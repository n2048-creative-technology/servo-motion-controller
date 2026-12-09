#include "SettingsStore.h"

#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <string.h>
#include <stdio.h>

void SettingsStore::generateDefaultSsid(char *out, size_t outLen) {
  uint8_t mac[6];
  WiFi.macAddress(mac);
  snprintf(out, outLen, "%s%02X%02X%02X", AP_SSID_PREFIX, mac[3], mac[4], mac[5]);
}

void SettingsStore::factoryDefaults() {
  settings_ = PersistedSettings{};
  generateDefaultSsid(settings_.apSsid, sizeof(settings_.apSsid));
  strncpy(settings_.apPassword, AP_DEFAULT_PASSWORD, sizeof(settings_.apPassword) - 1);
  settings_.autostartPatternX = PatternParams{};
  settings_.autostartPatternY = PatternParams{};

  // Derive a default node id from the MAC so freshly-flashed boards don't all
  // collide on id 1 before the user assigns one in Settings.
  uint8_t mac[6];
  WiFi.macAddress(mac);
  uint8_t range = NET_NODE_ID_MAX - NET_NODE_ID_MIN + 1;
  settings_.nodeId = NET_NODE_ID_MIN + (mac[5] % range);
}

void SettingsStore::load() {
  Preferences prefs;
  prefs.begin(NVS_NAMESPACE, /*readOnly=*/true);
  PersistedSettings loaded;
  size_t got = prefs.getBytes(NVS_KEY, &loaded, sizeof(loaded));
  prefs.end();

  if (got == sizeof(loaded) && loaded.magic == SETTINGS_MAGIC && loaded.version == SETTINGS_VERSION) {
    settings_ = loaded;
    // Defensive null-termination in case of a corrupted blob.
    settings_.apSsid[sizeof(settings_.apSsid) - 1] = '\0';
    settings_.apPassword[sizeof(settings_.apPassword) - 1] = '\0';
  } else {
    factoryDefaults();
    save();
  }

  // Always runs last, whether the block above did a normal load or a
  // version-mismatch factory reset: puts the persisted SSID/password/
  // network mode/node id back regardless, since those live independently of
  // SETTINGS_VERSION. See Config.h's NET_IDENTITY_NVS_KEY comment.
  loadNetworkIdentity();

  applyEnvOverrides();
}

void SettingsStore::applyEnvOverrides() {
#ifdef SMC_CFG_HASH
  Preferences prefs;
#if !(defined(SMC_FORCE) && SMC_FORCE)
  prefs.begin(NVS_NAMESPACE, /*readOnly=*/true);
  const uint32_t applied = prefs.getUInt(ENV_CFG_HASH_NVS_KEY, 0);
  prefs.end();
  if (applied == SMC_CFG_HASH) {
    Serial.printf("[SELFTEST] env config %08x already applied\n", static_cast<unsigned>(SMC_CFG_HASH));
    return;
  }
#endif

  PersistedSettings &s = settings_;
#ifdef SMC_MODE
  s.networkMode = static_cast<OperatingMode>(SMC_MODE);
#endif
#ifdef SMC_NAME
  strncpy(s.apSsid, SMC_NAME, sizeof(s.apSsid) - 1);
  s.apSsid[sizeof(s.apSsid) - 1] = '\0';
#endif
#ifdef SMC_AP_PASSWORD
  strncpy(s.apPassword, SMC_AP_PASSWORD, sizeof(s.apPassword) - 1);
  s.apPassword[sizeof(s.apPassword) - 1] = '\0';
#endif
#ifdef SMC_NODE_ID
  s.nodeId = clampValue<int>(SMC_NODE_ID, NET_NODE_ID_MIN, NET_NODE_ID_MAX);
#endif
#ifdef SMC_RELAY_ACTIVE_LOW
  s.relayActiveLow = SMC_RELAY_ACTIVE_LOW;
#endif
#ifdef SMC_AUTOSTART
  s.autostartTarget = static_cast<AutostartTarget>(SMC_AUTOSTART);
  s.autostartEnabled = s.autostartTarget != AutostartTarget::NONE;
#endif
#ifdef SMC_AUTOSTART_SEQUENCE
  strncpy(s.autostartSequenceName, SMC_AUTOSTART_SEQUENCE, sizeof(s.autostartSequenceName) - 1);
  s.autostartSequenceName[sizeof(s.autostartSequenceName) - 1] = '\0';
#endif

  // Per-axis servo calibration / motion limits and autostart pattern.

#ifdef SMC_X_MIN_US
  s.servoX.minUs = SMC_X_MIN_US;
#endif
#ifdef SMC_X_MAX_US
  s.servoX.maxUs = SMC_X_MAX_US;
#endif
#ifdef SMC_X_MIN_ANGLE
  s.servoX.minAngle = SMC_X_MIN_ANGLE;
#endif
#ifdef SMC_X_MAX_ANGLE
  s.servoX.maxAngle = SMC_X_MAX_ANGLE;
#endif
#ifdef SMC_X_CENTER_ANGLE
  s.servoX.centerAngle = SMC_X_CENTER_ANGLE;
#endif
#ifdef SMC_X_INVERT
  s.servoX.invert = SMC_X_INVERT;
#endif
#ifdef SMC_X_PATTERN
  s.autostartPatternX.type = static_cast<PatternType>(SMC_X_PATTERN);
#endif
#ifdef SMC_X_PERIOD_MS
  s.autostartPatternX.periodMs = SMC_X_PERIOD_MS;
#endif
#ifdef SMC_X_AMPLITUDE
  s.autostartPatternX.amplitudeDeg = SMC_X_AMPLITUDE;
#endif
#ifdef SMC_X_OFFSET
  s.autostartPatternX.offsetDeg = SMC_X_OFFSET;
#endif
#ifdef SMC_X_DUTY_PCT
  s.autostartPatternX.dutyPct = SMC_X_DUTY_PCT;
#endif
#ifdef SMC_X_RISE_PCT
  s.autostartPatternX.risePct = SMC_X_RISE_PCT;
#endif
#ifdef SMC_X_HOLD_PCT
  s.autostartPatternX.holdPct = SMC_X_HOLD_PCT;
#endif
#ifdef SMC_X_FALL_PCT
  s.autostartPatternX.fallPct = SMC_X_FALL_PCT;
#endif
#ifdef SMC_X_RAND_MIN_INTERVAL_MS
  s.autostartPatternX.randMinIntervalMs = SMC_X_RAND_MIN_INTERVAL_MS;
#endif
#ifdef SMC_X_RAND_MAX_INTERVAL_MS
  s.autostartPatternX.randMaxIntervalMs = SMC_X_RAND_MAX_INTERVAL_MS;
#endif
#ifdef SMC_X_RAND_MAX_SPEED
  s.autostartPatternX.randMaxSpeedDps = SMC_X_RAND_MAX_SPEED;
#endif
#ifdef SMC_Y_MIN_US
  s.servoY.minUs = SMC_Y_MIN_US;
#endif
#ifdef SMC_Y_MAX_US
  s.servoY.maxUs = SMC_Y_MAX_US;
#endif
#ifdef SMC_Y_MIN_ANGLE
  s.servoY.minAngle = SMC_Y_MIN_ANGLE;
#endif
#ifdef SMC_Y_MAX_ANGLE
  s.servoY.maxAngle = SMC_Y_MAX_ANGLE;
#endif
#ifdef SMC_Y_CENTER_ANGLE
  s.servoY.centerAngle = SMC_Y_CENTER_ANGLE;
#endif
#ifdef SMC_Y_INVERT
  s.servoY.invert = SMC_Y_INVERT;
#endif
#ifdef SMC_Y_PATTERN
  s.autostartPatternY.type = static_cast<PatternType>(SMC_Y_PATTERN);
#endif
#ifdef SMC_Y_PERIOD_MS
  s.autostartPatternY.periodMs = SMC_Y_PERIOD_MS;
#endif
#ifdef SMC_Y_AMPLITUDE
  s.autostartPatternY.amplitudeDeg = SMC_Y_AMPLITUDE;
#endif
#ifdef SMC_Y_OFFSET
  s.autostartPatternY.offsetDeg = SMC_Y_OFFSET;
#endif
#ifdef SMC_Y_DUTY_PCT
  s.autostartPatternY.dutyPct = SMC_Y_DUTY_PCT;
#endif
#ifdef SMC_Y_RISE_PCT
  s.autostartPatternY.risePct = SMC_Y_RISE_PCT;
#endif
#ifdef SMC_Y_HOLD_PCT
  s.autostartPatternY.holdPct = SMC_Y_HOLD_PCT;
#endif
#ifdef SMC_Y_FALL_PCT
  s.autostartPatternY.fallPct = SMC_Y_FALL_PCT;
#endif
#ifdef SMC_Y_RAND_MIN_INTERVAL_MS
  s.autostartPatternY.randMinIntervalMs = SMC_Y_RAND_MIN_INTERVAL_MS;
#endif
#ifdef SMC_Y_RAND_MAX_INTERVAL_MS
  s.autostartPatternY.randMaxIntervalMs = SMC_Y_RAND_MAX_INTERVAL_MS;
#endif
#ifdef SMC_Y_RAND_MAX_SPEED
  s.autostartPatternY.randMaxSpeedDps = SMC_Y_RAND_MAX_SPEED;
#endif

  // Keep calibration self-consistent whatever combination was set.
  for (ServoCalibration *cal : {&s.servoX, &s.servoY}) {
    if (cal->minUs > cal->maxUs) {
      const uint16_t t = cal->minUs;
      cal->minUs = cal->maxUs;
      cal->maxUs = t;
    }
    if (cal->minAngle > cal->maxAngle) {
      const float t = cal->minAngle;
      cal->minAngle = cal->maxAngle;
      cal->maxAngle = t;
    }
    cal->centerAngle = clampValue(cal->centerAngle, cal->minAngle, cal->maxAngle);
  }

  save();
  prefs.begin(NVS_NAMESPACE, /*readOnly=*/false);
  prefs.putUInt(ENV_CFG_HASH_NVS_KEY, SMC_CFG_HASH);
  prefs.end();
  Serial.printf("[SELFTEST] env config %08x applied\n", static_cast<unsigned>(SMC_CFG_HASH));
#endif
}

void SettingsStore::save() {
  Preferences prefs;
  prefs.begin(NVS_NAMESPACE, /*readOnly=*/false);
  prefs.putBytes(NVS_KEY, &settings_, sizeof(settings_));
  prefs.end();
  saveNetworkIdentity();
}

void SettingsStore::loadNetworkIdentity() {
  struct NetworkIdentity {
    uint32_t magic = 0;
    char apSsid[33] = {0};
    char apPassword[65] = {0};
    OperatingMode networkMode = OperatingMode::STANDALONE;
    uint8_t nodeId = NET_NODE_ID_MIN;
  };

  Preferences prefs;
  prefs.begin(NVS_NAMESPACE, /*readOnly=*/true);
  NetworkIdentity id;
  size_t got = prefs.getBytes(NET_IDENTITY_NVS_KEY, &id, sizeof(id));
  prefs.end();

  if (got == sizeof(id) && id.magic == NET_IDENTITY_MAGIC) {
    strncpy(settings_.apSsid, id.apSsid, sizeof(settings_.apSsid) - 1);
    settings_.apSsid[sizeof(settings_.apSsid) - 1] = '\0';
    strncpy(settings_.apPassword, id.apPassword, sizeof(settings_.apPassword) - 1);
    settings_.apPassword[sizeof(settings_.apPassword) - 1] = '\0';
    settings_.networkMode = id.networkMode;
    settings_.nodeId = id.nodeId;
  } else {
    // No identity saved under this key yet (a board's first boot on
    // firmware that has this fix, or a genuinely first-ever boot) — seed it
    // from whatever settings_ already holds so it exists from here on.
    saveNetworkIdentity();
  }
}

void SettingsStore::saveNetworkIdentity() {
  struct NetworkIdentity {
    uint32_t magic = NET_IDENTITY_MAGIC;
    char apSsid[33] = {0};
    char apPassword[65] = {0};
    OperatingMode networkMode = OperatingMode::STANDALONE;
    uint8_t nodeId = NET_NODE_ID_MIN;
  };

  NetworkIdentity id;
  strncpy(id.apSsid, settings_.apSsid, sizeof(id.apSsid) - 1);
  strncpy(id.apPassword, settings_.apPassword, sizeof(id.apPassword) - 1);
  id.networkMode = settings_.networkMode;
  id.nodeId = settings_.nodeId;

  Preferences prefs;
  prefs.begin(NVS_NAMESPACE, /*readOnly=*/false);
  prefs.putBytes(NET_IDENTITY_NVS_KEY, &id, sizeof(id));
  prefs.end();
}
