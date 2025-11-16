FROM python:3.10-slim

# Directorio de trabajo
WORKDIR /app

# Copiamos el código
COPY valence-processor /app/valence-processor
COPY middleware /app/middleware
COPY common /app/common

# Dependencias del sistema
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1 \
 && rm -rf /var/lib/apt/lists/*

# Dependencias de Python
RUN pip install --upgrade pip \
 && pip install scipy==1.11.0 py-feat pika ujson pillow opencv-python onnx onnxruntime pydantic pydantic-settings

# Variable de entorno
ENV PYTHONPATH=/app:/app/valence-processor:/app/middleware:/app/common

# Comando por defecto
CMD ["python", "valence-processor/main.py"]
