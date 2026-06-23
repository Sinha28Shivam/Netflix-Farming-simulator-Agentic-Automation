"""
Into the Breach — 10 test scenarios (sourced from Into_The_Breach.md).

Each scenario is a dict with:
  id          int    — 1-based scenario number
  name        str    — short label (matches the test glossary)
  description str    — what is being validated
  prompt      str    — full natural-language instruction sent to the agent
  tags        list   — categorisation
"""

SCENARIOS: list[dict] = [
    {
        "id": 1,
        "name": "Netflix Account Handshake & Profile Selection",
        "description": (
            "Navigating the Netflix OAuth/profile layer to access the game — "
            "confirms the agent handles the authentication flow."
        ),
        "tags": ["navigation", "auth"],
        "prompt": (
            "Open Netflix. "
            "If a profile-selection screen is visible (showing profile avatars), "
            "identify the correct target profile avatar by name or position and tap it. "
            "Wait 3 seconds for the profile to load. "
            "Confirm the Netflix home screen loads successfully after profile selection "
            "(look for the Home, Games, Search navigation bar at the bottom). "
            "If the profile screen appeared and the correct profile was selected and "
            "the home screen loaded, call task_complete with the profile name selected. "
            "If no profile screen appeared (auto-login), call task_complete with "
            "'Auto-logged in, no profile selection required'. "
            "If login fails or the home screen does not load, call task_failed."
        ),
    },
    {
        "id": 2,
        "name": "Settings UI Scroll and Toggle",
        "description": (
            "Interacts with scroll views and slider/checkbox components in the "
            "Into the Breach settings menu."
        ),
        "tags": ["ui", "settings"],
        "prompt": (
            "Open Netflix, find and launch Into the Breach. "
            "Wait 10 seconds for the game to reach the main menu. "
            "Tap the 'Options' button on the main menu (centered around x=500, read y from grid). "
            "In the Options/Settings screen: "
            "  1. Locate the 'Sound Volume' or 'Music Volume' slider. "
            "     Drag or tap it toward the left (minimum/0%) end. "
            "  2. Scroll down the settings list to reveal any hidden settings below the fold. "
            "  3. Look for a 'Grid Coordinates' or 'Show Grid' checkbox/toggle and tap it ON. "
            "Confirm each action produced a visible change on screen. "
            "After all three interactions, call task_complete with a summary of which "
            "settings were successfully changed. "
            "If Options menu is not accessible or any setting is missing, call task_failed."
        ),
    },
    {
        "id": 3,
        "name": "Enemy Intent Identification via Long-Press",
        "description": (
            "Long-press a Vek alien tile to inspect the enemy attack overlay and "
            "identify which building is being targeted."
        ),
        "tags": ["gameplay", "combat"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "to reach a combat grid with at least one Vek alien unit visible. "
            "Identify a Vek unit on the combat grid using the coordinate grid overlay. "
            "Use the long_press tool on the Vek tile (hold for 1000 ms). "
            "Wait 1 second for the threat overlay to appear. "
            "Observe the orange attack-line or arrow overlay that shows the Vek's intent "
            "— which grid cell or building is it targeting? "
            "Call task_complete with: "
            "  'Long-pressed Vek at (x,y). Threat overlay appeared. "
            "   Targeting: [description of the target cell/building]'. "
            "If no threat overlay appears after long-press, try once more. "
            "If still not visible, call task_failed."
        ),
    },
    {
        "id": 4,
        "name": "Undo Move Safety Valve",
        "description": (
            "Move a Mech to an adjacent tile and then successfully roll back the "
            "move using the Undo Move button."
        ),
        "tags": ["gameplay", "undo"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "to reach a combat turn where a Mech can be moved. "
            "Tap a friendly Mech unit on the grid to select it. "
            "Wait 1 second for movement range to highlight. "
            "Tap an adjacent highlighted tile to move the Mech there. "
            "Wait 1 second — an 'Undo Move' button should appear on screen. "
            "Tap the 'Undo Move' button (read its position from the coordinate grid). "
            "Verify the Mech has returned to its original position. "
            "Call task_complete with: "
            "  'Moved Mech from (x1,y1) to (x2,y2). Undo Move tapped. "
            "   Mech restored to original position.' "
            "If Undo Move button does not appear or the Mech does not revert, "
            "call task_failed."
        ),
    },
    {
        "id": 5,
        "name": "Reset Turn Emergency Protocol",
        "description": (
            "Execute multiple mech actions then use the in-game menu to reset "
            "the entire turn back to the start."
        ),
        "tags": ["gameplay", "reset"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "to a combat turn. "
            "Perform at least one mech movement or attack action. "
            "Then open the in-game menu — look for a menu/pause icon "
            "(typically bottom-center or a hamburger icon). "
            "In the menu, find and tap 'Reset Turn' (this resets all actions taken "
            "this turn — it is available once per battle). "
            "Wait 2 seconds for the game to reload the start of the player turn. "
            "Confirm the turn has reset: Mech should be in its original position "
            "and any spent action points should be restored. "
            "Call task_complete with: "
            "  'Actions taken, Reset Turn used, turn restored to beginning.' "
            "If Reset Turn is not found or the turn does not reset, call task_failed."
        ),
    },
    {
        "id": 6,
        "name": "Single-Target Melee Attack Execution",
        "description": (
            "Select the Combat Mech, choose the Titan Fist weapon, and execute "
            "a melee attack on an adjacent Vek target."
        ),
        "tags": ["gameplay", "combat"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "to a combat turn where a Combat Mech is adjacent to or near a Vek. "
            "Tap the Combat Mech to select it. "
            "In the weapon card panel (usually at the bottom of the screen), "
            "find the 'Titan Fist' weapon card and tap it. "
            "The attack range should highlight — tap an adjacent Vek unit to "
            "confirm the punch attack. "
            "Wait 2 seconds for the attack animation to complete. "
            "Confirm the Vek took damage (HP reduced or is eliminated). "
            "Call task_complete with: "
            "  'Combat Mech selected, Titan Fist used, Vek at (x,y) attacked. "
            "   Result: [damage dealt / Vek eliminated].' "
            "If no Vek is adjacent, reposition first using a move action. "
            "If Titan Fist is not selectable, call task_failed."
        ),
    },
    {
        "id": 7,
        "name": "Environmental Kill via Push Mechanics",
        "description": (
            "Use push mechanics to knock a Vek into water, causing an instant kill "
            "without direct damage."
        ),
        "tags": ["gameplay", "combat", "strategy"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game. "
            "Find a combat grid tile where a Vek unit is adjacent to a water tile. "
            "If no such position exists, move a mech into range to push the Vek toward water. "
            "Select a Mech with a push-type weapon (Artillery Mech's cannon pushes targets). "
            "Aim the weapon at the Vek such that the push direction points toward the water tile. "
            "Confirm the targeting overlay shows the Vek will be pushed into water "
            "(look for the push arrow and the target tile type). "
            "Execute the attack. "
            "Wait 2 seconds for the animation — the Vek should drown and be removed. "
            "Call task_complete with: "
            "  'Vek at (x,y) pushed into water at (x2,y2) — instant kill confirmed.' "
            "If no water tile is near any Vek in this map, call task_complete with "
            "  'No water-adjacent Vek available on this map — environmental kill not possible.' "
            "If the push does not work as expected, call task_failed with what happened."
        ),
    },
    {
        "id": 8,
        "name": "Threat Intercept via Block Mitigation",
        "description": (
            "Intentionally move a Mech into the line of fire to absorb damage "
            "and protect a high-value civilian building."
        ),
        "tags": ["gameplay", "combat", "defense"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "to a turn where a Vek is targeting a civilian building. "
            "Long-press the Vek to confirm which building it is targeting via the threat overlay. "
            "Identify the attack trajectory (the path from Vek to building). "
            "Move a Mech into any tile on that attack trajectory to intercept the shot. "
            "  The Mech will take damage but the building will be spared. "
            "Confirm the interception by ending the turn (tap End Turn if available). "
            "After the Vek attacks, verify: "
            "  (a) The Mech took damage (HP reduced), "
            "  (b) The civilian building's HP was not reduced. "
            "Call task_complete with: "
            "  'Mech moved into attack line at (x,y). Mech took [N] damage. "
            "   Building at (bx,by) protected — HP unchanged.' "
            "If no suitable blocking position exists, call task_failed with reason."
        ),
    },
    {
        "id": 9,
        "name": "Dynamic Hazard Interruption Handling",
        "description": (
            "Stop all actions during the Vek enemy turn animations, wait for "
            "board changes (mountain collapse, fire spread), then correctly "
            "recognise the start of Player Turn 2."
        ),
        "tags": ["gameplay", "timing"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "to an active combat grid. "
            "Complete all player actions for Turn 1 (move mechs, attack, end turn). "
            "When the Vek enemy turn begins, do NOT tap anything — wait and observe. "
            "Watch for dynamic tile changes: mountains collapsing, fire spreading, "
            "or terrain being damaged. Note what changes occur. "
            "Wait until the enemy turn animations fully complete "
            "and the 'Player Turn 2' or similar indicator appears on screen. "
            "Only then resume interactions. "
            "Call task_complete with: "
            "  'Vek turn observed. Board changes: [list changes]. "
            "   Player Turn 2 detected — ready to act.' "
            "If the enemy turn never ends or the game freezes, call task_failed."
        ),
    },
    {
        "id": 10,
        "name": "Weapon Sub-System Power Upgrade",
        "description": (
            "Navigate to the between-mission upgrade screen, select a weapon to "
            "upgrade, and drag a Reactor Core into an empty power slot."
        ),
        "tags": ["gameplay", "upgrade"],
        "prompt": (
            "Open Netflix and launch Into the Breach. "
            "Wait 10 seconds to reach the main menu, then start or continue a game "
            "that has reached the strategic map (between missions). "
            "On the strategic map, find and tap the 'Mech Upgrade' or 'Reactor' tab. "
            "In the upgrade screen, identify a Mech weapon that has an empty power slot "
            "(shown as an empty socket or outlined box). "
            "Find a 'Reactor Core' item in the inventory section. "
            "Drag the Reactor Core (swipe from its position to the empty power slot) "
            "to equip the upgrade. "
            "Wait 1 second for the upgrade animation to confirm. "
            "Verify the power slot is now filled (the socket should show as occupied). "
            "Call task_complete with: "
            "  'Reactor Core dragged to [Mech name] [weapon name] power slot. "
            "   Upgrade confirmed.' "
            "If the strategic map is not accessible or no empty slots exist, "
            "call task_failed with a description of the current game state."
        ),
    },
]
