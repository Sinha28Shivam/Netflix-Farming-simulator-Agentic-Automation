"""
Low-level Appium wrapper.
All device interactions (tap, swipe, type, screenshot) live here so the
agent layer never imports Appium directly.
"""

import base64
import logging
import time
from io import BytesIO

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from PIL import Image, ImageDraw, ImageFont
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.actions import interaction
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput

from config import (
    APPIUM_SERVER_URL,
    DESIRED_CAPS,
    FALLBACK_DEVICE_NAME,
    FALLBACK_PLATFORM_VERSION,
    MAX_SCREEN_ELEMENTS,
    SCREENSHOT_JPEG_QUALITY,
)
from .device_detector import detect_device

logger = logging.getLogger(__name__)


def is_terminal_driver_error(exc: Exception) -> bool:
    """Return True if the exception indicates the Appium session is dead or unreachable."""
    exc_str = str(exc).lower()
    return any(
        term in exc_str
        for term in (
            "session",
            "terminated",
            "not started",
            "connection",
            "refused",
            "nosuchdriver",
            "invalid session id",
            "instrumentation",
        )
    )


class AppiumController:
    def __init__(self):
        self.driver: webdriver.Remote | None = None
        self._window_size: dict | None = None  # cached once per session; phones don't resize

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def connect(self) -> None:
        self._window_size = None  # reset so fresh value is fetched after reconnect
        logger.info("Connecting to Appium at %s …", APPIUM_SERVER_URL)

        # Auto-detect device; fall back to env vars if adb is unavailable
        detected = detect_device()
        caps = {**DESIRED_CAPS}
        caps["deviceName"]      = detected.get("deviceName")      or FALLBACK_DEVICE_NAME
        caps["platformVersion"] = detected.get("platformVersion") or FALLBACK_PLATFORM_VERSION

        if not caps["deviceName"]:
            logger.warning(
                "No device detected and DEVICE_NAME not set. "
                "Appium will try the first available device."
            )
            caps.pop("deviceName", None)

        options = UiAutomator2Options()
        options.load_capabilities(caps)
        self.driver = webdriver.Remote(APPIUM_SERVER_URL, options=options)
        logger.info("Connected. Session id: %s", self.driver.session_id)
        
        # Optimize Appium driver settings for fast execution in game views
        try:
            logger.info("Optimizing Appium driver settings for fast execution...")
            self.driver.update_settings({
                "waitForIdleTimeout": 500,            # Reduce wait-for-idle from default 10s to 500ms
                "actionAcknowledgmentTimeout": 500,  # Reduce action confirmation delay
            })
            logger.info("Appium driver settings updated successfully.")
        except Exception as e:
            logger.warning("Could not optimize Appium settings: %s", e)

    def disconnect(self) -> None:
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None
            logger.info("Appium session closed.")

    # ── Screen capture ────────────────────────────────────────────────────────

    def take_screenshot(self, max_size: int = 768, draw_grid: bool = False) -> str:
        """Return current screen as base64-encoded JPEG (resized for faster API performance)."""
        try:
            raw_png = self.driver.get_screenshot_as_png()
            img = Image.open(BytesIO(raw_png)).convert("RGB")
        except Exception as exc:
            if is_terminal_driver_error(exc):
                logger.error("Appium driver session is dead. Propagating exception.")
                raise exc
            logger.warning("Failed to get screenshot via driver: %s. Using blank black fallback.", exc)
            try:
                size = self.get_window_size()
                w, h = size["width"], size["height"]
            except Exception:
                w, h = 1080, 2400
                
            # Swapping width and height if in landscape mode
            is_landscape = False
            try:
                orientation = self.driver.orientation
                is_landscape = (orientation == "LANDSCAPE")
            except Exception:
                try:
                    pkg = self.driver.current_package
                    if pkg and "com.netflix.NGP" in pkg:
                        is_landscape = True
                except Exception:
                    pass
            if is_landscape:
                real_w, real_h = max(w, h), min(w, h)
            else:
                real_w, real_h = min(w, h), max(w, h)
                
            img = Image.new("RGB", (real_w, real_h), (0, 0, 0))
            try:
                draw = ImageDraw.Draw(img)
                draw.text((real_w // 10, real_h // 2), "FLAG_SECURE Active - Screenshot Blocked", fill=(255, 255, 255))
            except Exception:
                pass
        
        # Resize to max_size while maintaining aspect ratio
        width, height = img.size
        if max(width, height) > max_size:
            if width > height:
                new_width = max_size
                new_height = int(height * (max_size / width))
            else:
                new_height = max_size
                new_width = int(width * (max_size / height))
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
        if draw_grid:
            from PIL import ImageDraw
            draw = ImageDraw.Draw(img)
            w, h = img.size
            
            # Draw vertical lines & labels (every 100 units on the 0-1000 scale)
            for i in range(1, 10):
                x = int((i / 10.0) * w)
                draw.line([(x, 0), (x, h)], fill=(120, 120, 120), width=1)
                draw.text((x + 2, 5), str(i * 100), fill=(200, 50, 50))
                
            # Draw horizontal lines & labels (every 100 units on the 0-1000 scale)
            for i in range(1, 10):
                y = int((i / 10.0) * h)
                draw.line([(0, y), (w, y)], fill=(120, 120, 120), width=1)
                draw.text((5, y + 2), str(i * 100), fill=(200, 50, 50))
            
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=SCREENSHOT_JPEG_QUALITY, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    def get_window_size(self) -> dict:
        if self._window_size is None:
            self._window_size = self.driver.get_window_size()
        return self._window_size

    # ── Tap / press ───────────────────────────────────────────────────────────

    def _to_native_coords(self, x: int, y: int) -> tuple[int, int]:
        """Convert normalized (0-1000) coordinates to native device pixels."""
        size = self.get_window_size()
        w, h = size["width"], size["height"]
        
        # Detect landscape mode and swap if width/height are reported incorrectly
        is_landscape = False
        try:
            orientation = self.driver.orientation
            is_landscape = (orientation == "LANDSCAPE")
        except Exception as e:
            logger.debug("Orientation check failed: %s", e)
            try:
                pkg = self.driver.current_package
                logger.debug("Fallback check pkg: %s", pkg)
                if pkg and "com.netflix.NGP" in pkg:
                    is_landscape = True
            except Exception as e2:
                logger.debug("Package check failed: %s", e2)
                pass
                
        if is_landscape:
            real_w = max(w, h)
            real_h = min(w, h)
        else:
            real_w = min(w, h)
            real_h = max(w, h)

        real_x = int((x / 1000.0) * real_w)
        real_y = int((y / 1000.0) * real_h)
        # Ensure we stay within screen boundaries
        real_x = max(0, min(real_x, real_w - 1))
        real_y = max(0, min(real_y, real_h - 1))
        logger.info("Scaled coordinate: normalized (%d, %d) -> native (%d, %d) on %dx%d screen (landscape=%s)", 
                    x, y, real_x, real_y, real_w, real_h, is_landscape)
        return real_x, real_y

    def _to_normalized_coords(self, x: int, y: int, w: int, h: int) -> tuple[int, int]:
        """Convert native device pixels to normalized (0-1000) coordinates."""
        norm_x = int((x / w) * 1000)
        norm_y = int((y / h) * 1000)
        return norm_x, norm_y

    # ── Tap / press ───────────────────────────────────────────────────────────

    def tap(self, x: int, y: int) -> None:
        """W3C-compliant tap gesture (Appium 2.x safe & highly reliable)."""
        real_x, real_y = self._to_native_coords(x, y)
        actions = ActionChains(self.driver)
        actions.w3c_actions = ActionBuilder(
            self.driver,
            mouse=PointerInput(interaction.POINTER_TOUCH, "touch"),
        )
        (
            actions.w3c_actions.pointer_action.move_to_location(real_x, real_y)
            .pointer_down()
            .pause(0.1)
            .pointer_up()
        )
        actions.perform()

    def tap_element_by_text(self, text: str, exact: bool = False) -> bool:
        selector = (
            f'new UiSelector().text("{text}")'
            if exact
            else f'new UiSelector().textContains("{text}")'
        )
        try:
            el = self.driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, selector)
            el.click()
            return True
        except Exception as exc:
            if is_terminal_driver_error(exc):
                raise exc
            return False

    def long_press(self, x: int, y: int, duration_ms: int = 1000) -> None:
        """W3C-compliant long press (Appium 2.x safe)."""
        real_x, real_y = self._to_native_coords(x, y)
        actions = ActionChains(self.driver)
        actions.w3c_actions = ActionBuilder(
            self.driver,
            mouse=PointerInput(interaction.POINTER_TOUCH, "touch"),
        )
        (
            actions.w3c_actions.pointer_action.move_to_location(real_x, real_y)
            .pointer_down()
            .pause(duration_ms / 1000)
            .pointer_up()
        )
        actions.perform()

    def press_back(self) -> None:
        self.driver.back()

    def press_home(self) -> None:
        self.driver.press_keycode(3)

    def press_enter(self) -> None:
        self.driver.press_keycode(66)

    # ── Text input ────────────────────────────────────────────────────────────

    def type_text(self, text: str, clear_first: bool = True) -> None:
        try:
            # Try to find a focused EditText first
            el = self.driver.find_element(
                AppiumBy.ANDROID_UIAUTOMATOR,
                "new UiSelector().focused(true).className(android.widget.EditText)",
            )
        except Exception:
            el = self.driver.switch_to.active_element

        if clear_first:
            el.clear()
        el.send_keys(text)

    # ── Gestures ─────────────────────────────────────────────────────────────

    def scroll(self, direction: str, duration_ms: int = 600) -> None:
        size = self.get_window_size()
        w, h = size["width"], size["height"]
        
        # Detect landscape mode and swap if width/height are reported incorrectly
        is_landscape = False
        try:
            orientation = self.driver.orientation
            is_landscape = (orientation == "LANDSCAPE")
        except Exception:
            try:
                pkg = self.driver.current_package
                if pkg and "com.netflix.NGP" in pkg:
                    is_landscape = True
            except Exception:
                pass
                
        if is_landscape:
            real_w = max(w, h)
            real_h = min(w, h)
        else:
            real_w = min(w, h)
            real_h = max(w, h)
            
        mid_x = real_w // 2
        mid_y = real_h // 2
        vectors = {
            "down":  (mid_x, real_h * 3 // 4, mid_x, real_h // 4),
            "up":    (mid_x, real_h // 4,     mid_x, real_h * 3 // 4),
            "right": (real_w // 4,  mid_y,   real_w * 3 // 4, mid_y),
            "left":  (real_w * 3 // 4, mid_y, real_w // 4, mid_y),
        }
        sx, sy, ex, ey = vectors[direction]
        self.driver.swipe(sx, sy, ex, ey, duration_ms)

    def swipe(
        self,
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
        duration_ms: int = 500,
    ) -> None:
        real_start_x, real_start_y = self._to_native_coords(start_x, start_y)
        real_end_x, real_end_y = self._to_native_coords(end_x, end_y)
        self.driver.swipe(real_start_x, real_start_y, real_end_x, real_end_y, duration_ms)

    # ── Accessibility tree ────────────────────────────────────────────────────

    def get_screen_elements(self) -> list[dict]:
        """Return visible text elements with center coordinates normalized to 0-1000 scale."""
        try:
            size = self.get_window_size()
            w, h = size["width"], size["height"]
            
            # Detect landscape mode and swap if width/height are reported incorrectly
            is_landscape = False
            try:
                orientation = self.driver.orientation
                is_landscape = (orientation == "LANDSCAPE")
            except Exception:
                try:
                    pkg = self.driver.current_package
                    if pkg and "com.netflix.NGP" in pkg:
                        is_landscape = True
                except Exception:
                    pass
                    
            if is_landscape:
                real_w = max(w, h)
                real_h = min(w, h)
            else:
                real_w = min(w, h)
                real_h = max(w, h)
                
            elements = self.driver.find_elements(AppiumBy.XPATH, "//*[@text!='']")
            result = []
            for el in elements[:MAX_SCREEN_ELEMENTS]:
                try:
                    loc = el.location
                    sz = el.size
                    cx = loc["x"] + sz["width"] // 2
                    cy = loc["y"] + sz["height"] // 2
                    norm_cx, norm_cy = self._to_normalized_coords(cx, cy, real_w, real_h)
                    result.append(
                        {
                            "text": el.text,
                            "x": norm_cx,
                            "y": norm_cy,
                            "bounds": {
                                "left": int((loc["x"] / real_w) * 1000),
                                "top": int((loc["y"] / real_h) * 1000),
                                "right": int(((loc["x"] + sz["width"]) / real_w) * 1000),
                                "bottom": int(((loc["y"] + sz["height"]) / real_h) * 1000),
                            },
                        }
                    )
                except Exception:
                    pass
            return result
        except Exception as exc:
            logger.warning("get_screen_elements failed: %s", exc)
            return []

    # ── App lifecycle ─────────────────────────────────────────────────────────

    def open_netflix(self) -> None:
        self.driver.activate_app("com.netflix.mediaclient")

    def get_current_package(self) -> str:
        return self.driver.current_package

    # ── Utility ───────────────────────────────────────────────────────────────

    @staticmethod
    def wait(seconds: float) -> None:
        time.sleep(max(0.0, seconds))
