from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Use local data directory relative to package
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
DATA_DIR = PROJECT_ROOT / "data" / "series"

# Load environment variables from .env
env_path = PROJECT_ROOT / ".env"
if env_path.exists():
    load_dotenv(env_path)

OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "claude-3-5-sonnet-20241022")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")
CONTEXT7_API_KEY = os.getenv("CONTEXT7_API_KEY")
CLAUDE_API_KEY = (
    os.getenv("ANTHROPIC_API_KEY")
    or os.getenv("CLAUDE_API_KEY")
    or os.getenv("CLAUDE_CODE_API_KEY")
    or os.getenv("ANTHROPIC_AUTH_TOKEN")
)
CLAUDE_AUTH_TOKEN = os.getenv("ANTHROPIC_AUTH_TOKEN")
CLAUDE_BASE_URL = os.getenv("ANTHROPIC_BASE_URL")
CLAUDE_DEFAULT_MODELS = {
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": os.getenv("ANTHROPIC_DEFAULT_HAIKU_MODEL"),
    "ANTHROPIC_DEFAULT_SONNET_MODEL": os.getenv("ANTHROPIC_DEFAULT_SONNET_MODEL"),
    "ANTHROPIC_DEFAULT_OPUS_MODEL": os.getenv("ANTHROPIC_DEFAULT_OPUS_MODEL"),
}

for directory in [DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)
