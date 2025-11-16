# FROM python:3.10-slim

# WORKDIR /app

# COPY deepface_converter /app/deepface_converter

# COPY middleware /app/middleware

# COPY common /app/common

# # Instalar dependencias del sistema necesarias para OpenCV / DeepFace
# RUN apt-get update && apt-get install -y \
#     libglib2.0-0 \
#     libsm6 \
#     libxrender1 \
#     libxext6 \
#     libgl1 \
#  && rm -rf /var/lib/apt/lists/*

# # Instalar requerimientos
# RUN pip install --no-cache-dir -r /app/deepface_converter/requirements.txt

# ENV PYTHONPATH=/app:/app/deepface_converter:/app/middleware:/app/common

# CMD ["python", "deepface_converter/main.py"]

# Imagen base
FROM python:3.10-slim

# Configurar el directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema (solo se ejecuta una vez si no cambian)
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    libgl1 \
 && rm -rf /var/lib/apt/lists/*

# Copiar solo el archivo de requirements para aprovechar la caché
COPY deepface_converter/requirements.txt /app/deepface_converter/requirements.txt

# Instalar dependencias de Python con timeout extendido y mirror rápido
RUN pip install --upgrade pip && \
    pip install --no-cache-dir --default-timeout=120 \
        -r /app/deepface_converter/requirements.txt \
        -i https://pypi.org/simple

# Copiar el resto del proyecto
COPY deepface_converter /app/deepface_converter
COPY middleware /app/middleware
COPY common /app/common

# Variables de entorno
ENV PYTHONPATH=/app:/app/deepface_converter:/app/middleware:/app/common

# Comando de inicio
CMD ["python", "deepface_converter/main.py"]
