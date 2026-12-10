#!/usr/bin/env python3
"""Update a local Markdown task plan.

Modified for agent-use on 2026-12-10; source and changes in ../UPSTREAM.md.
"""

import argparse
import re
from datetime import datetime
from pathlib import Path


STATUS_ICONS = {
    "pending": "⬜",
    "in_progress": "🔄",
    "completed": "✅",
    "blocked": "⚠️",
}
STATUS_NAMES = {
    "pending": ("Pending", "未开始"),
    "in_progress": ("In progress", "进行中"),
    "completed": ("Completed", "已完成"),
    "blocked": ("Blocked", "阻塞"),
}
STATUS_ALIASES = {
    "待办": "pending",
    "进行中": "in_progress",
    "完成": "completed",
    "阻塞": "blocked",
}
TASK_PATTERN = re.compile(
    r"^####[ \t]+(?P<icon>⬜|🔄|✅|⚠️?)[ \t]+"
    r"(?P<kind>Task|任务)[ \t]+(?P<number>\d+)[:：][ \t]*"
    r"(?P<title>[^\n]*)(?:\n|\Z).*?(?=^#{1,4}[ \t]|\Z)",
    re.MULTILINE | re.DOTALL,
)
STEP_PATTERN = re.compile(r"^([ \t]*\d+\.[ \t]+)\[([ xX])\](.*)$", re.MULTILINE)


def set_field(task_block, labels, value, chinese, after=None):
    pattern = re.compile(
        r"^(-[ \t]+\*\*(?:" + "|".join(map(re.escape, labels)) + r")\*\*:[ \t]*).*$",
        re.MULTILINE,
    )
    if pattern.search(task_block):
        return pattern.sub(lambda match: match[1] + value, task_block, count=1)
    label = labels[1 if chinese else 0]
    line = f"- **{label}**: {value}\n"
    if after:
        anchor = re.search(
            r"^- \*\*(?:" + "|".join(map(re.escape, after)) + r")\*\*:.*(?:\n|\Z)",
            task_block,
            re.MULTILINE,
        )
        if anchor:
            separator = "" if anchor[0].endswith("\n") else "\n"
            return task_block[:anchor.end()] + separator + line + task_block[anchor.end():]
    heading_end = task_block.find("\n")
    if heading_end == -1:
        return task_block + "\n" + line
    return task_block[:heading_end + 1] + line + task_block[heading_end + 1:]


def update_task(task_match, args):
    task_block = task_match[0]
    chinese = task_match["kind"] == "任务"
    steps = list(STEP_PATTERN.finditer(task_block))
    step_index = args.complete_substep if args.complete_substep is not None else args.uncomplete_substep
    if step_index is not None:
        if not 1 <= step_index <= len(steps):
            raise ValueError(f"Step must be between 1 and {len(steps)}.")
        step = steps[step_index - 1]
        checked = "x" if args.complete_substep is not None else " "
        suffix = re.sub(r"[ \t]+[✅🔄]$", "", step[3])
        task_block = task_block[:step.start()] + f"{step[1]}[{checked}]{suffix}" + task_block[step.end():]

    progress = args.progress
    if args.auto_progress:
        steps = STEP_PATTERN.findall(task_block)
        if not steps:
            raise ValueError("The task has no steps.")
        progress = sum(mark.lower() == "x" for _, mark, _ in steps) * 100 // len(steps)

    status = STATUS_ALIASES.get(args.status, args.status)
    if args.block is not None:
        status = "blocked"
        task_block = set_field(task_block, ("Blocking issue", "阻塞问题"), args.block, chinese, ("Dependencies", "依赖"))
    current_status = next(
        state for state, icon in STATUS_ICONS.items()
        if task_match["icon"].rstrip("️") == icon.rstrip("️")
    )
    effective_status = status or current_status
    if effective_status == "completed":
        if progress is not None and progress != 100:
            raise ValueError("A completed task must have 100% progress.")
        progress = 100
    if status:
        icon = STATUS_ICONS[status]
        task_block = re.sub(r"^(####[ \t]+)(?:⬜|🔄|✅|⚠️?)", lambda match: match[1] + icon, task_block, count=1)
        task_block = set_field(task_block, ("Status", "状态"), f"{icon} {STATUS_NAMES[status][chinese]}", chinese)
        if status != "completed":
            task_block = re.sub(r"^- \*\*(?:Completed at|完成时间)\*\*:.*(?:\n|\Z)", "", task_block, flags=re.MULTILINE)
    if progress is not None:
        task_block = set_field(task_block, ("Progress", "进度"), f"{progress}%", chinese, ("Status", "状态"))
    if status in ("in_progress", "completed"):
        labels = ("Started at", "开始时间") if status == "in_progress" else ("Completed at", "完成时间")
        if not any(f"**{label}**" in task_block for label in labels):
            task_block = set_field(task_block, labels, datetime.now().strftime("%Y-%m-%d %H:%M"), chinese, ("Progress", "进度"))
    return task_block


def render_progress_bar(progress):
    filled = progress // 10
    return f"[{'█' * filled}{'░' * (10 - filled)}] {progress}%"


def update_overview(content):
    tasks = list(TASK_PATTERN.finditer(content))
    counts = {status: 0 for status in STATUS_ICONS}
    priorities = {priority: [0, 0] for priority in ("P0", "P1", "P2")}
    for task in tasks:
        for status, icon in STATUS_ICONS.items():
            if task["icon"].rstrip("️") == icon.rstrip("️"):
                counts[status] += 1
                break
        priority = re.search(r"^- \*\*(?:Priority|优先级)\*\*:[ \t]*(P[012])\b", task[0], re.MULTILINE)
        if priority:
            priorities[priority[1]][0] += 1
            priorities[priority[1]][1] += task["icon"] == "✅"

    total = len(tasks)
    completion = counts["completed"] * 100 // total if total else 0
    values = {
        "total": str(total), "总任务数": str(total), "任务总数": str(total),
        "completed": str(counts["completed"]), "已完成": str(counts["completed"]),
        "in progress": str(counts["in_progress"]), "进行中": str(counts["in_progress"]),
        "pending": str(counts["pending"]), "未开始": str(counts["pending"]), "待办": str(counts["pending"]),
        "blocked": str(counts["blocked"]), "阻塞": str(counts["blocked"]),
        "completion": f"{completion}%", "完成率": f"{completion}%",
    }

    def update_table(match):
        columns = [cell.strip().lower() for cell in match[1].strip().strip("|").split("|")]
        if not all(column in values for column in columns):
            return match[0]
        return match[1] + match[2] + "| " + " | ".join(values[column] for column in columns) + " |\n"

    content = re.sub(r"(^\|[^\n]*\|\n)(\|[ \t:|\-]+\|\n)\|[^\n]*\|(?:\n|\Z)", update_table, content, flags=re.MULTILINE)
    content = re.sub(
        r"(\*\*(?:Current progress|当前进度)\*\*:[ \t]*)\[[^\]\n]*\][ \t]*\d+%",
        lambda match: match[1] + render_progress_bar(completion), content,
    )
    content = re.sub(
        r"(\*\*(?:Overall progress|总体进度)\*\*:[ \t]*).*",
        lambda match: match[1] + render_progress_bar(completion) + f" ({counts['completed']}/{total} " + ("完成)" if "总体进度" in match[1] else "complete)"),
        content,
    )
    for priority, (priority_total, completed) in priorities.items():
        percentage = completed * 100 // priority_total if priority_total else 0
        content = re.sub(
            rf"(- \*\*{priority} (?:tasks|任务)\*\*:[ \t]*).*",
            lambda match: match[1] + render_progress_bar(percentage) + f" ({completed}/{priority_total} " + ("完成)" if "任务" in match[1] else "complete)"),
            content,
        )
    for status, icon in STATUS_ICONS.items():
        content = re.sub(
            rf"^(- {re.escape(icon)} (?:已完成|进行中|未开始|阻塞):[ \t]*)\d+([ \t]*个)$",
            lambda match: match[1] + str(counts[status]) + match[2], content, flags=re.MULTILINE,
        )
    return content


def add_changelog(content, message):
    message = message.replace("|", r"\|")
    row = f"| {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {message} | Agent |\n"
    section = re.search(
        r"^##[ \t]+(?:📝[ \t]+)?(?:Changelog|变更日志)[^\n]*(?:\n|\Z).*?(?=^##[ \t]|\Z)",
        content, re.MULTILINE | re.DOTALL,
    )
    table_header = "| Time | Change | Author |\n| --- | --- | --- |\n"
    if section:
        table = re.search(r"^\|[^\n]*\|\n\|[ \t:|\-]+\|(?:\n|\Z)", section[0], re.MULTILINE)
        if table:
            position = section.start() + table.end()
            separator = "" if table[0].endswith("\n") else "\n"
            return content[:position] + separator + row + content[position:]
        return content[:section.end()].rstrip() + "\n\n" + table_header + row + "\n" + content[section.end():]
    return content.rstrip() + "\n\n## Changelog\n\n" + table_header + row


def main():
    parser = argparse.ArgumentParser(description="Update a local Markdown task plan.")
    parser.add_argument("--file", "-f", required=True, help="Path to the plan file.")
    parser.add_argument("--task", "-t", help="Task number or exact title.")
    parser.add_argument("--status", "-s", choices=list(STATUS_ICONS) + list(STATUS_ALIASES))
    parser.add_argument("--progress", "-p", type=int, help="Progress from 0 to 100.")
    parser.add_argument("--block", "-b", help="Set a blocking issue and blocked status.")
    parser.add_argument("--log", "-l", help="Text for the change log.")
    substeps = parser.add_mutually_exclusive_group()
    substeps.add_argument("--complete-substep", type=int)
    substeps.add_argument("--uncomplete-substep", type=int)
    parser.add_argument("--auto-progress", action="store_true", help="Calculate progress from the task steps.")
    args = parser.parse_args()

    if args.progress is not None and not 0 <= args.progress <= 100:
        parser.error("--progress must be between 0 and 100.")
    if args.auto_progress and args.progress is not None:
        parser.error("Use --auto-progress or --progress, not both.")
    if args.block is not None and STATUS_ALIASES.get(args.status, args.status) not in (None, "blocked"):
        parser.error("--block requires blocked status.")
    task_options = (args.status, args.progress, args.block, args.complete_substep, args.uncomplete_substep)
    if not args.task and (any(value is not None for value in task_options) or args.auto_progress):
        parser.error("Task changes require --task.")
    if any(value is not None and (not value.strip() or "\n" in value or "\r" in value) for value in (args.task, args.block, args.log)):
        parser.error("Task, blocking issue, and log text must be non-empty single lines.")

    file_path = Path(args.file)
    try:
        content = file_path.read_text(encoding="utf-8")
        if args.task:
            matches = [match for match in TASK_PATTERN.finditer(content) if args.task in (match["number"], match["title"].strip())]
            if len(matches) != 1:
                raise ValueError(f"Expected one task for {args.task!r}; found {len(matches)}.")
            task = matches[0]
            task_block = update_task(task, args)
            content = content[:task.start()] + task_block + content[task.end():]
            details = args.log
            if details is None:
                changes = []
                if args.status:
                    changes.append(f"status {STATUS_ALIASES.get(args.status, args.status)}")
                if args.progress is not None:
                    changes.append(f"progress {args.progress}%")
                if args.block is not None:
                    changes.append(f"blocked: {args.block}")
                if args.complete_substep is not None:
                    changes.append(f"completed step {args.complete_substep}")
                if args.uncomplete_substep is not None:
                    changes.append(f"reopened step {args.uncomplete_substep}")
                if args.auto_progress:
                    changes.append("calculated progress from steps")
                details = "; ".join(changes) or "refreshed task"
            content = add_changelog(content, f"Task {task['number']}: {details}")
        elif args.log:
            content = add_changelog(content, args.log)
        content = update_overview(content)
        file_path.write_text(content, encoding="utf-8")
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Updated task plan: {file_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
