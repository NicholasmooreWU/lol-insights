# scripts/utils.py
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUT_DIR = PROJECT_ROOT / "out"

def load_env():
    load_dotenv(PROJECT_ROOT / ".env")

def ensure_dirs():
    DATA_DIR.mkdir(exist_ok=True)
    (DATA_DIR / "raw_matches").mkdir(exist_ok=True)
    OUT_DIR.mkdir(exist_ok=True)

