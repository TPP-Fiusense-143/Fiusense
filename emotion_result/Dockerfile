FROM python:3.10-slim

WORKDIR /app

COPY emotion_result /app/emotion_result

COPY middleware /app/middleware

COPY common /app/common

# Instalar requerimientos
RUN pip install --no-cache-dir -r /app/emotion_result/requirements.txt

ENV PYTHONPATH=/app:/app/emotion_result:/app/middleware:/app/common

CMD ["python", "emotion_result/main.py"]

