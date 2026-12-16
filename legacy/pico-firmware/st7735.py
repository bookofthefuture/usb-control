"""
ST7735S 1.8" 128x160 TFT driver for MicroPython on Raspberry Pi Pico.
SPI interface. Landscape or portrait selectable.
"""

import struct
import time
from micropython import const

# Commands
_SWRESET = const(0x01)
_SLPOUT  = const(0x11)
_NORON   = const(0x13)
_INVOFF  = const(0x20)
_DISPON  = const(0x29)
_CASET   = const(0x2A)
_RASET   = const(0x2B)
_RAMWR   = const(0x2C)
_MADCTL  = const(0x36)
_COLMOD  = const(0x3A)
_FRMCTR1 = const(0xB1)
_FRMCTR2 = const(0xB2)
_FRMCTR3 = const(0xB3)
_INVCTR  = const(0xB4)
_PWCTR1  = const(0xC0)
_PWCTR2  = const(0xC1)
_PWCTR3  = const(0xC2)
_PWCTR4  = const(0xC3)
_PWCTR5  = const(0xC4)
_VMCTR1  = const(0xC5)
_GMCTRP1 = const(0xE0)
_GMCTRN1 = const(0xE1)

# MADCTL orientation flags
_MADCTL_MY  = const(0x80)
_MADCTL_MX  = const(0x40)
_MADCTL_MV  = const(0x20)
_MADCTL_BGR = const(0x08)

# Colour helpers (RGB565)
def color(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)

BLACK   = const(0x0000)
WHITE   = const(0xFFFF)
RED     = color(255, 0, 0)
GREEN   = color(0, 200, 0)
BLUE    = color(0, 0, 255)
CYAN    = color(0, 200, 200)
YELLOW  = color(255, 220, 0)
ORANGE  = color(255, 140, 0)
GREY    = color(80, 80, 80)
DKGREY  = color(30, 30, 30)


class ST7735:
    def __init__(self, spi, cs, dc, rst, bl=None, width=128, height=160, rotation=0):
        self.spi = spi
        self.cs  = cs
        self.dc  = dc
        self.rst = rst
        self.bl  = bl
        self.width  = width
        self.height = height

        self.cs.init(self.cs.OUT, value=1)
        self.dc.init(self.dc.OUT, value=0)
        self.rst.init(self.rst.OUT, value=1)
        if self.bl:
            self.bl.init(self.bl.OUT, value=1)

        self._reset()
        self._init()
        self.set_rotation(rotation)

    # ------------------------------------------------------------------ low level

    def _reset(self):
        self.rst(1); time.sleep_ms(10)
        self.rst(0); time.sleep_ms(10)
        self.rst(1); time.sleep_ms(120)

    def _cmd(self, cmd):
        self.dc(0); self.cs(0)
        self.spi.write(bytes([cmd]))
        self.cs(1)

    def _data(self, data):
        self.dc(1); self.cs(0)
        self.spi.write(data if isinstance(data, (bytes, bytearray)) else bytes(data))
        self.cs(1)

    def _cmd_data(self, cmd, data):
        self._cmd(cmd)
        self._data(data)

    # ------------------------------------------------------------------ init

    def _init(self):
        self._cmd(_SWRESET); time.sleep_ms(150)
        self._cmd(_SLPOUT);  time.sleep_ms(500)

        self._cmd_data(_FRMCTR1, b'\x01\x2C\x2D')
        self._cmd_data(_FRMCTR2, b'\x01\x2C\x2D')
        self._cmd_data(_FRMCTR3, b'\x01\x2C\x2D\x01\x2C\x2D')
        self._cmd_data(_INVCTR,  b'\x07')

        self._cmd_data(_PWCTR1,  b'\xA2\x02\x84')
        self._cmd_data(_PWCTR2,  b'\xC5')
        self._cmd_data(_PWCTR3,  b'\x0A\x00')
        self._cmd_data(_PWCTR4,  b'\x8A\x2A')
        self._cmd_data(_PWCTR5,  b'\x8A\xEE')
        self._cmd_data(_VMCTR1,  b'\x0E')

        self._cmd(_INVOFF)
        self._cmd_data(_COLMOD, b'\x05')  # 16-bit colour

        self._cmd_data(_GMCTRP1, b'\x02\x1c\x07\x12\x37\x32\x29\x2d'
                                  b'\x29\x25\x2B\x39\x00\x01\x03\x10')
        self._cmd_data(_GMCTRN1, b'\x03\x1d\x07\x06\x2E\x2C\x29\x2D'
                                  b'\x2E\x2E\x37\x3F\x00\x00\x02\x10')

        self._cmd(_NORON);  time.sleep_ms(10)
        self._cmd(_DISPON); time.sleep_ms(100)

    def set_rotation(self, r):
        configs = [
            _MADCTL_MX | _MADCTL_BGR,                           # 0 portrait
            _MADCTL_MV | _MADCTL_BGR,                           # 1 landscape
            _MADCTL_MY | _MADCTL_BGR,                           # 2 portrait flipped
            _MADCTL_MX | _MADCTL_MY | _MADCTL_MV | _MADCTL_BGR, # 3 landscape flipped
            _MADCTL_MV | _MADCTL_MY | _MADCTL_BGR,              # 4 landscape + h-flip
            _MADCTL_MV | _MADCTL_MX | _MADCTL_BGR,              # 5 landscape + v-flip
        ]
        self._cmd_data(_MADCTL, bytes([configs[r % len(configs)]]))

    # ------------------------------------------------------------------ drawing

    def _set_window(self, x0, y0, x1, y1):
        self._cmd_data(_CASET, struct.pack('>HH', x0, x1))
        self._cmd_data(_RASET, struct.pack('>HH', y0, y1))
        self._cmd(_RAMWR)

    def fill(self, colour):
        self._set_window(0, 0, self.width - 1, self.height - 1)
        chunk = bytes([colour >> 8, colour & 0xFF]) * 64
        self.dc(1); self.cs(0)
        for _ in range((self.width * self.height) // 64):
            self.spi.write(chunk)
        self.cs(1)

    def fill_rect(self, x, y, w, h, colour):
        self._set_window(x, y, x + w - 1, y + h - 1)
        chunk = bytes([colour >> 8, colour & 0xFF]) * min(64, w * h)
        total = w * h
        self.dc(1); self.cs(0)
        written = 0
        while written < total:
            batch = min(64, total - written)
            self.spi.write(bytes([colour >> 8, colour & 0xFF]) * batch)
            written += batch
        self.cs(1)

    def pixel(self, x, y, colour):
        self._set_window(x, y, x, y)
        self._data(struct.pack('>H', colour))

    def hline(self, x, y, w, colour):
        self.fill_rect(x, y, w, 1, colour)

    def vline(self, x, y, h, colour):
        self.fill_rect(x, y, 1, h, colour)

    def rect(self, x, y, w, h, colour):
        self.hline(x, y, w, colour)
        self.hline(x, y + h - 1, w, colour)
        self.vline(x, y, h, colour)
        self.vline(x + w - 1, y, h, colour)

    # ------------------------------------------------------------------ text (font5x7)

    _FONT = {
        ' ': b'\x00\x00\x00\x00\x00',
        '!': b'\x00\x00\x5F\x00\x00',
        '"': b'\x00\x07\x00\x07\x00',
        '#': b'\x14\x7F\x14\x7F\x14',
        '%': b'\x23\x13\x08\x64\x62',
        '+': b'\x08\x08\x3E\x08\x08',
        '-': b'\x08\x08\x08\x08\x08',
        '.': b'\x00\x60\x60\x00\x00',
        '/': b'\x20\x10\x08\x04\x02',
        ':': b'\x00\x36\x36\x00\x00',
        '0': b'\x3E\x51\x49\x45\x3E',
        '1': b'\x00\x42\x7F\x40\x00',
        '2': b'\x42\x61\x51\x49\x46',
        '3': b'\x21\x41\x45\x4B\x31',
        '4': b'\x18\x14\x12\x7F\x10',
        '5': b'\x27\x45\x45\x45\x39',
        '6': b'\x3C\x4A\x49\x49\x30',
        '7': b'\x01\x71\x09\x05\x03',
        '8': b'\x36\x49\x49\x49\x36',
        '9': b'\x06\x49\x49\x29\x1E',
        'A': b'\x7E\x11\x11\x11\x7E',
        'B': b'\x7F\x49\x49\x49\x36',
        'C': b'\x3E\x41\x41\x41\x22',
        'D': b'\x7F\x41\x41\x22\x1C',
        'E': b'\x7F\x49\x49\x49\x41',
        'F': b'\x7F\x09\x09\x09\x01',
        'G': b'\x3E\x41\x49\x49\x7A',
        'H': b'\x7F\x08\x08\x08\x7F',
        'I': b'\x00\x41\x7F\x41\x00',
        'J': b'\x20\x40\x41\x3F\x01',
        'K': b'\x7F\x08\x14\x22\x41',
        'L': b'\x7F\x40\x40\x40\x40',
        'M': b'\x7F\x02\x0C\x02\x7F',
        'N': b'\x7F\x04\x08\x10\x7F',
        'O': b'\x3E\x41\x41\x41\x3E',
        'P': b'\x7F\x09\x09\x09\x06',
        'Q': b'\x3E\x41\x51\x21\x5E',
        'R': b'\x7F\x09\x19\x29\x46',
        'S': b'\x46\x49\x49\x49\x31',
        'T': b'\x01\x01\x7F\x01\x01',
        'U': b'\x3F\x40\x40\x40\x3F',
        'V': b'\x1F\x20\x40\x20\x1F',
        'W': b'\x3F\x40\x38\x40\x3F',
        'X': b'\x63\x14\x08\x14\x63',
        'Y': b'\x07\x08\x70\x08\x07',
        'Z': b'\x61\x51\x49\x45\x43',
        'a': b'\x20\x54\x54\x54\x78',
        'b': b'\x7F\x48\x44\x44\x38',
        'c': b'\x38\x44\x44\x44\x20',
        'd': b'\x38\x44\x44\x48\x7F',
        'e': b'\x38\x54\x54\x54\x18',
        'f': b'\x08\x7E\x09\x01\x02',
        'g': b'\x0C\x52\x52\x52\x3E',
        'h': b'\x7F\x08\x04\x04\x78',
        'i': b'\x00\x44\x7D\x40\x00',
        'j': b'\x20\x40\x44\x3D\x00',
        'k': b'\x7F\x10\x28\x44\x00',
        'l': b'\x00\x41\x7F\x40\x00',
        'm': b'\x7C\x04\x18\x04\x78',
        'n': b'\x7C\x08\x04\x04\x78',
        'o': b'\x38\x44\x44\x44\x38',
        'p': b'\x7C\x14\x14\x14\x08',
        'q': b'\x08\x14\x14\x18\x7C',
        'r': b'\x7C\x08\x04\x04\x08',
        's': b'\x48\x54\x54\x54\x20',
        't': b'\x04\x3F\x44\x40\x20',
        'u': b'\x3C\x40\x40\x20\x7C',
        'v': b'\x1C\x20\x40\x20\x1C',
        'w': b'\x3C\x40\x30\x40\x3C',
        'x': b'\x44\x28\x10\x28\x44',
        'y': b'\x0C\x50\x50\x50\x3C',
        'z': b'\x44\x64\x54\x4C\x44',
    }

    def char(self, x, y, ch, colour, bg=BLACK, scale=1):
        glyph = self._FONT.get(ch, self._FONT[' '])
        for col_i, byte in enumerate(glyph):
            for row_i in range(7):
                c = colour if (byte >> row_i) & 1 else bg
                if scale == 1:
                    self.pixel(x + col_i, y + row_i, c)
                else:
                    self.fill_rect(x + col_i * scale, y + row_i * scale, scale, scale, c)
        # gap column
        if scale == 1:
            for row_i in range(7):
                self.pixel(x + 5, y + row_i, bg)
        else:
            self.fill_rect(x + 5 * scale, y, scale, 7 * scale, bg)

    def text(self, x, y, s, colour, bg=BLACK, scale=1):
        cx = x
        for ch in s:
            self.char(cx, y, ch, colour, bg, scale)
            cx += 6 * scale
        return cx
