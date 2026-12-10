# Source and Changes

This package is adapted from [00OO666/task-planner-skill](https://github.com/00OO666/task-planner-skill), revision `b90a6f1da745d55af0502cd990562d2916304e85`.

The upstream README, skill metadata, and license file declare Apache License 2.0. The upstream license file contains the copyright statement and a short license notice. This package preserves the copyright statement in [NOTICE](NOTICE) and includes the full license text in [LICENSE](LICENSE). The full text comes from [the Apache Software Foundation](https://www.apache.org/licenses/LICENSE-2.0.txt).

## Retained Work

- `scripts/update_progress.py` is adapted from the upstream progress editor.
- `scripts/parallel_tasks.py` and `scripts/generate_dependency_graph.py` are adapted from the upstream dependency tools.
- `references/plan-template.md` is adapted from the upstream plan templates.
- `SKILL.md` replaces the upstream entry point with instructions for local planning and progress tracking.

## Changes on 2026-12-10

- Fix progress updates that failed before saving the plan.
- Support the English plan format and retain support for Chinese task fields.
- Use caller-supplied plan paths and resolve scripts from the skill directory.
- Share dependency parsing and analysis between the dependency tools.
- Reject invalid task references and dependency cycles.
- Calculate hours only from explicit estimates. Keep dependency groups available when estimates are absent.
- Remove the requirement to use Claude Code task tools or the upstream author's Windows directory.
- Keep the local planning tools. Omit upstream remote synchronization, skill search, heuristic estimates, archives, and reports from this package.
- Add behavior tests for the retained tools.

The upstream has no NOTICE file. This package does not claim that the upstream author has reviewed these changes.

## Run the Checks

From the repository root, run:

```bash
python3 -m unittest discover -s skills/task-planner/tests -v
```

The tests use the Python standard library. Set `TMPDIR` to a suitable local test directory when the workspace requires one.
