# Setup Guide

## Pico firmware

1. Install [MicroPython](https://micropython.org/download/RPI_PICO/) on the Pico
   (hold BOOTSEL, plug in USB, drag `.uf2` to the `RPI-RP2` drive).

2. Copy the four firmware files to the Pico root using
   [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html)
   or [Thonny](https://thonny.org/):

   ```
   mpremote cp firmware/st7735.py   :
   mpremote cp firmware/display.py  :
   mpremote cp firmware/buttons.py  :
   mpremote cp firmware/main.py     :
   ```

3. The Pico will run `main.py` automatically on boot.

## Server daemon

```bash
# Clone / copy the repo to the server
cd /opt
git clone https://github.com/bookofthefuture/usb-control.git
cd usb-control

# Create virtualenv and install deps
python3 -m venv venv
venv/bin/pip install -r server/requirements.txt

# Test it manually first
venv/bin/python server/daemon.py

# Install as a systemd service
cp server/usb-panel.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now usb-panel
systemctl status usb-panel
```

## Serial port permissions

The daemon runs as root (via systemd) so serial access is automatic.
If you run it as a regular user, add yourself to the `dialout` group:

```bash
sudo usermod -aG dialout $USER
# log out and back in
```

## Wake-on-LAN (optional fallback)

Enable WoL on the server NIC:

```bash
sudo ethtool -s enp3s0 wol g    # replace with your interface
```

Make it persistent by adding to `/etc/network/interfaces` or a
`networkd` unit. Then from another machine:

```bash
wakeonlan <MAC address>
```
