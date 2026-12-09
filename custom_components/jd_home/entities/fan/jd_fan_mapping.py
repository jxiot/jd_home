"""Fan mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.fan import GenericFanEntity
from custom_components.jd_home.entities.common.spec import (
    FAN_SERVICE,
    find_service,
    select_services,
)
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.fan import FanEntity

_LOGGER = logging.getLogger(__name__)

# 预留专用实体类注册表；没有专用类时使用通用实现
_entities: dict[str, type[FanEntity]] = {}


def register_fan_entity(cls):
    """注册风扇 / 净化器专用实体类."""
    _LOGGER.info("Register: %s", cls.TYPE)
    _entities[cls.TYPE] = cls
    return cls


def create_fan_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[FanEntity]:
    """创建风扇实体（风扇 / 净化器 / 消毒机 / 烟机）."""
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]

    category = device.type.name
    service_name = FAN_SERVICE.get(category)
    if service_name is None:
        return []

    service = find_service(device, (service_name,))
    if service is None:
        _LOGGER.info("No %s service found: %s", service_name, device_type)
        return []

    clazz = _entities.get(device_type)
    if clazz is not None:
        return [clazz(device, client, detail)]

    # 烟机等型号把风速放在独立的风扇服务中
    fan_level_service = service
    if category == "hood":
        services = select_services(device, ("fan-control",))
        if services:
            fan_level_service = services[0]

    _LOGGER.info("Create generic fan: %s", device_type)
    return [GenericFanEntity(device, client, detail, service, fan_level_service)]
