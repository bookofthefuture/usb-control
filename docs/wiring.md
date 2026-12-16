# Wiring: Wemos D1 mini ESP32

The panel runs on its **own** 5 V USB supply, not one of the host's ports: it has to keep working
when the host is hung or off.

## Pins

| Function | GPIO | Goes to |
|---|---|---|
| TFT SCK | 18 | ST7735 SCL/CLK |
| TFT MOSI | 23 | ST7735 SDA/MOSI |
| TFT CS | 27 | ST7735 CS |
| TFT DC | 17 | ST7735 DC/RS |
| TFT RST | 16 | ST7735 RES/RST |
| TFT backlight | 4 | ST7735 BL (PWM: dims from Home Assistant) |
| LED red (critical) | 22 | to the LED's cathode side (with its resistor); the LEDs' shared anode to IO33 |
| LED yellow (warning, not answering) | 21 | as above |
| LED blue (healthy) | 19 | as above |
| Relay IN | 26 | relay module input |
| LED shared anode | 33 | high from boot; supplies all three LEDs (about 10 mA) |
| spare | 13, 25, 32 | |

ST7735 VCC to 3V3, GND to GND. Clone boards label pins differently: go by the IO numbers on the
silkscreen. Pins avoided on purpose: 0, 2, 5, 12, 15 (they set the boot mode), 1 and 3 (USB
serial), 34-39 (input only, no pull-ups), 6-11 (the flash chip).

## Power switch: relay module

A 1-channel relay module with its own optocoupler (the input side is isolated from the coil).

```
D1 mini 3V3 ── module VCC (and JD-VCC, if it has the jumper): a 3.3 V relay module
D1 mini GND ── module GND
GPIO26      ── module IN
module NO  ─┐
            ├── the host's two power switch wires (polarity doesn't matter: dry contacts)
module COM ─┘
```

- **A 3.3 V relay module**, powered from 3V3: its input switches from the ESP32's pins with no
  doubt. (A 5 V module on 5V would need an input that switches at 3.3 V, which many don't.) The
  board's 3.3 V regulator has room for the coil, the screen and the ESP32 together.
- **Active-low modules** (on when IN is pulled low): set `relay_inverted: "true"` at the top of
  `esphome/codeserver-panel.yaml`. Get this right before connecting the host: wrong, and the relay
  sits closed, which is the power button held down.
- GPIO26 is quiet while the ESP32 boots, and the firmware holds the relay off from the first
  moment, so restarting or flashing the panel never presses the button.

Timing (the substitutions at the top of the config): 200 ms is a tap (on, or a clean shutdown),
4 s forces it off. A hard reset is 4 s, a 10 s wait, then a tap.

## Front panel button

Straight across the host's power switch wires, **in parallel with the relay's NO/COM**, not into
the ESP32. It then works exactly like the host's own button (a tap, or a 4 s hold), even with the
panel dead or being flashed.

## Button LED (12 V)

The switch's LED needs 12 V, so a small boost module (HW-668, set to 12 V) feeds it, always on:

```
D1 mini 5V  ── boost IN+        boost OUT+ ── LED +
D1 mini GND ── boost IN-        boost OUT- ── LED -
```

- Before connecting anything, **check with a meter that the LED terminals aren't connected to the
  switch terminals.** 12 V on the host's power switch wires could damage it.
- Measure the boost output with the LED connected, and fix the trimpot with a dab of glue or nail
  varnish once it's right.
- Insulate the module (heat-shrink or Kapton): it sits in a metal rack tray.

It's lit whenever the panel has power: a "controller alive" light.
