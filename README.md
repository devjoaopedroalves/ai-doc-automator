# AI Doc Automator

Automação em Python com IA para ler pastas de documentos (`.md`, `.txt`, `.csv`, `.json`, `.log`), classificar por categoria, extrair próximas ações, gerar resumos em Markdown e consolidar um relatório pronto para uso.

Funciona com qualquer API compatível com OpenAI (**OpenAI, Groq, OpenRouter ou Ollama local**) e inclui **modo heurístico offline** para rodar imediatamente sem precisar de chave de API.

## Funcionalidades

- **Classificação automática** em categorias (`financeiro`, `tecnico`, `reuniao`, `operacional`, `juridico`, `geral`).
- **Extração de tarefas (`action_items`)** e tags em formato estruturado.
- **Organização em pastas** sem alterar os arquivos originais (`output/organizados/<categoria>/`).
- **Relatórios prontos**: resumos individuais em Markdown (`output/resumos/`) + índice geral (`REPORT.md` e `report.json`).
- **Modo `--watch`** para monitorar uma pasta continuamente e processar novos arquivos automaticamente.
- **Zero dependências externas obrigatórias** (100% Python padrão 3.9+).

## Estrutura do Projeto

```text
ai-doc-automator/
├── examples/              # Documentos de exemplo para testar rapidamente
├── src/doc_automator/
│   ├── cli.py             # Interface de linha de comando
│   ├── config.py          # Leitura de variáveis de ambiente / .env
│   ├── extractor.py       # Extração segura de texto (.md, .txt, .csv, .json, .log)
│   ├── llm_client.py      # Cliente OpenAI-compatible + fallback heurístico
│   ├── pipeline.py        # Pipeline de processamento e geração de relatórios
│   └── watcher.py         # Monitoramento contínuo de pasta (--watch)
├── tests/
│   └── test_pipeline.py   # Testes automatizados (unittest)
└── pyproject.toml
```

## Como usar

### 1. Teste imediato (modo offline, sem API key)

```bash
PYTHONPATH=src python -m doc_automator examples --out output --offline
```

No PowerShell (Windows):

```powershell
$env:PYTHONPATH="src"; python -m doc_automator examples --out output --offline
```

### 2. Usando com IA (OpenAI, Groq ou Ollama)

Copie `.env.example` para `.env`, configure sua chave/modelo e execute:

```bash
cp .env.example .env
PYTHONPATH=src python -m doc_automator examples --out output
```

### 3. Monitoramento automático de pasta

```bash
PYTHONPATH=src python -m doc_automator ./entrada --out ./saida --watch --interval 5
```

## Testes

```bash
python -m unittest discover -s tests -v
```

## Licença

MIT — veja [LICENSE](LICENSE).
