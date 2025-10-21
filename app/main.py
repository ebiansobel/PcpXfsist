import streamlit as st
import pandas as pd
from utils import carregar_excel, conectar_protheus, buscar_dados_protheus_por_chaves
import io
from openpyxl import load_workbook

st.set_page_config(page_title="Validador Excel x Protheus", page_icon="📊", layout="wide")
st.title("📊 Validador de dados Excel x Protheus")

# ========================
# Inputs do usuário
# ========================
arquivo = st.file_uploader("📂 Escolha o arquivo Excel", type=["xlsx", "xls"])

# Colunas fixas
coluna_chave_excel = "Chave"          
coluna_chave_protheus = "F1_CHVNFE"   

# ========================
# Botão de validação
# ========================
if st.button("🚀 Validar"):
    if not arquivo:
        st.warning("⚠️ Por favor, selecione o arquivo com a coluna 'Chave'.")
        st.stop()

    try:
        # 1. Carregar Excel
        df_excel = carregar_excel(arquivo)
        if coluna_chave_excel not in df_excel.columns:
            st.error(f"A coluna '{coluna_chave_excel}' não foi encontrada no arquivo Excel.")
            st.stop()

        # 2. Extrair chaves da planilha
        lista_chaves = df_excel[coluna_chave_excel].astype(str).str.strip().tolist()

        # 3. Conectar ao Protheus
        conn = conectar_protheus()

        # 4. Buscar dados no Protheus com base nas chaves
        df_protheus = buscar_dados_protheus_por_chaves(conn, lista_chaves)

        if coluna_chave_protheus not in df_protheus.columns:
            st.error(f"A coluna '{coluna_chave_protheus}' não foi encontrada na tabela retornada do Protheus.")
            st.stop()

        # 5. Comparar dados usando 'Chave' x 'F1_CHVNFE'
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
