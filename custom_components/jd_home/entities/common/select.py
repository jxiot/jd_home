"""通用下拉选择实体（枚举属性）."""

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

from homeassistant.components.select import SelectEntity

from .base import JdHomeEntityBase
from .spec import enum_items, property_entity_name

_LOGGER = logging.getLogger(__name__)


class GenericSelectEntity(JdHomeEntityBase, SelectEntity):
    """把一个可写枚举属性映射为下拉选择."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        property_: PropertyController,
        counts: Counter[str],
    ) -> None:
        """初始化选择实体."""
        self._service = service
        self._property = property_
        self._setup_entity(
            "select",
            controller,
            client,
            detail,
            name=property_entity_name(detail, service, property_, counts),
            suffix=f"{service.iid}_{property_.iid}",
        )

        self._raw_to_label: dict[Any, str] = {}
        self._label_to_raw: dict[str, Any] = {}
        for raw, label in enum_items(property_) or []:
            if label in self._label_to_raw:
                label = f"{label} ({raw})"
            self._raw_to_label[raw] = label
            self._label_to_raw[label] = raw
        self._attr_options = list(self._label_to_raw)
        self._attr_current_option = None

    async def async_select_option(self, option: str) -> None:
        """选择选项."""
        raw = self._label_to_raw.get(option)
        if raw is None:
            return
        if await self._write_property(self._property, raw):
            self._attr_current_option = option
            self.async_write_ha_state()

    async def async_update(self) -> None:
        """读取当前选项."""
        value = await self._read_property(self._property)
        self._attr_available = value is not None
        if value is not None:
            self._attr_current_option = self._raw_to_label.get(value)
