import os
import sys
import threading
import time
import glob
from datetime import datetime, timedelta

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)

src_path = os.path.join(project_root, 'src')
sys.path.append(src_path)

from rich.console import Console
from whisperwallet.core.log_viewer import display_logs
from whisperwallet.core.logging import log_event
from whisperwallet.sensors.clipboard import watch_clipboard
from whisperwallet.sensors.screenshots import run
from whisperwallet.sensors.screenshots import cleanup_old_screenshots
# Commenting out failing import until screenshots module is fixed
# from whisperwallet.sensors.screenshots import watch_screenshots

console = Console()

# Threads for watchers
clipboard_thread = None
screenshot_thread = None


def start_clipboard_watcher():
    global clipboard_thread
    if clipboard_thread is None or not clipboard_thread.is_alive():
        clipboard_thread = threading.Thread(target=watch_clipboard, daemon=True)
        clipboard_thread.start()
        log_event("System", "Clipboard watcher started in background")
        console.print("[green]✅ Clipboard watcher running in background[/]")
    else:
        console.print("[yellow]⚠ Clipboard watcher is already running[/]")


def start_screenshot_watcher(interval=10):
    global screenshot_thread
    if screenshot_thread is None or not screenshot_thread.is_alive():
        screenshot_thread = threading.Thread(target=lambda: run(), daemon=True)
        screenshot_thread.start()
        log_event("System", "Screenshot watcher started in background")
        console.print("[green]✅ Screenshot watcher running in background[/]")
    else:
        console.print("[yellow]⚠ Screenshot watcher is already running[/]")


def cleanup_screenshots():
    try:
        cleanup_old_screenshots()
        console.print("[green]✅ Old screenshots cleaned up successfully[/]")
        log_event("System", "Old screenshots cleaned up")
    except Exception as e:
        console.print(f"[red]Error cleaning up screenshots: {str(e)}[/]")
        log_event("Error", f"Screenshot cleanup error: {str(e)}")


def main():
    console.print("[bold green]🚀 WhisperWallet Started[/]")
    log_event("System", "WhisperWallet application started")

    while True:
        try:
            console.print("\n[cyan]Menu:[/]")
            console.print("1. Run Clipboard Watcher")
            console.print("2. View Logs")
            console.print("3. Run Screenshot Watcher")
            console.print("4. Clean Old Screenshots")
            console.print("5. Exit")

            choice = input("Enter choice: ")

            if choice == "1":
                start_clipboard_watcher()

            elif choice == "2":
                console.print("[blue]📜 Showing latest logs...[/]")
                display_logs(limit=10)

            elif choice == "3":
                start_screenshot_watcher(interval=10)

            elif choice == "4":
               
                cleanup_screenshots()

            elif choice == "5":
                log_event("System", "WhisperWallet exited by user")
                console.print("[red]👋 Exiting WhisperWallet[/]")
                break

            else:
                console.print("[yellow]⚠ Invalid choice, try again![/]")

            # Small pause so menu refresh looks cleaner
            time.sleep(0.5)

        except Exception as e:
            console.print(f"[red]An error occurred: {str(e)}[/]")
            log_event("Error", f"Main menu error: {str(e)}")


if __name__ == "__main__":
    main()


