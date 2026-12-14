from __future__ import annotations

import csv
import io
import json
from pathlib import Path

SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".json", ".csv", ".log"}


def is_supported_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS


def extract_text(path: Path, max_chars: int = 12000) -> str:
    """Extrai texto limpo de arquivos suportados com truncamento seguro."""
    ext = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="replace")

    if ext == ".json":
        try:
            parsed = json.loads(raw)
            text = json.dumps(parsed, ensure_ascii=False, indent=2)
        except json.JSONDecodeError:
            text = raw
    elif ext == ".csv":
        reader = csv.reader(io.StringIO(raw))
        rows = [" | ".join(cell.strip() for cell in row) for row in reader if any(row)]
        text = "\n".join(rows)
    else:
        text = raw

    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if len(cleaned) > max_chars:
        return cleaned[:max_chars] + "\n...[conteúdo truncado]"
    return cleaned
