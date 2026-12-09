"""通用风扇实体（风扇 / 空气净化器 / 消毒机 / 烟机）."""

from __future__ import annotations

import logging
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.fan import (
    FanEntity,
    FanEntityFeature,
)

from .base import JdHomeEntityBase
from .spec import enum_items, first_property, number_range, power_property

_LOGGER = logging.getLogger(__name__)

# 不应该出现在"预设模式"里的枚举描述
_OFF_LABELS = {"关闭", "无模式", "无", "off", "none", "关闭模式"}


def _is_off_label(label: str) -> bool:
    return label.strip().lower() in _OFF_LABELS or "关闭" in label


class GenericFanEntity(JdHomeEntityBase, FanEntity):
    """基于风扇服务生成的 Fan 实体.

    风速可能是数值范围（映射为百分比）或枚举（映射为预设模式），
    部分型号还有独立的模式枚举（婴儿风 / 暴风 / 睡眠风）。
    """

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        fan_level_service: ServiceController | None = None,
    ) -> None:
        """初始化风扇实体.

        部分型号（如烟机）把电源与风速拆在不同服务中，此时通过
        ``fan_level_service`` 指定风速属性所在的服务。
        """
        self._service = service
        self._power = power_property(service)
        self._fan_level = first_property(
            fan_level_service or service,
            ("fan-level", "wind-speed-adjustment"),
            writable=True,
        )
        self._mode = first_property(service, ("mode",), writable=True)

        self._setup_entity("fan", controller, client, detail)

        self._level_range = (
            number_range(self._fan_level) if self._fan_level is not None else None
        )
        self._level_items = (
            (enum_items(self._fan_level) or [])
            if self._fan_level is not None
            else []
        )
        self._mode_items = (
            (enum_items(self._mode) or []) if self._mode is not None else []
        )

        # 预设模式优先使用 mode 枚举，其次使用风速枚举
        self._preset_property = None
        preset_items: list[tuple[Any, str]] = []
        if self._mode_items:
            self._preset_property = self._mode
            preset_items = self._mode_items
        elif self._level_items:
            self._preset_property = self._fan_level
            preset_items = self._level_items

        self._preset_to_raw: dict[str, Any] = {}
        self._raw_to_preset: dict[Any, str] = {}
        for raw, label in preset_items:
            if _is_off_label(label) or label in self._preset_to_raw:
                continue
            self._preset_to_raw[label] = raw
            self._raw_to_preset[raw] = label
        self._attr_preset_modes = list(self._preset_to_raw) or None

        # 没有独立电源属性时，用风速枚举里的「关闭」档关机
        self._off_raw = next(
            (
                raw
                for raw, label in self._level_items
                if _is_off_label(label)
            ),
            None,
        )

        features = FanEntityFeature(0)
        if self._level_range is not None:
            features |= FanEntityFeature.SET_SPEED
        if self._attr_preset_modes:
            features |= FanEntityFeature.PRESET_MODE
        self._attr_supported_features = features

        self._attr_is_on = False
        self._attr_percentage = None
        self._attr_preset_mode = None

    # ------------------------------------------------------------------
    # 换算
    # ------------------------------------------------------------------
    def _level_to_percentage(self, value: Any) -> int | None:
        if self._level_range is None:
            return None
        try:
            raw = float(value)
        except (TypeError, ValueError):
            return None
        minimum, maximum, _ = self._level_range
        if maximum <= minimum:
            return None
        return round(max(0.0, min(100.0, (raw - minimum) * 100 / (maximum - minimum))))

    def _percentage_to_level(self, percentage: float) -> float | int | None:
        if self._level_range is None:
            return None
        minimum, maximum, step = self._level_range
        raw = minimum + (maximum - minimum) * max(0.0, min(100.0, percentage)) / 100
        if step:
            raw = round(raw / step) * step
        raw = max(minimum, min(maximum, raw))
        if step and float(step).is_integer() and float(raw).is_integer():
            return int(raw)
        return raw

    # ------------------------------------------------------------------
    # 控制
    # ------------------------------------------------------------------
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """打开风扇."""
        if self._power is not None:
            await self._write_property(self._power, True)
        elif self._preset_property is not None and preset_mode is None:
            # 没有独立电源属性时，用最小风速 / 第一个预设档开机
            if self._level_range is not None:
                raw = self._percentage_to_level(1)
                if raw is not None:
                    await self._write_property(self._fan_level, raw)
            elif self._preset_to_raw:
                await self._write_property(
                    self._preset_property,
                    next(iter(self._preset_to_raw.values())),
                )

        if percentage is not None:
            await self.async_set_percentage(percentage)
        if preset_mode is not None:
            await self.async_set_preset_mode(preset_mode)

        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """关闭风扇."""
        if self._power is not None:
            await self._write_property(self._power, False)
        elif self._level_range is not None:
            raw = self._percentage_to_level(0)
            if raw is not None:
                await self._write_property(self._fan_level, raw)
        elif self._off_raw is not None and self._preset_property is not None:
            await self._write_property(self._preset_property, self._off_raw)
        self._attr_is_on = False
        self._attr_percentage = None
        self.async_write_ha_state()

    async def async_set_percentage(self, percentage: int) -> None:
        """设置风速百分比."""
        if self._fan_level is None or self._level_range is None:
            return
        raw = self._percentage_to_level(percentage)
        if raw is None:
            return
        if await self._write_property(self._fan_level, raw):
            self._attr_percentage = percentage
            self.async_write_ha_state()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """设置预设模式."""
        if self._preset_property is None:
            return
        raw = self._preset_to_raw.get(preset_mode)
        if raw is None:
            return
        if self._power is not None:
            await self._write_property(self._power, True)
        if await self._write_property(self._preset_property, raw):
            self._attr_preset_mode = preset_mode
            self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取风扇状态."""
        power_value: Any = None
        if self._power is not None:
            power_value = await self._read_property(self._power)
            self._attr_available = power_value is not None

        level = await self._read_property(self._fan_level)
        self._attr_percentage = self._level_to_percentage(level)

        preset_value = await self._read_property(self._preset_property)
        self._attr_preset_mode = self._raw_to_preset.get(preset_value)

        if self._power is not None:
            self._attr_is_on = bool(power_value)
        elif self._level_range is not None and isinstance(level, (int, float)):
            minimum = self._level_range[0]
            self._attr_is_on = level > minimum
        else:
            self._attr_is_on = self._attr_preset_mode is not None
