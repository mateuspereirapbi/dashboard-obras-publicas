-- Vistas de análise sobre fact_empreitadas (gerada por etl_obras.py)

-- 1. Ranking nacional de empreiteiros por valor adjudicado
-- Agrupa só pelo NIF: a mesma empresa aparece com o nome escrito de formas
-- diferentes (ex.: maiúsculas/minúsculas), e o NIF é o identificador único.
DROP VIEW IF EXISTS vw_top_empreiteiros;
CREATE VIEW vw_top_empreiteiros AS
SELECT
    adjudicatario_nif,
    MAX(adjudicatario_nome)                          AS adjudicatario_nome,
    COUNT(idcontrato)                                AS num_obras_ganhas,
    ROUND(SUM(precocontratual), 2)                   AS valor_total_adjudicado,
    ROUND(100.0 * SUM(precocontratual)
          / (SELECT SUM(precocontratual) FROM fact_empreitadas), 2) AS quota_valor_pct,
    RANK() OVER (ORDER BY SUM(precocontratual) DESC) AS ranking_nacional
FROM fact_empreitadas
WHERE adjudicatario_nif IS NOT NULL
GROUP BY adjudicatario_nif;

-- 2. Evolução mensal do investimento e variação face ao mês anterior
DROP VIEW IF EXISTS vw_evolucao_mensal;
CREATE VIEW vw_evolucao_mensal AS
WITH acumulado_mensal AS (
    SELECT
        mes_ano,
        COUNT(idcontrato)              AS total_obras,
        ROUND(SUM(precocontratual), 2) AS investimento_mes
    FROM fact_empreitadas
    WHERE mes_ano IS NOT NULL
    GROUP BY mes_ano
)
SELECT
    mes_ano,
    total_obras,
    investimento_mes,
    LAG(investimento_mes) OVER (ORDER BY mes_ano) AS investimento_mes_anterior,
    ROUND(100.0 * (investimento_mes - LAG(investimento_mes) OVER (ORDER BY mes_ano))
          / LAG(investimento_mes) OVER (ORDER BY mes_ano), 2) AS variacao_percentual_mom
FROM acumulado_mensal;

-- 3. Investimento por tipo de procedimento
DROP VIEW IF EXISTS vw_tipo_procedimento;
CREATE VIEW vw_tipo_procedimento AS
SELECT
    tipoprocedimento,
    COUNT(idcontrato)              AS quantidade_obras,
    ROUND(SUM(precocontratual), 2) AS valor_total_euros,
    ROUND(AVG(precocontratual), 2) AS valor_medio_euros
FROM fact_empreitadas
GROUP BY tipoprocedimento;

-- 4. Investimento por entidade adjudicante (agrupado pelo NIF)
DROP VIEW IF EXISTS vw_entidades_adjudicantes;
CREATE VIEW vw_entidades_adjudicantes AS
SELECT
    adjudicante_nif,
    MAX(adjudicante_nome)          AS adjudicante_nome,
    COUNT(idcontrato)              AS total_contratos,
    ROUND(SUM(precocontratual), 2) AS investimento_total_adjudicado,
    ROUND(AVG(precocontratual), 2) AS valor_medio_contrato
FROM fact_empreitadas
GROUP BY adjudicante_nif;

-- 5. Indicadores gerais (KPIs) num só registo
DROP VIEW IF EXISTS vw_kpis;
CREATE VIEW vw_kpis AS
SELECT
    COUNT(idcontrato)              AS total_obras,
    ROUND(SUM(precocontratual), 2) AS total_investido,
    ROUND(AVG(precocontratual), 2) AS valor_medio,
    ROUND(AVG(prazoexecucao), 1)   AS prazo_medio_dias,
    ROUND(SUM(poupanca), 2)        AS poupanca_total
FROM fact_empreitadas;

-- 6. Investimento por local de execução (para o mapa)
-- O campo vem como texto de lista, ex.: ['Portugal, Lisboa, Lisboa'];
-- tiramos os parênteses retos e as aspas.
DROP VIEW IF EXISTS vw_investimento_local;
CREATE VIEW vw_investimento_local AS
SELECT
    TRIM(REPLACE(REPLACE(REPLACE(localexecucao, '[', ''), ']', ''), '''', '')) AS local_execucao,
    COUNT(idcontrato)              AS total_obras,
    ROUND(SUM(precocontratual), 2) AS investimento
FROM fact_empreitadas
WHERE localexecucao IS NOT NULL
GROUP BY local_execucao;

