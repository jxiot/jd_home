"""Platform for button integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.jd_client import JingDongClient
from .entities.button.jd_button_mapping import create_button_entities
from .entities.common.platform import async_setup_platform_entities

# 定义配置条目的类型
type JdHomeConfigEntry = ConfigEntry[JingDongClient]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JdHomeConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the button platform."""
    await async_setup_platform_entities(
        hass, entry, async_add_entities, create_button_entities, "button"
    )
