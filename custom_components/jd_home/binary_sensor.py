"""Platform for binary sensor integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.jd_client import JingDongClient
from .entities.binary_sensor.jd_binary_sensor_mapping import (
    create_binary_sensor_entities,
)
from .entities.common.platform import async_setup_platform_entities

# 定义配置条目的类型
type JdHomeConfigEntry = ConfigEntry[JingDongClient]

SCAN_INTERVAL = timedelta(seconds=60)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JdHomeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensor platform."""
    await async_setup_platform_entities(
        hass,
        entry,
        async_add_entities,
        create_binary_sensor_entities,
        "binary_sensor",
    )
