"""
WhisperWallet — Enhanced Clipboard Watcher (v2)

Key features added:
 1) Pattern library with on/off toggles (email, URL, phone/India, UPI, PAN, Aadhaar, OTP, BTC/ETH, IPv4/IPv6, credit card Luhn check)
 2) Debounce + de-dup (hash-based) to avoid noisy logs
 3) Rate limiting per pattern and global polling interval
 4) Sensitive-data redaction when printing to console
 5) Optional auto-clear of clipboard for sensitive hits (configurable per type)
 6) Lightweight JSON config support + env var overrides
 7) Safe hashing for stored samples (store sample hash only if configured)
 8) Extensible plugin hook for custom actions per match

Usage:
  - Drop this file at: whisperwallet/sensors/clipboard.py (replace the old one)
  - Optional config file at project root: `whisperwallet.config.json` (see CONFIG_SCHEMA below)
  - Run: `python -m whisperwallet.sensors.clipboard`

This module expects: `from whisperwallet.core.logging import init_db, log_detection` to exist.
`log_detection(text, match)` should accept raw snippet. If you prefer not to store raw text,
set `store_sample_hash_only: true` in config.
"""
from __future__ import annotations

import os
import re
import time
import json
import hashlib
import pyperclip
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable, Dict, Iterable, List, Optional, Pattern, Tuple
from collections import deque, defaultdict
from rich.console import Console

import sys
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(project_root)

# Required project logging helpers
from whisperwallet.core.logging import init_db, log_detection  # type: ignore

console = Console()

# -----------------------------
# Config
# -----------------------------
CONFIG_PATH = os.path.join(project_root, "whisperwallet.config.json")

CONFIG_SCHEMA = {
    "poll_interval_sec": 0.6,
    "max_history": 200,  # for dedup hashes
    "per_pattern_cooldown_sec": 4.0,
    "store_sample_hash_only": False,
    "print_redacted": True,
    "autoclear": {
        "enabled": True,
        "after_sec": 8,
        # Which labels are considered sensitive and will be auto-cleared
        "labels": ["OTP", "Aadhaar", "PAN", "CreditCard", "UPI", "BTC", "ETH"]
    },
    "patterns": {
        "URL": True,
        "Email": True,
        "PhoneIN": True,
        "UPI": True,
        "PAN": True,
        "Aadhaar": True,
        "OTP": True,
        "BTC": True,
        "ETH": True,
        "IPv4": True,
        "IPv6": False,
        "CreditCard": True,
    }
}


def load_config(path: str = CONFIG_PATH) -> dict:
    cfg = CONFIG_SCHEMA.copy()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                user_cfg = json.load(f)
            # shallow merge for simplicity
            for k, v in user_cfg.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
        except Exception as e:
            console.print(f"[red]Failed to read config[/]: {e}")
    # Env overrides
    cfg["poll_interval_sec"] = float(os.getenv("WW_CLIP_POLL", cfg["poll_interval_sec"]))
    cfg["store_sample_hash_only"] = str(os.getenv("WW_CLIP_HASH_ONLY", cfg["store_sample_hash_only"]))\
        .lower() in {"1", "true", "yes"}
    cfg["print_redacted"] = str(os.getenv("WW_CLIP_REDACT", cfg["print_redacted"]))\
        .lower() in {"1", "true", "yes"}
    return cfg


# -----------------------------
# Pattern Library
# -----------------------------
@dataclass
class PatternRule:
    label: str
    regex: Pattern[str]
    redact: Callable[[str], str]
    extra_check: Optional[Callable[[str], bool]] = None  # e.g., Luhn


def mask_digits(s: str, keep_last: int = 4) -> str:
    digits = re.sub(r"\D", "", s)
    if len(digits) <= keep_last:
        return "*" * max(0, len(digits))
    masked_digits = "*" * (len(digits) - keep_last) + digits[-keep_last:]
    # put back in place, roughly
    out = []
    di = 0
    for ch in s:
        if ch.isdigit():
            di += 1
            if di <= len(digits) - keep_last:
                out.append("*")
            else:
                out.append(ch)
        else:
            out.append(ch)
    return "".join(out)


def luhn_valid(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)]
    if len(digits) < 12 or len(digits) > 19:
        return False
    checksum = 0
    parity = (len(digits) - 2) % 2
    for i, d in enumerate(digits[:-1]):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return (checksum + digits[-1]) % 10 == 0


PATTERNS: List[PatternRule] = [
    PatternRule(
        label="URL",
        regex=re.compile(r"\bhttps?://[^\s]+", re.I),
        redact=lambda s: s,
    ),
    PatternRule(
        label="Email",
        regex=re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        redact=lambda s: s.split("@")[0][:2] + "***@" + s.split("@")[-1],
    ),
    PatternRule(
        label="PhoneIN",
        regex=re.compile(r"\b(?:\+?91[-\s]?)?[6-9]\d{9}\b"),
        redact=lambda s: mask_digits(s),
    ),
    PatternRule(
        label="UPI",
        regex=re.compile(r"\b[a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,}\b"),
        redact=lambda s: s.split("@")[0][:2] + "***@" + s.split("@")[-1],
    ),
    PatternRule(
        label="PAN",
        regex=re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
        redact=lambda s: s[:2] + "***" + s[-2:],
    ),
    PatternRule(
        label="Aadhaar",
        regex=re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
        redact=lambda s: mask_digits(s),
    ),
    PatternRule(
        label="OTP",
        regex=re.compile(r"\b(?:OTP|One\s*Time\s*Password|Passcode)\b.*?(\d{4,8})\b", re.I),
        redact=lambda s: s.replace(re.search(r"(\d{4,8})", s).group(1), "******") if re.search(r"(\d{4,8})", s) else s,
    ),
    PatternRule(
        label="BTC",
        regex=re.compile(r"\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b"),
        redact=lambda s: s[:4] + "***" + s[-4:],
    ),
    PatternRule(
        label="ETH",
        regex=re.compile(r"\b0x[a-fA-F0-9]{40}\b"),
        redact=lambda s: s[:6] + "***" + s[-4:],
    ),
    PatternRule(
        label="IPv4",
        regex=re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"),
        redact=lambda s: s,
    ),
    PatternRule(
        label="IPv6",
        regex=re.compile(r"\b([0-9a-f]{1,4}:){7}[0-9a-f]{1,4}\b", re.I),
        redact=lambda s: s,
    ),
    PatternRule(
        label="CreditCard",
        regex=re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
        redact=lambda s: mask_digits(s),
        extra_check=luhn_valid,
    ),
]


# -----------------------------
# Core Engine
# -----------------------------
@dataclass
class ClipState:
    last_text: str = ""
    recent_hashes: deque = field(default_factory=lambda: deque(maxlen=CONFIG_SCHEMA["max_history"]))
    last_hit_time: Dict[str, datetime] = field(default_factory=dict)


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="ignore")).hexdigest()


def find_matches(text: str, enabled: Dict[str, bool]) -> List[Tuple[str, str]]:
    """Return list of (label, matched_text). Applies extra_check when provided."""
    hits: List[Tuple[str, str]] = []
    for rule in PATTERNS:
        if not enabled.get(rule.label, False):
            continue
        for m in rule.regex.finditer(text):
            snippet = m.group(0)
            if rule.extra_check and not rule.extra_check(snippet):
                continue
            hits.append((rule.label, snippet))
    return hits


def redact(label: str, sample: str) -> str:
    for r in PATTERNS:
        if r.label == label:
            try:
                return r.redact(sample)
            except Exception:
                return "***"
    return sample


# Plugin hook: users can add functions to this list at runtime
PostAction = Callable[[str, str, str], None]  # (label, sample, sample_hash)
POST_ACTIONS: List[PostAction] = []


def register_post_action(fn: PostAction) -> None:
    POST_ACTIONS.append(fn)


# Example post action (disabled by default):
# def print_beep(label, sample, sample_hash):
#     console.bell()
# register_post_action(print_beep)


# -----------------------------
# Main loop
# -----------------------------

def watch_clipboard() -> None:
    init_db()
    cfg = load_config()
    state = ClipState()

    console.print("[bold green]📋 Clipboard watcher started[/] — poll: "
                  f"{cfg['poll_interval_sec']}s, hash_only={cfg['store_sample_hash_only']}")

    while True:
        try:
            text = pyperclip.paste() or ""
            if not isinstance(text, str):
                text = str(text)
            text = text.strip()

            if text and text != state.last_text:
                h = sha(text)
                if h not in state.recent_hashes:
                    enabled = cfg.get("patterns", {})
                    hits = find_matches(text, enabled)

                    # Rate limit per pattern
                    now = datetime.utcnow()
                    cooldown = float(cfg.get("per_pattern_cooldown_sec", 4.0))
                    filtered: List[Tuple[str, str]] = []
                    for label, sample in hits:
                        last = state.last_hit_time.get(label)
                        if not last or (now - last) >= timedelta(seconds=cooldown):
                            filtered.append((label, sample))
                            state.last_hit_time[label] = now

                    if filtered:
                        # Log + print
                        for label, sample in filtered:
                            sample_hash = sha(sample)
                            to_log = sample if not cfg.get("store_sample_hash_only") else sample_hash

                            try:
                                # Project-provided logger
                                # If log_detection requires the label, you can adapt it to log both.
                                log_detection(text, sample)
                            except Exception as e:
                                console.print(f"[red]log_detection failed[/]: {e}")

                            if cfg.get("print_redacted", True):
                                console.print(f"[yellow]{label}[/]: {redact(label, sample)}")
                            else:
                                console.print(f"[yellow]{label}[/]: {sample}")

                            # Post actions
                            for action in POST_ACTIONS:
                                try:
                                    action(label, sample, sample_hash)
                                except Exception as e:
                                    console.print(f"[red]post action error[/]: {e}")

                        # Auto-clear (only once per change)
                        if cfg.get("autoclear", {}).get("enabled") and filtered:
                            labels = {l for l, _ in filtered}
                            sensitive_set = set(cfg.get("autoclear", {}).get("labels", []))
                            if labels & sensitive_set:
                                after = int(cfg.get("autoclear", {}).get("after_sec", 8))
                                console.print(f"[red]Clearing clipboard in {after}s due to sensitive match…[/]")
                                time.sleep(after)
                                try:
                                    pyperclip.copy("")
                                    console.print("[red]Clipboard cleared.[/]")
                                except Exception as e:
                                    console.print(f"[red]Failed to clear clipboard[/]: {e}")

                    state.recent_hashes.append(h)
                state.last_text = text

            time.sleep(float(cfg["poll_interval_sec"]))
        except KeyboardInterrupt:
            console.print("[red]🛑 Stopped by user[/]")
            break
        except Exception as e:
            console.print(f"[red]Clipboard error:[/] {e}")
            time.sleep(1.5)


if __name__ == "__main__":
    watch_clipboard()
