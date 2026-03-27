"""
main.py — Pico firmware entry point.

Pin assignments:
  GP10  SCK   (SPI1)
  GP11  MOSI  (SPI1)
  GP12  CS
  GP13  DC
  GP14  RST
  GP15  BL    (backlight, PWM-capable)

  GP0   Button: power toggle   (short=sleep, long=power off)
  GP1   Button: reboot
  GP2   Button: spare

  GP6   Optocoupler output → motherboard power switch header
"""

import sys
import time
import json
from machine import SPI, Pin, PWM

from st7735 import ST7735
from display import StatusDisplay
from buttons import ButtonBank, PRESS_SHORT, PRESS_LONG

# ------------------------------------------------------------------ hardware setup

spi = SPI(1, baudrate=20_000_000, polarity=0, phase=0,
          sck=Pin(10), mosi=Pin(11))

tft = ST7735(
    spi,
    cs  = Pin(12),
    dc  = Pin(13),
    rst = Pin(14),
    bl  = Pin(15),
    width=128, height=160, rotation=0,
)

screen = StatusDisplay(tft)
screen.boot_screen('Waiting for host...')

# Backlight PWM (optional dimming)
bl_pwm = PWM(Pin(15))
bl_pwm.freq(1000)
bl_pwm.duty_u16(65535)  # full brightness

# Power control: pulse low to trigger optocoupler
pwr_pin = Pin(6, Pin.OUT, value=1)

def pulse_power(ms=200):
    """Short pulse = power toggle / wake; long pulse = force off."""
    pwr_pin(0)
    time.sleep_ms(ms)
    pwr_pin(1)

# Buttons
bank = ButtonBank({'power': 0, 'reboot': 1, 'spare': 2})

def on_power_short():
    # Short press: send sleep command to host, or wake via pulse
    sys.stdout.write('CMD:SLEEP\n')

def on_power_long():
    # Long press (>800 ms): hard power off pulse (4 s)
    sys.stdout.write('CMD:POWEROFF\n')
    pulse_power(4000)

def on_reboot_short():
    sys.stdout.write('CMD:REBOOT\n')

bank.on('power',  PRESS_SHORT, on_power_short)
bank.on('power',  PRESS_LONG,  on_power_long)
bank.on('reboot', PRESS_SHORT, on_reboot_short)

# ------------------------------------------------------------------ main loop

_buf    = ''
_last_rx = time.ticks_ms()
_TIMEOUT_MS = 10_000  # show 'no data' warning after 10 s

while True:
    bank.poll()

    # Read a line from USB CDC (stdin)
    while sys.stdin in [sys.stdin]:  # non-blocking check
        try:
            ch = sys.stdin.read(1)
            if ch is None:
                break
            if ch == '\n':
                line = _buf.strip()
                _buf = ''
                if line:
                    try:
                        stats = json.loads(line)
                        screen.set_hostname(stats.get('host', 'server'))
                        screen.update(stats)
                        _last_rx = time.ticks_ms()
                    except Exception:
                        pass  # malformed JSON — ignore
            else:
                _buf += ch
                if len(_buf) > 256:
                    _buf = ''  # overflow guard
        except Exception:
            break

    # Stale data warning
    if time.ticks_diff(time.ticks_ms(), _last_rx) > _TIMEOUT_MS:
        screen.boot_screen('No data...')
        _last_rx = time.ticks_ms() + _TIMEOUT_MS  # re-arm after another timeout

    time.sleep_ms(10)
