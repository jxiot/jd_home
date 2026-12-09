"""通用按钮实体（零参数动作）."""

from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

from homeassistant.components.button import ButtonEntity

from .base import JdHomeEntityBase
from .spec import action_entity_name

_LOGGER = logging.getLogger(__name__)


class GenericButtonEntity(JdHomeEntityBase, ButtonEntity):
    """把一个零参数动作映射为按钮."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        action: Any,
        counts: Counter[str],
    ) -> None:
        """初始化按钮."""
        self._service = service
        self._action = action
        self._setup_entity(
            "button",
            controller,
            client,
            detail,
            name=action_entity_name(detail, service, action, counts),
            suffix=f"{service.iid}_{action.iid}",
        )

    async def async_press(self) -> None:
        """执行动作."""
        invoker = self._action.invoker
        if invoker is None:
            _LOGGER.error("Action invoker is not bound: %s", self._attr_unique_id)
            return
        try:
            await invoker.call(self._action.iid, {})
        except (ValueError, IOError, NotImplementedError) as err:
            _LOGGER.error("Invoke action %s failed: %s", self._attr_unique_id, err)
