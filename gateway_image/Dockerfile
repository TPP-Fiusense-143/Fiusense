FROM python:3.10-slim

WORKDIR /app

# Copia toda la carpeta `gateway_image` dentro del contenedor
COPY gateway_image /app/gateway_image

COPY middleware /app/middleware

COPY common /app/common

# Instalar requerimientos
RUN pip install --no-cache-dir -r /app/gateway_image/requirements.txt

ENV PYTHONPATH=/app:/app/gateway_image:/app/middleware:/app/common


EXPOSE 8000

CMD ["uvicorn", "gateway_image.gateway:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

