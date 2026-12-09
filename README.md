**简体中文** | [English](README_EN.md)

> 📖 在线文档：<https://jxiot.github.io/jd_home/>

# JingDong Home for Home Assistant

通过局域网中控屏接入京东小家（JD Home）智能家居设备的 Home Assistant 自定义集成。

> 本集成基于 `jd-xiot-core` 与 `jd-xiot-device-controller` 两个库实现本地控制，
> 需要 Home Assistant 与中控屏处于同一局域网。

## 功能

- 通过中控屏 IP 自动获取并添加设备，无需登录京东账号
- 支持灯光、开关、窗帘、温控、风扇、热水器、传感器、二元传感器、
  下拉选择、数值、按钮、媒体播放器共 12 类实体
- 灯光、开关、窗帘、媒体播放器提供型号专用适配；其余 76 个型号按设备物模型
  自动生成实体（主实体 + 辅助开关/传感器/选择/数值/按钮）
- 支持在集成选项中重新选择要同步的设备
- 界面支持英文、简体中文、繁体中文

## 支持的设备

| 平台 | 型号 |
| --- | --- |
| 灯光 Light | `jdznsd01sy`、`jdznsd02sy`、`jdznsd03sy`、`jdznsd04sy`、`jdzntd01sy`、`jdzntd02sy`、`jdznxtd01sy`、`jdznxtd02sy`、`jdznxtd03sy`、`d1-max-150`、`hhlt0706`、`jd-fl31`、`jdo-20`、`jz_fy`、`jz_fy_jx`、`jz_fy_qk`、`qil-led_ai` |
| 开关 Switch | `jdzn1kg01lf`、`jdzn1kg04lf`、`jdzn2kg02lf`、`jdzn2kg05lf`、`jdzn3kg03lf`、`jdzn3kg06lf`、`l2`（智能插座） |
| 窗帘 Cover | `jdzncl01dy` |
| 温控 Climate | `e5f1b76`、`f1-pro`、`kfr-35gw-j22bpd22-1`、`kfr-50gw`、`kfr-51lw-j11bpd11-1`、`kfr-72lw_j11bpd11-1`、`mbo001`（空调）、`hyr22xgr`（取暖器） |
| 风扇 Fan | `20176`、`fs-dc35d1r`、`kj900f-x99`（空气净化器）、`space-y-d60-n1`（消毒机）、`cxw-200-j6058`（烟机） |
| 热水器 Water Heater | `a6prox`、`awh1286`、`awh1289`、`es60-e7ai` |
| 媒体播放器 Media Player | `jdzhp01qs`、`jdzhp02qs` |

其余品类（浴霸、浴室柜、咖啡机、电饭煲、制冰机、按摩椅、烤箱、体脂秤、
淋浴设备、智能床、智能水杯、智能毛巾架、蒸烤箱、茶吧机、马桶、跑步机、
洗衣机、净水器等）通过通用实体生成传感器、二元传感器、开关、下拉选择、
数值和按钮。若某个型号未被识别，日志中会出现 `Create Device Controller
failed`，可在集成选项中重新选择设备后再试。

## 安装

### 通过 Marketplace（Home Assistant 2026.11+ 内置）

1. 进入 **设置 → Marketplace**，首次使用需接受安全警告
2. 点击右上角 `⋮` → **Add from link**，填入
   `https://github.com/jxiot/jd_home` 并添加（提示选择类型时选 **Integration**）
3. 按提示连接 GitHub（<https://github.com/login/device> 输入设备码）
4. 打开 **JingDong Home**，点击 **Install**
5. 重启 Home Assistant

> Home Assistant 2026.11 起，HACS 已被内置的 Marketplace 取代，新版本请使用以上方式。

### 通过 HACS（Home Assistant < 2026.11）

1. 打开 HACS，点击右上角 `⋮` → **自定义存储库（Custom repositories）**
2. URL 填写 `https://github.com/jxiot/jd_home`，类别选择 **Integration**
3. 在 HACS 中搜索 **JingDong Home** 并下载
4. 重启 Home Assistant

> **从 0.1.12 及更早版本升级**：集成目录与集成域名由 `jd_xiot` 改为 `jd_home`。
> 升级前请在「设置 → 设备与服务」中删除旧的 **JingDong Home** 集成，并清理其残留实体，
> 然后按上述方式安装新版本并重新添加集成。

### 手动安装

下载仓库（或 Release），将 `custom_components/jd_home` 整个目录复制到 Home Assistant
配置目录下的 `custom_components/` 中，然后重启 Home Assistant。

## 配置

1. 进入 **设置 → 设备与服务 → 添加集成**
2. 搜索 **JingDong Home**
3. 输入中控屏的 IP 地址
4. 勾选需要添加到 Home Assistant 的设备并提交

修改已添加的设备：在集成卡片上点击 **配置**，重新选择设备后集成会自动重载。

## 依赖

集成安装时会由 Home Assistant 自动从 PyPI 安装以下依赖：

- [`jd-xiot-core`](https://pypi.org/project/jd-xiot-core/)
- [`jd-xiot-device-controller`](https://pypi.org/project/jd-xiot-device-controller/)

因此要求 Home Assistant 所在环境可以访问 PyPI。

## 故障排查

- **添加集成时无法连接中控屏**：确认 IP 填写正确、中控屏与 Home Assistant
  在同一网段，并尝试在浏览器打开 `http://<中控屏IP>:8080/device/v1/devices`
  确认接口可访问。
- **依赖安装失败**：确认 Home Assistant 能访问 PyPI，并在日志中搜索
  `custom_components.jd_home` 查看具体错误。
- **设备没有出现**：确认设备型号在上表支持范围内；可在集成选项中重新选择设备，
  保存后集成会自动重载。
- **修改代码后不生效**：重启 Home Assistant，并确认 `custom_components/jd_home/`
  下没有残留的 `__pycache__`。

## 测试

安装与功能的人工验证步骤见 [TESTING.md](TESTING.md)。

## 许可证

本项目基于 [LICENSE](LICENSE) 授权。
