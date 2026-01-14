"""Configuration management for claudolo."""

import json
from pathlib import Path
from typing import Optional


def get_config_path() -> Path:
    """Get the config file path."""
    return Path.home() / ".claudolo" / "config.json"


def load_config() -> dict:
    """Load config from file."""
    config_path = get_config_path()
    if config_path.exists():
        with open(config_path) as f:
            return json.load(f)
    return {}


def save_config(config: dict):
    """Save config to file."""
    config_path = get_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)


def get_api_key() -> Optional[str]:
    """Get API key from config or environment."""
    import os

    # First check environment
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key

    # Then check config file
    config = load_config()
    return config.get("anthropic_api_key")


def set_api_key(key: str):
    """Store API key in config."""
    config = load_config()
    config["anthropic_api_key"] = key
    save_config(config)
