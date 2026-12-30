# REV CUL Controller — Home Assistant Add-on

Home Assistant Add-on zur Steuerung von **REV Ritter 008342** Funksteckdosen
(433,92 MHz, ASK/OOK, 12-Bit-Tri-State) über einen **Busware CUL V3**
(a-culfw).

Erstellt als MQTT-Bridge: legt per MQTT Discovery automatisch eine
optimistische Switch-Entity in Home Assistant an.

## Installation

1. In Home Assistant: **Einstellungen → Add-ons → ADD-ON STORE → ⋮ → Repositories**
   und diese Repository-URL hinzufügen.
2. Add-on **„REV CUL Controller"** installieren.
3. USB-Gerät freigeben: **Einstellungen → System → Hardware → Alle Hardware**
   → das CUL-Gerät (`busware.de CUL433`) auswählen und dem Add-on zuweisen.
4. Konfiguration setzen (MQTT-Broker, User/Passwort, Adresse) und starten.

## Konfiguration

| Option | Default | Beschreibung |
|---|---|---|
| `mqtt_host` | `core-mosquitto` | MQTT-Broker-Host |
| `mqtt_port` | `1883` | MQTT-Port |
| `mqtt_user` | `""` | MQTT-Benutzer |
| `mqtt_password` | `""` | MQTT-Passwort |
| `rev_address` | `A2` | Funkadresse (Gruppe A–D, Kanal 1–3) |
| `rev_pulse` | `350` | Basisimpuls in µs |
| `rev_repeat` | `10` | Wiederholungen pro Befehl |

## Codierung (verifiziert)

12 Tri-State-Zeichen (`0`, `1`, `F`): Gruppe(4) + Gerät(3) + `000` + Status(2).

| Gruppe | Code | Gerät | Code |
|---|---|---|---|
| A | `1FFF` | 1 | `1FF` |
| B | `F1FF` | 2 | `F1F` |
| C | `FF1F` | 3 | `FF1` |
| D | `FFF1` | | |

ON = `10`, OFF = `01`. Beispiel A2: `is1FFFF1F00010` (ON), `is1FFFF1F00001` (OFF).

Quellen: graznik.de (Teil 4), rc-switch `getCodeWordD`, a-culfw `intertechno.c`.
