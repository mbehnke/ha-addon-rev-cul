# REV CUL Controller — Home Assistant Add-on

[![Add-on version](https://img.shields.io/badge/addon-v0.2.0-blue)](rev_cul_controller/config.yaml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Architecture](https://img.shields.io/badge/arch-aarch64%20%7C%20amd64%20%7C%20armv7-lightgrey)](rev_cul_controller/config.yaml)

Control **REV Ritter 008342** remote-controlled power sockets (433.92 MHz,
ASK/OOK, 12-bit tri-state) from Home Assistant through a **Busware CUL V3**
transceiver running the **a-culfw** firmware.

The add-on runs as a lightweight MQTT bridge inside the Home Assistant
Supervisor. It speaks the CUL protocol natively, exposes an
**optimistic switch** entity via **MQTT Discovery**, and requires **no**
additional gateway software (no FHEM, no RFlink).

---

## What it does

- Translates Home Assistant switch commands into CUL tri-state radio frames.
- Auto-registers a switch entity in Home Assistant via MQTT Discovery.
- Reports the *requested* state as **assumed state** (the socket has no
  physical feedback channel) — never a fake physical reading.
- Publishes **availability** via MQTT Last Will (online/offline).
- Sends **no** retained switch commands and performs **no** automatic
  switching on startup.

## Supported hardware

| Component | Detail |
|---|---|
| Transceiver | Busware CUL V3 (`03eb:204b`), CC1101, ATmega32U4 |
| Firmware | a-culfw 1.30.x (CUL433 / 433 MHz band) |
| Radio | 433.92 MHz, ASK/OOK |
| Socket | REV Ritter 008342, 12-bit tri-state |

## Installation

1. In Home Assistant, open **Settings → Add-ons → Add-on Store**.
2. Open the ⋮ menu and select **Repositories**.
3. Add this repository URL:

   ```
   https://github.com/mbehnke/ha-addon-rev-cul
   ```

4. Install the **REV CUL Controller** add-on.
5. Grant the USB device to the add-on:
   **Settings → System → Hardware → All hardware** → select the
   `busware.de CUL433` (`ttyACM0`) device → **Use with add-ons**.
6. Configure the options below and **Start** the add-on.

> The container needs direct access to the serial device. The add-on requests
> `uart`/`usb` access and disables AppArmor for the `/dev/ttyACM0` device path.
> Step 5 (hardware assignment) is required for the device to be mounted.

## Configuration

| Option | Default | Description |
|---|---|---|
| `mqtt_host` | `core-mosquitto` | MQTT broker host (internal HA broker by default) |
| `mqtt_port` | `1883` | MQTT broker port |
| `mqtt_user` | *(empty)* | MQTT username |
| `mqtt_password` | *(empty)* | MQTT password |
| `rev_address` | `A2` | Socket address: group `A`–`D` + channel `1`–`3` |
| `rev_pulse` | `350` | Base pulse in µs (a-culfw default is 420) |
| `rev_repeat` | `10` | Transmissions per command |

## MQTT topics

| Topic | Direction | Purpose |
|---|---|---|
| `home/rev/<ADDR>/set` | HA → add-on | Switch command (`ON` / `OFF`) |
| `home/rev/<ADDR>/state` | add-on → HA | Optimistic state |
| `home/rev/<ADDR>/availability` | add-on → HA | Last-Will availability |

`<ADDR>` is the configured `rev_address` (e.g. `A2`).

## Verification checklist

After starting the add-on, confirm the following:

- [ ] Add-on state is `started` (no `error` in the Supervisor log).
- [ ] Logs show `connected core-mosquitto:1883 … port=/dev/ttyACM0`.
- [ ] A device named **REV CUL Controller** appears under
      **Settings → Devices & Services → MQTT**.
- [ ] A switch entity `switch.rev_cul_controller_rev_steckdose_<addr>` exists.
- [ ] Toggling the switch makes the socket physically click (relay audible).

If the socket does not switch, see Troubleshooting below.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `could not open port … Operation not permitted` | USB device not assigned to the add-on | Re-run installation step 5 (hardware assignment) |
| `MQTT connect failed rc=5` | Wrong MQTT username/password | Check `mqtt_user` / `mqtt_password` against the broker |
| No switch entity | MQTT Discovery not received | Ensure the **MQTT** integration is enabled and broker reachable |
| Socket ignores commands | Wrong address or pulse | Verify the rotary switch setting; try `rev_address` `A2` → `C2` |
| Short range | Antenna / position | Move the CUL closer to the socket |

## Radio encoding (verified)

The REV 008342 uses a 12-symbol tri-state code word:

```
group (4) + device (3) + "000" + state (2)
```

| Group | Code | Device | Code | State | Code |
|---|---|---|---|---|---|
| A | `1FFF` | 1 | `1FF` | ON | `10` |
| B | `F1FF` | 2 | `F1F` | OFF | `01` |
| C | `FF1F` | 3 | `FF1` | | |
| D | `FFF1` | | | | |

Example **A2**:
```
ON:  is1FFFF1F00010
OFF: is1FFFF1F00001
```

Encoding confirmed against the graznik.de reverse-engineering series
("Funksteckdosen, Teil 4"), rc-switch `getCodeWordD`, and a physical switch
test. Base pulse **350 µs**, sync `1T/31T`, 10 repetitions.

## Development

```bash
git clone https://github.com/mbehnke/ha-addon-rev-cul
cd ha-addon-rev-cul/rev_cul_controller
# unit tests for code generation
python3 -m unittest discover -s tests
```

The add-on is a plain `python:3.13-alpine` image; `run.sh` reads
`/data/options.json` and starts `mqtt_bridge.py`.

## License

MIT — see [LICENSE](LICENSE).
