import math
import re


TASK_HEADING = re.compile(
    r"^####[ \t]+(?P<icon>⬜|🔄|✅|⚠\ufe0f?)[ \t]+"
    r"(?:Task|任务)[ \t]*(?P<number>\d+)[ \t]*[:：][ \t]*(?P<title>[^\r\n]+)",
    re.MULTILINE | re.IGNORECASE,
)
TASK_REFERENCE = re.compile(r"(?:Task|任务)[ \t]*(\d+)", re.IGNORECASE)
STATUS = {"⬜": "pending", "🔄": "in_progress", "✅": "completed", "⚠": "blocked"}


def read_field(block, names):
    labels = "|".join(re.escape(name) for name in names)
    match = re.search(
        rf"^[ \t]*(?:[-*][ \t]+)?\*\*(?:{labels})\*\*[ \t]*[:：][ \t]*([^\r\n]*)",
        block,
        re.MULTILINE | re.IGNORECASE,
    )
    return match.group(1).strip() if match else None


def parse_tasks(content):
    tasks = []
    for match in TASK_HEADING.finditer(content):
        task_id = f"Task {int(match.group('number'))}"
        next_heading = re.search(r"^#{1,4}[ \t]+", content[match.end():], re.MULTILINE)
        end = match.end() + next_heading.start() if next_heading else len(content)
        block = content[match.end():end]
        dependencies = read_field(block, ("Dependencies", "依赖"))
        if dependencies is None:
            raise ValueError(f"{task_id}: set Dependencies to task IDs or None")
        if dependencies.lower() in ("none", "无", "-", "/"):
            dependency_ids = []
        else:
            references = list(TASK_REFERENCE.finditer(dependencies))
            remainder = TASK_REFERENCE.sub("", dependencies)
            remainder = re.sub(r"[\s,，、;；⬜🔄✅⚠\ufe0f]", "", remainder)
            if not references or remainder:
                raise ValueError(f"{task_id}: invalid Dependencies: {dependencies}")
            dependency_ids = list(dict.fromkeys(f"Task {int(item.group(1))}" for item in references))
        estimate = read_field(block, ("Estimated time", "预计时间"))
        if estimate is not None and not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)[ \t]*h", estimate, re.IGNORECASE):
            raise ValueError(f"{task_id}: Estimated time must be a non-negative number followed by h")
        hours = float(estimate[:-1].strip()) if estimate is not None else None
        if hours is not None and not math.isfinite(hours):
            raise ValueError(f"{task_id}: Estimated time must be finite")
        priority = read_field(block, ("Priority", "优先级")) or "P1"
        if priority.upper() not in ("P0", "P1", "P2"):
            raise ValueError(f"{task_id}: Priority must be P0, P1, or P2")
        tasks.append({
            "id": task_id,
            "title": match.group("title").strip(),
            "status": STATUS[match.group("icon").replace("\ufe0f", "")],
            "priority": priority.upper(),
            "estimated_hours": hours,
            "dependencies": dependency_ids,
        })
    if not tasks:
        raise ValueError("No task headings found. Use: #### ⬜ Task 1: Title")
    return tasks


def dependency_groups(tasks):
    task_map = {task["id"]: task for task in tasks}
    if len(task_map) != len(tasks):
        raise ValueError("Duplicate task IDs")
    for task in tasks:
        for dependency in task["dependencies"]:
            if dependency not in task_map:
                raise ValueError(f"{task['id']}: unknown dependency {dependency}")
    remaining = list(task_map)
    completed = set()
    groups = []
    while remaining:
        group = [task_id for task_id in remaining if all(
            dependency in completed for dependency in task_map[task_id]["dependencies"]
        )]
        if not group:
            raise ValueError(f"Dependency cycle found among: {', '.join(remaining)}")
        groups.append(group)
        completed.update(group)
        remaining = [task_id for task_id in remaining if task_id not in completed]
    return groups


def critical_path(tasks, groups):
    task_map = {task["id"]: task for task in tasks}
    finish = {}
    previous = {}
    for group in groups:
        for task_id in group:
            dependencies = task_map[task_id]["dependencies"]
            predecessor = max(dependencies, key=finish.get) if dependencies else None
            previous[task_id] = predecessor
            finish[task_id] = (finish[predecessor] if predecessor else 0) + task_map[task_id]["estimated_hours"]
    last = max(finish, key=finish.get)
    hours = finish[last]
    path = []
    while last is not None:
        path.append(last)
        last = previous[last]
    return path[::-1], hours


def replace_section(content, heading, body):
    section = f"{heading}\n\n{body.strip()}\n\n"
    existing = re.search(rf"^{re.escape(heading)}\n.*?(?=^## |\Z)", content, re.MULTILINE | re.DOTALL)
    if existing:
        return content[:existing.start()] + section + content[existing.end():]
    return content.rstrip() + "\n\n" + section
