from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .config import AutomatorConfig
from .extractor import extract_text, is_supported_file
from .llm_client import AnalysisResult, LLMAnalyzer


@dataclass
class ProcessedRecord:
    source_path: str
    organized_path: str
    summary_path: str
    content_hash: str
    processed_at: str
    analysis: AnalysisResult

    def to_dict(self) -> dict:
        return {
            "source_path": self.source_path,
            "organized_path": self.organized_path,
            "summary_path": self.summary_path,
            "content_hash": self.content_hash,
            "processed_at": self.processed_at,
            "analysis": self.analysis.to_dict(),
        }


class DocumentPipeline:
    """Orquestra leitura, análise por IA, cópia categorizada e geração de relatório."""

    def __init__(self, config: AutomatorConfig, force_offline: bool = False) -> None:
        self.config = config
        self.force_offline = force_offline
        self.analyzer = LLMAnalyzer(config)

    def process_directory(self, input_dir: Path, output_dir: Path) -> list[ProcessedRecord]:
        if not input_dir.exists():
            raise FileNotFoundError(f"Diretório de entrada não encontrado: {input_dir}")

        output_dir.mkdir(parents=True, exist_ok=True)
        files = sorted(p for p in input_dir.rglob("*") if is_supported_file(p))
        records: list[ProcessedRecord] = []

        for file_path in files:
            record = self.process_file(file_path, output_dir)
            records.append(record)

        self._write_index(output_dir, records)
        return records

    def process_file(self, file_path: Path, output_dir: Path) -> ProcessedRecord:
        text = extract_text(file_path, max_chars=self.config.max_chars)
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        analysis = self.analyzer.analyze(file_path.name, text, force_offline=self.force_offline)

        category_dir = output_dir / "organizados" / analysis.category
        summaries_dir = output_dir / "resumos"
        category_dir.mkdir(parents=True, exist_ok=True)
        summaries_dir.mkdir(parents=True, exist_ok=True)

        target_file = category_dir / file_path.name
        shutil.copy2(file_path, target_file)

        summary_file = summaries_dir / f"{file_path.stem}.summary.md"
        summary_file.write_text(self._render_summary_md(file_path.name, analysis), encoding="utf-8")

        return ProcessedRecord(
            source_path=str(file_path),
            organized_path=str(target_file),
            summary_path=str(summary_file),
            content_hash=content_hash,
            processed_at=datetime.now(timezone.utc).isoformat(),
            analysis=analysis,
        )

    def _render_summary_md(self, filename: str, analysis: AnalysisResult) -> str:
        actions = (
            "\n".join(f"- [ ] {item}" for item in analysis.action_items)
            if analysis.action_items
            else "- Nenhuma ação explícita identificada."
        )
        tags = ", ".join(f"`{tag}`" for tag in analysis.tags) if analysis.tags else "`sem-tags`"
        return (
            f"# {analysis.title}\n\n"
            f"- **Arquivo:** `{filename}`\n"
            f"- **Categoria:** `{analysis.category}`\n"
            f"- **Prioridade:** `{analysis.priority}`\n"
            f"- **Engine:** `{analysis.engine}`\n"
            f"- **Tags:** {tags}\n\n"
            f"## Resumo\n\n{analysis.summary}\n\n"
            f"## Próximas Ações\n\n{actions}\n"
        )

    def _write_index(self, output_dir: Path, records: list[ProcessedRecord]) -> None:
        json_path = output_dir / "report.json"
        json_path.write_text(
            json.dumps([r.to_dict() for r in records], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        lines = [
            "# Relatório de Triagem Documental",
            "",
            f"Total processado: **{len(records)}** arquivo(s).",
            "",
            "| Arquivo | Categoria | Prioridade | Ações | Engine |",
            "| :--- | :--- | :--- | :---: | :--- |",
        ]
        for rec in records:
            name = Path(rec.source_path).name
            lines.append(
                f"| `{name}` | `{rec.analysis.category}` | `{rec.analysis.priority}` "
                f"| {len(rec.analysis.action_items)} | `{rec.analysis.engine}` |"
            )

        (output_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
