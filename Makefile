SHELL := /bin/bash
PWD := $(shell pwd)


default: build

all:

deps:
	go mod tidy
	# go mod vendor  NO HACE FALTA CREO



docker-image-gateway-heartrate:
	docker build -f ./gateway_heartrate/Dockerfile -t "gateway_heartrate:latest" .  # Construir imagen del gateway_heartrate
.PHONY: docker-image-gateway-heartrate

docker-image-gateway-image:
	docker build -f ./gateway_image/Dockerfile -t "gateway_image:latest" .  # Construir imagen del gateway_image
.PHONY: docker-image-gateway-image

docker-image-heartrate-to-arousal-converter:
	docker build -f ./heartrate_to_arousal_converter/Dockerfile -t "heartrate_to_arousal_converter:latest" .  # Construir imagen del conversor
.PHONY: docker-image-heartrate-to-arousal-converter

docker-image-deepface-converter:
	docker build -f ./deepface_converter/Dockerfile -t "deepface_converter:latest" .  # Construir imagen del deepface_converter
.PHONY: docker-image-deepface-converter

docker-image-emotion-result:
	docker build -f ./emotion_result/Dockerfile -t "emotion_result:latest" .  # Construir imagen del emotion result
.PHONY: docker-image-emotion-result

docker-image-arousal-processor:
	docker build -f ./arousal-processor/docker/Dockerfile -t "arousal_processor:latest" .  # Construir imagen del arousal_processor
.PHONY: docker-image-arousal-processor

docker-image-valence-processor:
	docker build -f ./valence-processor/Dockerfile -t "valence_processor:latest" .  # Construir imagen del valence_processor
.PHONY: docker-image-valence-processor

docker-image-client-send-recording:
	docker build -f ./client-send-recording/Dockerfile -t "client_send_recording:latest" ./client-send-recording  # Construir imagen del client-send-recording
.PHONY: docker-image-client-send-recording

docker-image-video-storage:
	docker build -f ./video-storage/Dockerfile -t "video_storage:latest" ./video-storage  # Construir imagen del video_storage
.PHONY: docker-image-video-storage

docker-image-emotion-result-api:
	docker build -f ./emotion_result_api/Dockerfile -t "emotion_result_api:latest" . # Construir imagen del emotion_result_api
.PHONY: docker-image-emotion-result-api

docker-image-gemini-api:
	docker build -f ./gemini_api/Dockerfile -t "gemini_api:latest" . # Construir imagen del gemini_api
.PHONY: docker-image-gemini-api

# docker-image: docker-image-gateway-heartrate docker-image-gateway-image docker-image-deepface-converter docker-image-heartrate-to-arousal-converter docker-image-emotion-result docker-image-arousal-processor docker-image-client-send-recording docker-image-emotion-result-api docker-image-video-storage docker-image-valence-processor

docker-image:  docker-image-gateway-image \
			   docker-image-deepface-converter \
			   docker-image-emotion-result \
			   docker-image-client-send-recording \
			   docker-image-emotion-result-api \
			   docker-image-video-storage \
			   docker-image-gemini-api \
			   docker-image-heartrate-to-arousal-converter \
			   docker-image-gateway-heartrate \
# 			   docker-image-arousal-processor \
# 			   docker-image-valence-processor \
# 			   #docker-image-arousal-processor \

docker-compose-up: docker-image
	docker compose -f docker-compose-dev.yaml up -d --build  # Levantar servicios
.PHONY: docker-compose-up

docker-compose-down:
	docker compose -f docker-compose-dev.yaml down --timeout 6
.PHONY: docker-compose-down

docker-compose-logs:
	docker compose -f docker-compose-dev.yaml logs -f
.PHONY: docker-compose-logs

docker-compose-rebuild-deepface:
	@echo "♻️  Rebuild de deepface_converter..."
	docker compose -f docker-compose-dev.yaml build deepface_converter
	@echo "🚀 Levantando todos los servicios..."
	docker compose -f docker-compose-dev.yaml up -d
.PHONY: docker-compose-rebuild-deepface


docker-compose-logs-emotion-result-api:
	docker compose -f docker-compose-dev.yaml logs -f emotion_result_api
.PHONY: docker-compose-logs-emotion-result-api