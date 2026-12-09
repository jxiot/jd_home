"""Cover mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.cover import GenericCoverEntity
from custom_components.jd_home.entities.common.spec import find_service
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.cover import CoverEntity

_LOGGER = logging.getLogger(__name__)


_entities: dict[str, type[CoverEntity]] = {}


def register_cover_entity(cls):
    """注册窗帘实体类到实体注册表中.

    Args:
        cls: 待注册的实体类，需包含 TYPE 类属性

    Returns:
        传入的设备控制器类
    """
    _LOGGER.info("Register: %s", cls.TYPE)
    _entities[cls.TYPE] = cls
    return cls


def create_cover_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[CoverEntity]:
    """创建一台设备的窗帘实体.

    Args:
        device_type: Device Type
        client: JingDongClient
        detail: Device Detail Info

    Returns:
        窗帘实体列表
    """
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]

    if device.type.name != "curtain":
        return []

    clazz = _entities.get(device_type)
    if clazz is not None:
        return [clazz(device, client, detail)]

    service = find_service(device, ("curtain",))
    if service is None:
        _LOGGER.info("No curtain service found: %s", device_type)
        return []
    _LOGGER.info("Create generic cover: %s", device_type)
    return [GenericCoverEntity(device, client, detail, service)]
