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
        conn_str = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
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
