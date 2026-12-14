from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from .config import AutomatorConfig

CATEGORIES = ("financeiro", "tecnico", "reuniao", "operacional", "juridico", "geral")

SYSTEM_PROMPT = """Você é um assistente de automação documental.
Analise o documento fornecido e responda APENAS com um objeto JSON válido contendo:
{
  "title": "título curto e claro",
  "category": "uma entre: financeiro, tecnico, reuniao, operacional, juridico, geral",
  "priority": "alta, media ou baixa",
  "summary": "resumo objetivo em até 3 frases",
  "action_items": ["lista de ações práticas extraídas do texto"],
  "tags": ["3 a 5 palavras-chave em minúsculas sem acento"]
}"""


@dataclass
class AnalysisResult:
    title: str
    category: str
    priority: str
    summary: str
    action_items: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    engine: str = "heuristic"

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "category": self.category,
            "priority": self.priority,
            "summary": self.summary,
            "action_items": self.action_items,
            "tags": self.tags,
            "engine": self.engine,
        }


class LLMAnalyzer:
    """Cliente compatível com APIs OpenAI/Groq/Ollama com fallback heurístico offline."""

    def __init__(self, config: AutomatorConfig) -> None:
        self.config = config

    def analyze(self, filename: str, content: str, force_offline: bool = False) -> AnalysisResult:
        if not force_offline and self.config.has_llm:
            try:
                return self._call_llm(filename, content)
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
                pass
        return self._heuristic_analyze(filename, content)

    def _call_llm(self, filename: str, content: str) -> AnalysisResult:
        payload = {
            "model": self.config.model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Arquivo: {filename}\n\nConteúdo:\n{content}",
                },
            ],
        }
        req = urllib.request.Request(
            f"{self.config.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
            body = json.loads(resp.read().decode("utf-8"))

        raw_text = body["choices"][0]["message"]["content"]
        parsed = _extract_json_object(raw_text)
        category = str(parsed.get("category", "geral")).lower().strip()
        if category not in CATEGORIES:
            category = "geral"

        priority = str(parsed.get("priority", "media")).lower().strip()
        if priority not in {"alta", "media", "baixa"}:
            priority = "media"

        return AnalysisResult(
            title=str(parsed.get("title") or filename),
            category=category,
            priority=priority,
            summary=str(parsed.get("summary") or "Resumo indisponível."),
            action_items=[str(item).strip() for item in parsed.get("action_items", []) if str(item).strip()],
            tags=[str(tag).lower().strip() for tag in parsed.get("tags", []) if str(tag).strip()][:5],
            engine=f"llm:{self.config.model}",
        )

    def _heuristic_analyze(self, filename: str, content: str) -> AnalysisResult:
        lower = content.lower()
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        title = lines[0].lstrip("#").strip()[:80] if lines else filename

        category_keywords = {
            "financeiro": ("fatura", "pagamento", "orcamento", "orçamento", "nota fiscal", "r$", "custo", "receita"),
            "tecnico": ("api", "deploy", "bug", "erro", "servidor", "python", "banco de dados", "endpoint", "docker"),
            "reuniao": ("reunião", "reuniao", "ata", "participantes", "pauta", "sprint", "alinhamento"),
            "juridico": ("contrato", "cláusula", "clausula", "termo", "lgpd", "jurídico", "assinatura"),
            "operacional": ("entrega", "processo", "checklist", "estoque", "suporte", "chamado"),
        }
        category = "geral"
        best_hits = 0
        for candidate, words in category_keywords.items():
            hits = sum(1 for word in words if word in lower)
            if hits > best_hits:
                best_hits = hits
                category = candidate

        if any(w in lower for w in ("urgente", "crítico", "critico", "hoje", "imediato", "bloqueio", "prazo")):
            priority = "alta"
        elif any(w in lower for w in ("próxima semana", "proxima semana", "revisar", "agendar", "pendente")):
            priority = "media"
        else:
            priority = "baixa"

        action_items: list[str] = []
        action_pattern = re.compile(r"^([-*•]|\d+[.)]|\[[ ]?\])\s*(.+)$")
        for line in lines:
            match = action_pattern.match(line)
            if match:
                item = match.group(2).strip()
                if len(item) >= 6:
                    action_items.append(item)
            elif any(line.lower().startswith(prefix) for prefix in ("todo:", "ação:", "acao:", "pendente:")):
                action_items.append(line.split(":", 1)[1].strip())

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join(lines[:6])) if s.strip()]
        summary = " ".join(sentences[:2])[:320] if sentences else "Documento sem conteúdo textual suficiente."

        words = re.findall(r"[a-zA-ZÀ-ÿ]{4,}", lower)
        stopwords = {
            "para", "como", "mais", "isso", "esse", "esta", "está", "pelo", "pela",
            "sobre", "entre", "todos", "todas", "pode", "será", "sera", "foram",
            "fazer", "feito", "aqui", "onde", "quando", "muito", "ainda", "depois",
        }
        freq: dict[str, int] = {}
        for word in words:
            if word not in stopwords:
                freq[word] = freq.get(word, 0) + 1
        top_tags = [w for w, _ in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:5]]

        return AnalysisResult(
            title=title,
            category=category,
            priority=priority,
            summary=summary,
            action_items=action_items[:8],
            tags=top_tags,
            engine="heuristic-offline",
        )


def _extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("JSON não encontrado na resposta do LLM.")
    return json.loads(text[start : end + 1])
