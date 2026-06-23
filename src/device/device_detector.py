"""
Auto-detect the first connected Android device or emulator via adb.

Returns a partial caps dict  {"deviceName": ..., "platformVersion": ...}
that is merged into DESIRED_CAPS at connect-time.

Requirements:
  - adb must be on PATH  (Android SDK Platform Tools)
  - At least one device/emulator must be online
"""

import logging
import subprocess

logger = logging.getLogger(__name__)

import os

_ADB_TIMEOUT = 10  # seconds per adb call
_RESOLVED_ADB_PATH = None


def _resolve_adb_path() -> str:
    global _RESOLVED_ADB_PATH
    if _RESOLVED_ADB_PATH is not None:
        return _RESOLVED_ADB_PATH

    # Attempt to locate adb dynamically
    local_appdata = os.environ.get("LOCALAPPDATA", "")
    user_profile = os.environ.get("USERPROFILE", "")

    possible_paths = [
        r"C:\Program Files (x86)\platform-tools\adb.exe",
        r"C:\Program Files\platform-tools\adb.exe",
    ]
    if local_appdata:
        possible_paths.append(os.path.join(local_appdata, "Android", "sdk", "platform-tools", "adb.exe"))
    if user_profile:
        possible_paths.append(os.path.join(user_profile, "AppData", "Local", "Android", "sdk", "platform-tools", "adb.exe"))


    # Hydrate virtual file system namespace if under Windows AppData
    for path in possible_paths:
        parent = os.path.dirname(path)
        # e.g., C:\Users\sinha\AppData\Local\Android\sdk
        local_dir = os.path.dirname(parent)
        # C:\Users\sinha\AppData\Local\Android
        android_dir = os.path.dirname(local_dir) if local_dir else None
        
        if android_dir and os.path.exists(os.path.dirname(android_dir)):
            for r, d, fs in os.walk(os.path.dirname(android_dir)):
                if "adb.exe" in fs:
                    _RESOLVED_ADB_PATH = os.path.join(r, "adb.exe")
                    logger.info("Auto-located adb via filesystem hydration: %s", _RESOLVED_ADB_PATH)
                    return _RESOLVED_ADB_PATH

        if os.path.isfile(path):
            _RESOLVED_ADB_PATH = path
            logger.info("Found adb at default path: %s", _RESOLVED_ADB_PATH)
            return _RESOLVED_ADB_PATH

    # Fallback to PATH
    _RESOLVED_ADB_PATH = "adb"
    return _RESOLVED_ADB_PATH


def _adb(*args: str) -> str:
    """Run an adb command and return stdout (stripped)."""
    adb_cmd = _resolve_adb_path()
    result = subprocess.run(
        [adb_cmd, *args],
        capture_output=True,
        text=True,
        timeout=_ADB_TIMEOUT,
    )
    return result.stdout.strip()



def list_devices() -> list[dict]:
    """
    Return a list of all online devices.
    Each entry: {"serial": str, "model": str, "android": str}
    """
    raw = _adb("devices")
    serials = []
    for line in raw.splitlines()[1:]:          # skip "List of devices attached"
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])

    devices = []
    for serial in serials:
        android = _adb("-s", serial, "shell", "getprop", "ro.build.version.release")
        model   = _adb("-s", serial, "shell", "getprop", "ro.product.model")
        devices.append({"serial": serial, "model": model, "android": android})

    return devices


def detect_device(prefer_serial: str | None = None) -> dict:
    """
    Auto-detect a connected device and return Appium cap overrides.

    prefer_serial: if given, use that device; otherwise use the first found.
    Returns {} when nothing is found or adb is unavailable (caller falls back
    to env-var / config values).
    """
    try:
        devices = list_devices()

        if not devices:
            logger.warning(
                "adb: no online Android devices found. "
                "Make sure a device is connected and USB debugging is on."
            )
            return {}

        # Pick preferred serial or first available
        device = next(
            (d for d in devices if d["serial"] == prefer_serial),
            devices[0],
        )

        if len(devices) > 1:
            serials = [d["serial"] for d in devices]
            logger.info(
                "Multiple devices: %s — using %s", serials, device["serial"]
            )

        logger.info(
            "Auto-detected — serial: %s | model: %s | Android: %s",
            device["serial"], device["model"], device["android"],
        )

        return {
            "deviceName":      device["serial"],
            "platformVersion": device["android"],
        }

    except FileNotFoundError:
        logger.error(
            "adb not found in PATH. Install Android SDK Platform Tools "
            "and add the platform-tools directory to PATH."
        )
        return {}
    except subprocess.TimeoutExpired:
        logger.error("adb timed out during device detection.")
        return {}
    except Exception as exc:
        logger.error("Device detection failed: %s", exc)
        return {}
