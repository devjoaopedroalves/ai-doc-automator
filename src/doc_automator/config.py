from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AutomatorConfig:
    """Configuração de execução do pipeline e provedor LLM."""

    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    timeout_seconds: int = 45
    max_chars: int = 12000

    @property
    def has_llm(self) -> bool:
        return bool(self.api_key.strip())

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> "AutomatorConfig":
        if env_file and env_file.exists():
            _load_dotenv(env_file)
        return cls(
            api_key=os.environ.get("LLM_API_KEY", os.environ.get("OPENAI_API_KEY", "")),
            base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
            timeout_seconds=int(os.environ.get("LLM_TIMEOUT", "45")),
        )


def _load_dotenv(path: Path) -> None:
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
