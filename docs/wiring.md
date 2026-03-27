# Wiring Guide

## Display — ST7735S 1.8" 128×160 TFT

| TFT pin | Pico pin | GPIO |
|---------|----------|------|
| VCC     | 3V3      | —    |
| GND     | GND      | —    |
| SCL/CLK | GP10     | SPI1 SCK  |
| SDA/MOSI| GP11     | SPI1 TX   |
| CS      | GP12     | —    |
| DC/RS   | GP13     | —    |
| RES/RST | GP14     | —    |
| BL      | GP15     | PWM  |

> The BL pin should be connected through a 100Ω resistor to GP15,
> or tied directly to 3V3 if you don't need software dimming.

## Buttons

Wire each button between the GPIO pin and GND.
Internal pull-ups are enabled in firmware — no external resistors needed.

| Function      | GPIO | Notes                          |
|---------------|------|--------------------------------|
| Power / sleep | GP0  | Short = sleep, Long = power off|
| Reboot        | GP1  | Short press                    |
| Spare         | GP2  | Unassigned                     |

## Power Switch (optocoupler)

To allow the Pico to trigger the motherboard power button:

```
GP6 ──[330Ω]── LED+ of PC817 (or similar optocoupler)
               LED- ── GND

Collector ── Motherboard PWR_SW+ header pin
Emitter  ── Motherboard PWR_SW- header pin (GND)
```

The Pico pulls GP6 low to activate the optocoupler, which shorts
the two power-switch header pins — identical to pressing the physical
button. A 200 ms pulse toggles power/wake; a 4 s pulse forces off.

> **Dell XPS 12 note**: The power button connects via a small ribbon
> cable to the motherboard. You can solder to the two pads on the
> button PCB (or the ribbon connector) rather than using the header.
> Measure continuity to identify the correct pads.

## GPIO summary

| GPIO | Function       |
|------|----------------|
| 0    | Button: power  |
| 1    | Button: reboot |
| 2    | Button: spare  |
| 6    | Optocoupler out|
| 10   | SPI1 SCK       |
| 11   | SPI1 MOSI      |
| 12   | TFT CS         |
| 13   | TFT DC         |
| 14   | TFT RST        |
| 15   | TFT BL (PWM)   |
