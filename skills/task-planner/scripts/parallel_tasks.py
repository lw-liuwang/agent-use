"""Analyze explicit plan dependencies and time estimates.

Modified for agent-use on 2026-12-10; source and changes in ../UPSTREAM.md.
"""

import argparse
import json
from pathlib import Path
import sys

from plan_tasks import critical_path, dependency_groups, parse_tasks, replace_section


def analyze_tasks(tasks):
    groups = dependency_groups(tasks)
    path = None
    estimate = None
    if all(task["estimated_hours"] is not None for task in tasks):
        path, parallel_hours = critical_path(tasks, groups)
        serial_hours = sum(task["estimated_hours"] for task in tasks)
        estimate = {
            "serial_hours": serial_hours,
            "parallel_hours": parallel_hours,
            "saved_hours": serial_hours - parallel_hours,
        }
    return {
        "parallel_groups": groups,
        "critical_path": path,
        "time_estimate": estimate,
        "tasks": tasks,
    }


def format_text(analysis):
    estimate = analysis["time_estimate"]
    task_map = {task["id"]: task for task in analysis["tasks"]}
    lines = ["Dependency analysis", ""]
    if estimate is None:
        lines.append("Critical path and time estimates were not calculated. Set Estimated time for every task.")
    else:
        lines.extend((
            f"Serial estimate: {estimate['serial_hours']:g}h",
            f"Critical path estimate: {estimate['parallel_hours']:g}h",
            "The parallel estimate assumes enough workers and no other delays.",
        ))
    lines.extend(("Groups describe dependencies. Check task status before starting work.", ""))
    for number, group in enumerate(analysis["parallel_groups"], 1):
        lines.append(f"Group {number}:")
        for task_id in group:
            task = task_map[task_id]
            duration = "" if task["estimated_hours"] is None else f" {task['estimated_hours']:g}h"
            lines.append(f"  {task_id}: {task['title']} [{task['priority']}, {task['status']}]{duration}")
    if analysis["critical_path"] is not None:
        lines.extend(("", f"Critical path: {' -> '.join(analysis['critical_path'])}"))
    if "execution_order" in analysis:
        lines.extend(("", f"Suggested order: {', '.join(analysis['execution_order'])}"))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Analyze explicit plan dependencies and time estimates")
    parser.add_argument("--file", "-f", required=True, type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--optimize", "-o", action="store_true", help="Order each dependency group by priority, then duration")
    parser.add_argument("--insert", "-i", action="store_true", help="Add or replace the analysis section in the plan")
    args = parser.parse_args()
    try:
        content = args.file.read_text(encoding="utf-8")
        analysis = analyze_tasks(parse_tasks(content))
        if args.optimize:
            task_map = {task["id"]: task for task in analysis["tasks"]}
            analysis["execution_order"] = [
                task["id"] for group in analysis["parallel_groups"]
                for task in sorted((task_map[task_id] for task_id in group), key=lambda task: (
                    task["priority"], task["estimated_hours"] if task["estimated_hours"] is not None else float("inf")
                ))
            ]
        if args.insert:
            args.file.write_text(replace_section(content, "## Dependency analysis", format_text(analysis)), encoding="utf-8")
        print(json.dumps(analysis, ensure_ascii=False, allow_nan=False, indent=2) if args.format == "json" else format_text(analysis))
        return 0
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
