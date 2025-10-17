# Base Python slim (Debian) para imagem leve
FROM python:3.12-slim

# Evita prompts interativos do apt
ENV DEBIAN_FRONTEND=noninteractive

# Instalar dependências do sistema para pyodbc e ODBC da Microsoft
# - curl/gnupg para adicionar o repositório MS
# - msodbcsql18 para SQL Server
# - unixodbc-dev e build-essential para compilar/ligar pyodbc, se necessário
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       curl gnupg apt-transport-https \
    && curl https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor > /etc/apt/trusted.gpg.d/microsoft.gpg \
    && . /etc/os-release \
    && echo "deb [arch=amd64,arm64,armhf] https://packages.microsoft.com/debian/${VERSION_ID}/prod ${VERSION_CODENAME} main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends \
       msodbcsql18 unixodbc-dev build-essential \
    && rm -rf /var/lib/apt/lists/*

# Diretório de trabalho
WORKDIR /app

# Copiar requisitos primeiro (melhor cache)
COPY requirements.docker.txt ./requirements.txt

# Instalar dependências Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código da aplicação
COPY app ./app

# Expor porta do Streamlit
EXPOSE 8509

# Variáveis utilizadas pelo Streamlit (opcional)
ENV STREAMLIT_SERVER_PORT=8509 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Comando para iniciar a aplicação Streamlit
CMD ["streamlit", "run", "app/main.py", "--server.port=8509", "--server.address=0.0.0.0"]
