# REV CUL Controller

Home Assistant add-on to control **REV Ritter 008342** power sockets
(433.92 MHz, 12-bit tri-state) via a **Busware CUL V3** (a-culfw).

Exposes an optimistic switch entity through MQTT Discovery — no FHEM/RFlink
required.

## Requirements

- Busware CUL V3 (433 MHz, a-culfw firmware) connected via USB.
- The **MQTT** integration enabled in Home Assistant.
- USB device assigned to the add-on (Settings → System → Hardware).

## Configuration

| Option | Default | Description |
|---|---|---|
| `mqtt_host` | `core-mosquitto` | MQTT broker host |
| `mqtt_port` | `1883` | MQTT broker port |
| `mqtt_user` | *(empty)* | MQTT username |
| `mqtt_password` | *(empty)* | MQTT password |
| `rev_address` | `A2` | Socket address (group A–D, channel 1–3) |
| `rev_pulse` | `350` | Base pulse in µs |
| `rev_repeat` | `10` | Transmissions per command |

## Notes

- **Assumed state:** the socket has no feedback channel, so the switch reports
  the *requested* state only.
- No retained commands, no switching on startup.
- If the socket does not react, verify the rotary-switch setting and try the
  alternative address (e.g. `A2` ↔ `C2`).

See the repository README for the full radio encoding reference and
troubleshooting guide.
