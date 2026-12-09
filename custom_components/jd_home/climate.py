"""Platform for climate integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.jd_client import JingDongClient
from .entities.climate.jd_climate_mapping import create_climate_entities
from .entities.common.platform import async_setup_platform_entities

# 定义配置条目的类型
type JdHomeConfigEntry = ConfigEntry[JingDongClient]

# 物模型属性变更后由中控屏推送，这里做兜底轮询
SCAN_INTERVAL = timedelta(seconds=60)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JdHomeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the climate platform."""
    await async_setup_platform_entities(
        hass, entry, async_add_entities, create_climate_entities, "climate"
    )
