**简体中文** | [English](#english)

# JingDong XIoT 人工测试指南

用于在 Home Assistant 中安装并人工验证 `jd_xiot` 集成。
建议使用干净的 Home Assistant 实例，以便同时验证依赖安装与首次配置。

## 1. 前置条件

- Home Assistant **2024.6+**（显示品牌图标需要 2026.3+，功能本身不受影响）
- Home Assistant 与中控屏处于**同一局域网**
- 浏览器能打开 `http://<中控屏IP>:8080/device/v1/devices` 并返回 JSON
- Home Assistant 所在环境可以访问 **PyPI**（首次启动需要安装依赖）
- 设备型号在 [README](README.md#支持的设备) 的支持列表内

## 2. 搭建测试环境（可选）

已有 Home Assistant 可跳过本节。使用 Docker 快速启动一个独立实例：

```bash
mkdir -p ~/ha-test/config

docker run -d \
  --name ha-test \
  --restart unless-stopped \
  -v ~/ha-test/config:/config \
  -p 8123:8123 \
  homeassistant/home-assistant:stable
```

打开 <http://localhost:8123> 完成初始化。此后的「配置目录」即 `~/ha-test/config`。

> Home Assistant OS 用户可通过 Samba、SSH 或 File Editor 附加组件访问配置目录。

## 3. 安装

### 方式 A：手动安装（推荐，最接近发布包）

1. 下载 Release 资产并解压：

   ```bash
   curl -LO https://github.com/jxiot/jd_xiot_ha/releases/download/v0.1.11/jd_xiot.zip
   unzip jd_xiot.zip
   ```

2. 将解压出的 `jd_xiot/` 整个目录放到配置目录的 `custom_components/` 下：

   ```
   <config>/custom_components/jd_xiot/manifest.json
   ```

3. 重启 Home Assistant：

   ```bash
   docker restart ha-test
   ```

4. 查看日志，确认依赖安装成功：

   ```bash
   grep -iE "jd_xiot|jd-xiot" ~/ha-test/config/home-assistant.log
   ```

   首次启动会自动从 PyPI 安装 `jd-xiot-core` 与 `jd-xiot-device-controller`，
   通常需要几十秒。

### 方式 B：HACS

1. 打开 HACS，点击右上角 `⋮` → **自定义存储库（Custom repositories）**
2. URL 填写 `https://github.com/jxiot/jd_xiot_ha`，类别选择 **Integration**
3. 搜索 **JingDong XIoT**，下载 `v0.1.11`
4. 重启 Home Assistant

## 4. 首次配置

1. 进入 **设置 → 设备与服务 → 添加集成**
2. 搜索 **JingDong XIoT**
3. 输入中控屏 IP，提交
4. 勾选需要添加的设备，提交

检查点：

- [ ] 集成卡片「JingDong XIoT」出现且状态正常
- [ ] 设备与服务页面出现对应设备
- [ ] 设备图标为京东小家官方图标（Home Assistant 2026.3+）
- [ ] 灯光 / 开关 / 窗帘 / 媒体播放器实体已生成
- [ ] 实体 `unique_id` 形如 `jd_xiot_<did>`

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
grep -iE "jd_xiot|jd_xiot_device_controller|jd_xiot_core" ~/ha-test/config/home-assistant.log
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

- 修改代码后不生效：重启 Home Assistant，并确认 `custom_components/jd_xiot/`
  下没有残留的 `__pycache__`

## 10. 清理

1. 设置 → 设备与服务 → JingDong XIoT → 删除集成
2. 删除 `custom_components/jd_xiot/` 目录（含 `__pycache__`）
3. 重启 Home Assistant
4. 如使用本指南的 Docker 实例：`docker rm -f ha-test && rm -rf ~/ha-test`

## 参考

- 仓库：<https://github.com/jxiot/jd_xiot_ha>
- 发布页：<https://github.com/jxiot/jd_xiot_ha/releases>
- 使用文档：[README.md](README.md)

---

## English

Manual test guide for installing and verifying the `jd_xiot` integration in
Home Assistant. A clean Home Assistant instance is recommended so that
dependency installation and first-time setup are both exercised.

### Prerequisites

- Home Assistant **2024.6+** (brand icon display requires 2026.3+)
- Home Assistant and the central control screen on the **same LAN**
- The screen's device API is reachable:
  `http://<screen-ip>:8080/device/v1/devices`
- Home Assistant can reach **PyPI** (dependencies are installed on first start)
- The device model is listed in the [README](README_EN.md#supported-devices)

### Install

- **Manual (recommended)**: download `jd_xiot.zip` from the
  [latest release](https://github.com/jxiot/jd_xiot_ha/releases), extract it and
  copy the `jd_xiot/` folder into `<config>/custom_components/`, then restart
  Home Assistant.
- **HACS**: add `https://github.com/jxiot/jd_xiot_ha` as a custom repository
  (category **Integration**), download `v0.1.11` and restart.

### First-time setup

1. **Settings → Devices & Services → Add Integration**
2. Search **JingDong XIoT**
3. Enter the central screen's IP address
4. Select the devices to add and submit

### Verification checklist

- [ ] Integration card appears and loads without errors
- [ ] Devices appear in the device registry; official brand icon on 2026.3+
- [ ] Lights: on/off, brightness, color temperature (supported models)
- [ ] Switches: each button works independently, state reads back correctly
- [ ] Covers: open/close/stop, position set and read back
- [ ] Media player responds to `media_player.play_media` on both gateway
      versions (v1 `...:1` and v2 `...:2`)
- [ ] Options flow re-selects devices and reloads the integration
- [ ] Entities persist across a Home Assistant restart with no duplicates
- [ ] Wrong IP shows an error without crashing

### Troubleshooting

- Check logs for `jd_xiot`, `jd_xiot_device_controller`, `jd_xiot_core`
- Verify dependency versions: `pip show jd-xiot-core jd-xiot-device-controller`
- Ensure no stale `__pycache__` under `custom_components/jd_xiot/`
