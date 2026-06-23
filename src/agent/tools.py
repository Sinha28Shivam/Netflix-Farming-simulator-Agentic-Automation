"""
Tool schemas in OpenAI function-calling format.
Keep in sync with AppiumController methods in appium_controller.py.

OpenAI shape:
  {"type": "function", "function": {"name": ..., "description": ..., "parameters": <JSON Schema>}}
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_netflix",
            "description": (
                "Launch / bring-to-foreground the Netflix app on the device. "
                "Call this first if Netflix is not already open."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "tap",
            "description": (
                "Tap at an exact (x, y) coordinate on the screen. "
                "Coordinates must be normalized on a 0-1000 scale: (0,0) is top-left, (1000,1000) is bottom-right. "
                "Prefer tap_element_by_text when the element has readable text."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "Normalized horizontal coordinate (0 to 1000)"},
                    "y": {"type": "integer", "description": "Normalized vertical coordinate (0 to 1000)"},
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "tap_element_by_text",
            "description": (
                "Find a UI element by its visible label and tap it. "
                "More reliable than raw coordinates. "
                "Set exact=true only when the label must match character-for-character."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Visible text on the element"},
                    "exact": {
                        "type": "boolean",
                        "description": "True = exact match, False (default) = substring match",
                    },
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": (
                "Type text into the currently focused input field (e.g. search box). "
                "Clears the field first by default."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to enter"},
                    "clear_first": {
                        "type": "boolean",
                        "description": "Clear existing text before typing (default true)",
                    },
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "press_back",
            "description": "Press the Android Back button to navigate to the previous screen.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "press_home",
            "description": "Press the Android Home button.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "press_enter",
            "description": "Press the Enter / Search key on the keyboard (submit a search).",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "scroll",
            "description": "Scroll the screen to reveal off-screen content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "direction": {
                        "type": "string",
                        "enum": ["up", "down", "left", "right"],
                    },
                    "times": {
                        "type": "integer",
                        "description": "How many scroll steps (default 1)",
                    },
                },
                "required": ["direction"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "swipe",
            "description": (
                "Free-form swipe between two points. "
                "All coordinates are on a 0-1000 normalized scale."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_x": {"type": "integer", "description": "Starting normalized horizontal coordinate (0 to 1000)"},
                    "start_y": {"type": "integer", "description": "Starting normalized vertical coordinate (0 to 1000)"},
                    "end_x": {"type": "integer", "description": "Ending normalized horizontal coordinate (0 to 1000)"},
                    "end_y": {"type": "integer", "description": "Ending normalized vertical coordinate (0 to 1000)"},
                    "duration_ms": {
                        "type": "integer",
                        "description": "Duration in milliseconds (default 500)",
                    },
                },
                "required": ["start_x", "start_y", "end_x", "end_y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "long_press",
            "description": (
                "Long-press at coordinates to open context menus or reveal tooltips. "
                "Coordinates must be normalized on a 0-1000 scale: (0,0) is top-left."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "Normalized horizontal coordinate (0 to 1000)"},
                    "y": {"type": "integer", "description": "Normalized vertical coordinate (0 to 1000)"},
                    "duration_ms": {
                        "type": "integer",
                        "description": "Hold duration in milliseconds (default 1000)",
                    },
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wait",
            "description": (
                "Pause for N seconds while an animation, loading spinner, or transition completes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {
                        "type": "number",
                        "description": "Seconds to wait (0.5 – 360)",
                    }
                },
                "required": ["seconds"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_screen_elements",
            "description": (
                "Return a JSON list of all visible text elements with their (x, y) center "
                "coordinates and bounding boxes. Useful when the screenshot alone is "
                "insufficient to identify element positions."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "task_complete",
            "description": (
                "Signal that the user's task has been fully accomplished. "
                "Call this as the LAST action once the goal is confirmed on screen."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "One-sentence description of what was achieved",
                    }
                },
                "required": ["summary"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "task_failed",
            "description": (
                "Signal that the task cannot be completed, with a clear reason. "
                "Use only when all reasonable attempts have been exhausted."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": "Why the task could not be completed",
                    }
                },
                "required": ["reason"],
            },
        },
    },
]
