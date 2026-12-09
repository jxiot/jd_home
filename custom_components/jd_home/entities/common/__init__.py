"""通用实体辅助包.

这里集中存放所有"按设备物模型动态生成实体"的通用实现，
供各平台的 mapping 模块在找不到专用型号类时作为兜底使用。
"""

from .base import JdHomeEntityBase
from .spec import (
    CLIMATE_SERVICE,
    FAN_SERVICE,
    WATER_HEATER_SERVICE,
    action_entity_name,
    action_label,
    aux_actions,
    aux_light_properties,
    aux_properties,
    dedicated_property_keys,
    device_model,
    device_name,
    entity_name,
    enum_items,
    first_property,
    first_writable_bool,
    has_scan_services,
    is_bool,
    is_numeric,
    label_counts,
    number_range,
    power_property,
    prop_label,
    property_entity_name,
    select_services,
    service_label,
)

__all__ = [
    "CLIMATE_SERVICE",
    "FAN_SERVICE",
    "WATER_HEATER_SERVICE",
    "JdHomeEntityBase",
    "action_entity_name",
    "action_label",
    "aux_actions",
    "aux_light_properties",
    "aux_properties",
    "dedicated_property_keys",
    "device_model",
    "device_name",
    "entity_name",
    "enum_items",
    "first_property",
    "first_writable_bool",
    "has_scan_services",
    "is_bool",
    "is_numeric",
    "label_counts",
    "number_range",
    "power_property",
    "prop_label",
    "property_entity_name",
    "select_services",
    "service_label",
]
