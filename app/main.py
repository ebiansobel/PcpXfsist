import streamlit as st
import pandas as pd
from utils import carregar_excel, conectar_protheus, buscar_dados_protheus
from datetime import datetime
import io
from openpyxl import load_workbook

st.set_page_config(page_title="Validador Excel x Protheus", page_icon="📊", layout="wide")
st.title("📊 Validador de dados Excel x Protheus")

# ========================
# Função utilitária para formatar data digitada
# ========================
def formatar_data_input(valor: str) -> str:
    valor = valor.strip().replace("/", "")
    if len(valor) == 8 and valor.isdigit():
        return f"{valor[:2]}/{valor[2:4]}/{valor[4:]}"
    return valor

# ========================
# Inputs do usuário
# ========================
arquivo = st.file_uploader("📂 Escolha o arquivo Excel", type=["xlsx", "xls"])

col1, col2 = st.columns(2)
with col1:
    data_inicio_input = st.text_input(
        "📅 Data de início (ddmmaaaa ou dd/mm/aaaa)",
        placeholder="Ex: 17102025 ou 17/10/2025"
    )
    data_inicio_input = formatar_data_input(data_inicio_input)
    if data_inicio_input:
        try:
            datetime.strptime(data_inicio_input, "%d/%m/%Y")
        except ValueError:
            st.warning("⚠️ Data inválida. Use o formato dd/mm/aaaa.")

with col2:
    data_fim_input = st.text_input(
        "📅 Data final (ddmmaaaa ou dd/mm/aaaa)",
        placeholder="Ex: 20102025 ou 20/10/2025"
    )
    data_fim_input = formatar_data_input(data_fim_input)
    if data_fim_input:
        try:
            datetime.strptime(data_fim_input, "%d/%m/%Y")
        except ValueError:
            st.warning("⚠️ Data inválida. Use o formato dd/mm/aaaa.")

# Colunas fixas
coluna_chave_excel = "Chave"          # Sempre a coluna "Chave" no Excel
coluna_chave_protheus = "F1_CHVNFE"   # Sempre essa coluna no retorno do Protheus

# ========================
# Botão de validação
# ========================
if st.button("🚀 Validar"):
    if not arquivo or not data_inicio_input or not data_fim_input:
        st.warning("⚠️ Por favor, selecione o arquivo e as datas de início e fim.")
        st.stop()

    try:
        # 1. Converter datas para formato 'YYYYMMDD'
        try:
            data_inicio_fmt = datetime.strptime(data_inicio_input, "%d/%m/%Y").strftime("%Y%m%d")
            data_fim_fmt = datetime.strptime(data_fim_input, "%d/%m/%Y").strftime("%Y%m%d")
        except ValueError:
            st.error("❌ As datas devem estar no formato dd/mm/aaaa (ex: 17/10/2025).")
            st.stop()

        # 2. Carregar Excel
        df_excel = carregar_excel(arquivo)
        if coluna_chave_excel not in df_excel.columns:
            st.error(f"A coluna '{coluna_chave_excel}' não foi encontrada no arquivo Excel.")
            st.stop()

        # 3. Conectar ao Protheus
        conn = conectar_protheus()

        # 4. Buscar dados no Protheus com base nas datas
        df_protheus = buscar_dados_protheus(conn, data_inicio_fmt, data_fim_fmt)

        if coluna_chave_protheus not in df_protheus.columns:
            st.error(f"A coluna '{coluna_chave_protheus}' não foi encontrada na tabela retornada do Protheus.")
            st.stop()

        # 5. Comparar dados usando coluna 'Chave' x 'F1_CHVNFE'
        conjunto_excel = set(df_excel[coluna_chave_excel].astype(str).str.strip())
        conjunto_protheus = set(df_protheus[coluna_chave_protheus].astype(str).str.strip())

        status_map = {valor: "Encontrado" if valor in conjunto_protheus else "Não encontrado"
                      for valor in conjunto_excel}

        # 6. Adicionar coluna Status no DataFrame do Excel
        df_excel['Status'] = df_excel[coluna_chave_excel].astype(str).str.strip().map(status_map)

        # Mover Status para o início
        cols = ['Status'] + [col for col in df_excel.columns if col != 'Status']
        df_resultado = df_excel[cols]

        # 7. Contagem
        total_encontrados = sum(df_resultado['Status'] == 'Encontrado')
        total_nao_encontrados = sum(df_resultado['Status'] == 'Não encontrado')

        # 8. Exibir resultado completo
        st.success(f"✅ {total_encontrados} valores encontrados | ❌ {total_nao_encontrados} não encontrados")
        st.dataframe(df_resultado, use_container_width=True)

        df_resultado = df_resultado.astype(str)
        # Criar buffer em memória
        output = io.BytesIO()
        
        # Salvar DataFrame em Excel
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_resultado.to_excel(writer, index=False, sheet_name='Validação')
        
        # Reposicionar o ponteiro no início do arquivo
        output.seek(0)
        
        # Botão de download em Excel
        st.download_button(
            label="📥 Baixar relatório em Excel",
            data=output,
            file_name="relatorio_validacao_com_status.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    except Exception as e:
        st.error(f"❌ Ocorreu um erro: {e}")
        st.stop()

    finally:
        # 10. Desconectar do Protheus
        try:
            conn.close()
        except:
            pass

st.markdown("---")
st.caption("Desenvolvido com ❤️ para validação de dados entre Excel e Protheus.")
