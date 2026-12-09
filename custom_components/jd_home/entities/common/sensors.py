"""通用传感器与二元传感器实体."""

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

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
    CONCENTRATION_PARTS_PER_MILLION,
    PERCENTAGE,
    UnitOfEnergy,
    UnitOfMass,
    UnitOfPower,
    UnitOfTemperature,
)

from .base import JdHomeEntityBase
from .spec import enum_items, is_numeric, property_entity_name

_LOGGER = logging.getLogger(__name__)

# 精确属性名 -> (device_class, unit)
_SENSOR_META: dict[str, tuple[SensorDeviceClass, str]] = {
    "temperature": (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS),
    "current-temperature": (
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    "ambient-temperature": (
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    "current-water-temperature": (
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    "drain-cold-water-temperature": (
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    "relative-humidity": (SensorDeviceClass.HUMIDITY, PERCENTAGE),
    "humidity": (SensorDeviceClass.HUMIDITY, PERCENTAGE),
    "pm2.5-density": (
        SensorDeviceClass.PM25,
        CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
    ),
    "pm25-density": (
        SensorDeviceClass.PM25,
        CONCENTRATION_MICROGRAMS_PER_CUBIC_METER,
    ),
    "carbon-dioxide": (
        SensorDeviceClass.CO2,
        CONCENTRATION_PARTS_PER_MILLION,
    ),
    "battery-level": (SensorDeviceClass.BATTERY, PERCENTAGE),
    "stable-weight": (SensorDeviceClass.WEIGHT, UnitOfMass.KILOGRAMS),
    "weight": (SensorDeviceClass.WEIGHT, UnitOfMass.KILOGRAMS),
    "power": (SensorDeviceClass.POWER, UnitOfPower.WATT),
    "electricity-consumption": (
        SensorDeviceClass.ENERGY,
        UnitOfEnergy.KILO_WATT_HOUR,
    ),
}


def _sensor_meta(
    property_: PropertyController,
) -> tuple[SensorDeviceClass | None, str | None]:
    name = property_.type.name if property_.type else ""
    meta = _SENSOR_META.get(name)
    if meta is not None:
        return meta
    if "temperature" in name and name != "light-temperature":
        return (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS)
    return (None, None)


def _numeric_value(value: Any) -> float | int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number.is_integer() else number


class GenericSensorEntity(JdHomeEntityBase, SensorEntity):
    """把一个只读属性映射为传感器."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        property_: PropertyController,
        counts: Counter[str],
    ) -> None:
        """初始化传感器."""
        self._service = service
        self._property = property_
        self._setup_entity(
            "sensor",
            controller,
            client,
            detail,
            name=property_entity_name(detail, service, property_, counts),
            suffix=f"{service.iid}_{property_.iid}",
        )

        self._enum = enum_items(property_)
        if self._enum:
            self._attr_device_class = None
            self._attr_native_unit_of_measurement = None
            self._attr_state_class = None
        else:
            device_class, unit = _sensor_meta(property_)
            self._attr_device_class = device_class
            self._attr_native_unit_of_measurement = unit
            self._attr_state_class = (
                SensorStateClass.MEASUREMENT if is_numeric(property_) else None
            )
        self._attr_native_value = None
        self._raw_value: Any = None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """枚举传感器附带原始值."""
        if not self._enum:
            return None
        return {"raw_value": self._raw_value}

    async def async_update(self) -> None:
        """读取传感器数值."""
        value = await self._read_property(self._property)
        self._attr_available = value is not None
        if value is None:
            return
        self._raw_value = value
        if self._enum:
            label = dict(self._enum).get(value)
            self._attr_native_value = label if label is not None else str(value)
        else:
            self._attr_native_value = _numeric_value(value)


class GenericBinarySensorEntity(JdHomeEntityBase, BinarySensorEntity):
    """把一个只读布尔属性映射为二元传感器."""

    def __init__(
        self,
        controller: DeviceController,
        client: JingDongClient,
        detail: JoyDeviceDetail,
        service: ServiceController,
        property_: PropertyController,
        counts: Counter[str],
    ) -> None:
        """初始化二元传感器."""
        self._service = service
        self._property = property_
        self._setup_entity(
            "binary_sensor",
            controller,
            client,
            detail,
            name=property_entity_name(detail, service, property_, counts),
            suffix=f"{service.iid}_{property_.iid}",
        )
        self._attr_is_on = None

    async def async_update(self) -> None:
        """读取布尔状态."""
        value = await self._read_property(self._property)
        self._attr_available = value is not None
        if value is not None:
            self._attr_is_on = bool(value)
