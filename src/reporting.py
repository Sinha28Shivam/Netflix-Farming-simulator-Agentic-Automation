"""
Multi-format report generator (CSV, JSON, Markdown) with AI completion analysis.
"""

import os
import csv
import json
import logging
from config import AZURE_OPENAI_DEPLOYMENT

logger = logging.getLogger(__name__)


def save_all_reports(results: list[dict], agent, game_name: str) -> None:
    """
    Generates and saves CSV, JSON, and MD reports for the scenario results.
    Creates a 'reports/' directory in the workspace root if not present.
    """
    # reports/ folder in the project root (adjacent to src/)
    src_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(src_dir)
    reports_dir = os.path.join(project_root, "reports", game_name)
    os.makedirs(reports_dir, exist_ok=True)
    
    # 1. Save JSON
    json_path = os.path.join(reports_dir, f"report_{game_name}.json")
    try:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        logger.info("Saved JSON report to %s", json_path)
    except Exception as exc:
        logger.error("Failed to save JSON report: %s", exc)

    # 2. Save CSV
    csv_path = os.path.join(reports_dir, f"report_{game_name}.csv")
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Name", "Description", "Tags", "Passed", "Elapsed (s)", "Agent Result"])
            for r in results:
                writer.writerow([
                    r.get("id"),
                    r.get("name"),
                    r.get("description"),
                    ", ".join(r.get("tags", [])),
                    "PASS" if r.get("passed") else "FAIL",
                    f"{r.get('elapsed_s', 0.0):.2f}",
                    r.get("agent_result")
                ])
        logger.info("Saved CSV report to %s", csv_path)
    except Exception as exc:
        logger.error("Failed to save CSV report: %s", exc)

    # 3. Generate AI Analysis and Save Markdown
    ai_analysis = "AI analysis could not be generated."
    try:
        ai_analysis = _generate_ai_analysis(results, agent, game_name)
    except Exception as exc:
        logger.error("Failed to generate AI analysis: %s", exc)

    md_path = os.path.join(reports_dir, f"report_{game_name}.md")
    try:
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(_build_md_report(results, ai_analysis, game_name))
        logger.info("Saved Markdown report to %s", md_path)
    except Exception as exc:
        logger.error("Failed to save MD report: %s", exc)

    # Print summary message
    print("\n" + "=" * 60)
    print(" Reports Successfully Generated".center(60))
    print("=" * 60)
    print(f"  JSON : {json_path}")
    print(f"  CSV  : {csv_path}")
    print(f"  MD   : {md_path}")
    print("=" * 60 + "\n")


def _generate_ai_analysis(results: list[dict], agent, game_name: str) -> str:
    """
    Constructs a prompt with test results and calls Azure OpenAI to analyze them.
    """
    if not agent or not hasattr(agent, "client"):
        return "AI analysis skipped: agent client not available."

    passed = [r for r in results if r.get("passed")]
    failed = [r for r in results if not r.get("passed")]

    summary_data = []
    for r in results:
        summary_data.append({
            "id": r.get("id"),
            "name": r.get("name"),
            "passed": r.get("passed"),
            "agent_result": r.get("agent_result")
        })

    prompt = (
        f"You are a Quality Assurance AI Analyst. Review the following test execution results for the game '{game_name}':\n\n"
        f"SUMMARY:\n"
        f"- Total Scenarios: {len(results)}\n"
        f"- Passed: {len(passed)}\n"
        f"- Failed: {len(failed)}\n\n"
        f"DETAILED RESULTS:\n"
        f"{json.dumps(summary_data, indent=2)}\n\n"
        f"Please provide a structured QA report focusing on:\n"
        f"1. Executive Summary: High-level status of the automation run.\n"
        f"2. Failure Analysis: If any scenarios failed, diagnose the failure based on the 'agent_result' message, suggesting possible root causes (e.g. app UI loading too slowly, element not found, coordinate misalignment, auth issues).\n"
        f"3. Recommendations: Actionable suggestions for stabilizing the tests or fixing issues in the application/automation."
    )

    try:
        response = agent.client.chat.completions.create(
            model=AZURE_OPENAI_DEPLOYMENT,
            messages=[
                {"role": "system", "content": "You are a professional QA automation analyst. Write clean, professional Markdown reports."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1500,
            temperature=0.3
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        logger.error("LLM call for analysis failed: %s", exc)
        return f"AI analysis failed to generate: {exc}"


def _build_md_report(results: list[dict], ai_analysis: str, game_name: str) -> str:
    """
    Constructs a clean Markdown report summarizing the results and attaching the AI analysis.
    """
    passed = [r for r in results if r.get("passed")]
    failed = [r for r in results if not r.get("passed")]
    total_time = sum(r.get("elapsed_s", 0.0) for r in results)
    pass_rate = (len(passed) / len(results) * 100) if results else 0.0

    md = []
    md.append(f"# QA Automation Execution Report - {game_name}")
    md.append("")
    md.append("## Execution Metrics")
    md.append("")
    md.append(f"| Metric | Value |")
    md.append(f"| :--- | :--- |")
    md.append(f"| **Total Scenarios** | {len(results)} |")
    md.append(f"| **Passed** | {len(passed)} |")
    md.append(f"| **Failed** | {len(failed)} |")
    md.append(f"| **Pass Rate** | {pass_rate:.1f}% |")
    md.append(f"| **Total Duration** | {total_time:.2f} s |")
    md.append("")
    md.append("## Scenario Summary Table")
    md.append("")
    md.append("| ID | Scenario Name | Status | Duration (s) | Agent Result |")
    md.append("| :---: | :--- | :---: | :---: | :--- |")
    for r in results:
        status_emoji = "✅ PASS" if r.get("passed") else "❌ FAIL"
        clean_result = r.get("agent_result", "").replace("\n", " ").replace("|", "\\|")
        md.append(f"| {r.get('id')} | {r.get('name')} | {status_emoji} | {r.get('elapsed_s', 0.0):.1f}s | {clean_result} |")
    md.append("")
    md.append("## AI Failure & Pass Analysis")
    md.append("")
    md.append(ai_analysis)
    md.append("")

    return "\n".join(md)
