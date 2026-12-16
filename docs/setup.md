# Setup

Three parts: the panel's firmware (ESPHome), the daemon on the host that publishes its stats, and
Home Assistant in the middle.

## 1. The host's daemon (codeserver)

It publishes CPU, RAM, disk, temperature, uptime and network to Home Assistant's MQTT broker, with
discovery, so the sensors appear by themselves: `sensor.codeserver_cpu`, `sensor.codeserver_ram`,
`sensor.codeserver_disk`, `sensor.codeserver_temp_c`, `sensor.codeserver_uptime_s`,
`sensor.codeserver_net_rx_kb`, `sensor.codeserver_net_tx_kb`.

An MQTT login first: a Home Assistant user for it (Settings > People > Users, e.g. `usb-panel`),
which the Mosquitto add-on accepts.

```bash
# Replacing the Pico version? Stop its daemon first.
sudo systemctl disable --now usb-panel 2>/dev/null

sudo git clone https://github.com/bookofthefuture/usb-control.git /opt/usb-control   # or git pull
cd /opt/usb-control
sudo python3 -m venv venv
sudo venv/bin/pip install -r server/requirements.txt

sudo cp server/usb-panel.env.example /etc/usb-panel.env
sudo chmod 600 /etc/usb-panel.env
sudo nano /etc/usb-panel.env          # MQTT_PASSWORD, and PANEL_HOST=codeserver

# Check what it would send
sudo bash -c 'set -a; . /etc/usb-panel.env; venv/bin/python server/daemon.py --print'

sudo cp server/usb-panel.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now usb-panel
journalctl -u usb-panel -f            # "connected to MQTT; announcing 7 sensors"
```

The sensors show in Home Assistant under a device called `codeserver`. Stop the daemon (or the
host) and they go unavailable within 30 seconds.

## 2. The panel's firmware (ESPHome)

1. Copy `esphome/codeserver-panel.yaml` into Home Assistant's `esphome/` folder.
2. Add to Home Assistant's `esphome/secrets.yaml` (next to `wifi_ssid` and `wifi_password`):
   ```yaml
   codeserver_panel_api_key: "<32 random bytes, base64: openssl rand -base64 32>"
   codeserver_panel_ota_password: "<anything>"
   codeserver_panel_ap_password: "<8+ characters>"
   ```
3. Check `relay_inverted` at the top of the file matches the relay module (see
   [wiring](wiring.md)).
4. Install from the ESPHome dashboard: the first time over USB, then over Wi-Fi.
5. Adopt the device in Home Assistant (Settings > Devices > ESPHome).

**First flash, screen orientation:** if the picture is mirrored or upside down, flip `mirror_x` /
`mirror_y` under `transform`; if red and blue are swapped, `color_order: bgr`; if the colours are
inverted, `invert_colors: true`.

**Test the relay before connecting the host:** with a meter on NO/COM (continuity), press
**Power press** in Home Assistant: it should beep for a moment. Then **Force off**: about 4 seconds.
At rest it must be open.

## 3. Home Assistant

The panel brings:

| Entity | What it does |
|---|---|
| `button.codeserver_panel_power_press` | a 200 ms tap: on, or a clean shutdown |
| `button.codeserver_panel_force_off` | held 4 s: forced off |
| `button.codeserver_panel_hard_reset` | force off, wait 10 s, tap: the "it's hung" button |
| `sensor.codeserver_panel_host_health` | healthy / warning / critical / not answering |
| `light.codeserver_panel_screen_backlight` | dim the screen at night |
| `binary_sensor.codeserver_panel_power_switch_busy` | a press is under way |

Force off and Hard reset cut the host off without shutting it down: keep them behind a
confirmation (Jock asks Tom first; on a dashboard, a confirm on the button card).
