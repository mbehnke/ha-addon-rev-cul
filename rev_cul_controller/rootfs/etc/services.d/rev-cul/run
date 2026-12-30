#!/bin/sh
set -e

OPTS=/data/options.json
if [ -f "$OPTS" ]; then
  export MQTT_HOST=$(jq -r '.mqtt_host // "core-mosquitto"' "$OPTS")
  export MQTT_PORT=$(jq -r '.mqtt_port // 1883' "$OPTS")
  export MQTT_USER=$(jq -r '.mqtt_user // ""' "$OPTS")
  export MQTT_PASS=$(jq -r '.mqtt_password // ""' "$OPTS")
  export REV_ADDRESS=$(jq -r '.rev_address // "A2"' "$OPTS")
  export REV_PULSE=$(jq -r '.rev_pulse // 350' "$OPTS")
  export REV_REPEAT=$(jq -r '.rev_repeat // 10' "$OPTS")
fi

exec python3 /app/mqtt_bridge.py
