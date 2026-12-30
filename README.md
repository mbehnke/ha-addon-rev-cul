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

### Prerequisites

- Home Assistant **OS** or **Supervised** (with the Supervisor — the add-on
  store is not available on a plain container install).
- A **Busware CUL V3** (433 MHz, a-culfw) connected to a USB port.
- The **MQTT** integration enabled and connected to a broker (the built-in
  **Mosquitto** add-on works out of the box).

### Add the repository

1. In Home Assistant, open **Settings → Add-ons → Add-on Store**.
2. Open the **⋮** menu (top right) and select **Repositories**.
3. Paste this URL and confirm:

   ```
   https://github.com/mbehnke/ha-addon-rev-cul
   ```

4. The store now lists **REV CUL Controller** under the new repository.

### Install the add-on

5. Select **REV CUL Controller** and click **Install** (this builds the image,
   which may take a minute).
6. Configure the options (see **Configuration** below).

### Grant USB access

7. Open **Settings → System → Hardware → All hardware**.
8. Find the `busware.de CUL433` device (serial port `ttyACM0`).
9. Select it and choose **Use with add-ons**, then enable it for
   **REV CUL Controller**.

   > This step is required: without it the container cannot open `/dev/ttyACM0`
   > and logs `could not open port … Operation not permitted`.

### Start and verify

10. Return to the add-on, click **Start**, and open the **Log** tab.
11. Confirm the log shows `Connected to MQTT …` (see **Verification checklist**).

> **Note on the two devices:** Home Assistant creates an *add-on device*
> (model “Home Assistant App”) automatically — it has no entities. The actual
> switch lives on a separate *MQTT device* (model “Busware CUL V3”) created via
> discovery. See **Verification checklist**.

## Configuration

### Connection

| Option | Default | Description |
|---|---|---|
| `mqtt_host` | `core-mosquitto` | MQTT broker host (internal HA broker by default) |
| `mqtt_port` | `1883` | MQTT broker port |
| `mqtt_user` | *(empty)* | MQTT username |
| `mqtt_password` | *(empty)* | MQTT password |
| `mqtt_keepalive` | `30` | MQTT keepalive interval in seconds |
| `mqtt_qos` | `1` | MQTT QoS for commands/state (0, 1, or 2) |

### Radio

| Option | Default | Description |
|---|---|---|
| `rev_address` | `A2` | Socket address: group `A`–`D` + channel `1`–`3` |
| `rev_pulse` | `350` | Base pulse in µs (a-culfw default is 420) |
| `rev_repeat` | `10` | Transmissions per command |

### Entity / device

| Option | Default | Description |
|---|---|---|
| `entity_name` | `REV Steckdose <addr>` | Switch entity name (empty = default) |
| `device_name` | `REV CUL Controller` | MQTT device name |
| `icon` | `mdi:power-socket-eu` | Entity icon (MDI name) |
| `state_retain` | `false` | Retain the optimistic state topic |

### Behaviour

| Option | Default | Description |
|---|---|---|
| `log_level` | `info` | Log verbosity: `debug`, `info`, `warning`, `error` |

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
- [ ] Logs show `Connected to MQTT <host>:<port> (topic home/rev/<addr>/set)`.
- [ ] Logs show `Published MQTT discovery for <addr>`.
- [ ] A device named **REV CUL Controller** (model *Busware CUL V3*) appears
      under **Settings → Devices & Services → MQTT**.
- [ ] A switch entity `switch.rev_cul_controller_rev_steckdose_<addr>` exists.
- [ ] Toggling the switch logs `Sent <addr> -> ON (resp is1FFFF1F00010)` and the
      socket physically clicks (relay audible).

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
