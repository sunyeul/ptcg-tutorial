import json
import os
from pathlib import Path

import kagglehub
from dotenv import load_dotenv

load_dotenv()

DEFAULT_COMPETITION_NAME = "pokemon-tcg-ai-battle"


def configure_kaggle_credentials() -> None:
    """Allow .env to contain the downloaded Kaggle API token JSON."""
    token = os.getenv("KAGGLE_API_TOKEN")
    if not token:
        return

    token = token.strip()
    if not token.startswith("{"):
        token_path = Path(token).expanduser()
        try:
            if token_path.is_file():
                token = token_path.read_text(encoding="utf-8").strip()
        except OSError:
            pass

    try:
        payload = json.loads(token)
    except json.JSONDecodeError:
        os.environ.setdefault("KAGGLE_KEY", token)
        return

    username = payload.get("username")
    key = payload.get("key")
    if not isinstance(username, str) or not isinstance(key, str):
        raise RuntimeError("KAGGLE_API_TOKEN JSON must contain username and key")

    os.environ.setdefault("KAGGLE_USERNAME", username)
    os.environ.setdefault("KAGGLE_KEY", key)


configure_kaggle_credentials()

COMPETITION_NAME = os.getenv("COMPETITION_NAME", DEFAULT_COMPETITION_NAME)

# Download latest version
path = kagglehub.competition_download(handle=COMPETITION_NAME, output_dir="./data/raw")

print("Path to competition files:", path)
