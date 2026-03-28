import os
import json
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "htb-cli"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULTS = {
    "api_key": "",
    "base_url": "https://labs.hackthebox.com/api/v4/",
}


def load() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            data = json.load(f)
        return {**DEFAULTS, **data}
    return dict(DEFAULTS)


def save(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)
    os.chmod(CONFIG_FILE, 0o600)


def get_api_key() -> str:
    cfg = load()
    key = cfg.get("api_key") or os.environ.get("HTB_API_KEY", "")
    return key
