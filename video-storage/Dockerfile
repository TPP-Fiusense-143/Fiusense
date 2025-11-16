FROM python:3.10-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Copiar requirements y hacer pip install antes del código
COPY requirements.txt .
RUN pip install -r requirements.txt

# Recién después copiás el código fuente
COPY video_upload_server.py .

EXPOSE 8002
CMD ["uvicorn", "video_upload_server:app", "--host", "0.0.0.0", "--port", "8002"]
