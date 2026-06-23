"""
Farming Simulator — game metadata and device-interaction helpers.

The agent loop (agent/core.py) drives all decisions via the LLM.  This module
provides constants and a thin helper class used by the scenario runner for
pre/post-condition checks that do not require LLM involvement.
"""

from device.controller import AppiumController

# Netflix wraps every game under com.netflix.NGP.*
# Verify the exact suffix by running: adb shell pm list packages | grep netflix
PACKAGE_NAME = "com.netflix.NGP.FarmingSimulator"
PACKAGE_PREFIX = "com.netflix.NGP"  # broad match used when exact name is uncertain

# How long the game typically takes to reach its main menu after launch
LOAD_WAIT_SECONDS = 14

# Coordinate hints (normalized 0-1000 scale) — update after first manual run
PAUSE_BUTTON_COORD   = (950, 80)   # hamburger menu icon — top-right during gameplay
SAVE_EXIT_COORD      = (250, 920)  # "QUIT GAME" button in pause overlay
MAIN_MENU_EXIT_COORD = (500, 800)  # "Exit Game" on main menu (unused fallback)

# System-prompt snippet injected into the agent for Farming Simulator context
SYSTEM_PROMPT_ADDON = """\
## Game-specific Guidelines (Farming Simulator)
- **Package:** Farming Simulator runs under a package containing `com.netflix.NGP`
  (exact suffix varies by version — the agent detects it via get_current_package).
- **Loading:** Wait **12–15 seconds** after the game package becomes active before
  interacting — large open-world games load slower than turn-based titles.
- **get_screen_elements & tap_element_by_text in-game:** Standard accessibility tree returns empty, but a Visual OCR fallback is available. You CAN call `get_screen_elements` and `tap_element_by_text` to locate buttons (e.g. "CAREER", "QUIT GAME", "✓ OK") and tap them automatically.
- **Main menu layout:** The main menu buttons on the left are "CAREER", "ACHIEVEMENTS",
  "CREDITS", "OPTIONS" (vertically stacked, x≈150). Always use **x=150** as your default x-coordinate, and use coordinate-based `tap` directly (e.g. ~(150, 320) for CAREER) to navigate the main menu, to ensure high tapping accuracy. There is no direct "New Farm",
  "Continue Farm", "Multiplayer", or "Exit" button on the main menu.
- **Game Load / Career Slot Flow**:
  1. Tap "CAREER" on the main menu to open the slot selection screen.
  2. Select one of the three slots (either "NEW GAME" or a save file).
  3. Tap the "✓ CONTINUE" button in the bottom-right corner (~(900, 880)).
  4. If a map selection screen appears (e.g. "AMBERSTONE"), tap the "✓ CONTINUE" button in the bottom-right corner (~(900, 880)) again.
- **Introductory / Tutorial Dialogue Boxes**: When starting a new game, one or more introductory/tutorial
  dialog popups may appear (e.g. "Welcome to your own farm..." or "You are doing well...").
  Tap the "✓ OK" button (~(740, 670) or ~(740, 630), or use tap_element_by_text) to dismiss each dialogue before doing any other action.
- **Pause menu during gameplay:** Look for a hamburger (≡) menu icon in the top-right corner
  (~(950, 80)). Tap it to open the pause overlay.
- **Quit flow (do NOT use press_back):**
  1. Tap the hamburger/menu icon in the top-right corner (~(950, 80)) during gameplay.
  2. Find and tap the "QUIT GAME" button at the bottom (~(250, 920)) of the pause overlay.
  3. Tap "✓ OK" or confirm if a confirmation dialog appears. This exits the farm session and returns to the main menu.
  4. Once back at the main menu, note that there is no quit/exit button. Exit by calling task_complete or closing the app.
- **Cloud sync indicator:** After loading a save, a cloud or spinner icon appears briefly
  at the top of the screen. Wait for it to disappear before interacting with the farm.
- **Netflix Games Overlay**: Tapping the blue smiley avatar button in the top-right corner of the main menu (~(920, 160)) opens the Netflix Games Overlay dashboard.
- **Switch profile flow (Scenario 6)**:
  1. Tap the blue avatar button in the top-right of the main menu (~(920, 160)) to open the overlay.
  2. Tap the profile name or arrow in the top-left (~(120, 140)) to open Profile Settings.
  3. Tap "Switch profile" (~(200, 560)).
  4. Select a different profile (e.g. tap ~(660, 530) for the second profile avatar).
  5. The game will reload. Tap "CAREER" to verify save data specific to the new profile.
- **Friends / Social flow (Scenario 8)**:
  1. Tap the blue avatar button in the top-right of the main menu (~(920, 160)) to open the overlay.
  2. Tap the "Friends" button (~(240, 800)) in the overlay.
  3. Verify the presence of the "Add Friends" button (~(470, 320)) or the list of active friends.
  4. Tap the back arrow `<` in the top-left corner (~(60, 160)) to exit the friends page, then tap the close button `X` to exit the overlay.
"""


class FarmingSimulatorGame:
    """Thin helper for pre/post-condition checks in the scenario runner."""

    def __init__(self, device: AppiumController) -> None:
        self.device = device

    def is_running(self) -> bool:
        """Return True when Farming Simulator is the foreground app."""
        try:
            pkg = self.device.get_current_package()
            return PACKAGE_PREFIX in pkg and "farming" in pkg.lower()
        except Exception:
            return False

    def is_installed(self) -> bool:
        """Return True if the Play button (not Install) is visible on the detail page."""
        elements = self.device.get_screen_elements()
        texts = [e["text"].lower() for e in elements]
        return "play" in texts and "install" not in texts

    def quit_via_menu(self) -> None:
        """
        Best-effort quit using in-game menu coordinates.
        The agent drives quit in most scenarios; this is a cleanup fallback
        called by the runner after a scenario if the game is still running.
        """
        if not self.is_running():
            return
        # Tap pause button, wait for overlay, tap Save & Exit
        self.device.tap(*PAUSE_BUTTON_COORD)
        self.device.wait(1.5)
        self.device.tap(*SAVE_EXIT_COORD)
        self.device.wait(2.0)
        # If still in game, try main-menu Exit
        if self.is_running():
            self.device.tap(*MAIN_MENU_EXIT_COORD)
            self.device.wait(2.0)
