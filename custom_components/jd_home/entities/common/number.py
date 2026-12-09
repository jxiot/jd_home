"""通用数值实体（数值范围属性）."""

from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.property_controller import (
    PropertyController,
)
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
)
from homeassistant.const import UnitOfTemperature

from .base import JdHomeEntityBase
from .spec import number_range, property_entity_name

_LOGGER = logging.getLogger(__name__)


class GenericNumberEntity(JdHomeEntityBase, NumberEntity):
    """把一个可写数值范围属性映射为数值实体."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        property_: PropertyController,
        counts: Counter[str],
    ) -> None:
        """初始化数值实体."""
        self._service = service
        self._property = property_
        self._setup_entity(
            "number",
            controller,
            client,
            detail,
            name=property_entity_name(detail, service, property_, counts),
            suffix=f"{service.iid}_{property_.iid}",
        )

        minimum, maximum, step = number_range(property_) or (0, 100, 1)
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self._attr_native_step = step or 1
        self._attr_mode = NumberMode.BOX

        prop_name = property_.type.name if property_.type else ""
        if "temperature" in prop_name:
            self._attr_device_class = NumberDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        self._attr_native_value = None

    async def async_set_native_value(self, value: float) -> None:
        """设置数值."""
        raw: float | int = value
        step = self._attr_native_step
        if step and float(step).is_integer() and float(value).is_integer():
            raw = int(value)
        if await self._write_property(self._property, raw):
            self._attr_native_value = value
            self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取当前数值."""
        value = await self._read_property(self._property)
        self._attr_available = value is not None
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            self._attr_native_value = value
        else:
            self._attr_native_value = None
