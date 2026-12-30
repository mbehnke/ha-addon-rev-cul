ARG BUILD_FROM=ghcr.io/home-assistant/aarch64-base-python:3.13-alpine3.20
FROM $BUILD_FROM

RUN apk add --no-cache jq

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY mqtt_bridge.py protocols.py run.sh ./
RUN chmod a+x run.sh

CMD [ "/app/run.sh" ]
