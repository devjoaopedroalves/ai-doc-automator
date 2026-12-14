from __future__ import annotations

import argparse
from pathlib import Path

from .config import AutomatorConfig
from .pipeline import DocumentPipeline
from .watcher import watch_directory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc-automator",
        description="Triagem, resumo e organização automática de documentos com IA.",
    )
    parser.add_argument("input_dir", type=Path, help="Diretório com documentos de entrada")
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=Path("output"),
        help="Diretório de saída para arquivos organizados e relatórios (padrão: ./output)",
    )
    parser.add_argument(
        "--env",
        type=Path,
        default=Path(".env"),
        help="Caminho opcional para arquivo .env (padrão: ./.env)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Força o modo heurístico local sem chamadas externas à API de LLM",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Mantém o monitoramento contínuo da pasta de entrada",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=3.0,
        help="Intervalo em segundos no modo --watch (padrão: 3.0)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = AutomatorConfig.from_env(args.env)
    pipeline = DocumentPipeline(config=config, force_offline=args.offline)

    if args.watch:
        watch_directory(pipeline, args.input_dir, args.out, interval_seconds=args.interval)
        return 0

    records = pipeline.process_directory(args.input_dir, args.out)
    print(f"Processados {len(records)} documento(s) em '{args.out}'.")
    for rec in records:
        print(
            f" - {Path(rec.source_path).name}: [{rec.analysis.category}] "
            f"(prioridade: {rec.analysis.priority}, ações: {len(rec.analysis.action_items)})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
