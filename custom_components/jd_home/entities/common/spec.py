"""设备能力描述与通用工具.

本模块把 ``jd-xiot-core`` 的运行时控制器（DeviceController / ServiceController /
PropertyController）抽象成「按名称查找属性」的工具函数，供通用实体使用。

京东小家的设备规格以大驼峰/短横线命名的 service / property 组织，例如
``light`` 服务下的 ``on`` / ``brightness`` / ``color-temperature``。
大部分型号共享同一套命名，因此这里不针对型号写死，而是按名称和数据类型
（bool / enum / range / string）动态生成实体。
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

from jd_xiot_core.spec.typedef.definition.property.data.data_format import DataFormat
from jd_xiot_core.spec.typedef.definition.property.value_list import ValueList
from jd_xiot_core.spec.typedef.definition.property.value_range import ValueRange
from jd_xiot_core.support.typedef.controller.device_controller import DeviceController
from jd_xiot_core.support.typedef.controller.property_controller import PropertyController
from jd_xiot_core.support.typedef.controller.service_controller import ServiceController

# 系统/基础设施服务，不生成用户实体
IGNORED_SERVICES: frozenset[str] = frozenset(
    {
        "device-information",
        "wifi-connectivity",
        "network-information",
        "network",
        "ota-management",
        "module-information",
        "mcu-information",
        "heartbeat",
        "repeater",
        "debug",
        "group-management",
        "interaction",
        "test",
        "alarm",
        "alarm-service",
        "rule-management",
        "ble-device-management",
        "zigbee-device-management",
        "button",
        "recovery-system",
        "non-gateway-mode",
        "system-setup",
        "system",
        "cloud",
        "iot",
        "nat",
        "gateway",
        "device-management",
        "voice",
        "speaker",
        "timer",
        "device-timer",
        "remote-control",
        "joyinside",
        "dialogue",
        "desktop-management",
        "microphone",
        "indicator-light",
        "multi-switch-control",
        "lock-network",
    }
)

# 低价值或纯协议字段，不生成传感器
IGNORED_PROPERTIES: frozenset[str] = frozenset(
    {
        "protocol",
        "protocol-version",
        "adjustable",
        "installed",
        "fan-function",
        "name",
    }
)

# 与主实体重复或没有独立价值的动作，不生成按钮
IGNORED_ACTIONS: frozenset[str] = frozenset(
    {
        "toggle",
        "get-groups",
        "delete-easylink",
        "start-easylink",
    }
)

# 各品类用于生成「辅助实体」（开关/选择/数值/传感器/按钮）的 service 列表。
# 列表中的 service 若在设备上不存在会被忽略；同名 service 会全部使用。
CATEGORY_SCAN_SERVICES: dict[str, tuple[str, ...]] = {
    "light": ("light",),
    "outlet": ("outlet",),
    "air-conditioner": ("air-conditioner",),
    "radiator": ("radiator", "fault"),
    "fan": ("fan",),
    "air-purifier": ("air-purifier", "air-quality-sensor", "fault"),
    "air-sterilizer": (
        "air-sterilizer-control",
        "air-quality-sensor",
        "fault-alarm",
    ),
    "hood": ("hood", "fan-control"),
    "storage-water-heater": ("water-heater", "fault", "filter"),
    "bath-heater": ("bath-heater",),
    "bathroom-cabinet": ("bathroom-cabinet",),
    "coffee-machine": ("coffee-machine-control",),
    "cooker": ("cooker", "mixing", "weighing", "error-status"),
    "ice-maker": ("ice-maker", "fault-alarm"),
    "massage-chair": ("chair-control", "massage-heating-management"),
    "oven": ("oven", "fault-alarm"),
    "scale": ("scale", "battery", "fault-alarm", "alarm-clock"),
    "shower": ("shower", "fault", "battery"),
    "smart-bed": (
        "basic-adjustment",
        "mattress",
        "mattress-massage",
        "fixed-duration-timer",
    ),
    "smart-cup": ("smart-cup", "battery", "display"),
    "smart-towel-rack": ("towel-rack", "fault-alarm"),
    "steam-oven": ("cooking", "fault-alarm"),
    "teabar": ("kettle", "tea-bar", "refrigerator", "filter"),
    "toilet": ("toilet", "toilet-main", "exception"),
    "treadmill": ("treadmill", "fault-alarm"),
    "washing-machine": (
        "washing-machine-basic",
        "drum",
        "main-control",
    ),
    "water-purifier": ("water-purifier", "filter"),
}

# 专用实体使用的 service 名称
CLIMATE_SERVICE: dict[str, str] = {
    "air-conditioner": "air-conditioner",
    "radiator": "radiator",
}
FAN_SERVICE: dict[str, str] = {
    "fan": "fan",
    "air-purifier": "air-purifier",
    "air-sterilizer": "air-sterilizer-control",
    "hood": "hood",
}
WATER_HEATER_SERVICE: dict[str, str] = {
    "storage-water-heater": "water-heater",
}


def prop_label(property_: PropertyController) -> str:
    """返回属性的中文描述，缺失时回退到英文描述或属性名."""
    description = property_.description or {}
    label = description.get("zh-CN") or description.get("en-US")
    if label:
        return label.strip()
    return (property_.type.name if property_.type else str(property_.iid)).replace(
        "-", " "
    )


def service_label(service: ServiceController) -> str:
    """返回服务的中文描述，缺失时回退到服务名."""
    description = service.description or {}
    label = description.get("zh-CN") or description.get("en-US")
    if label:
        return label.strip()
    return service.type.name if service.type else str(service.iid)


def device_name(detail: dict[str, Any]) -> str:
    """设备名称（配置流程保证非空，这里再做一次兜底）."""
    additional = detail.get("additional") or {}
    name = (additional.get("name") or "").strip()
    if name:
        return name
    summary = detail.get("summary")
    urn = summary.type if summary else None
    if urn is not None and urn.name:
        return urn.name
    return str(detail.get("did", ""))


def device_model(detail: dict[str, Any]) -> str:
    """设备型号（URN 的 model 段）."""
    summary = detail.get("summary")
    urn = summary.type if summary else None
    if urn is None:
        return ""
    return urn.model or urn.name or ""


def entity_name(detail: dict[str, Any], label: str | None = None) -> str:
    """生成实体名称.

    主实体不带 label 时直接使用设备名称；辅助实体使用「设备名 + 属性名」。
    """
    name = device_name(detail)
    if not label:
        return name
    return f"{name} {label}"


def select_services(
    device: DeviceController, names: Iterable[str]
) -> list[ServiceController]:
    """按给定名称顺序返回设备上存在的服务（同名服务按 iid 排序）."""
    services: list[ServiceController] = []
    for name in names:
        matched = [
            service
            for _, service in sorted(device.services.items())
            if service.type is not None and service.type.name == name
        ]
        services.extend(matched)
    return services


def find_service(
    device: DeviceController, names: Iterable[str]
) -> ServiceController | None:
    """返回第一个匹配名称的服务."""
    services = select_services(device, names)
    return services[0] if services else None


def first_property(
    service: ServiceController | None,
    names: Iterable[str],
    *,
    writable: bool | None = None,
    readable: bool | None = None,
) -> PropertyController | None:
    """在服务中按属性名查找属性（按 piid 升序，保证结果稳定）."""
    if service is None:
        return None
    wanted = set(names)
    for piid in sorted(service.properties):
        property_ = service.properties[piid]
        if property_.type is None or property_.type.name not in wanted:
            continue
        if writable is not None and property_.writable() != writable:
            continue
        if readable is not None and property_.readable() != readable:
            continue
        return property_
    return None


def power_property(service: ServiceController | None) -> PropertyController | None:
    """主开关属性（on / power），优先 piid 最小的可写 bool."""
    return first_property(service, ("on", "power"), writable=True)


def collect_properties(
    device: DeviceController, names: Iterable[str]
) -> list[tuple[ServiceController, PropertyController]]:
    """收集指定服务的属性，并按（属性名、中文描述、服务描述）去重.

    多筒洗衣机、左右水壶这类设备会用多个同名服务承载不同部件，
    服务描述不同时应当保留；完全重复的（如某些双份服务）则只保留一次。
    """
    seen: set[tuple[str, str, str]] = set()
    result: list[tuple[ServiceController, PropertyController]] = []
    for service in select_services(device, names):
        s_label = service_label(service)
        for piid in sorted(service.properties):
            property_ = service.properties[piid]
            if property_.type is None:
                continue
            key = (property_.type.name, prop_label(property_), s_label)
            if key in seen:
                continue
            seen.add(key)
            result.append((service, property_))
    return result


def label_counts(
    pairs: Iterable[tuple[ServiceController, PropertyController]],
) -> Counter[str]:
    """统计属性描述出现次数，用于同名实体去重命名."""
    return Counter(prop_label(property_) for _, property_ in pairs)


def property_entity_name(
    detail: dict[str, Any],
    service: ServiceController,
    property_: PropertyController,
    counts: Counter[str],
) -> str:
    """生成辅助实体名称；描述不唯一时加上服务描述前缀."""
    label = prop_label(property_)
    if counts[label] > 1:
        prefix = service_label(service)
        if prefix and prefix != label:
            return entity_name(detail, f"{prefix} {label}")
    return entity_name(detail, label)


def is_bool(property_: PropertyController) -> bool:
    """是否为布尔属性."""
    return property_.format == DataFormat.BOOL


def enum_items(property_: PropertyController) -> list[tuple[Any, str]] | None:
    """枚举属性的（原始值, 显示名）列表；非枚举返回 None."""
    constraint = getattr(property_, "constraint_value", None)
    if not isinstance(constraint, ValueList):
        return None
    items: list[tuple[Any, str]] = []
    for value in constraint.values:
        raw = value.get_value()
        description = value.description or {}
        label = (
            description.get("zh-CN")
            or description.get("en-US")
            or str(raw)
        ).strip()
        items.append((raw, label))
    return items


def number_range(
    property_: PropertyController,
) -> tuple[float, float, float] | None:
    """数值范围属性的 (min, max, step)；非范围返回 None."""
    constraint = getattr(property_, "constraint_value", None)
    if not isinstance(constraint, ValueRange):
        return None
    if constraint.min_value is None or constraint.max_value is None:
        return None
    step = 1
    if constraint.has_step and constraint.step_value is not None:
        step = constraint.step_value.raw_value()
    return (
        constraint.min_value.raw_value(),
        constraint.max_value.raw_value(),
        step,
    )


def _mark_properties(
    keys: set[tuple[int, int]],
    service: ServiceController | None,
    names: Iterable[str],
) -> None:
    if service is None:
        return
    for name in names:
        property_ = first_property(service, (name,))
        if property_ is not None:
            keys.add((service.iid, property_.iid))


def dedicated_property_keys(device: DeviceController) -> set[tuple[int, int]]:
    """已经被专用实体（climate / fan / water_heater）占用、不应重复生成的属性."""
    category = device.type.name if device.type else ""
    keys: set[tuple[int, int]] = set()

    if category in CLIMATE_SERVICE:
        service = find_service(device, (CLIMATE_SERVICE[category],))
        _mark_properties(
            keys,
            service,
            (
                "on",
                "power",
                "mode",
                "target-temperature",
                "fan-level",
                "gear",
                "current-temperature",
                "ambient-temperature",
            ),
        )
    elif category in FAN_SERVICE:
        service = find_service(device, (FAN_SERVICE[category],))
        _mark_properties(keys, service, ("on", "power", "fan-level", "mode"))
        # 烟机的风速在独立的 fan-control 服务里，避免再生成重复的档位实体
        if category == "hood":
            _mark_properties(
                keys,
                find_service(device, ("fan-control",)),
                ("on", "power", "fan-level", "mode"),
            )
    elif category in WATER_HEATER_SERVICE:
        service = find_service(device, (WATER_HEATER_SERVICE[category],))
        _mark_properties(
            keys,
            service,
            (
                "on",
                "power",
                "target-temperature",
                "temperature",
                "working-mode",
                "working-status",
            ),
        )
    elif category == "light":
        service = find_service(device, ("light",))
        _mark_properties(
            keys,
            service,
            ("on", "brightness", "light-brightness", "color-temperature"),
        )
    elif category in ("switch", "outlet"):
        for service in select_services(device, ("switch", "outlet")):
            for property_ in service.properties.values():
                if property_.type is not None and property_.type.name == "on":
                    keys.add((service.iid, property_.iid))
    elif category == "curtain":
        service = find_service(device, ("curtain",))
        _mark_properties(
            keys,
            service,
            ("motor-control", "current-position", "target-position"),
        )
    return keys


def has_scan_services(device: DeviceController) -> bool:
    """该品类是否使用通用辅助实体（开关/选择/数值/传感器/按钮）."""
    category = device.type.name if device.type else ""
    return category in CATEGORY_SCAN_SERVICES


NUMERIC_FORMATS: frozenset[DataFormat] = frozenset(
    {
        DataFormat.UINT8,
        DataFormat.UINT16,
        DataFormat.UINT32,
        DataFormat.INT8,
        DataFormat.INT16,
        DataFormat.INT32,
        DataFormat.INT64,
        DataFormat.FLOAT,
    }
)


def is_numeric(property_: PropertyController) -> bool:
    """是否为可用于传感器/数值实体的数字属性."""
    return property_.format in NUMERIC_FORMATS


def first_writable_bool(
    service: ServiceController | None,
) -> PropertyController | None:
    """第一个可写布尔属性，用于没有 on/power 命名的开关型服务."""
    if service is None:
        return None
    for piid in sorted(service.properties):
        property_ = service.properties[piid]
        if (
            property_.type is not None
            and property_.format == DataFormat.BOOL
            and property_.writable()
        ):
            return property_
    return None


def action_label(action: Any) -> str:
    """返回动作的中文描述."""
    description = getattr(action, "description", None) or {}
    label = description.get("zh-CN") or description.get("en-US")
    if label:
        return label.strip()
    action_type = getattr(action, "type", None)
    name = action_type.name if action_type is not None else ""
    return name.replace("-", " ") or str(action.iid)


def action_entity_name(
    detail: dict[str, Any],
    service: ServiceController,
    action: Any,
    counts: Counter[str],
) -> str:
    """生成按钮名称；动作描述在不同服务间重复时才加服务描述前缀."""
    label = action_label(action)
    if counts[label] > 1:
        prefix = service_label(service)
        if prefix and prefix != label:
            return entity_name(detail, f"{prefix} {label}")
    return entity_name(detail, label)


def aux_properties(
    device: DeviceController,
) -> list[tuple[ServiceController, PropertyController]]:
    """通用辅助实体可用的属性.

    只保留扫描服务中、未被专用实体占用、且不在忽略列表里的属性。
    """
    names = CATEGORY_SCAN_SERVICES.get(device.type.name if device.type else "")
    if not names:
        return []
    dedicated = dedicated_property_keys(device)
    return [
        (service, property_)
        for service, property_ in collect_properties(device, names)
        if (service.iid, property_.iid) not in dedicated
        and property_.type is not None
        and property_.type.name not in IGNORED_PROPERTIES
    ]


def aux_actions(device: DeviceController) -> list[tuple[ServiceController, Any]]:
    """通用按钮可用的零参数动作."""
    names = CATEGORY_SCAN_SERVICES.get(device.type.name if device.type else "")
    if not names:
        return []
    seen: set[tuple[str, str, str]] = set()
    result: list[tuple[ServiceController, Any]] = []
    for service in select_services(device, names):
        s_label = service_label(service)
        for aiid in sorted(service.actions):
            action = service.actions[aiid]
            action_type = getattr(action, "type", None)
            name = action_type.name if action_type is not None else str(aiid)
            if name in IGNORED_ACTIONS:
                continue
            if len(getattr(action, "arguments_in", ()) or ()) != 0:
                continue
            key = (name, action_label(action), s_label)
            if key in seen:
                continue
            seen.add(key)
            result.append((service, action))
    return result


def aux_light_properties(device: DeviceController) -> list[ServiceController]:
    """非灯光品类中可以作为辅助灯的服务（灯 / 夜灯 / 氛围灯）."""
    category = device.type.name if device.type else ""
    if category == "light":
        return []
    return select_services(device, ("light", "night-light", "ambient-light"))
