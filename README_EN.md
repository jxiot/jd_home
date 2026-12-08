[简体中文](README.md) | **English**

> 📖 Online docs: <https://jxiot.github.io/jd_home/>

# JingDong Home for Home Assistant

A custom Home Assistant integration that connects JingDong Home smart-home
devices through the central control screen on your local network.

> The integration performs local control via the `jd-xiot-core` and
> `jd-xiot-device-controller` libraries. Home Assistant and the central
> control screen must be on the same LAN.

## Features

- Discover and add devices automatically from the central screen's IP address;
  no JingDong account required
- Supports four entity types: lights, switches, covers and media players
- Re-select which devices to sync from the integration options
- UI available in English, Simplified Chinese and Traditional Chinese

## Supported devices

| Platform | Model |
| --- | --- |
| Light | `jdznsd01sy`, `jdznsd02sy`, `jdznsd03sy`, `jdznsd04sy`, `jdzntd01sy`, `jdzntd02sy`, `jdznxtd01sy`, `jdznxtd02sy`, `jdznxtd03sy` |
| Switch | `jdzn1kg01lf`, `jdzn1kg04lf`, `jdzn2kg02lf`, `jdzn2kg05lf`, `jdzn3kg03lf`, `jdzn3kg06lf` |
| Cover | `jdzncl01dy` |
| Media Player | `jdzhp01qs`, `jdzhp02qs` |

## Installation

### Via Marketplace (built in since Home Assistant 2026.11)

1. Go to **Settings → Marketplace** and accept the warning on first use
2. Open the `⋮` menu → **Add from link**, enter
   `https://github.com/jxiot/jd_home` (choose **Integration** if asked)
3. Connect GitHub when prompted (<https://github.com/login/device>)
4. Open **JingDong Home** and select **Install**
5. Restart Home Assistant

> HACS was replaced by the built-in Marketplace in Home Assistant 2026.11;
> use the steps above on newer versions.

### Via HACS (Home Assistant < 2026.11)

1. Open HACS, click `⋮` in the top-right corner → **Custom repositories**
2. Enter `https://github.com/jxiot/jd_home` as the URL and choose
   **Integration** as the category
3. Search for **JingDong Home** in HACS and download it
4. Restart Home Assistant

> **Upgrading from 0.1.12 or earlier**: the integration folder and domain changed
> from `jd_xiot` to `jd_home`. Remove the old **JingDong Home** integration (and its
> leftover entities) under **Settings → Devices & Services**, then install this
> version and add the integration again.

### Manual installation

Download the repository (or a Release) and copy the whole
`custom_components/jd_home` directory into the `custom_components/` folder of
your Home Assistant configuration directory, then restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **JingDong Home**
3. Enter the IP address of the central control screen
4. Select the devices to add to Home Assistant and submit

To change the devices later, click **Configure** on the integration card,
re-select the devices and the integration will reload automatically.

## Dependencies

Home Assistant installs the following dependencies automatically from PyPI
when the integration is set up:

- [`jd-xiot-core`](https://pypi.org/project/jd-xiot-core/)
- [`jd-xiot-device-controller`](https://pypi.org/project/jd-xiot-device-controller/)

Your Home Assistant environment therefore needs access to PyPI.

## Troubleshooting

- **Cannot reach the central screen while adding the integration**: make sure
  the IP is correct and that the screen is on the same network as Home
  Assistant; try opening `http://<screen-ip>:8080/device/v1/devices` in a
  browser to confirm the API is reachable.
- **Dependency installation fails**: check that Home Assistant can reach PyPI
  and search the logs for `custom_components.jd_home` to see the exact error.
- **Devices do not show up**: check that the model is in the supported list
  above; you can also re-select devices in the integration options — the
  integration reloads automatically after saving.
- **Code changes have no effect**: restart Home Assistant and make sure no
  stale `__pycache__` remains under `custom_components/jd_home/`.

## Testing

See [TESTING.md](TESTING.md) for the manual installation and verification steps.

## License

This project is licensed under the terms of [LICENSE](LICENSE).
