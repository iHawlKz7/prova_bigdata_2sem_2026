# Regras da camada silver

Entrada: `raw/` (inalterado). Saída válida: `silver/`. Rejeitados: `quarentena/` com coluna `motivo`. As regras são avaliadas **em ordem**; o primeiro motivo aplicável vence.

## Eventos (`silver/events`, particionado por `event_type`)
| # | Regra | Motivo na quarentena |
|---|---|---|
| 1 | `event_id` nulo ou vazio | `event_id_nulo` |
| 2 | `user_id` nulo ou não conversível para inteiro | `user_id_nulo_ou_invalido` |
| 3 | `product_id` nulo/não conversível | `product_id_nulo_ou_invalido` |
| 4 | `event_type` nulo | `event_type_nulo` |
| 5 | `event_type` ∉ {`view`,`add_to_cart`,`purchase`} | `event_type_fora_do_dominio` |
| 6 | `price` nulo/não numérico | `price_nulo_ou_invalido` |
| 7 | `price` ≤ 0 ou NaN | `price_invalido` |
| 8 | `ts` nulo ou ≤ 0 | `ts_invalido` |
| 9 | duplicata de `event_id` (mantém o de menor `ts`; desempate por `user_id`) | `event_id_duplicado` |

Tipagem: `event_id` string; `user_id`, `product_id`, `ts` long; `price` double; coluna derivada `dt` (data UTC).

## Produtos (`silver/products`)
| Regra | Motivo |
|---|---|
| `product_id` nulo | `product_id_nulo` |
| `category` nula/vazia | `category_nula` |
| `price` nulo ou ≤ 0 | `price_invalido` |
| `product_id` duplicado (mantém o primeiro por `title`) | `product_id_duplicado` |

## Observações
- Eventos cujo `product_id` não existe no catálogo ficam na silver, mas **não entram na gold** (join interno); é medida de qualidade a monitorar.
- Conferência: `silver + quarentena = raw` (nº de linhas).
