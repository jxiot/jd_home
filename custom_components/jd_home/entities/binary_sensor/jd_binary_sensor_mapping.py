"""Binary sensor mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.aux import aux_binary_sensor_entities
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.binary_sensor import BinarySensorEntity

_LOGGER = logging.getLogger(__name__)


def create_binary_sensor_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[BinarySensorEntity]:
    """把设备扫描服务中的只读布尔属性生成为二元传感器."""
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]
    return aux_binary_sensor_entities(device, client, detail)
