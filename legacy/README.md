# Legacy: the Raspberry Pi Pico version

The first version of the panel: a Pico running MicroPython, fed stats over USB serial by
`server/daemon.py` on the host, sending SLEEP / REBOOT / POWEROFF back to it.

Replaced (2026-12) by an ESP32 running ESPHome, on its own power and on Wi-Fi, so the power switch
still works when the host is hung or off: see the main README. Kept here for reference.

- `pico-firmware/`: the MicroPython firmware (ST7735 driver, layout, buttons)
- `pico-wiring.md`, `pico-setup.md`: its wiring and setup

The serial daemon it talked to is in git history (`git show d46fb2f:server/daemon.py`).
