ENABLE_PERSISTENCE_EMOTION_RESULT_API_DB = False
FILE_TARGET = "docker-compose-dev.yaml"




def generar_docker_compose():
    rta = "name: fiusense\n"
    rta += "services:\n"

    # RabbitMQ service
    rta += "  rabbitmq:\n"
    rta += "    image: rabbitmq:3-management\n"
    rta += "    container_name: rabbitmq\n"
    rta += "    ports:\n"
    rta += '      - "5672:5672"\n'
    rta += '      - "15672:15672"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    environment:\n"
    rta += "      - RABBITMQ_DEFAULT_USER=admin\n"
    rta += "      - RABBITMQ_DEFAULT_PASS=admin\n"
    rta += "      - RABBITMQ_LOG_LEVEL=warning\n"
    rta += "      - RABBITMQ_HEARTBEAT=120\n"
    rta += "    volumes:\n"
    rta += "      - ./middleware/rabbitmq.conf:/etc/rabbitmq/rabbitmq.conf\n\n"

    # gateway_heartrate

    rta += "  gateway_heartrate:\n"
    rta += "    container_name: gateway_heartrate\n"
    rta += "    image: gateway_heartrate:latest\n"
    rta += "    environment:\n"
    rta += "      - PYTHONUNBUFFERED=1\n"
    rta += "      - LOGGING_LEVEL=DEBUG\n"
    rta += "    ports:\n"
    rta += '      - "8000:8000"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - rabbitmq\n\n"

    # gateway image

    rta += "  gateway_image:\n"
    rta += "    container_name: gateway_image\n"
    rta += "    image: gateway_image:latest\n"
    rta += "    environment:\n"
    rta += "      - PYTHONUNBUFFERED=1\n"
    rta += "      - LOGGING_LEVEL=DEBUG\n"
    rta += "    ports:\n"
    rta += '      - "8001:8000"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - rabbitmq\n\n"

    # emotion_result_api

    rta += "  emotion_result_api:\n"
    rta += "    container_name: emotion_result_api\n"
    rta += "    image: emotion_result_api:latest\n"
    rta += "    environment:\n"
    rta += "      - PYTHONUNBUFFERED=1\n"
    rta += "      - LOGGING_LEVEL=DEBUG\n"
    rta += "    ports:\n"
    rta += '      - "8004:8000"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - emotion_result_api_db\n"

    # deepface_converter

    rta += "  deepface_converter:\n"
    rta += "    container_name: deepface_converter\n"
    rta += "    image: deepface_converter:latest\n"
    rta += "    environment:\n"
    rta += "      - PYTHONUNBUFFERED=1\n"
    rta += "      - LOGGING_LEVEL=DEBUG\n"
    rta += "    ports:\n"
    rta += '      - "8002:8000"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - rabbitmq\n\n"

    # heartrate_to_arousal_converter

    rta += "  heartrate_to_arousal_converter:\n"
    rta += "    container_name: heartrate_to_arousal_converter\n"
    rta += "    image: heartrate_to_arousal_converter:latest\n"
    rta += "    environment:\n"
    rta += "      - PYTHONUNBUFFERED=1\n"
    rta += "      - LOGGING_LEVEL=DEBUG\n"
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - rabbitmq\n\n"

    # emotion_result

    rta += "  emotion_result:\n"
    rta += "    container_name: emotion_result\n"
    rta += "    image: emotion_result:latest\n"
    rta += "    environment:\n"
    rta += "      - PYTHONUNBUFFERED=1\n"
    rta += "      - LOGGING_LEVEL=DEBUG\n"
    rta += "      - EMOTION_RESULT_API_URL=http://emotion_result_api:8000/upload-emotion-data\n"
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - rabbitmq\n\n"

    # arousal_processor

    rta += "  arousal_processor:\n"
    rta += "    container_name: arousal_processor\n"
    rta += "    image: arousal_processor:latest\n"
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += '    command: ["./build/bin/FaceLandmarkImg", "-aus"]\n'
    rta += "    depends_on:\n"
    rta += "      - rabbitmq\n\n"

    # video_storage
    rta += "  video_storage:\n"
    rta += "    container_name: video_storage\n"
    rta += "    build:\n"
    rta += "      context: ./video-storage\n"
    rta += "      dockerfile: Dockerfile\n"
    rta += "    ports:\n"
    rta += '      - "8003:8002"\n'
    rta += "    volumes:\n"
    rta += "      - ./video-storage/face_videos:/app/face_videos\n"
    rta += "      - ./video-storage/context_videos:/app/context_videos\n"
    rta += "    networks:\n"
    rta += "      - testing_net\n"

    # client_send_recording

    rta += "  client_send_recording:\n"
    rta += "    container_name: client_send_recording\n"
    rta += "    image: client_send_recording:latest\n"
    rta += "    environment:\n"
    rta += "      - VIDEO_PATH=/app/video.mp4\n"
    rta += "      - TIMEDELTA=1\n"
    rta += "      - USERNAME=test_user\n"
    rta += "      - GATEWAY_URL=http://gateway_image:8000/upload_image/\n"
    rta += "    volumes:\n"
    rta += "      - ./client-send-recording/example.mp4:/app/video.mp4 \n"
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - gateway_image\n\n"

    # emotion_result_api_db

    rta += "  emotion_result_api_db:\n"
    rta += "    container_name: emotion_result_api_db\n"
    rta += "    image: postgres:14\n"
    rta += "    environment:\n"
    rta += "      - POSTGRES_USER=user\n"
    rta += "      - POSTGRES_PASSWORD=password\n"
    rta += "      - POSTGRES_DB=emotion_result_api_db\n"
    rta += "    ports:\n"
    rta += '      - "5432:5432"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    if ENABLE_PERSISTENCE_EMOTION_RESULT_API_DB:
        rta += "    volumes:\n"
        rta += "      - emotion_result_api_data:/var/lib/postgresql/data\n"
    rta += "\n"

    # pgadmin
    
    rta += "  pgadmin:\n"
    rta += "    container_name: pgadmin\n"
    rta += "    image: dpage/pgadmin4\n"
    rta += "    environment:\n"
    rta += "      - PGADMIN_DEFAULT_EMAIL=admin@admin.com\n"
    rta += "      - PGADMIN_DEFAULT_PASSWORD=admin\n"
    rta += "    ports:\n"
    rta += '      - "8080:80"\n'
    rta += "    networks:\n"
    rta += "      - testing_net\n"
    rta += "    depends_on:\n"
    rta += "      - emotion_result_api_db\n\n"

    # Network
    rta += "networks:\n"
    rta += "  testing_net:\n"
    rta += "    ipam:\n"
    rta += "      driver: default\n"
    rta += "      config:\n"
    rta += "        - subnet: 172.26.0.0/16\n\n"

    if ENABLE_PERSISTENCE_EMOTION_RESULT_API_DB:
        rta += "\nvolumes:\n"
        rta += "  emotion_result_api_data:\n"


    return rta


def main():
    """
    Main function to generate the docker-compose file.
    """
    with open(FILE_TARGET, "w") as f:
        f.write(generar_docker_compose())
    print(f"Archivo {FILE_TARGET} generado correctamente.")

main()