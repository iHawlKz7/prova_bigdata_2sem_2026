# Visualização

Gráficos gerados por `python3 scripts/graficos.py` a partir da saída do estágio `viz`.

## 1. Receita das 5 maiores categorias

![Receita das maiores categorias](img/receita_top_categorias.png)

- **Pergunta:** quais categorias concentram a receita e qual a distância entre elas?
- **Leitura:** a categoria livros apresenta a maior receita da amostra, com R$ 885,52, seguida por eletrônicos, com R$ 679,58, e moda, com R$ 251,16. A maior parte da receita está concentrada em livros e eletrônicos.
- **Por que barras horizontais ordenadas:** facilitam a comparação dos valores absolutos entre as categorias, permitindo identificar rapidamente o ranking e as diferenças de receita.

## 2. Participação no Top 5

![Participação no Top 5](img/participacao_top5.png)

- **Pergunta:** quanto da receita do Top 5 depende de cada categoria (risco de concentração)?
- **Leitura:** livros representa 48,76% da receita, eletrônicos 37,42% e moda 13,83%. Juntas, as categorias livros e eletrônicos concentram aproximadamente 86,18% da receita, indicando uma elevada concentração.
- **Por que barra empilhada 100% e não pizza:** a barra empilhada permite visualizar a composição percentual da receita em uma escala linear, facilitando a comparação das participações sem depender da interpretação de ângulos, como ocorre no gráfico de pizza.

## Observação

A amostra apresenta apenas três categorias com receita. Por isso, embora a visualização contemple até cinco categorias, somente três aparecem nos gráficos.

Os percentuais individuais podem apresentar pequenas diferenças na soma devido ao arredondamento. Os resultados correspondem exclusivamente à amostra local, pois a execução em escala na AWS não foi realizada.