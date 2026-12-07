# API de consulta

Serviço HTTP somente leitura (stdlib Python, `ThreadingHTTPServer`: um processo, uma thread por requisição).

## Subir
```bash
./run.sh api --input <dir com revenue_by_category.csv top_categories.csv dashboard_dataset.csv pipeline_summary.json> [--port 8000]
```
Escuta em `0.0.0.0`; arquivos são lidos na inicialização. Falta de arquivo → erro e código ≠ 0.

## Endpoints
| Método e caminho | Resposta |
|---|---|
| `GET /health` | `{"status": "ok"}` |
| `GET /receita-por-categoria` | `[{"category": "...", "revenue": "0.00"}]` ordenada por categoria |
| `GET /receita-por-categoria/{categoria}` | objeto acima; inexistente → `404 {"erro": "..."}` (categoria com URL-encoding) |
| `GET /top-categorias` | `[{"category","pct_share","rank":int,"revenue"}]` por `rank` |
| `GET /resumo` | conteúdo de `pipeline_summary.json` |

Erros: caminho inexistente `404`, método não permitido `405`, ambos `{"erro": "<mensagem>"}`. JSON UTF-8 com chaves ordenadas.

## Exemplos
```bash
curl localhost:8000/health
# {"status": "ok"}
curl localhost:8000/receita-por-categoria/Eletronicos
# {"category": "Eletronicos", "revenue": "12345.67"}
curl -X POST localhost:8000/health
# 405 {"erro": "método POST não permitido em /health"}
```
Testes: `tests/test_api.py` (inclui 200 requisições concorrentes).
