"""通用灯光实体.

用于两类场景：

1. 品类为 ``light`` 但还没有专门实体类的型号（通用映射）；
2. 其他品类中带有 ``light`` / ``night-light`` / ``ambient-light`` 服务的
   辅助灯，例如浴霸照明、烟机灯。

京东小家的灯光服务通常包含 ``on`` / ``brightness`` / ``color-temperature``，
三者的数据类型（数值范围或枚举）在不同型号间并不统一，因此这里统一做
百分比 / 开尔文换算。
"""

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

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ColorMode,
    LightEntity,
)

from .base import JdHomeEntityBase
from .spec import (
    entity_name,
    enum_items,
    first_property,
    first_writable_bool,
    number_range,
    power_property,
    service_label,
)

_LOGGER = logging.getLogger(__name__)

# 非开尔文色温值（如 0-100 或 1/2 档）使用的默认范围
DEFAULT_MIN_KELVIN = 2700
DEFAULT_MAX_KELVIN = 6500


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _nearest(values: list[float], target: float) -> float:
    return min(values, key=lambda value: abs(value - target))


def _coerce_number(raw: float, step: float | None) -> float:
    """整数步长时写回 int，避免部分设备拒绝浮点值."""
    if step and float(step).is_integer() and float(raw).is_integer():
        return int(raw)
    return raw


class GenericLightEntity(JdHomeEntityBase, LightEntity):
    """基于属性名和数据类型生成的灯光实体."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        *,
        auxiliary: bool = False,
    ) -> None:
        """初始化灯光实体."""
        self._service = service
        self._power = power_property(service) or first_writable_bool(service)
        self._brightness = first_property(
            service, ("brightness", "light-brightness"), writable=True
        )
        self._color_temp = first_property(
            service, ("color-temperature", "color-temp"), writable=True
        )

        name = entity_name(detail, service_label(service)) if auxiliary else None
        self._setup_entity(
            "light",
            controller,
            client,
            detail,
            name=name,
            suffix=service.iid if auxiliary else None,
        )

        self._bright_range = (
            number_range(self._brightness) if self._brightness is not None else None
        )
        self._bright_values = self._sorted_enum_values(self._brightness)
        self._color_range = (
            number_range(self._color_temp) if self._color_temp is not None else None
        )
        self._color_values = self._sorted_enum_values(self._color_temp)
        self._kelvin_options = self._build_kelvin_options()

        # 色温属性无法换算出开尔文范围时，降级为亮度 / 开关模式
        if self._color_temp is not None and self._kelvin_options:
            color_mode = ColorMode.COLOR_TEMP
        elif self._brightness is not None:
            color_mode = ColorMode.BRIGHTNESS
        else:
            color_mode = ColorMode.ONOFF

        self._attr_color_mode = color_mode
        self._attr_supported_color_modes = {color_mode}
        if self._kelvin_options:
            self._attr_min_color_temp_kelvin = int(min(self._kelvin_options))
            self._attr_max_color_temp_kelvin = int(max(self._kelvin_options))

        self._attr_is_on = False
        self._attr_brightness = None
        self._attr_color_temp_kelvin = None
        _LOGGER.info(
            "Init generic light %s (service=%s, mode=%s)",
            detail["did"],
            service.type.name if service.type else service.iid,
            color_mode,
        )

    @staticmethod
    def _sorted_enum_values(
        property_: PropertyController | None,
    ) -> list[tuple[float, str]] | None:
        if property_ is None:
            return None
        items = enum_items(property_)
        if items is None:
            return None
        values: list[tuple[float, str]] = []
        for raw, label in items:
            try:
                values.append((float(raw), label))
            except (TypeError, ValueError):
                return None
        return sorted(values, key=lambda item: item[0])

    def _build_kelvin_options(self) -> list[float]:
        """构造可用的开尔文列表；非开尔文量纲按线性比例映射."""
        if self._color_range is not None:
            minimum, maximum, _ = self._color_range
            if maximum > 1000:
                return [minimum, maximum]
            return [DEFAULT_MIN_KELVIN, DEFAULT_MAX_KELVIN]
        if self._color_values:
            raws = [raw for raw, _ in self._color_values]
            if min(raws) >= 1000:
                return raws
            if len(raws) == 1:
                return [DEFAULT_MIN_KELVIN]
            step = (DEFAULT_MAX_KELVIN - DEFAULT_MIN_KELVIN) / (len(raws) - 1)
            return [DEFAULT_MIN_KELVIN + step * index for index in range(len(raws))]
        return []

    # ------------------------------------------------------------------
    # 数值换算
    # ------------------------------------------------------------------
    def _brightness_to_percent(self, value: Any) -> int | None:
        try:
            raw = float(value)
        except (TypeError, ValueError):
            return None
        if self._bright_range is not None:
            minimum, maximum, _ = self._bright_range
        elif self._bright_values:
            minimum = self._bright_values[0][0]
            maximum = self._bright_values[-1][0]
        else:
            return None
        if maximum <= minimum:
            return None
        return round(_clamp((raw - minimum) * 100 / (maximum - minimum), 0, 100))

    def _percent_to_brightness(self, percent: float) -> float | None:
        if self._bright_range is not None:
            minimum, maximum, step = self._bright_range
            raw = minimum + (maximum - minimum) * _clamp(percent, 0, 100) / 100
            if step:
                raw = round(raw / step) * step
            return _coerce_number(_clamp(raw, minimum, maximum), step)
        if self._bright_values:
            minimum = self._bright_values[0][0]
            maximum = self._bright_values[-1][0]
            if maximum <= minimum:
                return minimum
            raw = minimum + (maximum - minimum) * _clamp(percent, 0, 100) / 100
            return _coerce_number(
                _nearest([value for value, _ in self._bright_values], raw), 1
            )
        return None

    def _kelvin_to_raw(self, kelvin: float) -> float:
        if self._color_range is not None:
            minimum, maximum, step = self._color_range
            if maximum > 1000:
                if step:
                    kelvin = round(kelvin / step) * step
                return _coerce_number(_clamp(kelvin, minimum, maximum), step)
            percent = _clamp(
                (kelvin - DEFAULT_MIN_KELVIN)
                * 100
                / (DEFAULT_MAX_KELVIN - DEFAULT_MIN_KELVIN),
                0,
                100,
            )
            raw = minimum + (maximum - minimum) * percent / 100
            return _clamp(raw, minimum, maximum)
        if self._color_values:
            target = (
                _nearest(self._kelvin_options, kelvin)
                if self._kelvin_options
                else kelvin
            )
            index = (
                self._kelvin_options.index(target)
                if target in self._kelvin_options
                else 0
            )
            return _coerce_number(self._color_values[index][0], 1)
        return kelvin

    def _raw_to_kelvin(self, value: Any) -> int | None:
        try:
            raw = float(value)
        except (TypeError, ValueError):
            return None
        if self._color_range is not None:
            minimum, maximum, _ = self._color_range
            if maximum > 1000:
                return round(raw)
            percent = _clamp((raw - minimum) * 100 / (maximum - minimum), 0, 100)
            return round(
                DEFAULT_MIN_KELVIN
                + (DEFAULT_MAX_KELVIN - DEFAULT_MIN_KELVIN) * percent / 100
            )
        if self._color_values and self._kelvin_options:
            raws = [item[0] for item in self._color_values]
            if raw in raws:
                return round(self._kelvin_options[raws.index(raw)])
            return round(_nearest(self._kelvin_options, raw))
        return round(raw)

    # ------------------------------------------------------------------
    # 控制
    # ------------------------------------------------------------------
    async def async_turn_on(self, **kwargs: Any) -> None:
        """开灯，并按需设置亮度 / 色温."""
        if self._power is not None:
            await self._write_property(self._power, True)

        brightness = kwargs.get(ATTR_BRIGHTNESS)
        if brightness is not None and self._brightness is not None:
            raw = self._percent_to_brightness(brightness * 100 / 255)
            if raw is not None and await self._write_property(self._brightness, raw):
                self._attr_brightness = brightness

        kelvin = kwargs.get(ATTR_COLOR_TEMP_KELVIN)
        if kelvin is not None and self._color_temp is not None:
            raw = self._kelvin_to_raw(kelvin)
            if await self._write_property(self._color_temp, raw):
                self._attr_color_temp_kelvin = kelvin

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """关灯."""
        if self._power is not None:
            await self._write_property(self._power, False)
        self._attr_is_on = False
        self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取灯光状态."""
        if self._power is not None:
            value = await self._read_property(self._power)
            self._attr_available = value is not None
            if value is not None:
                self._attr_is_on = bool(value)

        if self._brightness is not None:
            value = await self._read_property(self._brightness)
            percent = self._brightness_to_percent(value)
            self._attr_brightness = (
                round(percent * 255 / 100) if percent is not None else None
            )

        if self._color_temp is not None:
            value = await self._read_property(self._color_temp)
            self._attr_color_temp_kelvin = self._raw_to_kelvin(value)
