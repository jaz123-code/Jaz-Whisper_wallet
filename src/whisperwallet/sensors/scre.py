import time
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console
import pyautogui

# Project root and screenshots directory
try:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
except Exception as e:
    # Fallback to current directory if path resolution fails
    PROJECT_ROOT = Path.cwd()
    SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"

console = Console()

# =========================
# CONFIGURATION (edit here)
# =========================
CONFIG = {
    "prefix": "screenshot",       # custom filename prefix
    "auto_delete": True,          # enable/disable old screenshot cleanup
    "delete_after_days": 7,       # days after which old screenshots are deleted
    "timestamp_format": "%Y%m%d_%H%M%S",  # filename timestamp format

    # Loop mode
    "auto_capture": True,         # if True, take screenshots in a loop
    "interval_seconds": 60,       # interval between screenshots (in seconds)
}


def ensure_screenshot_dir():
    """Ensure screenshots directory exists."""
    try:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        console.print(f"[red]Failed to create screenshot directory: {e}[/]")
        sys.exit(1)


def cleanup_old_screenshots():
    """Delete screenshots older than configured days."""
    if not CONFIG["auto_delete"]:
        return

    cutoff = datetime.now() - timedelta(days=CONFIG["delete_after_days"])
    deleted_files = 0

    try:
        for file in SCREENSHOT_DIR.glob("*.png"):
            try:
                mtime = datetime.fromtimestamp(file.stat().st_mtime)
                if mtime < cutoff:
                    file.unlink()
                    deleted_files += 1
            except OSError as e:
                console.print(f"[red]Failed to delete {file.name}: {e}[/]")
            except Exception as e:
                console.print(f"[red]Unexpected error with {file.name}: {e}[/]")

    except Exception as e:
        console.print(f"[red]Failed to scan screenshot directory: {e}[/]")
        return

    if deleted_files > 0:
        console.print(f"[yellow]🧹 Cleaned up {deleted_files} old screenshot(s).[/]")


def take_screenshot():
    """Capture and save a screenshot with prefix + timestamp."""
    ensure_screenshot_dir()

    try:
        timestamp = datetime.now().strftime(CONFIG["timestamp_format"])
        filename = f"{CONFIG['prefix']}_{timestamp}.png"
        filepath = SCREENSHOT_DIR / filename

        # Take screenshot
        screenshot = pyautogui.screenshot()
        screenshot.save(filepath)

        console.print(f"[green]📸 Screenshot saved:[/] {filepath}")

        # Cleanup old files after saving new one
        cleanup_old_screenshots()
    except Exception as e:
        console.print(f"[red]Failed to take screenshot: {e}[/]")


def run():
    """Run in manual or loop mode depending on config."""
    if CONFIG["auto_capture"]:
        console.print(
            f"[cyan]⏳ Auto-capture mode enabled. Taking screenshots every {CONFIG['interval_seconds']}s...[/]"
        )
        try:
            while True:
                take_screenshot()
                time.sleep(CONFIG["interval_seconds"])
        except KeyboardInterrupt:
            console.print("[red]🛑 Auto-capture stopped by user.[/]")
        except Exception as e:
            console.print(f"[red]Error in auto-capture mode: {e}[/]")
            sys.exit(1)
    else:
        console.print("[cyan]📸 Manual mode - Taking one screenshot...[/]")
        take_screenshot()


if __name__ == "__main__":
    console.print("[bold cyan]🚀 Screenshot module started[/]")
    run()

 