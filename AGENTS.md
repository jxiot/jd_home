# AGENTS.md

本文件面向后续参与本仓库的 AI/自动化代理，说明项目结构、运行链路、实体映射
机制和修改约定。开始修改前请先通读一遍。

## 项目简介

`jd_home` 是一个 Home Assistant 自定义集成，通过局域网内的京东小家「中控屏」
接入京东设备。集成不登录京东账号，而是直接访问中控屏的本地 HTTP 接口取得设备
列表、设备物模型和属性读写能力。

- 集成目录：`custom_components/jd_home`
- 集成域名：`jd_home`
- 最低 Home Assistant 版本：`2024.6.0`（见 `hacs.json`）
- 运行时依赖：
  - `jd-xiot-core`：物模型（spec）编解码、控制器基类
  - `jd-xiot-device-controller`：按设备 URN 生成具体 `DeviceController`

## 目录结构

```text
custom_components/jd_home/
├── __init__.py                # 集成入口，声明并转发各平台
├── config_flow.py             # 配置流程（中控屏 IP + 设备勾选）
├── api/                       # 中控屏 HTTP 客户端与数据类型
│   ├── jd_client.py           # JingDongClient：取设备列表、读写属性、执行动作
│   ├── const.py               # DOMAIN / 配置项 key 等常量
│   └── typedef/               # Joy 设备详情等数据结构
├── entities/                  # 实体映射层（按平台分目录）
│   ├── common/                # 通用实体实现（核心）
│   │   ├── spec.py            # 物模型名/类型 -> 实体的判断规则
│   │   ├── base.py            # JdHomeEntityBase：唯一 ID、DeviceInfo、读写封装
│   │   ├── platform.py        # 平台实体创建的统一流程
│   │   ├── light.py / switch.py / cover.py
│   │   ├── climate.py / fan.py / water_heater.py
│   │   ├── sensors.py         # 传感器 + 二元传感器
│   │   ├── select.py / number.py / button.py
│   │   └── aux.py             # 辅助实体批量工厂
│   ├── light/                 # 灯光映射：注册表 + 专用类
│   ├── switch/                # 开关映射：注册表 + 专用类
│   ├── cover/                 # 窗帘映射
│   ├── climate/ fan/ water_heater/
│   ├── sensor/ binary_sensor/ select/ number/ button/
│   └── mediaplayer/           # 媒体播放器映射（原有实现）
├── light.py / switch.py / cover.py / ...  # 各平台 async_setup_entry
├── translations/              # 多语言文案
└── manifest.json
```

### 平台入口与 mapping 的分工

- 集成根目录的 `light.py`、`switch.py`、`sensor.py` 等是 **Home Assistant 平台
  模块**，只负责把 `AddEntitiesCallback` 和映射工厂交给
  `entities/common/platform.py::async_setup_platform_entities`。
- `entities/<平台>/jd_*_mapping.py` 是 **设备 -> 实体工厂**，输入
  `(device_type, client, detail)`，输出实体列表。非本平台设备返回 `[]`。
- 新增平台时需要同时完成三处：`entities/<平台>/`（mapping + `__init__.py`）、
  集成根目录的平台模块、`__init__.py` 里的 `_PLATFORMS` 列表。

## 运行链路

1. `config_flow` 通过 `JingDongClient` 拉取设备列表，用户勾选后把设备 ID 存进
   `entry.data[SELECTED_DEVICE_IDS]`。
2. `async_setup_entry` 创建 `JingDongClient` 存入 `entry.runtime_data`，并
   `async_forward_entry_setups` 到 `_PLATFORMS` 中的所有平台。
3. 每个平台调用 `async_setup_platform_entities(hass, entry, async_add_entities,
   factory, platform_name)`：读取选中的设备 -> `async_get_devices_info` ->
   逐个调用 `factory` -> 汇总并 `async_add_entities`。设备详情会在一次集成
   加载内缓存到 `client._devices_info_cache`，避免每个平台重复请求中控屏。
4. 映射工厂用 `create_device_controller(device_type)` 拿到设备控制器；返回
   `None` 表示该 URN 暂不支持（记录日志并跳过）。
5. 实体读取/写入都通过控制器的 `PropertyController.get()/set()` 与
   `ActionController.invoker.call(iid, {})`，底层由 `JingDongClient` 访问中控屏。

## 实体映射策略

### 两套实现，优先专用类

1. **型号专用实体类**：位于 `entities/<平台>/jd/_<型号>/<型号>_entity.py`。
   类属性 `TYPE` 为完整 URN，通过模块 `__init__.py` 导入即完成注册（装饰器
   `register_*_entity` 写入模块级注册表）。
2. **通用实体**：未注册专用类的型号走 `Generic*Entity`，按物模型属性名与数据
   类型动态生成。这是覆盖全部 76 个型号的主要手段。

专用类属于手工精细适配，通用实体属于兜底；新增适配时优先保持两者共存，
通用逻辑不要针对单个型号写死。

### 通用规则所在位置

- `entities/common/spec.py`
  - `IGNORED_SERVICES`：设备信息、WiFi、OTA、心跳、定时器、语音等基础设施服务。
  - `IGNORED_PROPERTIES`：`protocol`、`installed`、`name` 等无展示价值的字段。
  - `IGNORED_ACTIONS`：`toggle`、`get-groups` 等与主实体重复的动作。
  - `CATEGORY_SCAN_SERVICES`：每个品类参与生成辅助实体的 service 列表。
  - `CLIMATE_SERVICE` / `FAN_SERVICE` / `WATER_HEATER_SERVICE`：专用实体使用的
    service 名（烟机的风速在独立的 `fan-control` 服务里）。
  - `dedicated_property_keys`：已经被 climate/fan/water_heater/light/switch/
    cover 主实体占用的属性，避免再生成重复的辅助实体。
- `entities/common/aux.py`：把剩余属性批量生成为开关、传感器、二元传感器、
  选择、数值、按钮；`aux_light_entities` 为其他品类生成灯/夜灯/氛围灯。
- `entities/common/base.py`：`_setup_entity` 统一设置唯一 ID、名称、
  `DeviceInfo` 并绑定 API 操作器；`_read_property` / `_write_property` 负责
  异常兜底。

### 命名与唯一 ID

- 主实体名称 = 设备名称；辅助实体名称 = 「设备名称 + 属性/动作描述」。
- 同一描述在多个服务中重复时，名称前加服务描述前缀（见
  `property_entity_name` / `action_entity_name`）。
- 唯一 ID 规则：
  - 主实体：`jd_home_<kind>_<did>`
  - 服务/属性辅助实体：`jd_home_<kind>_<did>_<siid>[_<piid>]`
  - 按钮：`jd_home_button_<did>_<siid>_<aiid>`
- 修改命名/唯一 ID 规则会导致已注册实体变成新实体，需谨慎。

### 数据类型处理

- 布尔：可写 -> switch，只读 -> binary_sensor。
- 枚举（`ValueList`）：可写 -> select，只读 -> sensor（显示中文标签）。
- 数值：是 `ValueRange` 且可写 -> number；climate/fan/water_heater 内部按
  百分比或开尔文做换算。
- 灯光亮度/色温在不同型号里可能是范围或枚举，统一在
  `entities/common/light.py` 做百分比、开尔文转换。
- 传感器按属性名映射 device_class/unit（见 `sensors.py::_SENSOR_META`），
  未识别的数值属性按纯数值传感器展示。

## 开发约定

- 代码风格：中文注释/日志，`from __future__ import annotations`，类型注解齐全。
- 平台模块只做薄封装；业务逻辑放 `entities/`。
- 单个设备创建失败不能影响其他设备：`async_setup_platform_entities` 已按设备
  捕获异常，工厂内部也应尽量返回空列表而不是抛异常。
- 轮询：全新平台设置 `SCAN_INTERVAL = timedelta(seconds=60)` 作为兜底；属性
  变更也依赖中控屏推送。
- 兼容性：以 `hacs.json` 中的最低 HA 版本为准（当前 2024.6）。不要使用更高版本
  才有的实体 API（例如 2024.6 的热水器没有 `WaterHeaterState` 枚举）。
- 修改实体层后至少做语法检查：

  ```bash
  python -m compileall -q custom_components/jd_home
  ```

  有条件时用安装了 `homeassistant` 与 `jd-xiot-*` 的环境导入各 mapping 模块，
  并用若干真实设备 URN 调用 `create_*_entities` 冒烟测试。

## 文档与发布

- 面向用户的安装/配置说明在 `README.md`、`README_EN.md`；`_site/` 由
  `.github/scripts/build_pages.py` 从 README 生成，不要手工编辑。
- 功能变更时同步更新 README 的「功能 / 支持的设备」表格。
- 版本号在 `custom_components/jd_home/manifest.json`；发布由 `v*` tag 触发。
- 未经维护者明确要求，不要执行 `git commit` / `git push`，把改动留在工作区
  供 review。
