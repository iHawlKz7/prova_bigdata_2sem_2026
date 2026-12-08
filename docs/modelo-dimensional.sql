-- =====================================================================
-- MercadoFacil – modelo dimensional (esquema estrela)
-- Tarefa 1: DDL das 6 tabelas   |   Tarefa 2: consulta analítica
-- Dialeto: SQL padrão (PostgreSQL; também roda em SQLite para testes)
-- Grão do fato principal: 1 evento de 1 usuário sobre 1 produto.
-- =====================================================================

-- ---------- TAREFA 1: TABELAS ----------

-- 1) Dimensão de data (chave surrogate = yyyymmdd)
CREATE TABLE dim_data (
    data_sk        INTEGER      PRIMARY KEY,
    data           DATE         NOT NULL UNIQUE,
    ano            SMALLINT     NOT NULL,
    trimestre      SMALLINT     NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    mes            SMALLINT     NOT NULL CHECK (mes BETWEEN 1 AND 12),
    dia            SMALLINT     NOT NULL CHECK (dia BETWEEN 1 AND 31),
    dia_semana     SMALLINT     NOT NULL CHECK (dia_semana BETWEEN 1 AND 7),
    fim_de_semana  BOOLEAN      NOT NULL
);

-- 2) Dimensão de tipo de evento (domínio fixo: view, add_to_cart, purchase)
CREATE TABLE dim_tipo_evento (
    tipo_evento_sk SMALLINT     PRIMARY KEY,
    event_type     VARCHAR(20)  NOT NULL UNIQUE,
    etapa_funil    SMALLINT     NOT NULL           -- 1=view, 2=add_to_cart, 3=purchase
);

-- 3) Dimensão de produto (SCD tipo 2: guarda histórico de categoria/preço)
--    Regras de integridade:
--      a) no máximo UMA versão corrente por produto (índice único parcial abaixo);
--      b) versao_corrente = TRUE  <=>  vigente_ate IS NULL (versão aberta);
--      c) quando fechada, vigente_ate > vigente_de.
CREATE TABLE dim_produto (
    produto_sk       BIGINT        PRIMARY KEY,
    product_id       BIGINT        NOT NULL,       -- chave natural
    category         VARCHAR(100)  NOT NULL,
    brand            VARCHAR(100),
    title            VARCHAR(300),
    preco_lista      NUMERIC(12,2),
    vigente_de       DATE          NOT NULL,
    vigente_ate      DATE,
    versao_corrente  BOOLEAN       NOT NULL,
    UNIQUE (product_id, vigente_de),
    CONSTRAINT ck_scd2_corrente_aberta CHECK (
        (versao_corrente = TRUE  AND vigente_ate IS NULL) OR
        (versao_corrente = FALSE AND vigente_ate IS NOT NULL)
    ),
    CONSTRAINT ck_scd2_periodo CHECK (vigente_ate IS NULL OR vigente_ate > vigente_de)
);

-- Impede duas versões "atuais" do mesmo produto: o índice só enxerga as linhas
-- correntes e exige product_id único entre elas.
CREATE UNIQUE INDEX ux_dim_produto_corrente
    ON dim_produto (product_id)
    WHERE versao_corrente = TRUE;
-- (Opcional, só PostgreSQL: impedir também períodos sobrepostos com uma
--  EXCLUDE USING gist (product_id WITH =, daterange(vigente_de, vigente_ate) WITH &&),
--  que exige a extensão btree_gist.)

-- 4) Dimensão de usuário
CREATE TABLE dim_usuario (
    usuario_sk   BIGINT    PRIMARY KEY,
    user_id      BIGINT    NOT NULL UNIQUE,        -- pseudonimizar em produção (LGPD)
    user_bucket  SMALLINT
);

-- 5) Fato de eventos (grão: 1 evento)
CREATE TABLE fato_evento (
    event_id        VARCHAR(64)    PRIMARY KEY,    -- dimensão degenerada
    data_sk         INTEGER        NOT NULL REFERENCES dim_data(data_sk),
    hora            SMALLINT       NOT NULL CHECK (hora BETWEEN 0 AND 23),
    ts_epoch        BIGINT         NOT NULL,
    usuario_sk      BIGINT         NOT NULL REFERENCES dim_usuario(usuario_sk),
    produto_sk      BIGINT         NOT NULL REFERENCES dim_produto(produto_sk),
    tipo_evento_sk  SMALLINT       NOT NULL REFERENCES dim_tipo_evento(tipo_evento_sk),
    preco           NUMERIC(12,2)  NOT NULL CHECK (preco > 0)   -- aditiva só para purchase
);

-- 6) Fato de avaliações (grão: 1 review)
CREATE TABLE fato_avaliacao (
    review_id    VARCHAR(32)  PRIMARY KEY,   -- texto, ex.: 'rev-000000000000'
    produto_sk   BIGINT       NOT NULL REFERENCES dim_produto(produto_sk),
    rating       SMALLINT     NOT NULL CHECK (rating BETWEEN 1 AND 5),
    qtd_tokens   INTEGER,
    sentimento   VARCHAR(3)   CHECK (sentimento IN ('pos', 'neu', 'neg'))
);

-- Índices nas chaves estrangeiras do fato (acelera os joins)
CREATE INDEX ix_fato_evento_data    ON fato_evento (data_sk);
CREATE INDEX ix_fato_evento_produto ON fato_evento (produto_sk);
CREATE INDEX ix_fato_evento_tipo    ON fato_evento (tipo_evento_sk);

-- ---------- TAREFA 2: CONSULTA ANALÍTICA ----------
-- Pergunta de negócio: "Qual a receita e a taxa de conversão de cada
-- categoria, mês a mês?"
--
-- COMO LER A TAXA DE CONVERSÃO:
--   taxa_conversao_eventos = nº de eventos 'purchase' ÷ nº de eventos 'view'
--   * Conta EVENTOS, não usuários únicos: se um usuário vê o mesmo produto 5 vezes
--     e compra 1 vez, o denominador é 5 (e não 1). Se compra 2 vezes, o numerador é 2.
--   * Por isso NÃO é "% de visitantes que compraram" e pode passar de 1,0
--     (compras sem view registrada, ou várias compras por view).
--   * Para a taxa por usuário, seria preciso COUNT(DISTINCT usuario_sk) em cada
--     etapa do funil, em vez de somar linhas.
SELECT d.ano,
       d.mes,
       p.category,
       SUM(CASE WHEN t.event_type = 'purchase' THEN f.preco ELSE 0 END)       AS receita,
       SUM(CASE WHEN t.event_type = 'view'     THEN 1 ELSE 0 END)             AS views,
       SUM(CASE WHEN t.event_type = 'purchase' THEN 1 ELSE 0 END)             AS compras,
       ROUND(
         SUM(CASE WHEN t.event_type = 'purchase' THEN 1 ELSE 0 END) * 1.0
         / NULLIF(SUM(CASE WHEN t.event_type = 'view' THEN 1 ELSE 0 END), 0)
       , 4)                                                                   AS taxa_conversao_eventos
FROM fato_evento f
JOIN dim_data        d ON d.data_sk        = f.data_sk
JOIN dim_produto     p ON p.produto_sk     = f.produto_sk
JOIN dim_tipo_evento t ON t.tipo_evento_sk = f.tipo_evento_sk
GROUP BY d.ano, d.mes, p.category
ORDER BY d.ano, d.mes, receita DESC;