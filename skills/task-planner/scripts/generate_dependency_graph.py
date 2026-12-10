"""Generate a Mermaid graph from explicit plan dependencies.

Modified for agent-use on 2026-12-10; source and changes in ../UPSTREAM.md.
"""

import argparse
from pathlib import Path
import sys

from plan_tasks import critical_path, dependency_groups, parse_tasks, replace_section


STATUS_STYLES = {
    "pending": "fill:#f9f9f9,stroke:#333,stroke-width:2px",
    "in_progress": "fill:#fff3cd,stroke:#ffc107,stroke-width:2px",
    "completed": "fill:#d4edda,stroke:#28a745,stroke-width:2px",
    "blocked": "fill:#f8d7da,stroke:#dc3545,stroke-width:2px",
}


def generate_mermaid(tasks, path):
    id_map = {task["id"]: f"T{index}" for index, task in enumerate(tasks, 1)}
    critical_edges = set(zip(path, path[1:]))
    lines = ["graph TD"]
    for task in tasks:
        label = f"{task['id']}: {task['title']}"
        label = label.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
        lines.append(f'    {id_map[task["id"]]}["{label}"]')
    for task in tasks:
        for dependency in task["dependencies"]:
            arrow = "==>" if (dependency, task["id"]) in critical_edges else "-->"
            lines.append(f"    {id_map[dependency]} {arrow} {id_map[task['id']]}")
    for task in tasks:
        lines.append(f"    style {id_map[task['id']]} {STATUS_STYLES[task['status']]}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Generate a Mermaid graph from explicit plan dependencies")
    parser.add_argument("--file", "-f", required=True, type=Path)
    parser.add_argument("--output", "-o", type=Path, help="Write raw Mermaid code to this path")
    parser.add_argument("--insert", "-i", action="store_true", help="Add or replace the graph section in the plan")
    parser.add_argument("--check-cycles", action="store_true", help="Validate dependencies without generating a graph")
    parser.add_argument("--no-summary", action="store_true")
    args = parser.parse_args()
    try:
        content = args.file.read_text(encoding="utf-8")
        tasks = parse_tasks(content)
        groups = dependency_groups(tasks)
        if args.check_cycles:
            print("No dependency cycles.")
            return 0
        if all(task["estimated_hours"] is not None for task in tasks):
            path, hours = critical_path(tasks, groups)
            summary = (
                f"Critical path: {' -> '.join(path)} ({hours:g}h).\n"
                "This estimate uses the given durations and assumes enough workers.\n"
                "Thick arrows mark the critical path.\n"
            )
        else:
            path = []
            summary = "Critical path was not calculated. Set Estimated time for every task.\n"
        code = generate_mermaid(tasks, path)
        summary = "" if args.no_summary else summary + "Check task status before starting work.\n\n"
        markdown = f"{summary}```mermaid\n{code}```\n"
        if args.output:
            args.output.write_text(code, encoding="utf-8")
        if args.insert:
            args.file.write_text(replace_section(content, "## Dependency graph", markdown), encoding="utf-8")
        if not args.output and not args.insert:
            print(markdown, end="")
        return 0
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
