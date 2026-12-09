"""通用温控实体（空调 / 取暖器）."""

from __future__ import annotations

import logging
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.climate import (
    ATTR_TEMPERATURE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import UnitOfTemperature

from .base import JdHomeEntityBase
from .spec import enum_items, first_property, number_range, power_property

_LOGGER = logging.getLogger(__name__)

# 模式描述关键词 -> HA HVAC 模式（按顺序匹配）
_HVAC_KEYWORDS: tuple[tuple[str, HVACMode], ...] = (
    ("auto", HVACMode.AUTO),
    ("自动", HVACMode.AUTO),
    ("cool", HVACMode.COOL),
    ("制冷", HVACMode.COOL),
    ("dry", HVACMode.DRY),
    ("除湿", HVACMode.DRY),
    ("fan", HVACMode.FAN_ONLY),
    ("送风", HVACMode.FAN_ONLY),
    ("通风", HVACMode.FAN_ONLY),
    ("heat", HVACMode.HEAT),
    ("制热", HVACMode.HEAT),
    ("制暖", HVACMode.HEAT),
    ("加热", HVACMode.HEAT),
)

# 没有模式枚举时的默认顺序（0=自动, 1=制冷, 2=除湿, 3=送风, 4=制热）
_HVAC_BY_INDEX: tuple[HVACMode, ...] = (
    HVACMode.AUTO,
    HVACMode.COOL,
    HVACMode.DRY,
    HVACMode.FAN_ONLY,
    HVACMode.HEAT,
)


def _match_hvac_mode(label: str) -> HVACMode | None:
    lowered = label.lower()
    for keyword, mode in _HVAC_KEYWORDS:
        if keyword in lowered:
            return mode
    return None


class GenericClimateEntity(JdHomeEntityBase, ClimateEntity):
    """基于空调 / 取暖器服务生成的温控实体."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
    ) -> None:
        """初始化温控实体."""
        self._service = service
        self._power = power_property(service)
        self._mode = first_property(service, ("mode",), writable=True)
        self._target = first_property(service, ("target-temperature",))
        self._current = first_property(
            service, ("current-temperature", "ambient-temperature")
        )
        self._fan = first_property(service, ("fan-level", "gear"))

        self._setup_entity("climate", controller, client, detail)

        # HVAC 模式
        self._hvac_to_raw: dict[HVACMode, Any] = {}
        self._raw_to_hvac: dict[Any, HVACMode] = {}
        if self._mode is not None:
            items = enum_items(self._mode) or []
            for index, (raw, label) in enumerate(items):
                mode = _match_hvac_mode(label)
                if mode is None and index < len(_HVAC_BY_INDEX):
                    mode = _HVAC_BY_INDEX[index]
                if mode is None or mode in self._hvac_to_raw:
                    continue
                self._hvac_to_raw[mode] = raw
                self._raw_to_hvac[raw] = mode
            self._attr_hvac_modes = [HVACMode.OFF, *self._hvac_to_raw]
        else:
            self._attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]

        # 风速 / 档位
        self._fan_to_raw: dict[str, Any] = {}
        self._raw_to_fan: dict[Any, str] = {}
        if self._fan is not None:
            for raw, label in enum_items(self._fan) or []:
                if label in self._fan_to_raw:
                    continue
                self._fan_to_raw[label] = raw
                self._raw_to_fan[raw] = label
        self._attr_fan_modes = list(self._fan_to_raw) or None

        features = ClimateEntityFeature(0)
        if self._target is not None:
            features |= ClimateEntityFeature.TARGET_TEMPERATURE
        if self._attr_fan_modes:
            features |= ClimateEntityFeature.FAN_MODE
        self._attr_supported_features = features

        # 温度范围
        self._attr_temperature_unit = UnitOfTemperature.CELSIUS
        self._attr_min_temp = 16
        self._attr_max_temp = 31
        self._attr_target_temperature_step = 1
        if self._target is not None:
            bounds = number_range(self._target)
            if bounds is not None:
                minimum, maximum, step = bounds
                self._attr_min_temp = minimum
                self._attr_max_temp = maximum
                if step:
                    self._attr_target_temperature_step = step

        self._attr_hvac_mode = HVACMode.OFF
        self._attr_target_temperature = None
        self._attr_current_temperature = None
        self._attr_fan_mode = None

    # ------------------------------------------------------------------
    # 状态换算
    # ------------------------------------------------------------------
    def _current_hvac_mode(self, power_value: Any, mode_value: Any) -> HVACMode:
        if self._power is not None and not power_value:
            return HVACMode.OFF
        if self._mode is None:
            return HVACMode.HEAT
        try:
            return self._raw_to_hvac.get(mode_value, HVACMode.HEAT)
        except TypeError:
            return HVACMode.HEAT

    def _current_fan_mode(self, value: Any) -> str | None:
        try:
            return self._raw_to_fan.get(value)
        except TypeError:
            return None

    # ------------------------------------------------------------------
    # 控制
    # ------------------------------------------------------------------
    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """设置运行模式."""
        if hvac_mode == HVACMode.OFF:
            if self._power is not None:
                await self._write_property(self._power, False)
            self._attr_hvac_mode = HVACMode.OFF
            self.async_write_ha_state()
            return

        if hvac_mode not in self._attr_hvac_modes:
            _LOGGER.warning("Unsupported HVAC mode %s", hvac_mode)
            return

        if self._power is not None:
            await self._write_property(self._power, True)
        if self._mode is not None:
            raw = self._hvac_to_raw.get(hvac_mode)
            if raw is None:
                _LOGGER.warning("No raw mode for %s", hvac_mode)
                return
            await self._write_property(self._mode, raw)

        self._attr_hvac_mode = hvac_mode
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
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None or self._target is None:
            return
        value = self._coerce_temperature(temperature)
        if await self._write_property(self._target, value):
            self._attr_target_temperature = value
            self.async_write_ha_state()

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """设置风速 / 档位."""
        if self._fan is None:
            return
        raw = self._fan_to_raw.get(fan_mode)
        if raw is None:
            return
        if await self._write_property(self._fan, raw):
            self._attr_fan_mode = fan_mode
            self.async_write_ha_state()

    async def async_turn_on(self) -> None:
        """打开空调（恢复制热或制冷）."""
        mode = HVACMode.HEAT
        if HVACMode.COOL in self._hvac_to_raw:
            mode = HVACMode.COOL
        elif self._mode is None:
            mode = HVACMode.HEAT
        await self.async_set_hvac_mode(mode)

    async def async_turn_off(self) -> None:
        """关闭空调."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_update(self) -> None:
        """读取温控状态."""
        power_value: Any = True
        if self._power is not None:
            power_value = await self._read_property(self._power)
            self._attr_available = power_value is not None

        mode_value = await self._read_property(self._mode)
        self._attr_hvac_mode = self._current_hvac_mode(power_value, mode_value)

        target = await self._read_property(self._target)
        self._attr_target_temperature = (
            float(target) if isinstance(target, (int, float)) else None
        )

        current = await self._read_property(self._current)
        self._attr_current_temperature = (
            float(current) if isinstance(current, (int, float)) else None
        )

        fan_value = await self._read_property(self._fan)
        self._attr_fan_mode = self._current_fan_mode(fan_value)
