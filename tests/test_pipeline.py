from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from doc_automator.config import AutomatorConfig
from doc_automator.pipeline import DocumentPipeline


class DocumentPipelineTests(unittest.TestCase):
    def test_process_directory_offline_organizes_and_generates_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inbox = root / "entrada"
            out = root / "saida"
            inbox.mkdir()

            (inbox / "ata.md").write_text(
                "# Ata de Reunião\nPauta de sprint urgente.\n- Validar deploy hoje\n- Atualizar docs\n",
                encoding="utf-8",
            )
            (inbox / "fatura.txt").write_text(
                "Fatura de pagamento mensal no valor de R$ 950,00.\n- Enviar nota fiscal para aprovação.\n",
                encoding="utf-8",
            )

            pipeline = DocumentPipeline(AutomatorConfig(), force_offline=True)
            records = pipeline.process_directory(inbox, out)

            self.assertEqual(len(records), 2)
            self.assertTrue((out / "REPORT.md").exists())
            self.assertTrue((out / "report.json").exists())

            report_data = json.loads((out / "report.json").read_text(encoding="utf-8"))
            categories = {Path(item["source_path"]).name: item["analysis"]["category"] for item in report_data}
            self.assertEqual(categories["ata.md"], "reuniao")
            self.assertEqual(categories["fatura.txt"], "financeiro")

            for rec in records:
                self.assertTrue(Path(rec.organized_path).exists())
                self.assertTrue(Path(rec.summary_path).exists())


if __name__ == "__main__":
    unittest.main()
