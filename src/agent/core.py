"""
Core agent loop — Azure OpenAI (GPT-4o) edition.

OpenAI message protocol differences from Anthropic
───────────────────────────────────────────────────
• System prompt  → {"role": "system", "content": "..."}  as first message
• Images         → {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,…"}}
• Tool results   → separate {"role": "tool", "tool_call_id": …, "content": …} messages
• finish_reason  → "stop" (normal) | "tool_calls" (wants tools)
• Tool args      → tool_call.function.arguments  (JSON string, must be parsed)

Flow per iteration
──────────────────
1. Take a screenshot.
2. Send messages to GPT-4o (system + history + new user message with screenshot).
3. If finish_reason == "tool_calls": execute every tool, add results, loop.
4. If finish_reason == "stop": agent is done naturally.
5. After all tools run, take a new screenshot and continue.
"""

import base64
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from typing import Any

from openai import AzureOpenAI
from PIL import Image, ImageChops

from device.controller import AppiumController, is_terminal_driver_error
from config import (
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_API_VERSION,
    AZURE_OPENAI_DEPLOYMENT,
    AZURE_OPENAI_DEPLOYMENT_FAST,
    AZURE_OPENAI_ENDPOINT,
    MAX_ITERATIONS,
    POST_ACTION_WAIT,
)
from agent.tools import TOOLS

logger = logging.getLogger(__name__)

# ── System prompt ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are an AI agent that controls a Netflix Android app through Appium automation.
After each action you take, you will receive a fresh screenshot showing the result.
Continue acting until the task is fully complete.

## How to work
- Analyse the screenshot BEFORE deciding which tool to call.
- DO NOT swipe or scroll if the target icon, button, or element is already visible on the screen. Tap it directly. Swiping/scrolling when the element is visible moves it off-screen and is a critical failure.
- Prefer `tap_element_by_text` over raw coordinates when a label is clearly readable.
- After tapping a search / navigation icon, always `wait` 1-2 s for the screen to load.
- Call `get_screen_elements` when the screenshot alone is ambiguous.
- You may call multiple tools per turn when the steps are obviously sequential
  (e.g. tap search → type text → press enter).
- If any dialog or alert pop-up (e.g., system permissions, app updates, notification prompts, or error dialogs) appears on screen, close/dismiss it immediately. If there is a cross 'X' button above or on the dialog, target and tap it to dismiss the dialog; otherwise, tap the close/cancel/OK button or press Back before continuing with the main task.

## Netflix-specific knowledge
- The Search icon (magnifying glass) is in the bottom navigation bar.
- Netflix Games live under the "Games" tab in the bottom nav or are discoverable via Search.
- A game that is **not installed** shows an "Install" or "Get" button on its detail page.
- A game that **is installed** shows a "Play" button instead.
- After tapping "Install", wait for the progress bar and confirm installation completes.
- If a sign-in screen appears, the user must handle authentication manually —
  call `task_failed` with a clear message.

## Coordinates System
- All coordinates (for `tap`, `swipe`, `long_press`, and coordinates returned by `get_screen_elements`) use a unified **normalized 0-1000 scale**.
- `(0, 0)` is the top-left corner, and `(1000, 1000)` is the bottom-right corner.
- `(500, 500)` is the center of the screen.
- When estimating tap targets visually in games (where text elements are not present), map the target location on the screenshot to this 0-1000 scale.
- A coordinate grid overlay (gray lines with red labels at every 100 units) will be drawn on screenshots when inside a game. Use this overlay as a visual ruler to pinpoint the exact coordinate values.

## Game-specific Guidelines (Into the Breach)
- **Loading:** After the game package (`com.netflix.NGP.*`) becomes active, always `wait` **8–10 seconds** before any interaction — Unity games take time to reach the main menu. Taps during loading are silently ignored.
- **get_screen_elements & tap_element_by_text in games:** Standard accessibility tree returns empty, but we have a fallback Visual OCR parser. You CAN call `get_screen_elements` or use `tap_element_by_text` inside games to find precise coordinates of UI buttons and labels.
- **Menu button positions:** Into the Breach menu buttons ("New Game", "Continue", "Options") are **horizontally centered** on screen. Always use **x=500** as your default x-coordinate for menu items. Confirm the correct y-position by reading the coordinate grid overlay on the screenshot before tapping.
- **Gameplay:** Do not immediately wait for the entire 5 minutes after launching the game. Play/interact with the combat grid first.
- **WARNING — pressing Back exits the game:** In Into the Breach, `press_back` does **not** open an in-game overlay — it exits the game entirely to the Android home screen. To exit the game cleanly, navigate through the in-game UI: tap the Options/Menu button on screen, then locate and tap "Save & Exit" or "Quit". Only use `press_back` as a last resort if the game appears completely frozen.
- **Exit Flow:**
  1. Locate the in-game Options or Menu button visually on the screenshot and tap it.
  2. Locate the "Save & Exit" button on the screen. It is typically positioned in the lower-middle section around `(500, 700)` or `(500, 800)`. Tap the button to exit to the main title screen.
  3. Ensure you have successfully exited the active game session before calling `task_complete`.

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

## Completion
- Call `task_complete` once the objective is confirmed on screen (e.g. Install button
  changed to Play, or game is visibly downloading).
- Call `task_failed` only when all reasonable approaches have been tried.

"""


class NetflixAgent:
    def __init__(self) -> None:
        self.device = AppiumController()
        self.client = AzureOpenAI(
            api_key=AZURE_OPENAI_API_KEY,
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_version=AZURE_OPENAI_API_VERSION,
        )

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def connect(self) -> None:
        self.device.connect()

    def disconnect(self) -> None:
        self.device.disconnect()

    # ── Tool execution ────────────────────────────────────────────────────────

    def _run_tool(self, name: str, inputs: dict[str, Any]) -> str:
        """Dispatch a tool call and return a human-readable result string."""
        logger.info("[tool] %s  inputs=%s", name, inputs)

        try:
            if name == "open_netflix":
                self.device.open_netflix()
                self.device.wait(2)
                return "Netflix app opened."

            if name == "tap":
                self.device.tap(inputs["x"], inputs["y"])
                return f"Tapped ({inputs['x']}, {inputs['y']})."

            if name == "tap_element_by_text":
                # Fallback visual OCR check when inside a game
                try:
                    pkg = self.device.get_current_package()
                except Exception:
                    pkg = ""

                if pkg and "com.netflix.NGP" in pkg:
                    logger.info("Visual OCR tap fallback active for package %s", pkg)
                    elements = self._visual_get_screen_elements()
                    target_text = inputs["text"].strip().lower()
                    exact = inputs.get("exact", False)

                    found = None
                    for el in elements:
                        el_text = el.get("text", "").strip().lower()
                        if exact:
                            if el_text == target_text:
                                found = el
                                break
                        else:
                            if target_text in el_text:
                                found = el
                                break

                    if found:
                        self.device.tap(found["x"], found["y"])
                        return f"Tapped element '{inputs['text']}' visually at ({found['x']}, {found['y']})."
                    else:
                        logger.warning("Visual OCR could not locate element: '%s'", inputs["text"])

                # Native Appium selector fallback
                ok = self.device.tap_element_by_text(
                    inputs["text"], inputs.get("exact", False)
                )
                if ok:
                    return f"Tapped element '{inputs['text']}'."
                return (
                    f"Element '{inputs['text']}' not found on screen. "
                    "Try using tap with explicit coordinates, or scroll to reveal it."
                )

            if name == "type_text":
                self.device.type_text(inputs["text"], inputs.get("clear_first", True))
                return f"Typed '{inputs['text']}'."

            if name == "press_back":
                self.device.press_back()
                return "Pressed Back."

            if name == "press_home":
                self.device.press_home()
                return "Pressed Home."

            if name == "press_enter":
                self.device.press_enter()
                return "Pressed Enter."

            if name == "scroll":
                times = inputs.get("times", 1)
                for _ in range(times):
                    self.device.scroll(inputs["direction"])
                    self.device.wait(0.3)
                return f"Scrolled {inputs['direction']} × {times}."

            if name == "swipe":
                self.device.swipe(
                    inputs["start_x"],
                    inputs["start_y"],
                    inputs["end_x"],
                    inputs["end_y"],
                    inputs.get("duration_ms", 500),
                )
                return (
                    f"Swiped ({inputs['start_x']},{inputs['start_y']}) → "
                    f"({inputs['end_x']},{inputs['end_y']})."
                )

            if name == "long_press":
                self.device.long_press(
                    inputs["x"], inputs["y"], inputs.get("duration_ms", 1000)
                )
                return f"Long-pressed ({inputs['x']}, {inputs['y']})."

            if name == "wait":
                secs = max(0.5, min(float(inputs["seconds"]), 360.0))
                self.device.wait(secs)
                return f"Waited {secs:.1f} s."

            if name == "get_screen_elements":
                try:
                    pkg = self.device.get_current_package()
                except Exception:
                    pkg = ""

                if pkg and "com.netflix.NGP" in pkg:
                    logger.info("Visual OCR get_elements fallback active for package %s", pkg)
                    elements = self._visual_get_screen_elements()
                else:
                    elements = self.device.get_screen_elements()

                if not elements:
                    return "No text elements found on screen."
                return json.dumps(elements, indent=2)

            if name in ("task_complete", "task_failed"):
                return inputs.get("summary") or inputs.get("reason", "")

        except Exception as exc:
            logger.exception("Tool '%s' raised an exception", name)
            if is_terminal_driver_error(exc):
                raise exc
            return f"Error running '{name}': {exc}"

        return f"Unknown tool: {name}"

    def _visual_get_screen_elements(self) -> list[dict[str, Any]]:
        """
        Uses Azure OpenAI Vision API (GPT-4o-mini) to detect text and coordinates
        from a clean screenshot of the device.
        """
        logger.info("Taking visual screenshot for OCR elements detection...")
        try:
            # Take clean screenshot (no grid overlay)
            screenshot = self.device.take_screenshot(draw_grid=False, max_size=_SCREENSHOT_SIZE_GAME)
        except Exception as e:
            logger.exception("Failed to take screenshot for visual elements detection: %s", e)
            return []

        prompt = """\
Analyze the provided screenshot of a mobile game. Your task is to detect and list all visible text elements, buttons, menu choices, and clickable labels.
For each element, you must provide:
1. The exact text content or a very close description if it's an icon with text.
2. The normalized coordinates (x, y) corresponding to the center of the element, using a 0-1000 scale.
   - (0, 0) is the top-left corner of the screen.
   - (1000, 1000) is the bottom-right corner of the screen.
   - (500, 500) is the center of the screen.

Respond ONLY with a valid JSON object matching this schema:
{
  "elements": [
    {"text": "element text", "x": center_x, "y": center_y},
    ...
  ]
}

Do not include any other markdown formatting outside of the JSON block. Do not include ```json ... ``` formatting. Just output the raw JSON object.
"""
        messages = [
            {
                "role": "system",
                "content": "You are a precise Visual OCR assistant. You only output valid JSON representing detected UI text elements."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{screenshot}",
                            "detail": "auto",
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ]

        try:
            logger.info("Calling Azure OpenAI Visual OCR on %s...", AZURE_OPENAI_DEPLOYMENT_FAST)
            response = self.client.chat.completions.create(
                model=AZURE_OPENAI_DEPLOYMENT_FAST,
                messages=messages,
                response_format={"type": "json_object"},
                max_tokens=1024,
            )
            content = response.choices[0].message.content
            logger.info("Visual OCR response content: %s", content)
            data = json.loads(content)
            elements = data.get("elements", [])
            valid_elements = []
            for el in elements:
                if "text" in el and "x" in el and "y" in el:
                    valid_elements.append({
                        "text": str(el["text"]),
                        "x": int(el["x"]),
                        "y": int(el["y"])
                    })
            logger.info("Successfully parsed %d visual elements", len(valid_elements))
            return valid_elements
        except Exception as e:
            logger.exception("Error in _visual_get_screen_elements: %s", e)
            return []

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self, user_prompt: str) -> str:
        """
        Execute a natural-language task on the device.
        Returns a human-readable outcome string.
        """
        logger.info("Task: %s", user_prompt)

        # System prompt is the first message; stays for the entire session.
        messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT},
        ]

        # Determine package for initial screenshot
        active_package = ""
        try:
            active_package = self.device.get_current_package()
        except Exception:
            pass
        use_grid = bool(active_package and "com.netflix.NGP" in active_package)

        # Seed: initial screenshot + task description
        seed_size = _SCREENSHOT_SIZE_GAME if use_grid else _SCREENSHOT_SIZE_NAV
        screenshot = self.device.take_screenshot(draw_grid=use_grid, max_size=seed_size)
        messages.append(
            _user_screenshot_message(
                screenshot,
                f"Task: {user_prompt}\n\nAnalyse the screen and begin.",
            )
        )

        # Rolling list of (tool_name, args_json_str) used for repetition detection.
        # Capped at 10 entries; older calls drop off the front.
        recent_calls: list[tuple[str, str]] = []

        for step in range(1, MAX_ITERATIONS + 1):
            logger.info("─── Step %d / %d ───", step, MAX_ITERATIONS)

            # ── History trimming: keep system + seed + last N rounds safely ───
            # Ensure we do not slice in the middle of an assistant tool_calls sequence 
            # and its corresponding tool responses, which causes API error 400.
            MAX_TAIL = 15
            if len(messages) > 2 + MAX_TAIL:
                system_and_seed = [messages[0], messages[1]]
                remaining = messages[2:]
                
                # Scan backwards from the tail target to find a safe user screenshot message boundary
                start_idx = len(remaining) - MAX_TAIL
                while start_idx > 0:
                    msg = remaining[start_idx]
                    if msg.get("role") == "user" and isinstance(msg.get("content"), list):
                        break
                    start_idx -= 1
                messages = system_and_seed + remaining[start_idx:]

            # Dynamically determine the active foreground package
            active_package = ""
            try:
                active_package = self.device.get_current_package()
                logger.info("Active foreground package: %s", active_package)
            except Exception as e:
                logger.warning("Could not retrieve current package: %s", e)

            # Route to gpt-4o for games, home launchers, and search/find tasks for superior vision.
            is_game = bool(active_package and "com.netflix.NGP" in active_package)
            is_home = bool(active_package and any(l in active_package for l in ("home", "launcher")))
            is_search_task = any(word in user_prompt.lower() for word in ("search", "find", "look for"))
            
            if is_game or is_home or is_search_task:
                model_deployment = AZURE_OPENAI_DEPLOYMENT
                model_label = "gpt-4o"
            else:
                model_deployment = AZURE_OPENAI_DEPLOYMENT_FAST
                model_label = "gpt-4o-mini"

            logger.info("Selected model deployment: %s (%s)", model_label, model_deployment)
            print(f"\n🤖 [Step {step}/{MAX_ITERATIONS}] Analyzing screen screenshot using {model_label}...")

            response = self.client.chat.completions.create(
                model=model_deployment,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=1024,
            )

            choice = response.choices[0]
            finish = choice.finish_reason
            msg = choice.message

            logger.info("finish_reason=%s", finish)

            if msg.content:
                print(f"💭 AI Thinking:\n{msg.content}\n")
                logger.info("AI Thinking: %s", msg.content)

            # ── Store assistant message ────────────────────────────────────
            # Build a clean dict so the messages list stays JSON-serialisable.
            assistant_entry: dict = {"role": "assistant", "content": msg.content}
            if msg.tool_calls:
                assistant_entry["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
            messages.append(assistant_entry)

            # ── Natural finish (no tool calls) ─────────────────────────────
            if finish == "stop":
                print(f"🏁 Agent finished naturally: {msg.content or '(no text)'}")
                return f"Agent finished: {msg.content or '(no text)'}"

            # ── Tool calls ────────────────────────────────────────────────
            if finish != "tool_calls":
                return f"Unexpected finish_reason: {finish}"

            task_outcome: str | None = None

            # ── Parallel vs sequential tool dispatch ──────────────────────────
            # When every tool in this response batch is read-only (e.g. `wait`
            # + `get_screen_elements`), run them concurrently with a thread pool.
            # Device-mutating tools (tap, swipe, type, …) always run sequentially
            # because order matters and Appium is not thread-safe for writes.
            all_read_only = (
                len(msg.tool_calls) > 1
                and all(tc.function.name in _READ_ONLY_TOOLS for tc in msg.tool_calls)
            )

            if all_read_only:
                logger.info("Running %d read-only tools in parallel", len(msg.tool_calls))
                with ThreadPoolExecutor(max_workers=len(msg.tool_calls)) as pool:
                    future_to_tc = {
                        pool.submit(
                            self._run_tool,
                            tc.function.name,
                            json.loads(tc.function.arguments),
                        ): tc
                        for tc in msg.tool_calls
                    }
                    tool_results: dict[str, str] = {}
                    for fut in as_completed(future_to_tc):
                        tc = future_to_tc[fut]
                        tool_results[tc.id] = fut.result()
                ordered_calls = [(tc, tool_results[tc.id]) for tc in msg.tool_calls]
            else:
                ordered_calls = [
                    (tc, self._run_tool(tc.function.name, json.loads(tc.function.arguments)))
                    for tc in msg.tool_calls
                ]

            for tc, result_text in ordered_calls:
                fn_name = tc.function.name
                fn_args = json.loads(tc.function.arguments)

                # ── Repetition detection ──────────────────────────────────────
                call_key = (fn_name, tc.function.arguments)
                recent_calls.append(call_key)
                if len(recent_calls) > 10:
                    recent_calls.pop(0)
                repeat_count = recent_calls.count(call_key)

                print(f"🔧 Calling Tool: {fn_name}({fn_args})")
                logger.info("Tool Response: %s", result_text)
                print(f"📥 Tool Response: {result_text}")

                # Tool results go as individual role=tool messages
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result_text,
                    }
                )

                # Inject a warning when the same call is repeated 3+ times
                if repeat_count >= 3:
                    warning = (
                        f"Warning: '{fn_name}' with the same arguments has been called "
                        f"{repeat_count} times in a row with no visible change on screen. "
                        "You MUST try a completely different approach — different coordinates, "
                        "a different tool, or a longer wait."
                    )
                    logger.warning(warning)
                    messages.append({"role": "user", "content": warning})

                if fn_name == "task_complete":
                    print(f"✅ Task Complete Summary: {result_text}")
                    if not task_outcome or not task_outcome.startswith("Failed:"):
                        task_outcome = f"Done: {result_text}"
                elif fn_name == "task_failed":
                    print(f"❌ Task Failed Reason: {result_text}")
                    task_outcome = f"Failed: {result_text}"

            if task_outcome:
                return task_outcome

            # ── Screenshot after all tools ran; attach as next user message ─
            # Re-read the package so a tool that just launched a game is detected.
            try:
                active_package = self.device.get_current_package()
            except Exception:
                pass
            in_game = bool(active_package and "com.netflix.NGP" in active_package)
            use_grid = in_game
            shot_size = _SCREENSHOT_SIZE_GAME if in_game else _SCREENSHOT_SIZE_NAV

            if in_game:
                # Stabilization algorithm: poll every 0.4 s until the screen stops
                # moving (animations settle), capped at 3 s.  Much faster than a
                # fixed 2 s sleep when the screen settles in < 1 s.
                screenshot = _wait_for_stable_screen(
                    self.device, draw_grid=use_grid, max_size=shot_size,
                    max_wait_s=3.0, poll_s=0.4,
                )
            else:
                self.device.wait(POST_ACTION_WAIT)
                screenshot = self.device.take_screenshot(
                    draw_grid=use_grid, max_size=shot_size
                )

            messages.append(
                _user_screenshot_message(
                    screenshot,
                    "Current screen after your actions. Continue the task.",
                )
            )

        return f"Stopped after {MAX_ITERATIONS} steps without completing the task."


# ── Helpers ────────────────────────────────────────────────────────────────────

# Tools that only read device state and never mutate it.
# These are safe to run concurrently with other read-only tools.
_READ_ONLY_TOOLS = frozenset({"wait", "get_screen_elements"})

# Screenshot pixels: game screens need more detail for coordinate precision;
# navigation screens are text-heavy and 512 px is plenty for GPT-4o-mini.
_SCREENSHOT_SIZE_GAME = 768
_SCREENSHOT_SIZE_NAV  = 512


def _user_screenshot_message(screenshot_b64: str, text: str) -> dict:
    """OpenAI vision user message with base64 JPEG image."""
    return {
        "role": "user",
        "content": [
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{screenshot_b64}",
                    "detail": "auto",
                },
            },
            {"type": "text", "text": text},
        ],
    }


def _wait_for_stable_screen(
    device,
    draw_grid: bool,
    max_size: int,
    max_wait_s: float = 3.0,
    poll_s: float = 0.4,
    stable_threshold: int = 20,
) -> str:
    """
    Screen-stabilization algorithm using pixel-level image diffing.

    Takes screenshots every poll_s seconds and compares consecutive frames
    with PIL.ImageChops.difference (C-level, fast).  Returns as soon as the
    maximum pixel delta across the entire frame drops below stable_threshold,
    meaning all animations / transitions have settled.  Falls back to the
    latest screenshot if max_wait_s elapses without stabilising.

    stable_threshold (0-255): how much any single pixel may change between
    two frames before the screen is considered still in motion.  20 is
    robust against JPEG re-encoding noise (~3-5 levels) while catching
    button highlights, loading spinners, and tile animations.
    """
    deadline = time.monotonic() + max_wait_s
    prev_b64 = device.take_screenshot(draw_grid=draw_grid, max_size=max_size)

    while time.monotonic() < deadline:
        time.sleep(poll_s)
        curr_b64 = device.take_screenshot(draw_grid=draw_grid, max_size=max_size)

        prev_img = Image.open(BytesIO(base64.b64decode(prev_b64))).convert("L")
        curr_img = Image.open(BytesIO(base64.b64decode(curr_b64))).convert("L")

        if prev_img.size == curr_img.size:
            _, max_diff = ImageChops.difference(prev_img, curr_img).getextrema()
            if max_diff <= stable_threshold:
                elapsed = max_wait_s - (deadline - time.monotonic())
                logger.info("Screen stable in %.2f s (max Δpx=%d)", elapsed, max_diff)
                return curr_b64

        prev_b64 = curr_b64

    logger.info("Screen-stabilization timeout after %.1f s", max_wait_s)
    return prev_b64
