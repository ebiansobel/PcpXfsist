import pandas as pd
import os
import pyodbc
from dotenv import load_dotenv
import streamlit as st

# ========================
# CARREGAR VARIÁVEIS DE AMBIENTE
# ========================
load_dotenv()
server = os.getenv("DB_SERVER")
database = os.getenv("DB_NAME")
username = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")

# ========================
# DETECTAR DRIVER ODBC DISPONÍVEL (preferir v18)
# ========================
def obter_driver_sqlserver() -> str:
    drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
    for preferred in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server"):
        if preferred in drivers:
            return preferred
    if drivers:
        return drivers[0]
    raise RuntimeError("Nenhum driver ODBC do SQL Server encontrado no sistema.")

# ========================
# FUNÇÃO PARA CARREGAR EXCEL
# ========================
def carregar_excel(file):
    """Carrega um arquivo Excel enviado pelo usuário"""
    df = pd.read_excel(file, engine="openpyxl")
    return df

# ========================
# CONEXÃO COM O PROTHEUS (CACHED)
# ========================
@st.cache_resource(show_spinner="Conectando ao banco de dados Protheus...")
def conectar_protheus():
    try:
        driver = obter_driver_sqlserver()
        conn_str = (
            f'DRIVER={{{driver}}};'
            f'SERVER={server};DATABASE={database};'
            f'UID={username};PWD={password};'
            f'Encrypt=no;TrustServerCertificate=yes;'
        )
        conn = pyodbc.connect(conn_str)
        return conn
    except Exception as e:
        st.error(f"❌ Erro ao conectar ao banco de dados: {e}")
        raise

# ========================
# BUSCAR DADOS NO PROTHEUS
# ========================
def buscar_dados_protheus(conn, data_inicio, data_fim):
    """
    Busca dados no Protheus filtrando por data de emissão.
    As datas já devem vir no formato 'YYYYMMDD'
    """
    query = f"""
        DECLARE @DATAINI AS VARCHAR(8),
                @DATAFIN AS VARCHAR(8)

        SET @DATAINI = '{data_inicio}'
        SET @DATAFIN = '{data_fim}'

        SELECT F1_CHVNFE, F1_EMISSAO, F1_DTDIGIT
        FROM SF1010
        WHERE D_E_L_E_T_ = ''
          AND F1_CHVNFE <> ''
          AND F1_EMISSAO BETWEEN @DATAINI AND @DATAFIN
    """
    return pd.read_sql(query, conn)

# ========================
# COMPARAR COLUNAS
# ========================
def comparar_colunas(df_excel, df_protheus, coluna_excel, coluna_protheus):
    conjunto_excel = set(df_excel[coluna_excel].astype(str).str.strip())
    conjunto_protheus = set(df_protheus[coluna_protheus].astype(str).str.strip())

    encontrados = conjunto_excel.intersection(conjunto_protheus)
    nao_encontrados = conjunto_excel.difference(conjunto_protheus)

    return list(encontrados), list(nao_encontrados)

# ========================
# BUSCAR DADOS POR CHAVES (IN query com chunk)
# ========================
def buscar_dados_protheus_por_chaves(conn, chaves):
    chaves = [str(c).strip() for c in chaves if str(c).strip()]
    if not chaves:
        return pd.DataFrame(columns=["F1_CHVNFE", "F1_EMISSAO", "F1_DTDIGIT"])

    dfs = []
    chunk_size = 900  # evitar limites de parâmetros do SQL Server
    for i in range(0, len(chaves), chunk_size):
        chunk = chaves[i:i + chunk_size]
        placeholders = ",".join(["?"] * len(chunk))
        query = f"""
            SELECT F1_CHVNFE, F1_EMISSAO, F1_DTDIGIT
            FROM SF1010
            WHERE D_E_L_E_T_ = ''
              AND F1_CHVNFE IN ({placeholders})
        """
        df_chunk = pd.read_sql(query, conn, params=chunk)
        dfs.append(df_chunk)

    if dfs:
        return pd.concat(dfs, ignore_index=True)
    return pd.DataFrame(columns=["F1_CHVNFE", "F1_EMISSAO", "F1_DTDIGIT"])
