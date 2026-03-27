"""
Collect system stats via psutil.
Returns a dict ready for JSON serialisation.
"""

import time
import socket
import psutil

_net_last = None
_net_time  = None


def get_stats() -> dict:
    global _net_last, _net_time

    cpu  = psutil.cpu_percent(interval=None)
    ram  = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent
    up_s = int(time.time() - psutil.boot_time())

    # Temperature (Linux: look for coretemp or acpitz)
    temp_c = 0.0
    try:
        temps = psutil.sensors_temperatures()
        for key in ('coretemp', 'acpitz', 'k10temp', 'cpu_thermal'):
            if key in temps and temps[key]:
                temp_c = temps[key][0].current
                break
    except Exception:
        pass

    # Network delta (KB/s since last call)
    net_rx_kb = 0.0
    net_tx_kb = 0.0
    try:
        now  = time.monotonic()
        curr = psutil.net_io_counters()
        if _net_last is not None and _net_time is not None:
            dt = now - _net_time
            if dt > 0:
                net_rx_kb = (curr.bytes_recv - _net_last.bytes_recv) / dt / 1024
                net_tx_kb = (curr.bytes_sent - _net_last.bytes_sent) / dt / 1024
        _net_last = curr
        _net_time  = now
    except Exception:
        pass

    return {
        'host':      socket.gethostname(),
        'cpu':       round(cpu, 1),
        'ram':       round(ram, 1),
        'disk':      round(disk, 1),
        'temp_c':    round(temp_c, 1),
        'uptime_s':  up_s,
        'net_rx_kb': round(max(net_rx_kb, 0), 2),
        'net_tx_kb': round(max(net_tx_kb, 0), 2),
    }
