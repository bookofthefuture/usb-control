"""
usb-panel daemon: publish this machine's stats to MQTT, as Home Assistant sensors.

The panel (an ESP32 running ESPHome, see ../esphome/) reads them back from Home Assistant. When
this machine stops, its sensors go unavailable (the broker's last-will marks it offline, and each
sensor expires after EXPIRE_S without an update) and the panel says "not answering".

Usage:
    python daemon.py                   # publish every 5 s (settings from the environment)
    python daemon.py --print           # print the discovery and one state message, then exit

Environment (see usb-panel.env.example):
    MQTT_HOST, MQTT_PORT (1883), MQTT_USER, MQTT_PASSWORD
    PANEL_HOST    the machine's name in Home Assistant (default: its hostname)
    PANEL_INTERVAL  seconds between updates (default 5)
"""

import argparse
import json
import logging
import os
import re
import socket
import sys
import time

from stats import get_stats

log = logging.getLogger("usb-panel")

PREFIX = "homeassistant"   # Home Assistant's MQTT discovery prefix
EXPIRE_S = 30              # a sensor with no update for this long shows unavailable

# key in get_stats() -> (name, unit, device_class, state_class, icon, precision)
SENSORS = {
    "cpu":       ("CPU",          "%",    None,          "measurement", "mdi:cpu-64-bit", 0),
    "ram":       ("RAM",          "%",    None,          "measurement", "mdi:memory", 0),
    "disk":      ("Disk",         "%",    None,          "measurement", "mdi:harddisk", 0),
    "temp_c":    ("Temperature",  "°C",   "temperature", "measurement", None, 0),
    "uptime_s":  ("Uptime",       "s",    "duration",    None,          "mdi:timer-outline", 0),
    "net_rx_kb": ("Network in",   "kB/s", "data_rate",   "measurement", "mdi:download", 1),
    "net_tx_kb": ("Network out",  "kB/s", "data_rate",   "measurement", "mdi:upload", 1),
}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "host"


def topics(host: str) -> dict:
    base = f"usb-panel/{slug(host)}"
    return {"state": f"{base}/state", "availability": f"{base}/availability"}


def discovery(host: str) -> list[tuple[str, dict]]:
    """(topic, config) for each sensor. Entity ids come out as sensor.<host>_<key>, e.g.
    sensor.codeserver_cpu, which is what the ESPHome panel reads."""
    h, t = slug(host), topics(host)
    device = {"identifiers": [f"usb-panel-{h}"], "name": host, "manufacturer": "usb-control",
              "model": "usb-panel daemon"}
    out = []
    for key, (name, unit, dev_class, state_class, icon, precision) in SENSORS.items():
        cfg = {
            "name": name,
            "unique_id": f"usb_panel_{h}_{key}",
            "default_entity_id": f"sensor.{h}_{key}",
            "state_topic": t["state"],
            "value_template": f"{{{{ value_json.{key} }}}}",
            "availability_topic": t["availability"],
            "expire_after": EXPIRE_S,
            "unit_of_measurement": unit,
            "suggested_display_precision": precision,
            "device": device,
        }
        if dev_class:
            cfg["device_class"] = dev_class
        if state_class:
            cfg["state_class"] = state_class
        if icon:
            cfg["icon"] = icon
        out.append((f"{PREFIX}/sensor/usb_panel_{h}/{key}/config", cfg))
    return out


def connect(host: str):
    import paho.mqtt.client as mqtt

    t = topics(host)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"usb-panel-{slug(host)}")
    if os.environ.get("MQTT_USER"):
        client.username_pw_set(os.environ["MQTT_USER"], os.environ.get("MQTT_PASSWORD"))
    client.will_set(t["availability"], "offline", retain=True)

    def on_connect(c, userdata, flags, reason, properties=None):
        if reason.is_failure:
            log.error("MQTT refused the connection: %s", reason)
            return
        log.info("connected to MQTT; announcing %d sensors", len(SENSORS))
        for topic, cfg in discovery(host):
            c.publish(topic, json.dumps(cfg), retain=True)
        c.publish(t["availability"], "online", retain=True)

    client.on_connect = on_connect
    client.reconnect_delay_set(min_delay=2, max_delay=60)
    client.connect_async(os.environ.get("MQTT_HOST", "homeassistant.local"),
                         int(os.environ.get("MQTT_PORT", 1883)), keepalive=30)
    client.loop_start()
    return client


def main():
    p = argparse.ArgumentParser(description="usb-panel: this machine's stats to Home Assistant over MQTT")
    p.add_argument("--print", action="store_true", help="print what would be sent, then exit")
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    host = os.environ.get("PANEL_HOST") or socket.gethostname()
    interval = float(os.environ.get("PANEL_INTERVAL", 5))

    import psutil
    psutil.cpu_percent(interval=None)    # prime the CPU baseline
    get_stats()                          # and the network one
    time.sleep(1)

    if args.print:
        for topic, cfg in discovery(host):
            print(topic, json.dumps(cfg))
        print(topics(host)["state"], json.dumps(get_stats()))
        return 0

    client = connect(host)
    t = topics(host)
    try:
        while True:
            client.publish(t["state"], json.dumps(get_stats()))
            time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:   # a clean stop says offline at once (a crash: the broker's last will does)
        client.publish(t["availability"], "offline", retain=True).wait_for_publish(2)
        client.loop_stop()
        client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
