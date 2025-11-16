# Use Python base image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install OS-level dependencies including libGL
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy application files
COPY requirements.txt /app/requirements.txt
COPY client.py /app/video_client.py

# Install Python dependencies
RUN pip install --no-cache-dir -r /app/requirements.txt

# Set default environment variables
ENV VIDEO_PATH=/app/video.mp4
ENV GATEWAY_URL=http://0.0.0.0:8001/upload_image/
ENV USERNAME=usertest1
ENV TIMEDELTA=5

# Copy example video (optional)
#COPY example.mp4 /app/video.mp4

# Run the script
CMD ["python", "video_client.py"]
