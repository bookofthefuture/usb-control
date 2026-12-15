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

## Troubleshooting

Start with the daemon log — most problems show up there:

```bash
journalctl -u usb-panel -f
```

### Screen says "Waiting for host..." or "No data..."

The Pico is running but isn't receiving stats. "No data..." appears
after 10 s without a valid update, and the amber LED stays lit.

1. Check the daemon is running: `systemctl status usb-panel`.
2. Check the Pico is visible to the host: `ls -l /dev/ttyACM*` and
   `lsusb | grep 2e8a` (Raspberry Pi's USB vendor ID).
3. If the log says `No Pico serial port found`, see
   [Pico not detected](#pico-not-detected) below.
4. If the log shows `Connected` but the screen never updates, another
   program may be holding the port — see [Driver and port conflicts](#driver-and-port-conflicts).

### Pico not detected

1. Use a data-capable USB cable — many charge-only cables have no data lines.
2. Run `dmesg -w`, then unplug and replug the Pico. You should see a
   `cdc_acm` line naming the device (usually `ttyACM0`).
3. If nothing appears, or the Pico shows up as the `RPI-RP2` drive,
   MicroPython isn't installed or BOOTSEL was held — reflash it
   (see [docs/setup.md](docs/setup.md)).
4. If the device appears but isn't `ttyACM0`, `ttyACM1` or `ttyUSB0`,
   pass it explicitly: `daemon.py --port /dev/ttyACM2`.

### Permission errors

**`Permission denied: '/dev/ttyACM0'`** when running the daemon as a
normal user:

1. Add yourself to the `dialout` group:
   `sudo usermod -aG dialout $USER`
2. Log out and back in (or reboot) — group changes only apply to new sessions.
3. Confirm with `groups`; `dialout` should be listed.

On Arch-based systems the group is `uucp` rather than `dialout`.

**Buttons are detected but sleep/reboot/power-off do nothing.** The log
shows `Command failed` — usually `Interactive authentication required`.
`systemctl suspend|reboot|poweroff` needs root (or a polkit rule) when
there is no logged-in desktop session. Run the daemon via the supplied
systemd unit, which runs as root.

### Driver and port conflicts

Only one program can use the Pico's serial port at a time.

1. Find what has it open: `sudo fuser -v /dev/ttyACM0` (or `lsof /dev/ttyACM0`).
2. **Thonny or mpremote** left open will block the daemon. Close them.
   The reverse is also true: stop the daemon before updating firmware —
   `sudo systemctl stop usb-panel`, copy files, then `sudo systemctl start usb-panel`.
3. **ModemManager** probes new `ttyACM` devices and can grab the Pico
   for several seconds after it's plugged in, sending AT commands that
   show up as garbage. If you don't need it, disable it:
   `sudo systemctl disable --now ModemManager`.
   Otherwise, tell it to ignore the Pico with a udev rule (below) that adds
   `ENV{ID_MM_DEVICE_IGNORE}="1"`.
4. **brltty** (braille display driver, installed by default on some
   Ubuntu releases) can claim USB serial adapters. If `dmesg` shows
   brltty grabbing the device, remove it: `sudo apt remove brltty`.

### Connection drops

Symptoms: `Serial error: ... reconnecting in 5s` in the log, or the
screen flipping to "No data..." intermittently.

1. **Port renumbering.** If the Pico disconnects and comes back as
   `ttyACM1`, the daemon keeps retrying the old path. Give it a stable
   name with a udev rule, `/etc/udev/rules.d/99-usb-panel.rules`:

   ```
   SUBSYSTEM=="tty", ATTRS{idVendor}=="2e8a", SYMLINK+="usb-panel", ENV{ID_MM_DEVICE_IGNORE}="1"
   ```

   Then `sudo udevadm control --reload && sudo udevadm trigger`, and
   edit the service's `ExecStart` to add `--port /dev/usb-panel`.
2. **USB autosuspend.** Power management can suspend the port when idle.
   Check `cat /sys/module/usbcore/parameters/autosuspend`; to disable it,
   add `usbcore.autosuspend=-1` to the kernel command line.
3. **Cable and power.** Try a shorter cable or a different port, ideally
   directly on the motherboard rather than through a hub. Brown-outs
   from a weak port reset the Pico.
4. **Pico crashed.** If the screen is frozen (not even "No data..."),
   connect with `mpremote repl` (daemon stopped) to see any traceback,
   or press Ctrl-D in the REPL to soft-reboot.

The systemd unit restarts the daemon automatically 10 s after a failure,
so short drops recover on their own.
