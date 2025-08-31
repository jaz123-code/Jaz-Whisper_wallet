from pathlib import Path

# Go up to project root (src/whisperwallet/core/config.py → project root is parents[2])
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "whisperwallet.db"
