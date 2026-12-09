"""通用窗帘实体."""

from __future__ import annotations

import logging
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.cover import (
    CoverEntity,
    CoverEntityFeature,
)

from .base import JdHomeEntityBase
from .spec import enum_items, first_property

_LOGGER = logging.getLogger(__name__)

# motor-control 枚举的常见取值
_MOTOR_OPEN_VALUES = {"open", "打开"}
_MOTOR_CLOSE_VALUES = {"close", "关闭"}
_MOTOR_STOP_VALUES = {"stop", "暂停", "停止"}


class GenericCoverEntity(JdHomeEntityBase, CoverEntity):
    """基于窗帘服务生成的窗帘实体.

    优先使用 ``open-curtain`` / ``close-curtain`` / ``stop-curtain`` 动作，
    没有动作时回退到 ``motor-control`` 枚举属性。
    """

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
    ) -> None:
        """初始化窗帘实体."""
        self._service = service
        self._target_position = first_property(
            service, ("target-position",), writable=True
        )
        self._current_position = first_property(service, ("current-position",))
        self._motor_control = first_property(
            service, ("motor-control",), writable=True
        )
        self._open_action = self._find_action(service, "open-curtain")
        self._close_action = self._find_action(service, "close-curtain")
        self._stop_action = self._find_action(service, "stop-curtain")

        features = CoverEntityFeature(0)
        if self._open_action is not None or self._motor_control is not None:
            features |= CoverEntityFeature.OPEN
        if self._close_action is not None or self._motor_control is not None:
            features |= CoverEntityFeature.CLOSE
        if self._stop_action is not None or self._motor_control is not None:
            features |= CoverEntityFeature.STOP
        if self._target_position is not None:
            features |= CoverEntityFeature.SET_POSITION
        self._attr_supported_features = features

        self._setup_entity("cover", controller, client, detail)

        self._attr_current_cover_position = None
        self._attr_is_closed = None
        self._attr_is_opening = False
        self._attr_is_closing = False

        self._motor_open_raw = self._find_motor_value(_MOTOR_OPEN_VALUES)
        self._motor_close_raw = self._find_motor_value(_MOTOR_CLOSE_VALUES)
        self._motor_stop_raw = self._find_motor_value(_MOTOR_STOP_VALUES)

    @staticmethod
    def _find_action(service: ServiceController, name: str) -> Any | None:
        for action in service.actions.values():
            if action.type is not None and action.type.name == name:
                return action
        return None

    def _find_motor_value(self, labels: set[str]) -> Any | None:
        if self._motor_control is None:
            return None
        items = enum_items(self._motor_control)
        if items is None:
            return None
        for raw, label in items:
            if label in labels:
                return raw
        return None

    async def _invoke(self, action: Any | None, raw_value: Any | None) -> None:
        """优先调用动作，其次写入 motor-control."""
        try:
            if action is not None and action.invoker is not None:
                await action.invoker.call(action.iid, {})
                return
        except (ValueError, IOError, NotImplementedError) as err:
            _LOGGER.error("Invoke cover action failed: %s", err)
            return
        if raw_value is not None:
            await self._write_property(self._motor_control, raw_value)

    async def async_open_cover(self, **kwargs: Any) -> None:
        """打开窗帘."""
        await self._invoke(self._open_action, self._motor_open_raw)
        self._attr_is_opening = True
        self._attr_is_closing = False
        self.async_write_ha_state()

    async def async_close_cover(self, **kwargs: Any) -> None:
        """关闭窗帘."""
        await self._invoke(self._close_action, self._motor_close_raw)
        self._attr_is_closing = True
        self._attr_is_opening = False
        self.async_write_ha_state()

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """暂停窗帘."""
        await self._invoke(self._stop_action, self._motor_stop_raw)
        self._attr_is_opening = False
        self._attr_is_closing = False
        self.async_write_ha_state()

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """设置窗帘位置（0-100）."""
        position = kwargs.get("position")
        if position is None or self._target_position is None:
            return
        if await self._write_property(self._target_position, int(position)):
            self._attr_current_cover_position = int(position)
            self._attr_is_closed = int(position) == 0
            self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取当前窗帘位置."""
        if self._current_position is None:
            return
        value = await self._read_property(self._current_position)
        if value is None:
            self._attr_available = False
            return
        self._attr_available = True
        try:
            position = int(value)
        except (TypeError, ValueError):
            return
        self._attr_current_cover_position = position
        self._attr_is_closed = position == 0
        self._attr_is_opening = False
        self._attr_is_closing = False
