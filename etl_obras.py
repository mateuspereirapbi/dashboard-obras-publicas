# ==============================================================================
# ETL - Contratos de Obras Públicas (Portal BASE, 2026)
# Lê o ficheiro bruto, filtra empreitadas de obras públicas, limpa os dados e
# grava-os numa base de dados SQLite para análise em SQL e Power BI.
# ==============================================================================
import pandas as pd
import sqlite3

print("=== INÍCIO DO PROCESSAMENTO ===")

# ------------------------------------------------------------------------------
# BLOCO 1: CARREGAR OS DADOS BRUTOS
# ------------------------------------------------------------------------------
NOME_FICHEIRO = "Contratos2026.json"
print(f"1. A carregar o ficheiro '{NOME_FICHEIRO}'...")

if NOME_FICHEIRO.endswith(".json"):
    df_bruto = pd.read_json(NOME_FICHEIRO)
elif NOME_FICHEIRO.endswith(".xlsx"):
    df_bruto = pd.read_excel(NOME_FICHEIRO)
else:
    df_bruto = pd.read_csv(NOME_FICHEIRO, sep=";", encoding="utf-8")

print(f"   -> Carregados {len(df_bruto)} registos brutos.")
df_bruto.columns = [col.lower().strip() for col in df_bruto.columns]


# ------------------------------------------------------------------------------
# BLOCO 2: FUNÇÕES AUXILIARES PARA CAMPOS EM LISTA
# No Portal BASE, 'cpv', 'adjudicatarios' e 'adjudicante' vêm como listas de
# dicionários. Extraímos os campos úteis ANTES de converter tudo para texto.
# ------------------------------------------------------------------------------
def primeiro(valor, chave):
    """Devolve 'chave' do primeiro dicionário de uma lista (ou None)."""
    if isinstance(valor, list) and valor and isinstance(valor[0], dict):
        return valor[0].get(chave)
    if isinstance(valor, dict):
        return valor.get(chave)
    return None


def cpv_principal(valor):
    """Código CPV marcado como 'Principal' (ou o primeiro da lista)."""
    if isinstance(valor, list):
        for item in valor:
            if isinstance(item, dict) and item.get("CPVObjeto") == "Principal":
                return item.get("cpvID")
        return primeiro(valor, "cpvID")
    return str(valor) if pd.notna(valor) else None


def tem_empreitada(valor):
    """True se 'tipocontrato' inclui 'Empreitadas de obras públicas'."""
    itens = valor if isinstance(valor, list) else [valor]
    return any("empreitada" in str(i).lower() for i in itens)


# ------------------------------------------------------------------------------
# BLOCO 3: FILTRAR EMPREITADAS DE OBRAS PÚBLICAS (CPV 45)
# Correção: antes, a coluna 'cpv' era uma lista e str.startswith('45') nunca
# era verdadeiro; o filtro também apanhava 'Concessão de obras públicas'.
# ------------------------------------------------------------------------------
print("2. A filtrar empreitadas de obras públicas...")

df_bruto["cpv_codigo"] = df_bruto["cpv"].apply(cpv_principal)
df_bruto["cpv_divisao"] = df_bruto["cpv_codigo"].astype(str).str[:2]

filtro_obras = df_bruto["tipocontrato"].apply(tem_empreitada) & (df_bruto["cpv_divisao"] == "45")
df_obras = df_bruto[filtro_obras].copy()
print(f"   -> Encontrados {len(df_obras)} contratos de empreitadas (CPV 45).")


# ------------------------------------------------------------------------------
# BLOCO 4: LIMPEZA E NOVAS COLUNAS
# ------------------------------------------------------------------------------
print("3. A limpar e transformar os dados...")

for col in ["precocontratual", "precobaseprocedimento", "precototalefetivo"]:
    if col in df_obras.columns:
        df_obras[col] = pd.to_numeric(
            df_obras[col].astype(str).str.replace(",", "."), errors="coerce"
        )

# Nomes e NIF legíveis (em vez da lista inteira como texto)
df_obras["adjudicatario_nome"] = df_obras["adjudicatarios"].apply(lambda v: primeiro(v, "descEntContrato"))
df_obras["adjudicatario_nif"] = df_obras["adjudicatarios"].apply(lambda v: primeiro(v, "nifEntContrato"))
df_obras["adjudicatario_pme"] = df_obras["adjudicatarios"].apply(lambda v: primeiro(v, "adjudicatarioPME"))
df_obras["adjudicante_nome"] = df_obras["adjudicante"].apply(lambda v: primeiro(v, "descEntContrato"))
df_obras["adjudicante_nif"] = df_obras["adjudicante"].apply(lambda v: primeiro(v, "nifEntContrato"))
df_obras["adjudicante_nuts"] = df_obras["adjudicante"].apply(lambda v: primeiro(v, "NUTsDesc"))

# Datas
df_obras["datacelebracaocontrato"] = pd.to_datetime(df_obras["datacelebracaocontrato"], errors="coerce")
df_obras["ano_celebracao"] = df_obras["datacelebracaocontrato"].dt.year
df_obras["mes_celebracao"] = df_obras["datacelebracaocontrato"].dt.month
df_obras["mes_ano"] = df_obras["datacelebracaocontrato"].dt.to_period("M").astype(str)

# Poupança face ao preço base, só quando os dois preços são válidos
base, preco = df_obras["precobaseprocedimento"], df_obras["precocontratual"]
valido = (base > 0) & (preco > 0) & (base >= preco) & (base <= 3 * preco)
df_obras["poupanca"] = (base - preco).where(valido)

# Remover registos sem preço, com preço 0 ou sem data de celebração
antes = len(df_obras)
df_limpo = df_obras[(df_obras["precocontratual"] > 0) & df_obras["datacelebracaocontrato"].notna()].copy()
print(f"   -> Removidos {antes - len(df_limpo)} registos sem preço ou sem data.")

# Restantes listas/dicionários passam a texto para caberem no SQLite
for col in df_limpo.columns:
    df_limpo[col] = df_limpo[col].apply(lambda x: str(x) if isinstance(x, (list, dict)) else x)


# ------------------------------------------------------------------------------
# BLOCO 5: EXPORTAR PARA SQLITE
# ------------------------------------------------------------------------------
print("4. A guardar em 'obras_publicas.db'...")
with sqlite3.connect("obras_publicas.db") as conexao:
    df_limpo.to_sql("fact_empreitadas", conexao, if_exists="replace", index=False)

print(f"=== CONCLUÍDO: {len(df_limpo)} contratos, "
      f"{df_limpo['precocontratual'].sum() / 1e9:.2f} mil M€ ===")
