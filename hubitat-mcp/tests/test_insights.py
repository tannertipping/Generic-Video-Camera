"""Tests for the pure insight helpers (no I/O)."""

from __future__ import annotations

from hubitat_mcp import insights

DEVICES = [
    {
        "id": "1",
        "label": "Kitchen Light",
        "type": "Generic Zigbee Dimmer",
        "attributes": [
            {"name": "switch", "currentValue": "on"},
            {"name": "level", "currentValue": 80},
        ],
    },
    {
        "id": "2",
        "label": "Hall Motion",
        "type": "Zooz Motion Sensor",
        "attributes": [
            {"name": "motion", "currentValue": "inactive"},
            {"name": "battery", "currentValue": 12},
        ],
    },
    {
        "id": "3",
        "label": "Back Door",
        "type": "Contact Sensor",
        "attributes": [
            {"name": "contact", "currentValue": None},
            {"name": "battery", "currentValue": 95},
        ],
    },
    {
        "id": "4",
        "label": "Front Lock",
        "type": "Z-Wave Lock",
        "attributes": {"lock": "locked"},
    },
]


def test_home_summary_counts_and_buckets():
    summary = insights.home_summary(DEVICES)
    assert summary["total_devices"] == 4
    assert summary["lights_or_switches_on"] == 1
    assert summary["counts"]["locks"] == 1
    assert summary["counts"]["lights_switches"] == 1
    assert summary["counts"]["sensors"] == 2


def test_device_health_flags_low_battery_and_blank():
    health = insights.device_health(DEVICES, low_battery_threshold=20)
    low_ids = {d["id"] for d in health["low_battery"]}
    blank_ids = {d["id"] for d in health["stale_or_blank"]}
    assert low_ids == {"2"}  # 12% battery
    assert "3" in blank_ids  # contact is None
    assert health["ok"] is False


def test_device_health_ok_when_clean():
    clean = [
        {
            "id": "9",
            "label": "Office Lamp",
            "type": "Dimmer",
            "attributes": [{"name": "switch", "currentValue": "off"}],
        }
    ]
    assert insights.device_health(clean)["ok"] is True


def test_find_devices_matches_label_and_type():
    hits = insights.find_devices(DEVICES, "motion")
    assert len(hits) == 1
    assert hits[0]["id"] == "2"
