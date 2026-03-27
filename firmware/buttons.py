"""
Button handler with debounce.

Buttons are active-low with internal pull-ups.
Supports short press and long press (>800 ms).
"""

import time
from machine import Pin

PRESS_SHORT = 'short'
PRESS_LONG  = 'long'

_DEBOUNCE_MS  = 50
_LONG_PRESS_MS = 800


class Button:
    def __init__(self, pin_num, name):
        self.name = name
        self.pin  = Pin(pin_num, Pin.IN, Pin.PULL_UP)
        self._down_at  = None
        self._last_raw = 1  # unpressed

    def poll(self):
        """
        Call regularly in the main loop.
        Returns (name, PRESS_SHORT) or (name, PRESS_LONG) on event, else None.
        """
        raw = self.pin.value()
        now = time.ticks_ms()

        if raw == 0 and self._last_raw == 1:
            # falling edge — button down
            self._down_at = now

        elif raw == 1 and self._last_raw == 0:
            # rising edge — button up
            if self._down_at is not None:
                held = time.ticks_diff(now, self._down_at)
                self._down_at = None
                if held >= _DEBOUNCE_MS:
                    kind = PRESS_LONG if held >= _LONG_PRESS_MS else PRESS_SHORT
                    self._last_raw = raw
                    return (self.name, kind)

        self._last_raw = raw
        return None


class ButtonBank:
    """Manage multiple buttons and dispatch events."""

    def __init__(self, pin_map: dict):
        """pin_map: {name: pin_num}"""
        self._buttons = [Button(pin, name) for name, pin in pin_map.items()]
        self._handlers = {}

    def on(self, name, kind, fn):
        """Register a callback: bank.on('power', PRESS_LONG, handler)"""
        self._handlers[(name, kind)] = fn

    def poll(self):
        for btn in self._buttons:
            event = btn.poll()
            if event:
                fn = self._handlers.get(event)
                if fn:
                    fn()
