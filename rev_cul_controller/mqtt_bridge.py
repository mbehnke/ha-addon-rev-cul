#!/usr/bin/env python3
"""MQTT bridge (container variant): REV 008342 -> Home Assistant.

Reads config from environment (set by run.sh from /data/options.json):
    MQTT_HOST, MQTT_PORT, MQTT_USER, MQTT_PASS, REV_ADDRESS,
    REV_PULSE, REV_REPEAT, CUL_PORT (optional).

Design: optimistic switch, MQTT discovery, LWT availability,
no retained commands, no auto-switching on startup.
"""

from __future__ import annotations

import os
import sys
import time

import paho.mqtt.client as mqtt
import serial

from protocols import rev_code


def env(name, default=""):
    v = os.environ.get(name, "")
    return v if v != "" else default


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
            self.ser = serial.Serial(self.port, 38400, timeout=0.3)
            time.sleep(0.5)
            self.ser.read(self.ser.in_waiting or 512)

    def send(self, cmd, wait=0.6):
        self.ser.write((cmd + "\n").encode())
        self.ser.flush()
        time.sleep(wait)
        return self.ser.read(self.ser.in_waiting or 512).decode("utf-8", "replace").rstrip()

    def configure(self):
        self.send(f"it{self.pulse}")
        self.send(f"isr{self.repeat}")


def main() -> int:
    host = env("MQTT_HOST", "core-mosquitto")
    port = int(env("MQTT_PORT", "1883"))
    user = env("MQTT_USER")
    passwd = env("MQTT_PASS")
    addr = env("REV_ADDRESS", "A2").strip().upper()
    pulse = int(env("REV_PULSE", "350"))
    repeat = int(env("REV_REPEAT", "10"))
    cul_port = env("CUL_PORT") or find_port()

    group, device = addr[0], int(addr[1])
    base = f"home/rev/{addr}"
    set_topic = f"{base}/set"
    state_topic = f"{base}/state"
    avail_topic = f"{base}/availability"
    disc_topic = f"homeassistant/switch/rev_{addr}/config"

    cul = CUL(cul_port, pulse, repeat)

    def on_connect(client, userdata, flags, rc):
        if rc != 0:
            print(f"MQTT connect failed rc={rc}", flush=True)
            return
        client.subscribe(set_topic, qos=1)
        client.publish(avail_topic, "online", retain=True)
        cfg = {
            "name": f"REV Steckdose {addr}",
            "command_topic": set_topic,
            "state_topic": state_topic,
            "availability_topic": avail_topic,
            "payload_on": "ON",
            "payload_off": "OFF",
            "payload_available": "online",
            "payload_not_available": "offline",
            "optimistic": True,
            "qos": 1,
            "retain": True,
            "unique_id": f"rev_cul_{addr.lower()}",
            "device": {
                "identifiers": ["rev_cul_controller"],
                "name": "REV CUL Controller",
                "model": "Busware CUL V3 (a-culfw)",
            },
        }
        import json
        client.publish(disc_topic, json.dumps(cfg), retain=True)

    def on_message(client, userdata, msg):
        payload = msg.payload.decode().strip().upper()
        if payload not in ("ON", "OFF"):
            print(f"ignoring {payload!r}", flush=True)
            return
        on = payload == "ON"
        cul.open()
        cul.configure()
        resp = cul.send("is" + rev_code(group, device, on))
        print(f"{addr} -> {payload} ({resp})", flush=True)
        # optimistic: report requested state, not a physical reading
        client.publish(state_topic, payload, qos=1, retain=False)

    client = mqtt.Client(client_id=f"rev-cul-{addr.lower()}")
    client.will_set(avail_topic, "offline", retain=True)
    if user:
        client.username_pw_set(user, passwd)
    client.on_connect = on_connect
    client.on_message = on_message

    while True:
        try:
            client.connect(host, port, keepalive=30)
            print(f"connected {host}:{port} topic={set_topic} port={cul_port}", flush=True)
            client.loop_forever()
        except Exception as e:
            print(f"MQTT error: {e} — retry 5s", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    sys.exit(main())
