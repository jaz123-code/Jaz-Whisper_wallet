import time
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console
import pyautogui
from PIL import Image
import torch
import torchvision.transforms as transforms
from torchvision import models

# =========================
# PATH & CONSOLE
# =========================
try:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
    FLAGGED_DIR = PROJECT_ROOT / "flagged"
except Exception:
    PROJECT_ROOT = Path.cwd()
    SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
    FLAGGED_DIR = PROJECT_ROOT / "flagged"

console = Console()

# =========================
# CONFIGURATION
# =========================
CONFIG = {
    "prefix": "screenshot",
    "auto_delete": True,
    "delete_after_days": 7,
    "timestamp_format": "%Y%m%d_%H%M%S",

    # Loop mode
    "auto_capture": True,
    "interval_seconds": 60,

    # AI Detection
    "enable_detection": True,
    "child_protection": True,
    "confidence_threshold": 0.6
}

# =========================
# IMAGE CLASSIFIER (ResNet18)
# =========================
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = models.resnet18(pretrained=True)
model.eval().to(device)

# Preprocessing
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor()
])

# Load labels (ImageNet)
LABELS_PATH = Path(torch.hub.get_dir()) / "imagenet_classes.txt"
if not LABELS_PATH.exists():
    import urllib.request
    urllib.request.urlretrieve(
        "https://raw.githubusercontent.com/pytorch/hub/master/imagenet_classes.txt",
        LABELS_PATH
    )
imagenet_classes = [line.strip() for line in open(LABELS_PATH)]


def ensure_dirs():
    """Ensure directories exist."""
    for d in [SCREENSHOT_DIR, FLAGGED_DIR]:
        d.mkdir(parents=True, exist_ok=True)


def cleanup_old_screenshots():
    """Delete screenshots older than configured days."""
    if not CONFIG["auto_delete"]:
        return
    cutoff = datetime.now() - timedelta(days=CONFIG["delete_after_days"])
    deleted = 0
    for file in SCREENSHOT_DIR.glob("*.png"):
        try:
            if datetime.fromtimestamp(file.stat().st_mtime) < cutoff:
                file.unlink()
                deleted += 1
        except Exception as e:
            console.print(f"[red]⚠ Failed to delete {file}: {e}[/]")
    if deleted:
        console.print(f"[yellow]🧹 Deleted {deleted} old screenshot(s)[/]")


def detect_unwanted_content(image_path: Path):
    """Run AI detection for sensitive/unwanted content."""
    if not CONFIG["enable_detection"]:
        return False, None

    try:
        img = Image.open(image_path).convert("RGB")
        img_t = transform(img).unsqueeze(0).to(device)
        out = model(img_t)
        _, index = torch.max(out, 1)
        score = torch.nn.functional.softmax(out, dim=1)[0][index].item()
        label = imagenet_classes[index]

        # Simple heuristic for sensitive content
        sensitive_keywords = ["nude", "weapon", "gun", "blood", "violence", "child", "porn"]
        flagged = any(word in label.lower() for word in sensitive_keywords)

        if flagged and score >= CONFIG["confidence_threshold"]:
            flagged_path = FLAGGED_DIR / image_path.name
            image_path.rename(flagged_path)
            console.print(f"[red]🚨 Sensitive content detected: {label} ({score:.2f}) → moved to flagged[/]")
            return True, label
        return False, label

    except Exception as e:
        console.print(f"[red]⚠ Detection error: {e}[/]")
        return False, None


def take_screenshot():
    """Capture and save screenshot, then run detection."""
    ensure_dirs()
    timestamp = datetime.now().strftime(CONFIG["timestamp_format"])
    filepath = SCREENSHOT_DIR / f"{CONFIG['prefix']}_{timestamp}.png"

    try:
        # Capture
        screenshot = pyautogui.screenshot()
        screenshot.save(filepath)
        console.print(f"[green]📸 Saved:[/] {filepath}")

        # Cleanup
        cleanup_old_screenshots()

        # Detection
        flagged, label = detect_unwanted_content(filepath)
        if flagged and CONFIG["child_protection"]:
            console.print("[bold red]🛡 Child Protection: Harmful content flagged & isolated![/]")

    except Exception as e:
        console.print(f"[red]⚠ Screenshot failed: {e}[/]")


def run():
    """Run auto or manual mode."""
    if CONFIG["auto_capture"]:
        console.print(f"[cyan]⏳ Auto mode: every {CONFIG['interval_seconds']}s[/]")
        try:
            while True:
                take_screenshot()
                time.sleep(CONFIG["interval_seconds"])
        except KeyboardInterrupt:
            console.print("[red]🛑 Stopped by user[/]")
    else:
        take_screenshot()


if __name__ == "__main__":
    console.print("[bold cyan]🚀 Screenshot Watchdog Started[/]")
    run()
