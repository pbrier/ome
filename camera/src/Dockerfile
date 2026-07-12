FROM python:3.11-slim

# libgl1/libglib2.0-0 are needed by opencv-python (GUI build) even when no
# display is attached, e.g. for cv2.imshow to import without erroring.
# ffmpeg (with its libx264 support, unlike opencv-python's bundled one) is used
# via a subprocess pipe to write web-compatible H.264 output video.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /ws
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
