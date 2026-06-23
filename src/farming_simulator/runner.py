"""
Farming Simulator — scenario runner.

Executes one or all of the 9 defined scenarios through the Netflix AI agent
and produces a structured pass/fail report.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from farming_simulator.game import FarmingSimulatorGame
from farming_simulator.scenarios import SCENARIOS

if TYPE_CHECKING:
    from agent.core import NetflixAgent

logger = logging.getLogger(__name__)


class ScenarioRunner:
    """
    Runs Farming Simulator scenarios against a live NetflixAgent session.

    Usage::

        agent = NetflixAgent()
        agent.connect()
        runner = ScenarioRunner(agent)

        # Run all scenarios
        results = runner.run_all()
        runner.print_report(results)

        # Run a single scenario by ID
        result = runner.run_one(3)
    """

    def __init__(self, agent: "NetflixAgent") -> None:
        self.agent = agent
        self.game = FarmingSimulatorGame(agent.device)

    # ── Public API ─────────────────────────────────────────────────────────────

    def run_one(self, scenario_id: int) -> dict:
        """Run a single scenario by its 1-based ID and return a result dict."""
        matches = [s for s in SCENARIOS if s["id"] == scenario_id]
        if not matches:
            raise ValueError(
                f"No Farming Simulator scenario with id={scenario_id}. "
                f"Valid ids: {[s['id'] for s in SCENARIOS]}"
            )
        return self._execute(matches[0])

    def run_all(self, scenario_ids: list[int] | None = None) -> list[dict]:
        """
        Run all (or a subset of) scenarios sequentially and return results.

        Parameters
        ----------
        scenario_ids:
            Optional list of 1-based IDs to run.  Runs all 9 if omitted.
        """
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
        print(" Farming Simulator — Scenario Run Report".center(width))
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
        """Run a single scenario dict and return an enriched result dict."""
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
        Best-effort cleanup between scenarios: quit the game if still running
        and return to the Netflix home screen so the next scenario starts clean.
        """
        try:
            if self.game.is_running():
                logger.info("Cleanup: game still running, attempting quit via menu")
                self.game.quit_via_menu()
            # Return to Netflix home
            self.agent.device.open_netflix()
            self.agent.device.wait(2.0)
        except Exception as exc:
            logger.warning("Cleanup step failed (non-fatal): %s", exc)
