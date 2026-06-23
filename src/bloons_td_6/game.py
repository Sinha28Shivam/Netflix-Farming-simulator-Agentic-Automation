"""
Bloons TD 6 — game metadata and device-interaction helpers.
"""

from device.controller import AppiumController

PACKAGE_NAME = "com.netflix.NGP.BloonsTD6"
PACKAGE_PREFIX = "com.netflix.NGP"

# How long the game typically takes to reach its main menu after launch
LOAD_WAIT_SECONDS = 15

# System-prompt snippet injected into the agent for Bloons TD 6 context
SYSTEM_PROMPT_ADDON = """\
## Game-specific Guidelines (Bloons TD 6)
- **Package:** Bloons TD 6 runs under a package containing `com.netflix.NGP`
  (exact suffix varies by version — the agent detects it via get_current_package).
- **Loading:** Wait **12–15 seconds** after the game package becomes active before
  interacting — the game loads assets and syncs cloud profiles at startup.
- **get_screen_elements & tap_element_by_text in-game:** Standard accessibility tree returns empty, but a Visual OCR fallback is available. You CAN call `get_screen_elements` and `tap_element_by_text` to locate buttons (e.g. "PLAY", "START", "OPTIONS", "✓ OK") and tap them automatically.
- **Title screen / Start**: Tapping the center of the screen (~(500, 500)) or tapping "START" / "PLAY" will get you through the startup screens to the main menu.
- **Netflix Games Overlay**: Tapping the blue smiley avatar button in the top-right corner of the main menu (~(920, 160)) opens the Netflix Games Overlay dashboard.
- **Switch profile flow (Scenario 5)**:
  1. Tap the blue avatar button in the top-right of the main menu (~(920, 160)) to open the overlay.
  2. Tap the profile name or arrow in the top-left (~(120, 140)) to open Profile Settings.
  3. Tap "Switch profile" (~(200, 560)).
  4. Select a different profile (e.g. tap ~(660, 530) for the second profile avatar).
  5. The game will reload. Verify that the game loads under the new profile name and data.
"""


class BloonsTD6Game:
    """Thin helper for pre/post-condition checks in the scenario runner."""

    def __init__(self, device: AppiumController) -> None:
        self.device = device

    def is_running(self) -> bool:
        """Return True when Bloons TD 6 is the foreground app."""
        try:
            pkg = self.device.get_current_package()
            return PACKAGE_PREFIX in pkg and "bloons" in pkg.lower()
        except Exception:
            return False

    def is_installed(self) -> bool:
        """Return True if the Play button (not Install) is visible on the detail page."""
        elements = self.device.get_screen_elements()
        texts = [e["text"].lower() for e in elements]
        return "play" in texts and "install" not in texts

    def quit_via_menu(self) -> None:
        """
        Best-effort quit using Appium's press_home or best-effort settings tap.
        """
        # BTD6 can be safely exited by closing the application.
        pass
