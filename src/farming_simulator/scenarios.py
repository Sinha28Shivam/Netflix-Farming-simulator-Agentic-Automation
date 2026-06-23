"""
Farming Simulator — 9 test scenarios for the Netflix AI agent.

Each scenario is a dict with:
  id          int    — 1-based scenario number
  name        str    — short label (matches the test glossary)
  description str    — what is being validated
  prompt      str    — full natural-language instruction sent to the agent
  tags        list   — categorisation (navigation / gameplay / social / lifecycle)
"""

SCENARIOS: list[dict] = [
    {
        "id": 1,
        "name": "Search for Title in Netflix App",
        "description": "User is able to search for Farming Simulator in the Netflix app.",
        "tags": ["navigation", "search"],
        "prompt": (
            "Open Netflix. "
            "Tap the Search icon (magnifying glass) in the bottom navigation bar. "
            "Type 'Farming Simulator' in the search box and press Enter. "
            "Wait 2 seconds for results to load. "
            "Scroll through results to find 'Farming Simulator'. "
            "If the game title appears in the search results list, call task_complete "
            "with a summary of what you saw (game title, any visible subtitle or version). "
            "If the game is not found after scrolling through all results, call task_failed "
            "with reason 'Farming Simulator not found in Netflix search results'."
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
            "Find 'Farming Simulator' — use the Search icon or the Games tab. "
            "Tap on the game to open its detail page. Wait 3 seconds for the page to load. "
            "Verify the following are visible on screen: "
            "(1) the game title 'Farming Simulator', "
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
            "Navigate to the Games tab or search for 'Farming Simulator'. "
            "Tap on 'Farming Simulator' to open the detail page. "
            "If an 'Install' or 'Get' button is shown, tap it and wait up to 3 minutes "
            "for installation to complete — monitor the progress indicator. "
            "Once a 'Play' button is visible, tap it to launch the game. "
            "Wait 15 seconds for the game to fully load. "
            "Confirm the game main menu or title screen is visible on screen "
            "(look for 'CAREER', 'ACHIEVEMENTS', 'OPTIONS', or the Farming Simulator logo). "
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
            "Look for a 'Farming Simulator', 'Farming Simulator 23', 'FS23', or 'FS 23' app icon on the home screen. "
            "If not visible on the home screen, swipe up to open the app drawer "
            "and search for 'Farming Simulator', 'Farming Simulator 23', or 'FS23' in the app list. "
            "Tap the Farming Simulator app icon to launch the game directly "
            "(bypassing the Netflix app). "
            "Wait 15 seconds for the game to load. "
            "Confirm the game title screen or main menu is visible "
            "('CAREER', 'ACHIEVEMENTS', 'OPTIONS', or the Farming Simulator logo). "
            "If launched successfully from the shortcut, call task_complete with "
            "'Game launched successfully from home screen shortcut'. "
            "If the icon is not found in the home screen or app drawer, call task_failed "
            "with 'Farming Simulator shortcut not found on device'. "
            "If the icon is found but the game does not launch, call task_failed with "
            "the reason."
        ),
    },
    {
        "id": 5,
        "name": "Menu Navigation",
        "description": "Verify all main menu sections are accessible and navigable.",
        "tags": ["navigation", "gameplay"],
        "prompt": (
            "Open Farming Simulator (via Netflix or the home screen shortcut). "
            "Wait 14 seconds for the game to load to the main menu. "
            "Identify the visible menu buttons on the main menu (CAREER, ACHIEVEMENTS, OPTIONS) stacked vertically on the left. "
            "Navigate to each of the following sections in order — tap using coordinate-based tap at x=150: "
            "  1. Tap 'CAREER' (~(150, 320)) -> observe the slot selection screen showing three slots. Tap '< BACK' at the bottom to return. "
            "  2. Tap 'ACHIEVEMENTS' (~(150, 380)) -> observe achievements list. Tap '< BACK' to return. "
            "  3. Tap 'OPTIONS' (~(150, 500)) -> observe options/settings categories. Tap '< BACK' to return. "
            "After exploring all accessible sections, call task_complete with a summary "
            "listing each menu section found and what it contained. "
            "If the game fails to load or the main menu is not reachable within 30 seconds, "
            "call task_failed."
        ),
    },
    {
        "id": 6,
        "name": "Game Data Loads After Profile Switch",
        "description": (
            "Verify game data loads correctly after switching Netflix profiles — "
            "each profile should have independent save state."
        ),
        "tags": ["profile", "data"],
        "prompt": (
            "Open Farming Simulator and wait 14 seconds to reach the main menu. "
            "To switch profile and verify save state: "
            "  1. Tap the blue smiley avatar button in the top-right corner of the main menu (~(920, 160)) to open the Netflix Games Overlay dashboard. "
            "  2. Tap the profile name or arrow in the top-left (~(120, 140)) to open Profile Settings. "
            "  3. Tap 'Switch profile' (~(200, 560)). "
            "  4. Select a different profile by tapping the other profile avatar (e.g. tap ~(660, 530) for the second profile avatar). "
            "  5. Wait for the game to reload to the main menu. "
            "  6. Tap 'CAREER' to open the slot selection screen. Observe whether slots contain existing save data or only 'NEW GAME' slots. "
            "Call task_complete with the profile name switched to and the status of save data found."
        ),
    },
    {
        "id": 7,
        "name": "Cloud Sync / Local Save / Continue Game",
        "description": (
            "Verify cloud sync indicators appear on load, local save persists, "
            "and the Continue Farm option resumes the correct game state."
        ),
        "tags": ["data", "save", "cloud"],
        "prompt": (
            "Open Farming Simulator and wait 14 seconds for it to load to the main menu. "
            "Tap 'CAREER' to view the slot selection screen. "
            "Check if any slot has save data. "
            "  If YES: Select the slot and tap '✓ CONTINUE' (~(900, 880)) at the bottom-right. "
            "    On the map screen if shown, tap '✓ CONTINUE' (~(900, 880)) again. Wait for the farm to load. "
            "    Verify fields, crops, and equipment are loaded. Note if cloud sync/spinner appeared at the top. "
            "  If NO: Select a 'NEW GAME' slot, tap '✓ CONTINUE', choose a map (e.g. 'AMBERSTONE'), "
            "    tap '✓ CONTINUE' again to load the game. Dismiss any introductory/tutorial popups "
            "    by tapping '✓ OK' (~(740, 670) or ~(740, 630)). Play for 30 seconds. Tap the hamburger icon in the top-right corner (~(950, 80)) "
            "    to open the pause menu, tap 'QUIT GAME' (~(250, 920)) at the bottom, and confirm if prompted to return to the main menu. "
            "    Tapping CAREER again should now show the save slot. "
            "After verifying save state, call task_complete with a summary of the continued/created game session."
        ),
    },
    {
        "id": 8,
        "name": "Friend Request and Invite Friends",
        "description": (
            "User is able to access the multiplayer section, find the friend invite flow, "
            "and initiate a friend request or game invite."
        ),
        "tags": ["social", "multiplayer"],
        "prompt": (
            "Open Farming Simulator and wait 14 seconds to reach the main menu. "
            "To verify the friend/invite flow: "
            "  1. Tap the blue smiley avatar button in the top-right corner of the main menu (~(920, 160)) to open the Netflix Games Overlay dashboard. "
            "  2. In the overlay, tap the 'Friends' button (~(240, 800)). "
            "  3. On the Friends screen, verify the presence of the 'Add Friends' button (~(470, 320)) or any active friends listed. "
            "  4. Tap the back arrow '<' in the top-left corner (~(60, 160)) to exit the friends screen. "
            "  5. Tap the close button 'X' to close the overlay and return to the game's main menu. "
            "Call task_complete with a detailed description of what you saw on the Friends screen."
        ),
    },
    {
        "id": 9,
        "name": "Quit Game Properly",
        "description": (
            "User is able to quit Farming Simulator cleanly using the in-game menu "
            "without pressing the Android Back button."
        ),
        "tags": ["lifecycle", "quit"],
        "prompt": (
            "Open Farming Simulator and wait 14 seconds to reach the main menu. "
            "Do NOT use the Android Back button at any point during this scenario. "
            "To exit cleanly: "
            "  1. Tap 'CAREER' using coordinate-based tap (~(150, 320)), select a game slot, and tap '✓ CONTINUE'. Tap '✓ CONTINUE' again to load. "
            "  2. Tap '✓ OK' (~(740, 670) or ~(740, 630)) to dismiss any introductory/tutorial dialogue popups. "
            "  3. Once on the farm, tap the hamburger menu icon in the top-right corner (~(950, 80)) to open the pause overlay. "
            "  4. In the pause overlay, use coordinate-based tap directly (either at ~(250, 920) or ~(750, 800) depending on the menu shown, do NOT use tap_element_by_text) to tap the 'QUIT GAME' button and return to the main menu, confirming if prompted. "
            "  5. Once returned to the main menu, since there is no quit button on the main menu, call task_complete confirming you successfully saved and returned to the main menu without using the Back button."
        ),
    },
]
