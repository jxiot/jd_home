"""平台实体创建辅助.

每个平台（light.py / switch.py / ...）的 ``async_setup_entry`` 都遵循相同的
步骤：读取用户选择的设备 -> 从本地中控屏获取设备详情 -> 交给映射工厂
创建实体。这里把这段流程抽出来，避免在每个平台里重复。
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from custom_components.jd_home.api.const import SELECTED_DEVICE_IDS
from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

_LOGGER = logging.getLogger(__name__)

EntityFactory = Callable[
    [str, JingDongClient, JoyDeviceDetail], Any | list[Any] | None
]


async def _get_device_details(
    client: JingDongClient, selected_device_ids: list[str]
) -> list[JoyDeviceDetail]:
    """获取设备详情，并在一次集成加载内缓存.

    各平台 (light/switch/...) 会依次 setup，如果每个平台都请求一次中控屏，
    启动时会产生十几次重复请求。缓存挂在 client 上，集成重载时会随新
    client 一起失效。
    """
    cached = getattr(client, "_devices_info_cache", None)
    if cached is not None and cached[0] == tuple(selected_device_ids):
        return cached[1]
    details = await client.async_get_devices_info(selected_device_ids)
    if details:
        client._devices_info_cache = (tuple(selected_device_ids), details)
    return details


async def async_setup_platform_entities(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
    factory: EntityFactory,
    platform_name: str,
) -> None:
    """按统一的设备发现流程创建并添加某个平台的实体."""
    _LOGGER.info("Set up the %s platform", platform_name)

    client: JingDongClient = entry.runtime_data
    selected_device_ids: list[str] = entry.data.get(SELECTED_DEVICE_IDS, [])

    if not selected_device_ids:
        _LOGGER.warning("No devices selected for JD Home integration")
        async_add_entities([])
        return

    details = await _get_device_details(client, selected_device_ids)

    if not details:
        _LOGGER.error("Failed to retrieve device info from JD API")
        async_add_entities([])
        return

    entities: list[Any] = []
    for detail in details:
        device_type = str(detail["summary"].type)
        try:
            created = factory(device_type, client, detail)
        except Exception:  # noqa: BLE001 - 单个设备失败不应影响其他设备
            _LOGGER.exception(
                "Create %s entity failed for %s (%s)",
                platform_name,
                detail.get("did"),
                device_type,
            )
            continue
        if created is None:
            continue
        if isinstance(created, list):
            entities.extend(created)
        else:
            entities.append(created)

    if not entities:
        _LOGGER.info("No %s entities created", platform_name)

    async_add_entities(entities)
