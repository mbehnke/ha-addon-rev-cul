FROM python:3.13-alpine

RUN apk add --no-cache jq

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY mqtt_bridge.py protocols.py run.sh ./
RUN chmod +x run.sh

CMD ["./run.sh"]
