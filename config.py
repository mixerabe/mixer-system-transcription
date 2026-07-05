"""
Configuration for the transcription tool.

Reads the OpenAI API key from the OPENAI_API_KEY environment variable,
falling back to mixer-system/settings.json when run inside a Mixer System vault.
"""

import os
import json
from pathlib import Path


def _load_settings():
    """Find mixer-system/settings.json by walking up from the current directory."""
    d = Path.cwd()
    for candidate in [d, *d.parents]:
        s = candidate / "mixer-system" / "settings.json"
        if s.exists():
            try:
                return json.loads(s.read_text())
            except Exception:
                return {}
    return {}


_settings = _load_settings()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or _settings.get("openai_api_key")

MAX_WORKERS = 4  # parallel transcription threads
