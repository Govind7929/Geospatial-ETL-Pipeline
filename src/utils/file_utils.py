import os
from pathlib import Path


def load_config(config_path: str = "config/config.yaml") -> dict:
    """
    Load pipeline configuration from YAML.
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    try:
        import yaml
    except ImportError as error:
        raise RuntimeError(
            "PyYAML is required to read config files. "
            "Install dependencies with: pip install -r requirements.txt"
        ) from error

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError(f"Config file is empty or invalid: {path}")

    return config


def create_directories(paths: dict) -> None:
    for path in paths.values():
        if path:
            os.makedirs(path, exist_ok=True)
