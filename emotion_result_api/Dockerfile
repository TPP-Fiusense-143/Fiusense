FROM python:3.10-slim

WORKDIR /app

# Copia toda la carpeta `emotion_result_api` dentro del contenedor
COPY emotion_result_api /app/emotion_result_api


COPY common /app/common

# Instalar requerimientos
RUN pip install --no-cache-dir -r /app/emotion_result_api/requirements.txt


EXPOSE 8000

CMD ["uvicorn", "emotion_result_api.api:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

