"""PlatformIO pre-build script: turn SMC_* environment variables into build flags.

Every setting a board normally gets from its web UI's Settings tab (network
mode, node id, AP name/password, servo calibration / motion limits, relay
polarity, autostart pattern/sequence) can instead be baked in at build time:

    SMC_MODE=master SMC_NAME=Rig-Master pio run -e seeed_xiao_esp32c3 -t upload

Values come from the process environment first, then from an optional dotenv
file (SMC_ENV_FILE, default firmware/.env). Anything left unset keeps the
firmware's normal default / whatever the board already has stored in NVS.

The firmware applies the baked-in values to NVS on the first boot after a
flash whose configuration differs from the last one applied (tracked by a
hash, SMC_CFG_HASH), so later changes made in the web UI survive reboots
until the next flash with a different configuration. Set SMC_FORCE=1 to
re-apply the baked-in values on every boot instead.

See docs/env-config.md for the full variable list.
"""

import hashlib
import os
import re

Import("env")  # noqa: F821  (provided by PlatformIO/SCons)

PROJECT_DIR = env.subst("$PROJECT_DIR")  # noqa: F821

MODES = {"standalone": 0, "node": 1, "master": 2}
AUTOSTART_TARGETS = {"none": 0, "pattern": 1, "sequence": 2}
PATTERN_TYPES = {"sine": 0, "square": 1, "triangle": 2, "sawtooth": 3, "trapezoid": 4, "random": 5}

# name -> kind. Kinds: str, int, float, bool, or a dict of enum names.
VARS = {
    "SMC_MODE": MODES,
    "SMC_NAME": "str",            # WiFi AP SSID (the board's name on the network)
    "SMC_AP_PASSWORD": "str",     # >= 8 chars, or empty for an open AP
    "SMC_NODE_ID": "int",
    "SMC_WIFI_CHANNEL": "int",    # AP + ESP-NOW channel; must match on Master and Nodes
    "SMC_RELAY_ACTIVE_LOW": "bool",
    "SMC_AUTOSTART": AUTOSTART_TARGETS,
    "SMC_AUTOSTART_SEQUENCE": "str",
    "SMC_FORCE": "bool",
}
for axis in ("X", "Y"):
    VARS.update({
        f"SMC_{axis}_MIN_US": "int",
        f"SMC_{axis}_MAX_US": "int",
        f"SMC_{axis}_MIN_ANGLE": "float",
        f"SMC_{axis}_MAX_ANGLE": "float",
        f"SMC_{axis}_CENTER_ANGLE": "float",
        f"SMC_{axis}_INVERT": "bool",
        f"SMC_{axis}_PATTERN": PATTERN_TYPES,
        f"SMC_{axis}_PERIOD_MS": "int",
        f"SMC_{axis}_AMPLITUDE": "float",
        f"SMC_{axis}_OFFSET": "float",
        f"SMC_{axis}_DUTY_PCT": "float",
        f"SMC_{axis}_RISE_PCT": "float",
        f"SMC_{axis}_HOLD_PCT": "float",
        f"SMC_{axis}_FALL_PCT": "float",
        f"SMC_{axis}_RAND_MIN_INTERVAL_MS": "int",
        f"SMC_{axis}_RAND_MAX_INTERVAL_MS": "int",
        f"SMC_{axis}_RAND_MAX_SPEED": "float",
    })


def read_dotenv(path):
    values = {}
    if not os.path.isfile(path):
        return values
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:]
            key, sep, value = line.partition("=")
            if not sep:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            values[key.strip()] = value
    return values


def fail(msg):
    print(f"\n*** env_config: {msg}\n")
    env.Exit(1)  # noqa: F821


def convert(name, kind, raw):
    raw = raw.strip() if kind != "str" else raw
    if isinstance(kind, dict):
        key = raw.lower()
        if key not in kind:
            fail(f"{name}={raw!r} must be one of: {', '.join(kind)}")
        return str(kind[key])
    if kind == "int":
        if not re.fullmatch(r"-?\d+", raw):
            fail(f"{name}={raw!r} is not an integer")
        return raw
    if kind == "float":
        try:
            float(raw)
        except ValueError:
            fail(f"{name}={raw!r} is not a number")
        return f"{float(raw)!r}f"
    if kind == "bool":
        low = raw.lower()
        if low in ("1", "true", "yes", "on"):
            return "1"
        if low in ("0", "false", "no", "off"):
            return "0"
        fail(f"{name}={raw!r} is not a boolean (1/0/true/false)")
    # str: a C string literal (written into a header, so no shell quoting)
    out = '"'
    for ch in raw:
        if ch in '"\\':
            out += "\\" + ch
        elif 32 <= ord(ch) < 127:
            out += ch
        else:
            out += "".join(f"\\{b:03o}" for b in ch.encode("utf-8"))
    return out + '"'


env_file = os.environ.get("SMC_ENV_FILE", os.path.join(PROJECT_DIR, ".env"))
source = read_dotenv(env_file)
source.update({k: v for k, v in os.environ.items() if k.startswith("SMC_")})

unknown = sorted(k for k in source if k.startswith("SMC_") and k not in VARS and k != "SMC_ENV_FILE")
if unknown:
    print(f"env_config: warning, ignoring unknown variables: {', '.join(unknown)}")

defines = []
for name, kind in VARS.items():
    if name in source:
        defines.append((name, convert(name, kind, source[name])))

# Sanity checks that would otherwise only show up as a silently-ignored value
# on the board.
if "SMC_NAME" in source and not (1 <= len(source["SMC_NAME"]) <= 32):
    fail("SMC_NAME must be 1-32 characters")
pw = source.get("SMC_AP_PASSWORD")
if pw is not None and pw != "" and not (8 <= len(pw) <= 63):
    fail("SMC_AP_PASSWORD must be 8-63 characters (or empty for an open AP)")
if "SMC_NODE_ID" in source and not (1 <= int(source["SMC_NODE_ID"] or 0) <= 250):
    fail("SMC_NODE_ID must be 1-250")
if "SMC_WIFI_CHANNEL" in source and not (1 <= int(source["SMC_WIFI_CHANNEL"] or 0) <= 13):
    fail("SMC_WIFI_CHANNEL must be 1-13")
if "SMC_AUTOSTART_SEQUENCE" in source and len(source["SMC_AUTOSTART_SEQUENCE"]) > 23:
    fail("SMC_AUTOSTART_SEQUENCE must be at most 23 characters")

if defines:
    digest = hashlib.sha1(repr(sorted(defines)).encode()).hexdigest()[:8]
    defines.append(("SMC_CFG_HASH", f"0x{digest}u"))
    shown = []
    for k, v in defines:
        shown.append(f"{k}=***" if k == "SMC_AP_PASSWORD" else f"{k}={v}")
    print("env_config: " + ", ".join(shown))
else:
    print("env_config: no SMC_* variables set, using firmware defaults")

# Written as a header in this environment's build dir rather than passed as
# -D flags: SSIDs/passwords may contain spaces or quotes, which don't survive
# the compiler command line. Rewritten only when it changes, so an unchanged
# configuration doesn't force a full rebuild.
gen_dir = os.path.join(env.subst("$BUILD_DIR"), "smc_env")  # noqa: F821
os.makedirs(gen_dir, exist_ok=True)
header = "// Generated by scripts/env_config.py from SMC_* variables. Do not edit.\n#pragma once\n"
header += "".join(f"#define {k} {v}\n" for k, v in defines)
header_path = os.path.join(gen_dir, "SmcEnvConfig.h")
old = open(header_path, encoding="utf-8").read() if os.path.isfile(header_path) else None
if old != header:
    with open(header_path, "w", encoding="utf-8") as fh:
        fh.write(header)
env.Append(CPPPATH=[gen_dir])  # noqa: F821
