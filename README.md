# usb-control

A server status panel and remote power switch: a Wemos D1 mini ESP32 running ESPHome, a 1.8"
ST7735S screen, traffic-light LEDs, and a relay across the host's power switch, joined to Home
Assistant. Built for codeserver (a laptop server in a 1U rack tray).

## Why an ESP32 (2026-12)

The first version was a Pico on the host's USB, fed stats over serial. It couldn't do the one
thing that matters when the host fails: it shared the host's power, and every command went
through a daemon on the host. Now the panel has its own power and Wi-Fi, so **Home Assistant (and
Jock, after asking Tom) can hard reset a hung host**. The old version is in [`legacy/`](legacy/).

## How it fits together

```
codeserver ── server/daemon.py ── MQTT ──▶ Home Assistant ──▶ ESPHome panel
  (psutil stats, every 5 s)                 sensor.codeserver_*     screen + LEDs
                                            buttons ◀──────────────  relay ── host power switch
```

- **Screen:** CPU, RAM and disk bars, temperature, uptime, network; "Not answering" when the stats
  stop (the host is down, or its daemon is).
- **LEDs:** blue healthy, yellow warning or not answering, red critical (CPU or RAM over 90%, disk
  over 95%, over 80 °C).
- **Power:** Power press (200 ms), Force off (4 s), Hard reset (force off, 10 s, press), from Home
  Assistant. The front panel button is wired straight to the host's switch, so it always works.

## Hardware

| Part | Notes |
|---|---|
| Wemos D1 mini ESP32 | ESP32-WROOM-32 |
| 1.8" ST7735S TFT | 128x160, SPI |
| 1-channel 3.3 V relay module, with optocoupler | powered from 3V3 |
| 3 LEDs + resistors | blue, yellow, red; common anode (shared wire to IO33) |
| Front panel button, 12 V LED | LED fed by a 5 V to 12 V boost module (HW-668) |
| 5 V USB supply | the panel's own, not the host's |

## Repo layout

```
esphome/   the panel's ESPHome config
server/    the host's stats daemon (MQTT), its systemd unit and tests
docs/      wiring and setup
legacy/    the Pico version
```

See [docs/wiring.md](docs/wiring.md) and [docs/setup.md](docs/setup.md).

## The daemon's messages

`usb-panel/<host>/state`, every 5 s:

```json
{"host": "codeserver", "cpu": 23.4, "ram": 51.2, "disk": 38.0, "temp_c": 52.0, "uptime_s": 86400, "net_rx_kb": 12.3, "net_tx_kb": 4.1}
```

`usb-panel/<host>/availability`: `online`, or `offline` (its last will, and on a clean stop).
Discovery configs under `homeassistant/sensor/usb_panel_<host>/<key>/config`, retained.

Tests: `cd server && python -m pytest`.
