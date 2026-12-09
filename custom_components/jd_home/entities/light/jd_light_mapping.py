"""Light mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.aux import aux_light_entities
from custom_components.jd_home.entities.common.light import GenericLightEntity
from custom_components.jd_home.entities.common.spec import find_service
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.light import LightEntity

_LOGGER = logging.getLogger(__name__)


_entities: dict[str, type[LightEntity]] = {}


def register_light_entity(cls):
    """注册灯光实体类到实体注册表中.

    Args:
        cls: 待注册的实体类，需包含 TYPE 类属性

    Returns:
        传入的设备控制器类
    """
    _LOGGER.info("Register: %s", cls.TYPE)
    _entities[cls.TYPE] = cls
    return cls


def create_light_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[LightEntity]:
    """创建一台设备的所有灯光实体.

    - 灯光品类：优先使用已注册的专用实体类，否则使用通用灯光实体；
    - 其他品类：把设备上的 ``light`` / ``night-light`` / ``ambient-light``
      服务生成为辅助灯（如浴霸照明、烟机灯）。

    Args:
        device_type: Device Type
        client: JingDongClient
        detail: Device Detail Info

    Returns:
        初始化后的灯光实体列表
    """
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]

    entities: list[LightEntity] = []
    if device.type.name == "light":
        clazz = _entities.get(device_type)
        if clazz is not None:
            entities.append(clazz(device, client, detail))
        else:
            service = find_service(device, ("light",))
            if service is not None:
                _LOGGER.info("Create generic light: %s", device_type)
                entities.append(GenericLightEntity(device, client, detail, service))
            else:
                _LOGGER.info("No light service found: %s", device_type)

    entities.extend(aux_light_entities(device, client, detail))
    return entities
