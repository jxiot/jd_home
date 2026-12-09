"""通用开关实体（单个布尔属性）."""

from __future__ import annotations

import logging
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.property_controller import (
    PropertyController,
)
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.switch import SwitchEntity

from .base import JdHomeEntityBase

_LOGGER = logging.getLogger(__name__)


class GenericSwitchEntity(JdHomeEntityBase, SwitchEntity):
    """把一个可写布尔属性映射为开关实体."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        property_: PropertyController,
        name: str,
        suffix: str | int | None,
    ) -> None:
        """初始化开关实体."""
        self._service = service
        self._property = property_
        self._setup_entity("switch", controller, client, detail, name=name, suffix=suffix)
        self._attr_is_on = False

    async def async_turn_on(self, **kwargs: Any) -> None:
        """打开开关."""
        if await self._write_property(self._property, True):
            self._attr_is_on = True
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """关闭开关."""
        if await self._write_property(self._property, False):
            self._attr_is_on = False
            self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取开关状态."""
        value = await self._read_property(self._property)
        self._attr_available = value is not None
        if value is not None:
            self._attr_is_on = bool(value)
