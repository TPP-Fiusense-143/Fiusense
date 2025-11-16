#Imagen base liviana de Python
FROM python:3.11-slim

#Directorio de trabajo
WORKDIR /app

#Copia toda la carpeta gemini_api dentro del contenedor
COPY gemini_api /app/gemini_api

#Instalar requerimientos
RUN pip install --no-cache-dir -r /app/gemini_api/requirements.txt

ENV PYTHONPATH=/app:/app/gemini_api:/app/middleware:/app/common

EXPOSE 8005

#Comando para ejecutar la app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]