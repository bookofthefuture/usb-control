# usb-control

A USB-connected server status panel built with a Raspberry Pi Pico and a 1.8" ST7735S TFT display.

## Features

- Live display of CPU, RAM, disk, temperature, uptime, and network I/O
- Physical buttons: sleep, reboot, and power-off
- Power button control via optocoupler wired to the motherboard power switch header
- Server daemon auto-detects the Pico serial port and runs as a systemd service

## Hardware

| Part | Notes |
|------|-------|
| Raspberry Pi Pico | RP2040, any variant |
| 1.8" ST7735S TFT | 128×160, SPI |
| PC817 optocoupler (or similar) | For power switch control |
| 330Ω resistor | Optocoupler LED current limiting |
| Momentary buttons × 3 | Active-low, no external pull-ups needed |

## Repo layout

```
firmware/   MicroPython code for the Pico
server/     Python daemon for the host machine
docs/       Wiring guide, setup instructions
```

## Quick start

See [docs/setup.md](docs/setup.md) for full installation instructions
and [docs/wiring.md](docs/wiring.md) for the pin diagram.

## Protocol

The server daemon sends one JSON line per update interval (default 2 s):

```json
{"host": "xps12", "cpu": 23.4, "ram": 51.2, "disk": 38.0, "temp_c": 52.0, "uptime_s": 86400, "net_rx_kb": 12.3, "net_tx_kb": 4.1}
```

The Pico sends plain-text commands back:

| Command | Trigger |
|---------|---------|
| `CMD:SLEEP` | Short press power button |
| `CMD:POWEROFF` | Long press power button (>800 ms) |
| `CMD:REBOOT` | Short press reboot button |
