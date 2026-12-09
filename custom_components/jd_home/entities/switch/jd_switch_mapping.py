"""Switch mapping for DeviceController."""

import logging

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from custom_components.jd_home.entities.common.aux import aux_switch_entities
from custom_components.jd_home.entities.common.spec import (
    device_name,
    first_property,
    first_writable_bool,
    select_services,
    service_label,
)
from custom_components.jd_home.entities.common.switch import GenericSwitchEntity
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_device_controller.device_mapping import create_device_controller

from homeassistant.components.switch import SwitchEntity

_LOGGER = logging.getLogger(__name__)

_classes: dict[str, list[type[SwitchEntity]]] = {}


def register_switch_entity(cls):
    """Register Switch Entity.

    Args:
        cls: SwitchEntity

    Returns:
        SwitchEntity class
    """
    _LOGGER.info("Register: %s", cls.TYPE)
    _classes.setdefault(cls.TYPE, []).append(cls)
    return cls


def _service_switch(
    device: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
    service_names: tuple[str, ...],
) -> list[SwitchEntity]:
    """为一个开关 / 插座设备的每个同名服务生成通用开关."""
    services = select_services(device, service_names)
    entities: list[SwitchEntity] = []
    for service in services:
        property_ = first_property(
            service, ("on", "power"), writable=True
        ) or first_writable_bool(service)
        if property_ is None:
            continue
        if len(services) == 1:
            name = device_name(detail)
            suffix: str | int | None = None
        else:
            name = f"{device_name(detail)} {service_label(service)}"
            suffix = service.iid
        entities.append(
            GenericSwitchEntity(
                device, client, detail, service, property_, name, suffix
            )
        )
    return entities


def create_switch_entities(
    device_type: str, client: JingDongClient, detail: JoyDeviceDetail
) -> list[SwitchEntity]:
    """创建一台设备的所有开关实体.

    - 开关 / 插座品类：优先使用已注册的专用实体类，否则按服务通用生成；
    - 其他品类：把扫描服务中的可写布尔属性生成为辅助开关。

    Args:
        device_type: DeviceType
        client: JingDongClient
        detail: JoyDeviceDetail

    Returns:
        开关实体列表
    """
    device = create_device_controller(device_type)
    if device is None:
        _LOGGER.info("Create Device Controller failed: %s", device_type)
        return []
    device.did = detail["did"]

    entities: list[SwitchEntity] = []
    category = device.type.name

    classes = _classes.get(device_type)
    if classes:
        entities.extend(clazz(device, client, detail) for clazz in classes)
    elif category == "switch":
        _LOGGER.info("Create generic switches: %s", device_type)
        entities.extend(_service_switch(device, client, detail, ("switch",)))
    elif category == "outlet":
        _LOGGER.info("Create generic outlet: %s", device_type)
        entities.extend(_service_switch(device, client, detail, ("outlet",)))

    entities.extend(aux_switch_entities(device, client, detail))
    return entities
