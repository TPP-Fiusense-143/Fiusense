FROM python:3.10-slim

WORKDIR /app

# Copia toda la carpeta `gateway_heartrate` dentro del contenedor
COPY gateway_heartrate /app/gateway_heartrate

COPY middleware /app/middleware

COPY common /app/common

# Instalar requerimientos
RUN pip install --no-cache-dir -r /app/gateway_heartrate/requirements.txt


EXPOSE 8000

CMD ["uvicorn", "gateway_heartrate.gateway:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

