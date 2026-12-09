"""通用热水器实体."""

from __future__ import annotations

import logging
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.water_heater import (
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.const import STATE_OFF, UnitOfTemperature

from .base import JdHomeEntityBase
from .spec import enum_items, first_property, number_range, power_property

_LOGGER = logging.getLogger(__name__)


class GenericWaterHeaterEntity(JdHomeEntityBase, WaterHeaterEntity):
    """基于热水器服务生成的 water_heater 实体."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
    ) -> None:
        """初始化热水器实体."""
        self._service = service
        self._power = power_property(service)
        self._target = first_property(service, ("target-temperature",))
        self._current = first_property(service, ("temperature",))
        self._working_mode = first_property(service, ("working-mode",), writable=True)

        self._setup_entity("water_heater", controller, client, detail)

        self._mode_to_raw: dict[str, Any] = {}
        self._raw_to_mode: dict[Any, str] = {}
        if self._working_mode is not None:
            for raw, label in enum_items(self._working_mode) or []:
                if label in self._mode_to_raw:
                    continue
                self._mode_to_raw[label] = raw
                self._raw_to_mode[raw] = label
        self._attr_operation_list = list(self._mode_to_raw) or None

        features = WaterHeaterEntityFeature(0)
        if self._target is not None:
            features |= WaterHeaterEntityFeature.TARGET_TEMPERATURE
        if self._attr_operation_list:
            features |= WaterHeaterEntityFeature.OPERATION_MODE
        if self._power is not None:
            features |= WaterHeaterEntityFeature.ON_OFF
        self._attr_supported_features = features

        self._attr_temperature_unit = UnitOfTemperature.CELSIUS
        self._attr_min_temp = 30
        self._attr_max_temp = 75
        self._attr_target_temperature_step = 1
        if self._target is not None:
            bounds = number_range(self._target)
            if bounds is not None:
                minimum, maximum, step = bounds
                self._attr_min_temp = minimum
                self._attr_max_temp = maximum
                if step:
                    self._attr_target_temperature_step = step

        self._attr_current_operation = STATE_OFF
        self._attr_target_temperature = None
        self._attr_current_temperature = None

    async def async_turn_on(self) -> None:
        """打开热水器."""
        if self._power is not None:
            if await self._write_property(self._power, True):
                self.async_write_ha_state()

    async def async_turn_off(self) -> None:
        """关闭热水器."""
        if self._power is not None:
            if await self._write_property(self._power, False):
                self._attr_current_operation = STATE_OFF
                self.async_write_ha_state()

    def _coerce_temperature(self, temperature: float) -> float | int:
        """按属性的范围 / 步长做取整，部分设备不接受浮点温度."""
        bounds = number_range(self._target) if self._target is not None else None
        if bounds is None:
            return temperature
        minimum, maximum, step = bounds
        value = max(minimum, min(maximum, temperature))
        if step and float(step).is_integer() and float(value).is_integer():
            return int(value)
        return value

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """设置目标温度."""
        temperature = kwargs.get("temperature")
        if temperature is None or self._target is None:
            return
        value = self._coerce_temperature(temperature)
        if await self._write_property(self._target, value):
            self._attr_target_temperature = value
            self.async_write_ha_state()

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """设置工作模式."""
        if self._working_mode is None:
            return
        raw = self._mode_to_raw.get(operation_mode)
        if raw is None:
            return
        if self._power is not None:
            await self._write_property(self._power, True)
        if await self._write_property(self._working_mode, raw):
            self._attr_current_operation = operation_mode
            self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取热水器状态."""
        power_value: Any = True
        if self._power is not None:
            power_value = await self._read_property(self._power)
            self._attr_available = power_value is not None

        target = await self._read_property(self._target)
        self._attr_target_temperature = (
            float(target) if isinstance(target, (int, float)) else None
        )

        current = await self._read_property(self._current)
        self._attr_current_temperature = (
            float(current) if isinstance(current, (int, float)) else None
        )

        mode_value = await self._read_property(self._working_mode)
        if self._power is not None and not power_value:
            self._attr_current_operation = STATE_OFF
        else:
            self._attr_current_operation = self._raw_to_mode.get(mode_value, STATE_OFF)
