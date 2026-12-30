#!/usr/bin/env python3
"""MQTT bridge (container variant): REV 008342 -> Home Assistant.

Reads config from environment (set by run.sh from /data/options.json):
    MQTT_HOST, MQTT_PORT, MQTT_USER, MQTT_PASS,
    REV_ADDRESS, REV_PULSE, REV_REPEAT,
    LOG_LEVEL, MQTT_KEEPALIVE, MQTT_QOS, STATE_RETAIN,
    ENTITY_NAME, DEVICE_NAME, ICON, CUL_PORT (optional).

Design: optimistic switch, MQTT discovery, LWT availability,
no retained commands, no auto-switching on startup.
"""

from __future__ import annotations

import logging
import os
import sys
import time

import paho.mqtt.client as mqtt
import serial

from protocols import rev_code

LOG = logging.getLogger("rev-cul")


def env(name, default=""):
    v = os.environ.get(name, "")
    return v if v != "" else default


def env_int(name, default):
    try:
        return int(env(name, str(default)))
    except ValueError:
        return default


def env_bool(name, default=False):
    return env(name, "").strip().lower() in ("1", "true", "yes", "on")


def find_port() -> str:
    # uart:true mounts /dev/ttyACM*, not the /dev/serial/by-id symlink
    for p in (
        "/dev/ttyACM0",
        "/dev/ttyACM1",
        "/dev/ttyUSB0",
        "/dev/serial/by-id/usb-busware.de_CUL433-if00",
    ):
        if os.path.exists(p) and os.access(p, os.R_OK | os.W_OK):
            return p
    return "/dev/ttyACM0"


class CUL:
    """Minimal CUL (a-culfw) transmitter."""

    def __init__(self, port, pulse=350, repeat=10):
        self.port = port
        self.pulse = pulse
        self.repeat = repeat
        self.ser = None

    def open(self):
        if self.ser is None:
            LOG.info("Opening serial port %s", self.port)
            self.ser = serial.Serial(self.port, 38400, timeout=0.3)
            time.sleep(0.5)
            self.ser.read(self.ser.in_waiting or 512)

    def send(self, cmd, wait=0.6):
        self.ser.write((cmd + "\n").encode())
        self.ser.flush()
        time.sleep(wait)
        return self.ser.read(self.ser.in_waiting or 512).decode("utf-8", "replace").rstrip()

    def configure(self):
        r1 = self.send(f"it{self.pulse}")
        r2 = self.send(f"isr{self.repeat}")
        LOG.debug("CUL config: it%s -> %r, isr%s -> %r", self.pulse, r1, self.repeat, r2)


def main() -> int:
    host = env("MQTT_HOST", "core-mosquitto")
    port = env_int("MQTT_PORT", 1883)
    user = env("MQTT_USER")
    passwd = env("MQTT_PASS")
    addr = env("REV_ADDRESS", "A2").strip().upper()
    pulse = env_int("REV_PULSE", 350)
    repeat = env_int("REV_REPEAT", 10)
    keepalive = env_int("MQTT_KEEPALIVE", 30)
    qos = env_int("MQTT_QOS", 1)
    state_retain = env_bool("STATE_RETAIN", False)
    entity_name = env("ENTITY_NAME") or f"REV Steckdose {addr}"
    device_name = env("DEVICE_NAME") or "REV CUL Controller"
    icon = env("ICON", "mdi:power-socket-eu")
    cul_port = env("CUL_PORT") or find_port()

    logging.basicConfig(
        level=env("LOG_LEVEL", "info").upper(),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    group, device = addr[0], int(addr[1])
    base = f"home/rev/{addr}"
    set_topic = f"{base}/set"
    state_topic = f"{base}/state"
    avail_topic = f"{base}/availability"
    disc_topic = f"homeassistant/switch/rev_{addr}/config"

    cul = CUL(cul_port, pulse, repeat)

    def on_connect(client, userdata, flags, rc):
        if rc != 0:
            LOG.error("MQTT connect failed rc=%s", rc)
            return
        LOG.info("Connected to MQTT %s:%s (topic %s)", host, port, set_topic)
        client.subscribe(set_topic, qos=qos)
        client.publish(avail_topic, "online", retain=True)
        cfg = {
            "name": entity_name,
            "command_topic": set_topic,
            "state_topic": state_topic,
            "availability_topic": avail_topic,
            "payload_on": "ON",
            "payload_off": "OFF",
            "payload_available": "online",
            "payload_not_available": "offline",
            "optimistic": True,
            "qos": qos,
            "retain": True,
            "icon": icon,
            "unique_id": f"rev_cul_{addr.lower()}",
            "device": {
                "identifiers": ["rev_cul_controller"],
                "name": device_name,
                "model": "Busware CUL V3 (a-culfw)",
            },
        }
        import json
        client.publish(disc_topic, json.dumps(cfg), retain=True)
        LOG.info("Published MQTT discovery for %s (%s)", addr, entity_name)

    def on_message(client, userdata, msg):
        payload = msg.payload.decode().strip().upper()
        if payload not in ("ON", "OFF"):
            LOG.warning("Ignoring unexpected payload %r on %s", payload, msg.topic)
            return
        on = payload == "ON"
        LOG.info("Command %s for %s", payload, addr)
        try:
            cul.open()
            cul.configure()
            resp = cul.send("is" + rev_code(group, device, on))
            LOG.info("Sent %s -> %s (resp %r)", addr, payload, resp)
        except Exception as e:
            LOG.error("Failed to send %s for %s: %s", payload, addr, e)
            return
        # optimistic: report requested state, not a physical reading
        client.publish(state_topic, payload, qos=qos, retain=state_retain)

    client = mqtt.Client(client_id=f"rev-cul-{addr.lower()}")
    client.will_set(avail_topic, "offline", retain=True)
    if user:
        client.username_pw_set(user, passwd)
    client.on_connect = on_connect
    client.on_message = on_message

    while True:
        try:
            client.connect(host, port, keepalive=keepalive)
            LOG.info("MQTT loop started")
            client.loop_forever()
        except Exception as e:
            LOG.error("MQTT error: %s — retrying in 5s", e)
            time.sleep(5)


if __name__ == "__main__":
    sys.exit(main())
