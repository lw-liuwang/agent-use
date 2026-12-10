---
name: task-planner
description: "Create a task plan with clear steps, dependencies, checks, and a local progress file. Use when the user asks to plan complex work, update a task plan, or continue work from an existing plan."
license: Apache-2.0
---

# Task Planner

Plan work in a local Markdown file. Track progress with the supplied Python 3 scripts. The scripts use the Python standard library.

This version is adapted from [00OO666/task-planner-skill](https://github.com/00OO666/task-planner-skill). Modified for agent-use on 2026-12-10. See [UPSTREAM.md](UPSTREAM.md) for the source and changes.

## Choose the work mode

Use the current request and any earlier approval to decide what to do. A request for a plan requires a plan. A request to carry out the work permits work within that scope. Do not ask the user to choose a mode when the request is already clear.

Use the user's chosen plan location. If none is given, select a suitable file in the current project's documentation directory. Read the project rules before creating the file. Use an existing task plan when it covers the same work.

Resolve script paths from this skill's directory. Do not assume that the skill is installed in a particular agent directory. The commands below use `<skill-dir>` for that directory and `<plan-file>` for the selected plan.

## Build the plan

Read the relevant project files and checks. Identify the result the user needs, the limits of the work, and how to verify completion. Ask only for decisions that affect the result and cannot be resolved from the available facts.

Use [references/plan-template.md](references/plan-template.md) as a starting point. Replace its sample tasks with concrete work. Each task needs a stable number, a status, a priority, explicit dependencies, and steps with observable completion checks.

- Use `P0` for required work, `P1` for work that follows it, and `P2` for optional work within the agreed scope.
- Write dependencies as `Task 1, Task 2`, or `None`. Refer to task numbers, not titles.
- Keep task numbers stable when updating the plan.
- Add `Estimated time` only when there is a basis for an estimate. Use hours, such as `2h` or `0.5h`. Explain the basis in the plan.
- Keep facts, assumptions, and open decisions distinct. Do not claim that a planned check has passed.

The scripts accept the English template and the upstream Chinese task format. Keep each task under a level-four heading such as `#### ⬜ Task 1: Check the current behavior`.

## Check dependencies

Run the dependency analysis before using task groups to order the work:

```bash
python3 "<skill-dir>/scripts/parallel_tasks.py" --file "<plan-file>" --format json
python3 "<skill-dir>/scripts/generate_dependency_graph.py" --file "<plan-file>"
```

The scripts read dependencies that are already in the plan. They do not infer dependencies from task descriptions. They reject missing task references and dependency cycles.

Groups show the structure of the plan. A blocked task still needs its blocker resolved before work can start. Completed tasks remain part of the dependency graph.

The scripts calculate a critical path and total hours only when every task has an explicit time estimate. These values describe the supplied plan. They are not measurements of actual speed or a promise of completion time. With missing estimates, use the dependency groups and graph alone.

The calculation includes completed tasks. It describes the full plan, not the time left to finish it.

## Track work

When execution is authorized, follow the dependencies and update the plan after each completed step. Use the project's own checks to verify the result. Record failures and blockers with the affected task.

```bash
python3 "<skill-dir>/scripts/update_progress.py" --file "<plan-file>" --task 1 --status in_progress
python3 "<skill-dir>/scripts/update_progress.py" --file "<plan-file>" --task 1 --complete-substep 1 --auto-progress
python3 "<skill-dir>/scripts/update_progress.py" --file "<plan-file>" --task 1 --status completed --log "The required checks passed."
```

Use `--progress 50` to set a measured task percentage. A progress-only change preserves the task status. Marking a task `completed` sets its progress to 100%. Checking a substep changes its checkbox; add `--auto-progress` to calculate progress from the checkboxes.

To lower the progress of a completed task, set its new status in the same command, such as `--status in_progress --progress 50`.

To record a blocker:

```bash
python3 "<skill-dir>/scripts/update_progress.py" --file "<plan-file>" --task 2 --block "The required input is not available."
```

This sets the task to `blocked`. Explain what is missing and what would resolve it. Continue independent work when the current request permits it.

The plan file is the progress record. Use an agent's task tools only when they are available and useful. Do not claim that an external task system is synchronized.

## Report the result

Give the user the plan path, completed work, actual checks, and remaining blockers. For a planning-only request, report the plan as a plan. For an execution request, verify the requested result before calling it complete.
