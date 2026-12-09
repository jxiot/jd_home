"""通用实体基类辅助."""

from __future__ import annotations

import logging
from typing import Any

from custom_components.jd_home.api.const import DOMAIN
from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.property_controller import (
    PropertyController,
)

from homeassistant.helpers.device_registry import DeviceInfo

from .spec import device_model, device_name

_LOGGER = logging.getLogger(__name__)


class JdHomeEntityBase:
    """为京东小家实体提供统一的初始化与读写封装.

    该类只作为 mixin 使用，必须与真正的 Home Assistant Entity 一起继承，
    例如 ``class GenericLightEntity(JdHomeEntityBase, LightEntity)``。
    """

    _client: JingDongClient
    _detail: JoyDeviceDetail
    _device: DeviceController
    _attr_available: bool

    def _setup_entity(
        self,
        kind: str,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        *,
        name: str | None = None,
        suffix: str | int | None = None,
    ) -> None:
        """保存上下文、注册唯一 ID 和设备信息，并绑定 API 操作器."""
        self._client = client
        self._detail = detail
        self._device = controller

        unique_id = f"jd_home_{kind}_{controller.did}"
        if suffix is not None:
            unique_id = f"{unique_id}_{suffix}"
        self._attr_unique_id = unique_id

        self._attr_name = name or device_name(detail)
        self._attr_available = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, controller.did)},
            name=device_name(detail),
            manufacturer="京东小家",
            model=device_model(detail),
        )

        controller.did = detail["did"]
        controller.set_operator(
            client.get_property,
            client.set_property,
            client.invoke_action,
            detail.get("userDeviceId", 0),
        )

    async def _read_property(
        self,
        property_: PropertyController | None,
        *,
        default: Any = None,
    ) -> Any:
        """安全读取属性；失败时记录日志并返回默认值."""
        if property_ is None:
            return default
        try:
            return await property_.get()
        except (ValueError, IOError, NotImplementedError) as err:
            _LOGGER.debug(
                "Read %s failed for %s: %s",
                property_.type.name if property_.type else property_.iid,
                self._attr_unique_id,
                err,
            )
            return default

    async def _write_property(
        self, property_: PropertyController | None, value: Any
    ) -> bool:
        """安全写入属性；成功返回 True."""
        if property_ is None:
            return False
        try:
            await property_.set(value)
            return True
        except (ValueError, IOError, NotImplementedError) as err:
            _LOGGER.error(
                "Write %s=%s failed for %s: %s",
                property_.type.name if property_.type else property_.iid,
                value,
                self._attr_unique_id,
                err,
            )
            return False
