# Análise

## Resultados
| Item | Valor da amostra | Escala |
|---|---|---|
| `event_counts` | view: 40, add_to_cart: 14, purchase: 6 | Não executado na AWS |
| `top_category` | livros | Não executado na AWS |
| Usuários com receita | 6 | Não aferido |
| `ml_accuracy` | 0.9444 (94,44%) | Não aferido |
| `sentiment_counts` | neg: 10, neu: 3, pos: 2 | Não aferido |

## Por que `event_type_idx` não pode ser feature
`converteu` é 1 exatamente quando o evento é `purchase`, e `event_type_idx` é a codificação numérica de `event_type`. A feature **determina** o rótulo (vazamento de alvo): a acurácia seria ≈ 1,0 sem que o modelo aprendesse nada útil, e em produção o tipo do evento só é conhecido depois da conversão. Por isso usamos só `price`, `price_ratio` e `user_bucket`.

## Qualidade do modelo
Linha de base escolhida: **classificador da classe majoritária** (prevê sempre "não converteu"). Justificativa: o rótulo é desbalanceado (compras são minoria dos eventos), então a acurácia sozinha engana; a baseline mostra o piso a superar.

**Distribuição das classes** (mesma divisão do modelo: `random_state=42`, `test_size=0.3`):

| Classe | Treinamento | Teste |
|---|---:|---:|
| Não converteu (0) | 38 | 16 |
| Converteu (1) | 4 | 2 |
| **Total** | **42** | **18** |

- `acc_modelo` = **0.9444** (17 acertos em 18 eventos de teste).
- `acc_baseline` = **0.8889** (16 acertos em 18: a baseline acerta os 16 eventos "não converteu" e erra os 2 que converteram).
- Diferença: 0.9444 − 0.8889 = **0.0556, ou 5,56 pontos percentuais** a favor do modelo.

**Interpretação.** O modelo supera a baseline, mas a vantagem é de **um único evento de teste** (17 acertos contra 16). Como o teste tem 18 eventos, cada evento vale 5,56 pontos percentuais, então a diferença inteira corresponde a uma previsão. Isso mostra que o modelo não faz pior do que simplesmente "chutar sempre 0" e que parece captar algum sinal sobre as compras, mas não permite afirmar que ele aprendeu um padrão confiável de conversão. Também vale notar que a baseline já acerta 88,89%, justamente porque as compras são raras: grande parte da acurácia do modelo (0.9444) vem apenas de acertar a classe majoritária. Só com a acurácia não dá para saber *como* o modelo ganhou esse evento extra: ele pode ter acertado uma compra, ou as duas compras com um erro entre as não compras. Para distinguir, é preciso olhar a matriz de confusão e a precisão e o recall da classe "converteu".

**Limitação pelo tamanho e pelo desequilíbrio da amostra.**
- **Tamanho:** a amostra tem 60 eventos, e o teste tem 18. Com tão poucos exemplos, uma mudança em uma única previsão altera a acurácia em 5,56 pontos, e outra divisão treino/teste poderia inverter o resultado. Não há base para um teste estatístico de que o modelo seja melhor que a baseline.
- **Desequilíbrio:** só 6 dos 60 eventos são compras (10%): 4 no treinamento e 2 no teste. Com 4 exemplos positivos para aprender, o modelo tem pouco material sobre a classe que mais interessa, e com 2 exemplos positivos no teste o desempenho nessa classe é praticamente anedótico.
- **Consequência:** o 0.9444 descreve esta amostra e esta divisão específica; não deve ser extrapolado para o dataset em escala, que não foi aferido. Para uma avaliação confiável seria preciso mais dados, validação cruzada estratificada (que preserva a proporção de compras em cada partição) e métricas voltadas à classe minoritária (precisão, recall, F1, AUC).

Limitações: árvore sem poda tende a *overfitting*; as features não carregam sinal de comportamento prévio do usuário.

## Sentimento vs. `rating`
Cálculo feito sobre a amostra (`data/amostra/reviews.jsonl`), cruzando o CSV gerado por `./run.sh nlp` com o `rating` original. O script `scripts/sentimento_vs_rating.py` só imprime o resultado se o CSV bater com o classificador de `mercadofacil/stages/nlp.py`; a saída abaixo passou nessa conferência. Comandos executados, no container, sem rede:

```bash
docker run --rm --network none --hostname localhost \
  -v "$PWD:/app:ro" -v /tmp/mercadofacil-api:/saida \
  mercadofacil-prova \
  ./run.sh nlp --input /app/data/amostra --output /saida/sentiment.csv

docker run --rm --network none --hostname localhost \
  -v "$PWD:/app:ro" -v /tmp/mercadofacil-api:/saida:ro \
  mercadofacil-prova \
  python scripts/sentimento_vs_rating.py /app/data/amostra/reviews.jsonl /saida/sentiment.csv
```

**Tabela cruzada** (linhas = `rating`, colunas = sentimento calculado; 15 reviews):

| rating | neg | neu | pos | total |
|---:|---:|---:|---:|---:|
| 1 | 5 | 0 | 0 | 5 |
| 2 | 5 | 0 | 0 | 5 |
| 3 | 0 | 3 | 0 | 3 |
| 4 | 0 | 0 | 2 | 2 |

**Rating médio por sentimento calculado:**

| sentimento | reviews | rating médio |
|---|---:|---:|
| neg | 10 | 1,50 |
| neu | 3 | 3,00 |
| pos | 2 | 4,00 |

Os ratings médios crescem de `neg` para `neu` e para `pos`: o léxico acompanha a nota dada pelo cliente. Não aparece nenhuma review fora da diagonal (nenhuma nota baixa classificada como positiva, ou o contrário).

**O que significa a concordância de 15/15 (100%).** Para medir a concordância, usamos uma regra de comparação simples: notas 1 e 2 são "negativas", nota 3 é "neutra" e notas 4 e 5 são "positivas". Em seguida, vemos se a classe que o léxico calculou a partir do texto é a mesma que a nota sugere. Em linguagem simples: em todas as 15 reviews, o que o texto "dizia" segundo o léxico apontava para o mesmo lado da nota de estrelas. Ou seja, nesta amostra o classificador nunca contrariou o cliente. Duas ressalvas sobre esse número: (1) a regra 1-2/3/4-5 é uma convenção nossa, não um gabarito oficial (uma nota 3, por exemplo, pode ser um texto misto, e não necessariamente neutro); (2) 100% descreve estas 15 reviews, não a qualidade do classificador em geral.

**Limitação do tamanho da amostra.** São só 15 reviews, e isso restringe o que se pode concluir:
- Cada review vale cerca de 6,7 pontos percentuais; um único erro derrubaria a concordância para 93,3%. Por isso "100%" não é evidência forte de que o método seja perfeito.
- As classes são pequenas: `pos` tem 2 reviews e `neu` tem 3, então as médias de rating dessas classes (4,00 e 3,00) são instáveis.
- Não há nenhuma review com nota 5 na amostra, então não sabemos como o léxico se comporta nas notas mais altas.
- A amostra é pequena demais para qualquer teste estatístico, e o resultado não deve ser extrapolado ao dataset em escala, que não foi aferido.
- Hipótese ainda não verificada: como os dados vêm de um gerador (`gerar_dados.py`), os textos podem ter sido produzidos de forma coerente com a nota, o que favoreceria a concordância. Em reviews reais, com negação, ironia e pontuação (ver a seção seguinte), é provável que o resultado seja pior.

## Limitações do léxico e melhorias
O classificador usa `text.split()` e compara cada token, em minúsculas, com o léxico por **igualdade exata**. Consequências:

- **Acentos:** `não` e `nao` são palavras diferentes. O léxico negativo só tem `nao` (sem acento); um `não` acentuado não é reconhecido como negativo.
- **Negação:** não é tratada. Exemplos, conforme o código: "não gostei" → `gostei` conta como positivo e `não` não conta → **pos** (o oposto do sentido). "nao gostei" → `nao` negativo e `gostei` positivo → empate → **neu**.
- **Pontuação:** o token inclui a pontuação colada. "ótima!" e "gostei." não casam com `otima` e `gostei`; por isso "nao gostei." vira **neg** (só `nao` casa), enquanto "nao gostei" vira **neu**. A mesma frase muda de classe só por causa do ponto.
- **Outros limites:** ironia, flexões, intensidade e léxico pequeno; palavras como "muito", "bastante", "qualidade" e "nao" são ambíguas.

Melhorias: normalizar acentos (`não` → `nao`) e pontuação antes de comparar, tratar negação por janela de tokens, usar um léxico maior (ex. SentiLex/OpLexicon), ou um modelo supervisionado (TF-IDF + regressão logística) treinado com `rating` como rótulo fraco.