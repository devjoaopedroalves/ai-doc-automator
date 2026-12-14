from __future__ import annotations

import time
from pathlib import Path

from .extractor import is_supported_file
from .pipeline import DocumentPipeline


def watch_directory(
    pipeline: DocumentPipeline,
    input_dir: Path,
    output_dir: Path,
    interval_seconds: float = 3.0,
) -> None:
    """Monitora uma pasta e processa novos arquivos ou arquivos alterados automaticamente."""
    seen: dict[Path, float] = {}
    print(f"[watch] Monitorando '{input_dir}' a cada {interval_seconds:.1f}s (Ctrl+C para encerrar)...")
    try:
        while True:
            for file_path in sorted(p for p in input_dir.rglob("*") if is_supported_file(p)):
                mtime = file_path.stat().st_mtime
                if seen.get(file_path) != mtime:
                    record = pipeline.process_file(file_path, output_dir)
                    seen[file_path] = mtime
                    print(
                        f"[ok] {file_path.name} -> categoria={record.analysis.category} "
                        f"prioridade={record.analysis.priority}"
                    )
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("\n[watch] Monitoramento encerrado.")
