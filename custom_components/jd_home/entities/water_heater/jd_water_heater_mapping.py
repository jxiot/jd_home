"""Water heater mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.spec import (
    WATER_HEATER_SERVICE,
    find_service,
)
from custom_components.jd_home.entities.common.water_heater import (
    GenericWaterHeaterEntity,
)
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.water_heater import WaterHeaterEntity

_LOGGER = logging.getLogger(__name__)

# 预留专用实体类注册表；没有专用类时使用通用实现
_entities: dict[str, type[WaterHeaterEntity]] = {}


def register_water_heater_entity(cls):
    """注册热水器专用实体类."""
    _LOGGER.info("Register: %s", cls.TYPE)
    _entities[cls.TYPE] = cls
    return cls


def create_water_heater_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[WaterHeaterEntity]:
    """创建热水器实体."""
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]

    category = device.type.name
    service_name = WATER_HEATER_SERVICE.get(category)
    if service_name is None:
        return []

    service = find_service(device, (service_name,))
    if service is None:
        _LOGGER.info("No %s service found: %s", service_name, device_type)
        return []

    clazz = _entities.get(device_type)
    if clazz is not None:
        return [clazz(device, client, detail)]

    _LOGGER.info("Create generic water heater: %s", device_type)
    return [GenericWaterHeaterEntity(device, client, detail, service)]
