#!/bin/bash

# Nombre de usuario fijo
USERNAME="marcos"

# URL del endpoint
URL="http://localhost:8000/heartrate"

# Loop infinito
while true; do
  # Generar valor de heartrate aleatorio entre 90 y 110
  HEARTRATE=$((RANDOM % 21 + 90))

  # Timestamp UTC actual en formato ISO 8601 (sin zona horaria)
  TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%S)

  # Construir y enviar el mensaje
  curl -s -X POST "$URL" \
    -H "Content-Type: application/json" \
    -d "{\"username\": \"$USERNAME\", \"heartrate\": $HEARTRATE, \"timestamp\": \"$TIMESTAMP\"}"

  # Imprimir para log visual
  echo "Sent: heartrate=$HEARTRATE at $TIMESTAMP"

  # Esperar 1 segundo
  sleep 1
done
