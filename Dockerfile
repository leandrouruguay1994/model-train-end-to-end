# Imagen base liviana con Python 3.12
FROM python:3.12-slim

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /scraper_app

# Instala dependencias del sistema necesarias para Playwright
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    gnupg \
    libglib2.0-0 \
    libnss3 \
    libgconf-2-4 \
    libfontconfig1 \
    libxss1 \
    libasound2 \
    libatk-bridge2.0-0 \
    libgtk-3-0 \
    libxshmfence-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia los archivos de dependencias (usa ambos si trabajás con pip-tools)
COPY requirements.in .
COPY requirements.txt .

# Instala las dependencias del proyecto
RUN pip install --upgrade pip && \
    pip install -r requirements.txt && \
    playwright install-deps && \
    playwright install

# Copia el código fuente
COPY src/ src/

# Comando por defecto: levantar la API FastAPI con uvicorn
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
