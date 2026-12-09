"""通用辅助实体工厂.

按物模型属性类型自动生成开关 / 传感器 / 二元传感器 / 下拉选择 / 数值 / 按钮，
并为非灯光品类生成辅助灯（light / night-light / ambient-light 服务）。
"""

from __future__ import annotations

import logging
from collections import Counter

from custom_components.jd_home.api.jd_client import JingDongClient
from custom_components.jd_home.api.typedef.joy_device_detail import JoyDeviceDetail
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.button import ButtonEntity
from homeassistant.components.light import LightEntity
from homeassistant.components.number import NumberEntity
from homeassistant.components.select import SelectEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.components.switch import SwitchEntity

from .button import GenericButtonEntity
from .light import GenericLightEntity
from .number import GenericNumberEntity
from .select import GenericSelectEntity
from .sensors import GenericBinarySensorEntity, GenericSensorEntity
from .spec import (
    action_label,
    aux_actions,
    aux_light_properties,
    aux_properties,
    enum_items,
    first_writable_bool,
    is_bool,
    is_numeric,
    label_counts,
    number_range,
    power_property,
    property_entity_name,
)
from .switch import GenericSwitchEntity

_LOGGER = logging.getLogger(__name__)


def aux_switch_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[SwitchEntity]:
    """可写布尔属性 -> 开关."""
    pairs = aux_properties(controller)
    counts = label_counts(pairs)
    entities: list[SwitchEntity] = []
    for service, property_ in pairs:
        if not is_bool(property_) or not property_.writable():
            continue
        if not property_.readable():
            continue
        entities.append(
            GenericSwitchEntity(
                controller,
                client,
                detail,
                service,
                property_,
                name=property_entity_name(detail, service, property_, counts),
                suffix=f"{service.iid}_{property_.iid}",
            )
        )
    return entities


def aux_sensor_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[SensorEntity]:
    """只读非布尔属性 -> 传感器（枚举属性以文字显示）."""
    pairs = aux_properties(controller)
    counts = label_counts(pairs)
    entities: list[SensorEntity] = []
    for service, property_ in pairs:
        if property_.writable() or not property_.readable() or is_bool(property_):
            continue
        if not is_numeric(property_) and enum_items(property_) is None:
            continue
        entities.append(
            GenericSensorEntity(controller, client, detail, service, property_, counts)
        )
    return entities


def aux_binary_sensor_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[BinarySensorEntity]:
    """只读布尔属性 -> 二元传感器."""
    pairs = aux_properties(controller)
    counts = label_counts(pairs)
    entities: list[BinarySensorEntity] = []
    for service, property_ in pairs:
        if property_.writable() or not property_.readable() or not is_bool(property_):
            continue
        entities.append(
            GenericBinarySensorEntity(
                controller, client, detail, service, property_, counts
            )
        )
    return entities


def aux_select_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[SelectEntity]:
    """可写枚举属性 -> 下拉选择."""
    pairs = aux_properties(controller)
    counts = label_counts(pairs)
    entities: list[SelectEntity] = []
    for service, property_ in pairs:
        if not property_.writable() or is_bool(property_):
            continue
        if not enum_items(property_):
            continue
        entities.append(
            GenericSelectEntity(controller, client, detail, service, property_, counts)
        )
    return entities


def aux_number_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[NumberEntity]:
    """可写数值范围属性 -> 数值实体."""
    pairs = aux_properties(controller)
    counts = label_counts(pairs)
    entities: list[NumberEntity] = []
    for service, property_ in pairs:
        if not property_.writable() or is_bool(property_):
            continue
        bounds = number_range(property_)
        if bounds is None:
            continue
        minimum, maximum, _ = bounds
        if maximum <= minimum:
            continue
        entities.append(
            GenericNumberEntity(controller, client, detail, service, property_, counts)
        )
    return entities


def aux_button_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[ButtonEntity]:
    """零参数动作 -> 按钮."""
    pairs = aux_actions(controller)
    counts = Counter(action_label(action) for _, action in pairs)
    return [
        GenericButtonEntity(controller, client, detail, service, action, counts)
        for service, action in pairs
    ]


def aux_light_entities(
    controller: DeviceController,
    client: JingDongClient,
    detail: JoyDeviceDetail,
) -> list[LightEntity]:
    """非灯光品类中的灯 / 夜灯 / 氛围灯服务 -> 辅助灯."""
    entities: list[LightEntity] = []
    for service in aux_light_properties(controller):
        if power_property(service) is None and first_writable_bool(service) is None:
            continue
        entities.append(
            GenericLightEntity(
                controller, client, detail, service, auxiliary=True
            )
        )
    return entities
