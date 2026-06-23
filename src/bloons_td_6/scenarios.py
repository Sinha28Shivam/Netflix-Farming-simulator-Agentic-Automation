"""
Bloons TD 6 — 5 test scenarios for the Netflix AI agent.
"""

SCENARIOS: list[dict] = [
    {
        "id": 1,
        "name": "Search for Title in Netflix App",
        "description": "User is able to search for Bloons TD 6 in the Netflix app.",
        "tags": ["navigation", "search"],
        "prompt": (
            "Open Netflix. "
            "Tap the Search icon (magnifying glass) in the bottom navigation bar. "
            "Type 'Bloons TD 6' in the search box and press Enter. "
            "Wait 2 seconds for results to load. "
            "Scroll through results to find 'Bloons TD 6'. "
            "If the game title appears in the search results list, call task_complete "
            "with a summary of what you saw (game title, any visible subtitle or version). "
            "If the game is not found after scrolling through all results, call task_failed "
            "with reason 'Bloons TD 6 not found in Netflix search results'."
        ),
    },
    {
        "id": 2,
        "name": "Game Details Page Loads Correctly",
        "description": (
            "Game details page loads properly and all key details "
            "(title, description, genre, Play/Install button) are visible."
        ),
        "tags": ["navigation", "ui"],
        "prompt": (
            "Open Netflix. "
            "Find 'Bloons TD 6' — use the Search icon or the Games tab. "
            "Tap on the game to open its detail page. Wait 3 seconds for the page to load. "
            "Verify the following are visible on screen: "
            "(1) the game title 'Bloons TD 6', "
            "(2) a description or summary paragraph, "
            "(3) either a 'Play' button or an 'Install' / 'Get' button. "
            "Use get_screen_elements to list all visible text on the page. "
            "If all three elements are present, call task_complete with a summary of the "
            "details you found (title, first line of description, button label). "
            "If the page is blank, partially loaded, or missing any of the three elements "
            "after a 5-second wait and one retry, call task_failed with a description of "
            "what was missing."
        ),
    },
    {
        "id": 3,
        "name": "Game Launches from Netflix App",
        "description": "Verify the game launches from the Netflix app Play button.",
        "tags": ["launch", "lifecycle"],
        "prompt": (
            "Open Netflix. "
            "Navigate to the Games tab or search for 'Bloons TD 6'. "
            "Tap on 'Bloons TD 6' to open the detail page. "
            "If an 'Install' or 'Get' button is shown, tap it and wait up to 3 minutes "
            "for installation to complete — monitor the progress indicator. "
            "Once a 'Play' button is visible, tap it to launch the game. "
            "Wait 15 seconds for the game to fully load. "
            "Confirm the game main menu or title screen is visible on screen "
            "(look for a 'Start' / 'Play' button, 'Options', or the Bloons TD 6 logo). "
            "If the main menu is visible, call task_complete with 'Game launched successfully'. "
            "If the game does not reach the main menu within 30 seconds of pressing Play, "
            "call task_failed with the last observed screen state."
        ),
    },
    {
        "id": 4,
        "name": "Game Launches from Application Shortcut",
        "description": "Verify the game can launch directly from the Android home screen shortcut.",
        "tags": ["launch", "lifecycle"],
        "prompt": (
            "Press the Home button to go to the Android home screen. "
            "Look for a 'Bloons TD 6', 'BTD 6', 'Bloons TD 6 Netflix', or 'BTD6' app icon on the home screen. "
            "If not visible on the home screen, swipe up to open the app drawer "
            "and search for 'Bloons TD 6', 'BTD6', or 'Bloons' in the app list. "
            "Tap the Bloons TD 6 app icon to launch the game directly "
            "(bypassing the Netflix app). "
            "Wait 15 seconds for the game to load. "
            "Confirm the game title screen or main menu is visible "
            "('START', 'PLAY', 'OPTIONS', or the Bloons TD 6 logo). "
            "If launched successfully from the shortcut, call task_complete with "
            "'Game launched successfully from home screen shortcut'. "
            "If the icon is not found in the home screen or app drawer, call task_failed "
            "with 'Bloons TD 6 shortcut not found on device'. "
            "If the icon is found but the game does not launch, call task_failed with "
            "the reason."
        ),
    },
    {
        "id": 5,
        "name": "Game Data Loads After Profile Switch",
        "description": (
            "Verify game data loads correctly after switching Netflix profiles — "
            "each profile should have independent save state."
        ),
        "tags": ["profile", "data"],
        "prompt": (
            "Open Bloons TD 6 and wait 15 seconds to reach the main menu. "
            "To switch profile and verify save state: "
            "  1. Tap the blue smiley avatar button in the top-right corner of the main menu (~(920, 160)) to open the Netflix Games Overlay dashboard. "
            "  2. Tap the profile name or arrow in the top-left (~(120, 140)) to open Profile Settings. "
            "  3. Tap 'Switch profile' (~(200, 560)). "
            "  4. Select a different profile by tapping the other profile avatar (e.g. tap ~(660, 530) for the second profile avatar). "
            "  5. Wait for the game to reload to the main menu. "
            "Call task_complete with the profile name switched to and confirm game reloaded successfully."
        ),
    },
]
