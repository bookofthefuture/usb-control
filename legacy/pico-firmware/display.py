"""
Display layout for the server status screen.
160x128 landscape, ST7735S.

Layout (landscape, top→bottom):
   0..13   hostname bar        (bg: dark blue)
  14       separator
  15..38   CPU row             label + bar + %
  39..62   RAM row
  63..86   DISK row
  87..101  Temp + uptime row
 102       separator
 103..114  Net RX / TX row
 115       bottom separator
 116..123  status dot
"""

from st7735 import ST7735, BLACK, WHITE, GREEN, RED, ORANGE, YELLOW, CYAN, GREY, DKGREY, color

_BAR_BG    = DKGREY
_TITLE_BG  = color(0, 0, 80)
_TITLE_FG  = WHITE
_LABEL_FG  = GREY
_VALUE_FG  = WHITE
_SEP       = color(40, 40, 40)

_W = 160  # display width  (landscape)
_H = 128  # display height (landscape)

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
        t.text(4, 60, msg, GREY, BLACK, 1)

    def set_hostname(self, name):
        if name == self._hostname:
            return
        self._hostname = name
        t = self.tft
        t.fill_rect(0, 0, _W, 14, _TITLE_BG)
        x = max(0, (_W - len(name) * 6) // 2)
        t.text(x, 3, name[:26], _TITLE_FG, _TITLE_BG, 1)
        t.hline(0, 14, _W, _SEP)

    def _stat_row(self, y, label, value_str, pct):
        """Draw a labelled progress-bar row at vertical offset y (height 24px)."""
        t = self.tft
        t.fill_rect(0, y, _W, 24, BLACK)
        # label + value on top line
        t.text(2, y + 1, label, _LABEL_FG, BLACK, 1)
        vx = _W - len(value_str) * 6 - 2
        t.text(vx, y + 1, value_str, _VALUE_FG, BLACK, 1)
        # bar
        bar_y = y + 11
        bar_w = _W - 4
        t.fill_rect(2, bar_y, bar_w, 9, _BAR_BG)
        filled = int(bar_w * min(pct, 100) / 100)
        if filled > 0:
            t.fill_rect(2, bar_y, filled, 9, _bar_colour(pct))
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

        self._stat_row(15, 'CPU',  '{:.0f}%'.format(cpu),  cpu)
        self._stat_row(39, 'RAM',  '{:.0f}%'.format(ram),  ram)
        self._stat_row(63, 'DISK', '{:.0f}%'.format(disk), disk)

        # Temp + uptime row (no bar)
        t.fill_rect(0, 87, _W, 15, BLACK)
        temp_str = '{:.0f}C'.format(temp)
        t.text(2,  90, 'TEMP', _LABEL_FG, BLACK, 1)
        t.text(38, 90, temp_str, _bar_colour(min(temp, 100)), BLACK, 1)

        hours   = up_s // 3600
        minutes = (up_s % 3600) // 60
        up_str  = '{}h{}m'.format(hours, minutes)
        ux = _W - len(up_str) * 6 - 2
        t.text(ux - 24, 90, 'UP', _LABEL_FG, BLACK, 1)
        t.text(ux,      90, up_str, _VALUE_FG, BLACK, 1)

        t.hline(0, 102, _W, _SEP)

        # Network row
        t.fill_rect(0, 103, _W, 12, BLACK)
        rx_str = _fmt_kb(rx)
        tx_str = _fmt_kb(tx)
        t.text(2,   105, 'RX', _LABEL_FG, BLACK, 1)
        t.text(16,  105, rx_str, CYAN,   BLACK, 1)
        t.text(86,  105, 'TX', _LABEL_FG, BLACK, 1)
        t.text(100, 105, tx_str, ORANGE, BLACK, 1)

        # bottom separator + status dot
        t.hline(0, 115, _W, _SEP)
        t.fill_rect(_W - 8, 119, 6, 6, GREEN)


def _fmt_kb(kb):
    if kb < 1024:
        return '{:.0f}K'.format(kb)
    return '{:.1f}M'.format(kb / 1024)
