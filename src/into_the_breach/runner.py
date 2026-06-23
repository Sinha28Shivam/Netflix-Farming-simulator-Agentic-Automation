"""
Into the Breach — scenario runner.

Executes one or all of the 10 defined scenarios through the Netflix AI agent
and produces a structured pass/fail report.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from into_the_breach.game import IntoTheBreachGame
from into_the_breach.scenarios import SCENARIOS

if TYPE_CHECKING:
    from agent.core import NetflixAgent

logger = logging.getLogger(__name__)


class ScenarioRunner:
    """
    Runs Into the Breach scenarios against a live NetflixAgent session.

    Usage::

        agent = NetflixAgent()
        agent.connect()
        runner = ScenarioRunner(agent)

        results = runner.run_all()
        runner.print_report(results)

        result = runner.run_one(6)   # run only scenario 6
    """

    def __init__(self, agent: "NetflixAgent") -> None:
        self.agent = agent
        self.game = IntoTheBreachGame(agent.device)

    # ── Public API ─────────────────────────────────────────────────────────────

    def run_one(self, scenario_id: int) -> dict:
        """Run a single scenario by its 1-based ID."""
        matches = [s for s in SCENARIOS if s["id"] == scenario_id]
        if not matches:
            raise ValueError(
                f"No Into the Breach scenario with id={scenario_id}. "
                f"Valid ids: {[s['id'] for s in SCENARIOS]}"
            )
        return self._execute(matches[0])

    def run_all(self, scenario_ids: list[int] | None = None) -> list[dict]:
        """Run all (or a subset of) scenarios sequentially."""
        targets = (
            [s for s in SCENARIOS if s["id"] in scenario_ids]
            if scenario_ids
            else SCENARIOS
        )
        results = []
        for scenario in targets:
            result = self._execute(scenario)
            results.append(result)
            self._cleanup_after_scenario()
        return results

    def print_report(self, results: list[dict]) -> None:
        """Print a human-readable pass/fail report to stdout."""
        passed = [r for r in results if r["passed"]]
        failed = [r for r in results if not r["passed"]]

        width = 72
        print("\n" + "=" * width)
        print(" Into the Breach — Scenario Run Report".center(width))
        print("=" * width)

        for r in results:
            status = "✅ PASS" if r["passed"] else "❌ FAIL"
            print(f"\n  [{r['id']:>2}] {r['name']}")
            print(f"       Status : {status}")
            print(f"       Tags   : {', '.join(r['tags'])}")
            print(f"       Result : {r['agent_result'][:120]}")
            print(f"       Time   : {r['elapsed_s']:.1f} s")

        print("\n" + "─" * width)
        print(
            f"  Total: {len(results)}  |  "
            f"Passed: {len(passed)}  |  "
            f"Failed: {len(failed)}"
        )
        if failed:
            print(f"  Failed IDs: {[r['id'] for r in failed]}")
        print("=" * width + "\n")

    # ── Internal ──────────────────────────────────────────────────────────────

    def _execute(self, scenario: dict) -> dict:
        logger.info(
            "▶ Scenario %d/%d: %s",
            scenario["id"],
            len(SCENARIOS),
            scenario["name"],
        )
        print(
            f"\n{'─'*60}\n"
            f"  Scenario {scenario['id']}: {scenario['name']}\n"
            f"  {scenario['description']}\n"
            f"{'─'*60}"
        )

        t0 = time.monotonic()
        try:
            agent_result = self.agent.run(scenario["prompt"])
        except Exception as exc:
            logger.exception("Scenario %d raised an exception", scenario["id"])
            agent_result = f"Exception: {exc}"

        elapsed = time.monotonic() - t0
        passed = agent_result.startswith("Done:")

        result = {
            "id": scenario["id"],
            "name": scenario["name"],
            "description": scenario["description"],
            "tags": scenario["tags"],
            "agent_result": agent_result,
            "passed": passed,
            "elapsed_s": elapsed,
        }

        status = "✅ PASSED" if passed else "❌ FAILED"
        logger.info("Scenario %d %s (%.1f s)", scenario["id"], status, elapsed)
        return result

    def _cleanup_after_scenario(self) -> None:
        """
        Return to Netflix home between scenarios so each test starts clean.
        IntoTheBreachGame.exit_game() uses the in-game menu, not press_back.
        """
        try:
            pkg = self.agent.device.get_current_package()
            if "com.netflix.NGP" in pkg:
                logger.info("Cleanup: exiting game via in-game menu")
                self.game.exit_game()
            self.agent.device.open_netflix()
            self.agent.device.wait(2.0)
        except Exception as exc:
            logger.warning("Cleanup step failed (non-fatal): %s", exc)
