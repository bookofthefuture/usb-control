import json

import daemon


def test_discovery_gives_the_entity_ids_the_panel_reads():
    cfgs = dict(daemon.discovery("codeserver"))
    ids = sorted(c["default_entity_id"] for c in cfgs.values())
    assert ids == sorted(f"sensor.codeserver_{k}" for k in daemon.SENSORS)
    cpu = cfgs["homeassistant/sensor/usb_panel_codeserver/cpu/config"]
    assert cpu["state_topic"] == "usb-panel/codeserver/state"
    assert cpu["value_template"] == "{{ value_json.cpu }}"
    assert cpu["availability_topic"] == "usb-panel/codeserver/availability"
    assert cpu["expire_after"] == daemon.EXPIRE_S
    assert len({c["unique_id"] for c in cfgs.values()}) == len(daemon.SENSORS)
    json.dumps(cfgs)   # all serialisable


def test_host_names_are_slugged():
    assert daemon.slug("Code Server-2") == "code_server_2"
    assert daemon.topics("Code Server-2")["state"] == "usb-panel/code_server_2/state"


def test_every_sensor_key_is_in_the_stats():
    import stats

    assert set(daemon.SENSORS) <= set(stats.get_stats())
