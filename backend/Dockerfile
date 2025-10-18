# backend/Dockerfile
FROM python:3.11-slim

# Instalar dependencias necesarias para la conectividad y compilación de algunas librerías
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    netcat-openbsd \
    gcc \
    libmariadb-dev-compat \
    libmariadb-dev \
    # Limpieza
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copia e instala dependencias
COPY ./requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# CORRECCIÓN CLAVE: Copia toda la carpeta 'app' (incluyendo main.py e init_db.py) a /app/app.
COPY ./app /app/app