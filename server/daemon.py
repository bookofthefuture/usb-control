"""
USB control panel daemon.

Sends system stats to the Pico over USB CDC serial, and executes
commands received back from the Pico (SLEEP, REBOOT, POWEROFF).

Usage:
    python daemon.py [--port /dev/ttyACM0] [--interval 2]

Install as a systemd service — see ../docs/systemd.md
"""

import argparse
import json
import logging
import os
import subprocess
import sys
import time

import serial

from stats import get_stats

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    datefmt='%H:%M:%S',
)
log = logging.getLogger('usb-panel')

COMMANDS = {
    'CMD:SLEEP':    ['systemctl', 'suspend'],
    'CMD:REBOOT':   ['systemctl', 'reboot'],
    'CMD:POWEROFF': ['systemctl', 'poweroff'],
}


def find_pico_port():
    """Try common Pico CDC ports in order."""
    candidates = ['/dev/ttyACM0', '/dev/ttyACM1', '/dev/ttyUSB0']
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def run(port: str, interval: float):
    log.info('Opening %s at 115200', port)
    ser = serial.Serial(port, 115200, timeout=0.1)
    log.info('Connected. Sending stats every %.1fs', interval)

    # Prime the CPU percent baseline
    import psutil
    psutil.cpu_percent(interval=None)
    time.sleep(0.5)

    buf = ''
    next_send = 0.0

    while True:
        now = time.monotonic()

        # Send stats on schedule
        if now >= next_send:
            try:
                data = get_stats()
                line = json.dumps(data) + '\n'
                ser.write(line.encode())
                log.debug('Sent: %s', line.rstrip())
            except Exception as exc:
                log.warning('Send error: %s', exc)
            next_send = now + interval

        # Read any incoming commands
        try:
            raw = ser.read(64)
            if raw:
                buf += raw.decode('utf-8', errors='replace')
                while '\n' in buf:
                    line, buf = buf.split('\n', 1)
                    line = line.strip()
                    if line in COMMANDS:
                        log.info('Command received: %s', line)
                        _execute(COMMANDS[line])
                    elif line:
                        log.debug('Pico says: %s', line)
        except serial.SerialException as exc:
            log.error('Serial error: %s — reconnecting in 5s', exc)
            ser.close()
            time.sleep(5)
            ser = serial.Serial(port, 115200, timeout=0.1)
            log.info('Reconnected.')

        time.sleep(0.05)


def _execute(cmd: list):
    log.info('Executing: %s', ' '.join(cmd))
    try:
        subprocess.run(cmd, check=True)
    except Exception as exc:
        log.error('Command failed: %s', exc)


def main():
    parser = argparse.ArgumentParser(description='USB panel daemon')
    parser.add_argument('--port',     default=None,  help='Serial port (auto-detect if omitted)')
    parser.add_argument('--interval', default=2.0, type=float, help='Stats update interval in seconds')
    args = parser.parse_args()

    port = args.port or find_pico_port()
    if not port:
        log.error('No Pico serial port found. Plug in the Pico or specify --port.')
        sys.exit(1)

    while True:
        try:
            run(port, args.interval)
        except KeyboardInterrupt:
            log.info('Stopped.')
            break
        except Exception as exc:
            log.error('Unexpected error: %s — restarting in 10s', exc)
            time.sleep(10)


if __name__ == '__main__':
    main()
