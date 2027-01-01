"""Load Neon CLI environment files before application settings are imported."""
from pathlib import Path
from dotenv import load_dotenv


def load_environment(root=None):
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    # The deployment environment takes precedence; Neon uses .env when present.
    load_dotenv(root / ".env", override=False)
    load_dotenv(root / ".env.local", override=False)


load_environment()
