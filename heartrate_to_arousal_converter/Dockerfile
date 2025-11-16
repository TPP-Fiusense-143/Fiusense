FROM python:3.10-slim

WORKDIR /app

COPY heartrate_to_arousal_converter /app/heartrate_to_arousal_converter

COPY middleware /app/middleware

COPY common /app/common

# Instalar requerimientos
RUN pip install --no-cache-dir -r /app/heartrate_to_arousal_converter/requirements.txt

ENV PYTHONPATH=/app:/app/heartrate_to_arousal_converter:/app/middleware:/app/common

CMD ["python", "heartrate_to_arousal_converter/main.py"]

