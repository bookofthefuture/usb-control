"""
Display layout for the server status screen.
128x160 portrait, ST7735S.

Layout (portrait, top→bottom):
  0..15   hostname bar        (bg: dark blue)
 16..27   separator
 28..55   CPU row             label + bar + %
 56..83   RAM row
 84..111  Disk row
112..131  Temp + uptime row
132..159  Net RX / TX row
"""

from st7735 import ST7735, BLACK, WHITE, GREEN, RED, ORANGE, YELLOW, CYAN, GREY, DKGREY, color

_BAR_BG    = DKGREY
_TITLE_BG  = color(0, 0, 80)
_TITLE_FG  = WHITE
_LABEL_FG  = GREY
_VALUE_FG  = WHITE
_SEP       = color(40, 40, 40)

_W = 128  # display width

def _bar_colour(pct):
    if pct < 60:
        return GREEN
    if pct < 85:
        return YELLOW
    return RED


class StatusDisplay:
    def __init__(self, tft: ST7735):
        self.tft = tft
        self._hostname = ''

    def boot_screen(self, msg='Waiting...'):
        t = self.tft
        t.fill(BLACK)
        t.text(4, 75, msg, GREY, BLACK, 1)

    def set_hostname(self, name):
        if name == self._hostname:
            return
        self._hostname = name
        t = self.tft
        t.fill_rect(0, 0, _W, 16, _TITLE_BG)
        # centre the hostname
        chars = len(name)
        x = max(0, (_W - chars * 6) // 2)
        t.text(x, 4, name[:20], _TITLE_FG, _TITLE_BG, 1)
        t.hline(0, 16, _W, _SEP)

    def _stat_row(self, y, label, value_str, pct):
        """Draw a labelled progress-bar row at vertical offset y (height 27px)."""
        t = self.tft
        # clear row
        t.fill_rect(0, y, _W, 27, BLACK)
        # label
        t.text(2, y + 1, label, _LABEL_FG, BLACK, 1)
        # value right-aligned
        vx = _W - len(value_str) * 6 - 2
        t.text(vx, y + 1, value_str, _VALUE_FG, BLACK, 1)
        # bar (full width, 8px tall)
        bar_y = y + 12
        bar_w = _W - 4
        t.fill_rect(2, bar_y, bar_w, 9, _BAR_BG)
        filled = int(bar_w * min(pct, 100) / 100)
        if filled > 0:
            t.fill_rect(2, bar_y, filled, 9, _bar_colour(pct))
        # border
        t.rect(2, bar_y, bar_w, 9, GREY)

    def update(self, stats: dict):
        """
        stats keys: cpu, ram, disk, temp_c, uptime_s, net_rx_kb, net_tx_kb
        """
        t = self.tft
        cpu  = stats.get('cpu', 0)
        ram  = stats.get('ram', 0)
        disk = stats.get('disk', 0)
        temp = stats.get('temp_c', 0)
        up_s = stats.get('uptime_s', 0)
        rx   = stats.get('net_rx_kb', 0)
        tx   = stats.get('net_tx_kb', 0)

        self._stat_row(18,  'CPU',  '{:.0f}%'.format(cpu),  cpu)
        self._stat_row(46,  'RAM',  '{:.0f}%'.format(ram),  ram)
        self._stat_row(74,  'DISK', '{:.0f}%'.format(disk), disk)

        # Temp + uptime row (no bar)
        t.fill_rect(0, 102, _W, 20, BLACK)
        temp_str = '{:.0f}C'.format(temp)
        t.text(2, 104, 'TEMP', _LABEL_FG, BLACK, 1)
        t.text(38, 104, temp_str, _bar_colour(min(temp, 100)), BLACK, 1)

        hours   = up_s // 3600
        minutes = (up_s % 3600) // 60
        up_str  = '{}h{}m'.format(hours, minutes)
        ux = _W - len(up_str) * 6 - 2
        t.text(ux - 24, 104, 'UP', _LABEL_FG, BLACK, 1)
        t.text(ux, 104, up_str, _VALUE_FG, BLACK, 1)

        t.hline(0, 122, _W, _SEP)

        # Network row
        t.fill_rect(0, 124, _W, 20, BLACK)
        rx_str = _fmt_kb(rx)
        tx_str = _fmt_kb(tx)
        t.text(2,  126, 'RX', _LABEL_FG, BLACK, 1)
        t.text(16, 126, rx_str, CYAN, BLACK, 1)
        t.text(66, 126, 'TX', _LABEL_FG, BLACK, 1)
        t.text(80, 126, tx_str, ORANGE, BLACK, 1)

        # bottom separator
        t.hline(0, 144, _W, _SEP)

        # status dot (green = live)
        t.fill_rect(_W - 8, 148, 6, 6, GREEN)


def _fmt_kb(kb):
    if kb < 1024:
        return '{:.0f}K'.format(kb)
    return '{:.1f}M'.format(kb / 1024)
