**简体中文** | [English](#english)

# JingDong Home 人工测试指南

用于在 Home Assistant 中安装并人工验证 `jd_home` 集成。
建议使用干净或独立的 Home Assistant 实例，以便同时验证依赖安装与首次配置。

## 1. 安装 Home Assistant

本集成要求 Home Assistant **2024.6+**，建议直接使用最新稳定版。
共有三种安装方式，按测试目的选择：

| 方式 | 适用场景 | 难度 |
| --- | --- | --- |
| Home Assistant OS（HAOS） | 推荐；最接近最终用户环境，适合发布验证 | 低 |
| Docker | 在 Mac / Linux / Windows 上快速搭一个独立测试实例 | 低 |
| Core（Python venv） | 开发调试，需要自行维护 Python 环境 | 高 |

安装完成后，下文的「配置目录」指：

- HAOS：`/config`（通过 Samba、SSH 或 File Editor 附加组件访问）
- Docker：容器映射到宿主机的目录（本指南使用 `~/ha-test/config`）
- Core：`hass --config` 指定的目录（本指南使用 `~/ha-test/config`）

### 1.1 方式 A：Home Assistant OS（推荐）

1. 准备硬件：树莓派 4/5、x86-64 小主机或虚拟机；建议 ≥2 GB 内存、≥32 GB 存储
2. 从官方安装页下载对应平台的镜像：
   <https://www.home-assistant.io/installation/>
3. 使用 Raspberry Pi Imager（树莓派）或 BalenaEtcher（x86 U 盘/SSD）烧录镜像
4. 设备接网线（优先）或配置 Wi-Fi 后上电，首次启动需要 5–10 分钟
5. 浏览器访问 `http://homeassistant.local:8123`（或 `http://<设备IP>:8123`）
6. 按页面提示创建账号，完成初始化（onboarding）
7. 安装 **Samba share**、**SSH & Web Terminal** 或 **File Editor** 附加组件，
   以便访问 `/config` 目录安装自定义集成

### 1.2 方式 B：Docker（最快的测试方式）

要求：已安装 Docker（macOS / Windows 使用 Docker Desktop）。

1. 创建配置目录并启动容器：

   ```bash
   mkdir -p ~/ha-test/config

   docker run -d \
     --name ha-test \
     --restart unless-stopped \
     --stop-timeout 30 \
     -v ~/ha-test/config:/config \
     -p 8123:8123 \
     homeassistant/home-assistant:stable
   ```

   > Linux 上如需与中控屏同网段发现更稳定，可把 `-p 8123:8123`
   > 换成 `--network host`（此时直接访问 `http://<主机IP>:8123`）。
   > macOS / Windows 的 Docker Desktop 不支持 host 网络，保持端口映射即可，
   > 容器出站访问局域网设备不受影响。

2. 查看日志，等待初始化完成：

   ```bash
   docker logs -f ha-test
   ```

   看到 `Home Assistant initialized` 或 `Starting Home Assistant REST API` 即可。

3. 打开 <http://localhost:8123>，创建账号完成初始化。

4. 之后本指南中的「配置目录」为 `~/ha-test/config`，重启命令：

   ```bash
   docker restart ha-test
   ```

**可选：使用 docker compose**

```yaml
services:
  homeassistant:
    container_name: ha-test
    image: homeassistant/home-assistant:stable
    restart: unless-stopped
    stop_grace_period: 30s
    volumes:
      - ./config:/config
      - /etc/localtime:/etc/localtime:ro
    ports:
      - "8123:8123"
```

保存为 `docker-compose.yml` 后执行 `docker compose up -d`。

### 1.3 方式 C：Home Assistant Core（Python venv）

适合熟悉 Python 的开发人员，需要自行维护 Python 版本（按官方安装页要求，
当前为 Python 3.13+）。

```bash
python3.13 -m venv ~/ha-venv
source ~/ha-venv/bin/activate
pip install --upgrade pip
pip install homeassistant

mkdir -p ~/ha-test/config
hass --config ~/ha-test/config
```

浏览器访问 <http://localhost:8123> 完成初始化。
此方式没有 Supervisor / 附加组件，依赖直接安装在 venv 中。

### 1.4 初始化检查

- [ ] 能打开 Home Assistant 登录页并完成初始化
- [ ] **设置 → 关于** 中版本号 ≥ 2024.6（看品牌图标需 ≥ 2026.3）
- [ ] 已确认配置目录位置，可以写入 `custom_components/`

## 2. 前置条件检查

- Home Assistant 与中控屏处于**同一局域网**
- 浏览器能打开 `http://<中控屏IP>:8080/device/v1/devices` 并返回 JSON
- Home Assistant 所在环境可以访问 **PyPI**（首次启动需要安装依赖）
- 设备型号在 [README](README.md#支持的设备) 的支持列表内

## 3. 安装集成

### 方式 A：手动安装（推荐，最接近发布包）

1. 下载 Release 资产并解压：

   ```bash
   mkdir -p <config>/custom_components
   curl -LO https://github.com/jxiot/jd_home/releases/download/v0.2.0/jd_home.zip
   unzip -o jd_home.zip -d /tmp/jd_home_extract
   ```

2. 将解压出的 `jd_home/` 整个目录放到配置目录的 `custom_components/` 下：

   ```bash
   cp -R /tmp/jd_home_extract/jd_home <config>/custom_components/
   ```

   最终路径应为：

   ```
   <config>/custom_components/jd_home/manifest.json
   ```

3. 重启 Home Assistant（Docker 环境：`docker restart ha-test`）

4. 查看日志，确认依赖安装成功：

   ```bash
   grep -iE "jd_home|jd-xiot" <config>/home-assistant.log
   ```

   首次启动会自动从 PyPI 安装 `jd-xiot-core` 与 `jd-xiot-device-controller`，
   通常需要几十秒。

### 方式 B：Marketplace（Home Assistant 2026.11+ 内置）

> Home Assistant 2026.11 起，HACS 已被内置的 **Marketplace** 取代
> （升级时 HACS 会被自动移除，已装内容自动迁移）。
> Marketplace 无需安装，管理员可直接使用。
> 本仓库包含 `hacs.json`，可直接作为自定义存储库添加。

1. **设置 → Marketplace**，首次打开时接受安全警告
2. 点击右上角 `⋮` → **Add from link**，填入
   `https://github.com/jxiot/jd_home`，点击 **Add**
3. 如提示无法识别类型，在 **Type** 中选择 **Integration** 后再次 Add
4. 添加自定义存储库需要连接 GitHub，按页面提示访问
   <https://github.com/login/device> 输入设备码完成授权
5. 在列表中打开 **JingDong Home**，点击 **Install**（默认安装最新稳定版 `v0.2.0`）
6. 重启 Home Assistant（Marketplace 会生成「需要重启」的修复提示）

### 方式 C：HACS（仅 Home Assistant < 2026.11）

> HACS 在 2026.11 及更新版本上已无法安装（`get.hacs.xyz` 脚本会直接报错），
> 新版本请使用方式 B。以下步骤仅适用于 2026.11 之前的 Home Assistant。
>
> HACS 不是 Home Assistant 自带组件，需要先安装 HACS 本身，
> 安装方法见 <https://hacs.xyz/docs/use/download/download/>。
> 重启后在「添加集成」中搜索 **HACS**，按提示访问
> <https://github.com/login/device> 输入设备码完成 GitHub 授权
> （HA 需要能访问 GitHub）。HACS 就绪后再执行以下步骤：

1. 打开 HACS，点击右上角 `⋮` → **自定义存储库（Custom repositories）**
2. URL 填写 `https://github.com/jxiot/jd_home`，类别选择 **Integration**
3. 搜索 **JingDong Home**，下载 `v0.2.0`
4. 重启 Home Assistant

## 4. 首次配置

1. 进入 **设置 → 设备与服务 → 添加集成**
2. 搜索 **JingDong Home**
3. 输入中控屏 IP，提交
4. 勾选需要添加的设备，提交

检查点：

- [ ] 集成卡片「JingDong Home」出现且状态正常
- [ ] 设备与服务页面出现对应设备
- [ ] 设备图标为京东小家官方图标（Home Assistant 2026.3+）
- [ ] 灯光 / 开关 / 窗帘 / 媒体播放器实体已生成
- [ ] 空调、取暖器生成温控实体；风扇、净化器、烟机生成风扇实体；
      热水器生成热水器实体
- [ ] 其余品类生成传感器 / 二元传感器 / 下拉选择 / 数值 / 按钮等辅助实体
- [ ] 实体 `unique_id` 形如 `jd_home_<kind>_<did>[_<siid>]`

## 5. 功能验证清单

### 灯光

- [ ] 开 / 关
- [ ] 亮度调节
- [ ] 色温调节（支持的型号）

### 开关

- [ ] 每个按键独立控制（1 / 2 / 3 键型号）
- [ ] 状态回读正确

### 窗帘

- [ ] 打开 / 关闭 / 停止
- [ ] 位置百分比设置与回读

### 温控（空调 / 取暖器）

- [ ] 开关机，模式（自动 / 制冷 / 除湿 / 送风 / 制热）切换正确
- [ ] 目标温度设置与回读正确，步长为 1 ℃
- [ ] 风速档位切换正确（支持的型号）

### 风扇（风扇 / 净化器 / 消毒机 / 烟机）

- [ ] 开关机；风速百分比或预设档位切换正确
- [ ] 烟机通过独立的风速服务控制，照明实体独立可用

### 热水器

- [ ] 开关机、目标温度设置与回读
- [ ] 工作模式（速热 / 节能等）切换正确

### 传感器与辅助实体

- [ ] 温度、湿度、PM2.5、滤芯寿命等传感器数值正确
- [ ] 可写枚举以「下拉选择」出现，可写数值范围以「数值」出现
- [ ] 零参数动作以「按钮」出现，点击后设备有响应

### 媒体播放器

- [ ] 调用 `media_player.play_media` 后设备有响应（中控屏「说话」）

  开发者工具 → 动作 / 服务 → `media_player.play_media`：

  ```yaml
  action: media_player.play_media
  target:
    entity_id: media_player.xxx
  data:
    media_content_type: music
    media_content_id: http://example.com/test.mp3
  ```

## 6. 网关版本专项验证

媒体播放器对应两个型号：`jdzhp01qs`、`jdzhp02qs`，每个型号又存在
v1（`...:1`）与 v2（`...:2`）两个设备版本：

- [ ] v2 中控屏：播放正常，日志无 `AttributeError`
- [ ] v1 中控屏：播放正常（走 `service_voice()` 接口），日志无异常

日志过滤：

```bash
grep -iE "jd_home|jd_xiot_device_controller|jd_xiot_core" <config>/home-assistant.log
```

## 7. 选项与持久化

- [ ] 集成卡片 → **配置**，修改设备选择后保存，集成自动重载，实体同步增减
- [ ] 重启 Home Assistant 后实体仍在，不会重复创建设备
- [ ] 重复添加同一中控屏时提示「已配置」（`already_configured`）

## 8. 异常与边界

- [ ] 填写错误 IP 时给出明确错误提示，集成不崩溃
- [ ] 中控屏离线时实体变为不可用，恢复后自动可用
- [ ] 不支持的设备型号被忽略，且日志有说明

## 9. 日志与排查

- 常见原因：
  - Home Assistant 无法访问 PyPI，导致依赖安装失败
  - 中控屏 IP 错误或 8080 端口不通
  - 设备型号不在支持列表
- 检查依赖版本（容器内执行）：

  ```bash
  docker exec ha-test pip show jd-xiot-core jd-xiot-device-controller
  ```

  应满足 `jd-xiot-core>=0.0.16`、`jd-xiot-device-controller>=0.1.3`

- 修改代码后不生效：重启 Home Assistant，并确认 `custom_components/jd_home/`
  下没有残留的 `__pycache__`

## 10. 清理

1. 设置 → 设备与服务 → JingDong Home → 删除集成
2. 删除 `custom_components/jd_home/` 目录（含 `__pycache__`）
3. 重启 Home Assistant
4. 如使用本指南的 Docker 实例：`docker rm -f ha-test && rm -rf ~/ha-test`

## 参考

- 仓库：<https://github.com/jxiot/jd_home>
- 发布页：<https://github.com/jxiot/jd_home/releases>
- Home Assistant 官方安装页：<https://www.home-assistant.io/installation/>
- 使用文档：[README.md](README.md)

---

## English

Manual test guide for installing and verifying the `jd_home` integration in
Home Assistant. A clean or dedicated Home Assistant instance is recommended so
that dependency installation and first-time setup are both exercised.

### Install Home Assistant

Home Assistant **2024.6+** is required (brand icon display requires 2026.3+).
Choose one of:

- **Home Assistant OS (recommended)**: download the image for your hardware from
  <https://www.home-assistant.io/installation/>, flash it, boot and complete
  onboarding at `http://homeassistant.local:8123`. Access `/config` through the
  Samba, SSH or File Editor add-on.
- **Docker (fastest for testing)**:

  ```bash
  mkdir -p ~/ha-test/config
  docker run -d --name ha-test --restart unless-stopped --stop-timeout 30 \
    -v ~/ha-test/config:/config -p 8123:8123 \
    homeassistant/home-assistant:stable
  ```

  Open <http://localhost:8123>; the config directory is `~/ha-test/config`.

- **Core (Python venv, advanced)**: create a venv, `pip install homeassistant`,
  then run `hass --config ~/ha-test/config`.

### Prerequisites

- Home Assistant and the central control screen on the **same LAN**
- The screen's device API is reachable:
  `http://<screen-ip>:8080/device/v1/devices`
- Home Assistant can reach **PyPI** (dependencies are installed on first start)
- The device model is listed in the [README](README_EN.md#supported-devices)

### Install the integration

- **Manual (recommended)**: download `jd_home.zip` from the
  [latest release](https://github.com/jxiot/jd_home/releases), extract it and
  copy the `jd_home/` folder into `<config>/custom_components/`, then restart
  Home Assistant.
- **Marketplace (built in since Home Assistant 2026.11)**: go to
  **Settings → Marketplace**, accept the warning, open the `⋮` menu →
  **Add from link**, enter `https://github.com/jxiot/jd_home` (type
  **Integration** if asked), connect GitHub via
  <https://github.com/login/device> when prompted, then open
  **JingDong Home** and select **Install**. Restart Home Assistant afterwards.
- **HACS (only Home Assistant < 2026.11)**: HACS was replaced by the built-in
  Marketplace and can no longer be installed on 2026.11+. On older versions,
  add `https://github.com/jxiot/jd_home` as a custom repository
  (category **Integration**), download `v0.2.0` and restart.

### First-time setup

1. **Settings → Devices & Services → Add Integration**
2. Search **JingDong Home**
3. Enter the central screen's IP address
4. Select the devices to add and submit

### Verification checklist

- [ ] Integration card appears and loads without errors
- [ ] Devices appear in the device registry; official brand icon on 2026.3+
- [ ] Lights: on/off, brightness, color temperature (supported models)
- [ ] Switches: each button works independently, state reads back correctly
- [ ] Covers: open/close/stop, position set and read back
- [ ] Climate: on/off, HVAC modes, target temperature and fan speed
- [ ] Fans: on/off, percentage or preset modes (hood fan uses its own service)
- [ ] Water heaters: on/off, target temperature and operation mode
- [ ] Sensors and auxiliary entities: values, selects, numbers and buttons work
- [ ] Media player responds to `media_player.play_media` on both gateway
      versions (v1 `...:1` and v2 `...:2`)
- [ ] Options flow re-selects devices and reloads the integration
- [ ] Entities persist across a Home Assistant restart with no duplicates
- [ ] Wrong IP shows an error without crashing

### Troubleshooting

- Check logs for `jd_home`, `jd_xiot_device_controller`, `jd_xiot_core`
- Verify dependency versions: `pip show jd-xiot-core jd-xiot-device-controller`
- Ensure no stale `__pycache__` under `custom_components/jd_home/`
