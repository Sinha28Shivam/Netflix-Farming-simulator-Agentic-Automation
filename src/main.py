"""
Entry point for the Netflix AI agent.

Usage examples
──────────────
# Default task (open Netflix → search Into the Breach → install if needed)
python main.py

# Custom one-off task
python main.py "Open Netflix, search for Oxenfree, and install it if not installed"

# Interactive REPL (run multiple tasks in the same Appium session)
python main.py --interactive
"""

import sys
import io
import argparse
import logging

# Force UTF-8 encoding on Windows to prevent UnicodeEncodeError with emojis
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

from agent import NetflixAgent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("netflix_agent.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

DEFAULT_TASK = (
    "Open Netflix. "
    "Search for the game 'Into the Breach'. "
    "If the game is not installed, install it. "
    "If it is already installed, confirm that."
    "Launch the game and follow the order and play the game."
    "Play the game with smart brain and make sure to win the game."
    "Play the game for 5 minutes and then exit the game."
)


def _run_task(agent: NetflixAgent, prompt: str) -> None:
    print(f"\n► Task: {prompt}\n")
    result = agent.run(prompt)
    print(f"\n✓ Result: {result}\n")
    logger.info("Task result: %s", result)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI-powered Netflix automation agent (Claude + Appium)"
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default=None,
        help="Natural-language task to execute",
    )
    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="REPL mode: run multiple tasks in one Appium session",
    )
    parser.add_argument(
        "--game",
        "-g",
        choices=["into_the_breach", "farming_simulator", "bloons_td_6"],
        help="Select a game to run scenarios for",
    )
    parser.add_argument(
        "--scenario",
        "-s",
        type=int,
        help="Run a specific scenario ID (integer). If omitted and --game is set, runs all scenarios.",
    )
    parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        help="List all scenarios for the selected game",
    )
    args = parser.parse_args()

    if args.list:
        if not args.game:
            parser.error("--list requires --game to be specified.")
        
        if args.game == "into_the_breach":
            import into_the_breach
            scenarios = into_the_breach.SCENARIOS
            game_title = "Into the Breach"
        elif args.game == "bloons_td_6":
            import bloons_td_6
            scenarios = bloons_td_6.SCENARIOS
            game_title = "Bloons TD 6"
        else:
            import farming_simulator
            scenarios = farming_simulator.SCENARIOS
            game_title = "Farming Simulator"

        print(f"\nAvailable Scenarios for {game_title}:")
        print("─" * 60)
        for s in scenarios:
            print(f"  [{s['id']:>2}] {s['name']}")
            print(f"       Description: {s['description']}")
        print("─" * 60 + "\n")
        return

    agent = NetflixAgent()
    try:
        if args.game:
            if args.game == "into_the_breach":
                import into_the_breach
                runner_class = into_the_breach.ScenarioRunner
                game_title = "Into the Breach"
            elif args.game == "bloons_td_6":
                import bloons_td_6
                runner_class = bloons_td_6.ScenarioRunner
                game_title = "Bloons TD 6"
            else:
                import farming_simulator
                runner_class = farming_simulator.ScenarioRunner
                game_title = "Farming Simulator"

            print("Connecting to Appium…")
            agent.connect()
            print("Connected.\n")

            runner = runner_class(agent)
            if args.scenario is not None:
                print(f"Running scenario {args.scenario} for {game_title}...")
                result = runner.run_one(args.scenario)
                results = [result]
            else:
                print(f"Running all scenarios for {game_title}...")
                results = runner.run_all()
            
            runner.print_report(results)

            try:
                import reporting
                reporting.save_all_reports(results, agent, args.game)
            except Exception as exc:
                print(f"⚠️ Warning: Could not generate reports: {exc}")
            return

        print("Connecting to Appium…")
        agent.connect()
        print("Connected.\n")

        if args.interactive:
            print("Netflix AI Agent — Interactive Mode  (type 'quit' to exit)")
            print("─" * 60)
            while True:
                try:
                    prompt = input("Task> ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if not prompt:
                    continue
                if prompt.lower() in ("quit", "exit", "q"):
                    break
                _run_task(agent, prompt)
        else:
            _run_task(agent, args.prompt or DEFAULT_TASK)

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    except Exception as exc:
        print("\n❌ Fatal Error: Could not run the agent.")
        print(f"Error details: {exc}")
        print("\n💡 Troubleshooting suggestions:")
        print("1. Ensure your Appium Server is running (usually on http://127.0.0.1:4723).")
        print("2. Make sure your Android SDK environment variables are set in the terminal starting Appium:")
        print("   - set ANDROID_HOME=C:\\Program Files (x86)")
        print("   - set PATH=%PATH%;C:\\Program Files (x86)\\platform-tools")
        print("3. Ensure the emulator/device is active by running 'adb devices'.\n")
        logger.exception("Fatal error: %s", exc)
        sys.exit(1)
    finally:
        print("Disconnecting…")
        agent.disconnect()


if __name__ == "__main__":
    main()
