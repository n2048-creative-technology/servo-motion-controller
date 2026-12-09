# Build-time configuration via environment variables

Every setting a board normally gets from its web UI's **Settings** tab can be
baked into the firmware at build time from `SMC_*` environment variables. That
covers its role, name, node id, AP credentials, servo calibration and motion
limits, relay polarity and autostart.

```bash
cd firmware
SMC_MODE=master SMC_NAME=Rig-Master pio run -e seeed_xiao_esp32c3 -t upload --upload-port /dev/ttyACM0
SMC_MODE=node SMC_NODE_ID=1 SMC_NAME=Rig-Node-1 pio run -e seeed_xiao_esp32c3 -t upload --upload-port /dev/ttyACM1
```

Or keep one dotenv file per board and point `SMC_ENV_FILE` at it (see
`firmware/config/master.env` and `firmware/config/node.env`):

```bash
SMC_ENV_FILE=config/master.env pio run -e seeed_xiao_esp32c3 -t upload --upload-port /dev/ttyACM0
SMC_ENV_FILE=config/node.env   pio run -e seeed_xiao_esp32c3 -t upload --upload-port /dev/ttyACM1
```

Sources, from lowest to highest priority:

1. Firmware defaults, or whatever the board already has stored in NVS.
2. The dotenv file `$SMC_ENV_FILE`, or `firmware/.env` if that's unset. `firmware/.env` is gitignored.
3. `SMC_*` variables in the process environment.

Unset variables leave that setting alone. `scripts/env_config.py` validates
every value and stops the build on a bad one, such as a 5-character password
or an unknown mode.

## When the values are applied

On boot, the firmware copies the baked-in values into NVS, but only the first
time it boots a given configuration. A hash of the configuration is stored as
NVS key `envhash` to track this. After that first boot, changes made in the web
UI persist across reboots until you flash a build with a *different* `SMC_*`
configuration. Set `SMC_FORCE=1` to re-apply the baked-in values on every boot.
The web UI's edits to those fields then last only until the next reset.

The serial log shows `[SELFTEST] env config <hash> applied` (or
`already applied`).

## Variables

| Variable | Values | Meaning |
|---|---|---|
| `SMC_MODE` | `standalone` / `node` / `master` | Operating role |
| `SMC_NAME` | 1–32 chars | WiFi AP SSID (the board's name) |
| `SMC_AP_PASSWORD` | 8–63 chars, or empty | AP password (empty = open AP) |
| `SMC_NODE_ID` | 1–250 | Node id the Master addresses |
| `SMC_WIFI_CHANNEL` | 1–13 | AP + ESP-NOW channel. **Must be identical on the Master and all Nodes.** Compile-time only. |
| `SMC_RELAY_ACTIVE_LOW` | bool | Relay (D7) polarity |
| `SMC_AUTOSTART` | `none` / `pattern` / `sequence` | What a Node/standalone board runs on power-up |
| `SMC_AUTOSTART_SEQUENCE` | ≤23 chars | Saved sequence to loop when `SMC_AUTOSTART=sequence` |
| `SMC_FORCE` | bool | Re-apply on every boot (see above) |

Per axis, with `<A>` = `X` (pan, D10) or `Y` (tilt, D3):

| Variable | Meaning |
|---|---|
| `SMC_<A>_MIN_US`, `SMC_<A>_MAX_US` | Servo pulse range (µs) |
| `SMC_<A>_MIN_ANGLE`, `SMC_<A>_MAX_ANGLE` | Motion limits (deg). Nothing commands the servo outside them. |
| `SMC_<A>_CENTER_ANGLE` | Boot / home position (clamped into the limits) |
| `SMC_<A>_INVERT` | Reverse direction |
| `SMC_<A>_PATTERN` | `sine` / `square` / `triangle` / `sawtooth` / `trapezoid` / `random` |
| `SMC_<A>_PERIOD_MS`, `SMC_<A>_AMPLITUDE`, `SMC_<A>_OFFSET` | Pattern shape |
| `SMC_<A>_DUTY_PCT` | SQUARE duty |
| `SMC_<A>_RISE_PCT`, `SMC_<A>_HOLD_PCT`, `SMC_<A>_FALL_PCT` | TRAPEZOID shape |
| `SMC_<A>_RAND_MIN_INTERVAL_MS`, `SMC_<A>_RAND_MAX_INTERVAL_MS`, `SMC_<A>_RAND_MAX_SPEED` | RANDOM dwell and speed limit (deg/s) |

Bool values accept `1/0`, `true/false`, `yes/no` and `on/off`.
