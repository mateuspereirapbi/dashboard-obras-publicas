# Dashboard de empreitadas e investimento (contratação pública)

Análise dos contratos de **empreitadas de obras públicas** celebrados em Portugal entre **janeiro e outubro de 2026**, com dados abertos do Portal BASE. O projeto cobre todo o processo: extração e limpeza em **Python**, modelação e consultas em **SQL (SQLite)** e um dashboard em **Power BI** ligado às vistas SQL.

<img width="1296" height="733" alt="image" src="https://github.com/user-attachments/assets/c5366bb0-89aa-41ea-9be6-3ff9d7797cef" />


## Principais conclusões

| Indicador | Valor |
|---|---|
| Contratos analisados (CPV 45) | **9 893** |
| Investimento total | **3,80 mil M€** |
| Valor médio por contrato | **383,7 mil €** |
| Prazo médio de execução | **136 dias** |
| Poupança face ao preço base | **421 M€ (~10,7%)** |

- **Concurso público domina:** 72% do valor foi adjudicado por concurso público e 13% por ajuste direto.
- **Empreiteiros pouco concentrados:** os 10 maiores adjudicatários (agrupados por NIF) ficaram com 23,3% do valor; o maior, a ZAGOPE, com 4,4% numa única obra (167 M€).
- **Estratégias diferentes no topo do ranking:** há empresas que ganham poucas obras de grande dimensão (a ZAGOPE, com uma) e outras que ganham dezenas de obras mais pequenas (a Construções JJR, com 30).
- **Investimento irregular ao longo do ano**, com picos em março e julho (outubro tem dados apenas até dia 28).

## Arquitetura

1. **Extração e tratamento (`etl_obras.py`):** lê o ficheiro de contratos, filtra as empreitadas com CPV principal 45, converte preços e datas, extrai o nome e NIF do adjudicatário e da entidade adjudicante, calcula a poupança e grava a tabela `fact_empreitadas` em SQLite.
2. **Modelação (SQL):** vistas analíticas sobre a base SQLite:
   - `vw_top_empreiteiros`: ranking nacional de adjudicatários por valor adjudicado (`RANK() OVER`);
   - `vw_evolucao_mensal`: investimento mensal e variação face ao mês anterior (`LAG`);
   - `vw_tipo_procedimento`: obras, valor total e valor médio por tipo de procedimento;
   - `vw_entidades_adjudicantes`: investimento por entidade adjudicante;
   - `vw_kpis`: os indicadores gerais (obras, investimento, valor médio, prazo médio e poupança);
   - `vw_investimento_local`: investimento por local de execução, com o texto do local limpo.
3. **Visualização (`Dashboard_Obras_Publicas_2026.pbix`):** o Power BI liga-se às vistas SQL (com um script Python) e todos os gráficos vêm delas: cartões de KPI, investimento por tipo de procedimento, top 10 adjudicatários, mapa por local de execução e evolução mensal (com a variação face ao mês anterior nas dicas). Os cálculos ficam no SQL, onde são validados; o Power BI faz a visualização.

```sql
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
```

## Critérios e qualidade dos dados

- São consideradas as empreitadas de obras públicas cujo **CPV principal** começa por 45 (trabalhos de construção); as concessões ficam de fora.
- Foram removidos 66 registos sem preço contratual ou sem data de celebração.
- Os rankings agrupam pelo **NIF**, porque a mesma empresa aparece com o nome escrito de formas diferentes (por exemplo, em maiúsculas e minúsculas). Agrupar por nome contava a mesma empresa várias vezes.
- Há 1 contrato executado em Moçambique: é real, está incluído nos totais, mas foi filtrado do mapa, que mostra a distribuição nacional.
- A **poupança** só é calculada quando o preço base e o preço contratual são válidos e o preço base não excede 3× o contratual. Isto evita contar várias vezes o preço base de procedimentos com vários lotes, bem como erros de registo.

## Dados

Fonte: [Contratos públicos – Portal BASE (IMPIC), contratos de 2012 a 2026](https://dados.gov.pt/pt/datasets/contratos-publicos-portal-base-impic-contratos-de-2012-a-2026), em dados.gov.pt.
Ficheiro usado: `Contratos2026.json` (cerca de 570 MB, por isso não está incluído neste repositório). Data de extração: 29/10/2026.

## Como correr

1. Descarregar o ficheiro de contratos de 2026 e guardá-lo como `Contratos2026.json` na pasta do projeto.
2. `pip install pandas` e `python etl_obras.py`. É gerada a base `obras_publicas.db`.
3. Abrir a base no DB Browser for SQLite e criar as vistas (correr o views.sql).
4. Abrir o `.pbix` no Power BI Desktop, ajustar o caminho da base no script Python (Transformar dados → Origem) e carregar em **Atualizar**.

---

**Autor:** Mateus Alves Pereira · [LinkedIn](https://linkedin.com/in/mateusalvespereira)

