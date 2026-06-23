import os
from dotenv import load_dotenv

load_dotenv()

# ── Appium ───────────────────────────────────────────────────────────────────
APPIUM_SERVER_URL = os.getenv("APPIUM_SERVER_URL", "http://localhost:4723").rstrip("/")

# Base caps — deviceName and platformVersion are filled in at connect-time
# by auto-detection (device_detector.py), with these env vars as fallback.
DESIRED_CAPS = {
    "platformName": "Android",
    "appPackage": "com.netflix.mediaclient",
    "appActivity": ".ui.launch.UIWebViewActivity",
    "automationName": "UiAutomator2",
    "noReset": True,
    "newCommandTimeout": 120,
    "autoGrantPermissions": True,
    "ignoreHiddenApiPolicyError": True,
    "disableWindowAnimation": True,
}

# Fallbacks used when adb auto-detection fails
FALLBACK_DEVICE_NAME      = os.getenv("DEVICE_NAME", "")
FALLBACK_PLATFORM_VERSION = os.getenv("PLATFORM_VERSION", "")

# ── Azure OpenAI ──────────────────────────────────────────────────────────────
AZURE_OPENAI_API_KEY      = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_ENDPOINT     = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_DEPLOYMENT   = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
AZURE_OPENAI_DEPLOYMENT_FAST = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME_FAST", "gpt-4o-mini")
AZURE_OPENAI_API_VERSION  = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

# ── Agent behaviour ───────────────────────────────────────────────────────────
MAX_ITERATIONS = 30          # max agent steps before giving up
POST_ACTION_WAIT = 0.5       # seconds to let UI settle after each action
SCREENSHOT_JPEG_QUALITY = 60 # compress screenshots sent to the API
MAX_SCREEN_ELEMENTS = 60     # cap on accessibility-tree elements returned
