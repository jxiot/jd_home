"""Sensor mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.aux import aux_sensor_entities
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.sensor import SensorEntity

_LOGGER = logging.getLogger(__name__)


def create_sensor_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[SensorEntity]:
    """把设备扫描服务中的只读属性生成为传感器."""
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]
    return aux_sensor_entities(device, client, detail)
