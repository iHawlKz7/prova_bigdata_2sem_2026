# Modelo dimensional

**Grão do fato principal:** um evento (`event_id`) de um usuário sobre um produto em um instante. É o grão mais atômico disponível: permite recompor views, carrinhos e compras e qualquer agregação (receita, funil) sem perder detalhe.

| Tabela | Tipo | Chave | Justificativa |
|---|---|---|---|
| `fato_evento` | fato | `event_id` (degenerada) + FKs surrogate | medida `preco`; aditiva apenas para `purchase`, por isso receita filtra pelo tipo |
| `dim_data` | dimensão | `data_sk` (yyyymmdd) | análises por mês/semana/fim de semana sem funções sobre `ts` |
| `dim_tipo_evento` | dimensão | `tipo_evento_sk` | domínio pequeno e fixo; `etapa_funil` ordena o funil |
| `dim_produto` | dimensão SCD2 | `produto_sk` (natural: `product_id`) | categoria/preço mudam; histórico evita reescrever o passado |
| `dim_usuario` | dimensão | `usuario_sk` (natural: `user_id`) | `user_bucket` como atributo; ponto de pseudonimização (LGPD) |
| `fato_avaliacao` | fato | `review_id` | 2º processo de negócio (satisfação), liga a `dim_produto` – dimensão conformada |

**Medidas:** `preco` (receita), contagem de eventos (`COUNT`), `rating`, `qtd_tokens`. **Razões** (conversão) são calculadas na consulta, nunca armazenadas, porque não são aditivas.

DDL e consulta de negócio ("receita e conversão por categoria e mês"): [`modelo-dimensional.sql`](modelo-dimensional.sql). Na nuvem, a camada gold (`receita_por_categoria`, `funil_por_categoria`) é uma agregação pré-computada deste modelo.
