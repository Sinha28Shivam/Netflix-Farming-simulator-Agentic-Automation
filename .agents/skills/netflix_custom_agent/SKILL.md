---
name: netflix_custom_agent
description: Guide for developing, debugging, and running the Netflix Custom Agent mobile automation.
---

# Netflix Custom Agent Skill

This skill provides guidelines and operational instructions for developers maintaining and extending the Netflix Custom Agent.

## Codebase Architecture
* **`src/main.py`**: The entrypoint script supporting CLI execution and interactive REPL mode.
* **`src/agent.py`**: The agent control loop orchestrating Azure OpenAI calls, choosing the routing models (gpt-4o vs. gpt-4o-mini), and executing tool calls.
* **`src/tools.py`**: Declares schemas for tools in the OpenAI function-calling format.
* **`src/appium_controller.py`**: Appium wrapper abstraction for low-level device interaction.

## Common Troubleshooting

### 1. Wait Duration Capping
* **Problem**: The agent's `wait` calls are capped by design to avoid blocking execution for too long.
* **Resolution**: The `wait` tool allows durations up to 360 seconds (6 minutes) for tasks like long-running simulations or gameplay. Keep the clamp synchronized between:
  * Schema description in `src/tools.py`
  * Execution clamp logic in `src/agent.py`

### 2. Coordinate Grid Overlay
* When the agent detects the active package is a game (`com.netflix.NGP.*`), it automatically draws a coordinate grid overlay on screenshots (`draw_grid=True` in `src/appium_controller.py`). Use this to determine layout coordinates visually.

### 3. Exit Flow in Games
* Turn-based games like *Into the Breach* intercept back presses or require menu traversal. In-game menu interactions should use a standardized coordinate set or sequential taps:
  1. Press Back key to display the in-game menu.
  2. Tap `(500, 700)` or standard coordinates to trigger the menu's Exit/Save button.

### 4. Dialog and Pop-up Interruption
* **Problem**: System dialogs, update prompts, notifications, or crash alerts can obstruct the app automation flow.
* **Resolution**: Ensure the agent immediately dismisses dialog pop-ups. If a cross 'X' button is visible above/on the dialog, target and tap it to dismiss; otherwise, tap the close/cancel/OK option or execute a back press before carrying on with the primary automation task.
