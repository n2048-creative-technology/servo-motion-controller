# Changelog

## 2.5.0

### Added
- **Build-time configuration from environment variables.** Mode
  (`master`/`node`/`standalone`), name (AP SSID), AP password, node id,
  WiFi/ESP-NOW channel, per-axis servo calibration and motion limits, relay
  polarity and autostart can be set with `SMC_*` variables or a dotenv file
  (`SMC_ENV_FILE`, default `firmware/.env`). `firmware/scripts/env_config.py`
  validates them at build time. The firmware copies them into NVS on the first
  boot of each new configuration, or on every boot with `SMC_FORCE=1`. See
  [docs/env-config.md](docs/env-config.md).
- Role profiles `firmware/config/master.env` and `firmware/config/node.env`.
- **Names in the device list.** Nodes send their name in the ESP-NOW
  heartbeat. The Master's node list (web UI Network table and Target card,
  serial `{"cmd":"list"}`, `/api/network/nodes`, `master_gui.py`,
  `joystick_master_gui.py`) shows the Master itself first, marked `master`,
  then every Node by name.

### Changed
- `NET_PACKET_VERSION` 6 → 7, because the HELLO packet gained a `name` field.
  **The Master and all Nodes must be reflashed together.**
- `/api/network/nodes` and the serial `list` reply gain a top-level
  `master: {name, role}` object and a `name` on each node. Existing fields are
  unchanged.
- `platformio.ini` pins `espressif32@6.10.0`. Newer platform releases don't
  compile the ESP-NOW callback.
