import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update_progress.py"
PLAN = """# Test plan

## Overview

| Total | Completed | In progress | Pending | Blocked | Completion |
| --- | --- | --- | --- | --- | --- |
| 2 | 0 | 0 | 2 | 0 | 0% |

**Current progress**: [░░░░░░░░░░] 0%
- **P0 tasks**: [░░░░░░░░░░] 0% (0/1 complete)
- **P1 tasks**: [░░░░░░░░░░] 0% (0/1 complete)
- **P2 tasks**: [░░░░░░░░░░] 0% (0/0 complete)

## Tasks

### P0

#### ⬜ Task 1: Read the input
- **Priority**: P0
- **Status**: ⬜ Pending
- **Progress**: 0%
- **Dependencies**: None
- **Steps**:
  1. [ ] Read the file
  2. [ ] Check the result

### P1

#### ⬜ Task 2: Save the result
- **Priority**: P1
- **Status**: ⬜ Pending
- **Progress**: 0%
- **Dependencies**: Task 1
- **Steps**:
  1. [ ] Write the file

## Changelog

| Time | Change | Author |
| --- | --- | --- |
| 2026-12-01 09:00 | Created plan | User |
"""


class UpdateProgressTests(unittest.TestCase):
    def setUp(self):
        temp_root = Path(os.environ.get("TMPDIR", Path(__file__).resolve().parents[4] / "tmp"))
        temp_root.mkdir(parents=True, exist_ok=True)
        self.temporary_directory = tempfile.TemporaryDirectory(dir=temp_root)
        self.addCleanup(self.temporary_directory.cleanup)
        self.plan_path = Path(self.temporary_directory.name) / "plan with spaces.md"
        self.plan_path.write_text(PLAN, encoding="utf-8")

    def run_cli(self, *arguments, expected_code=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--file", str(self.plan_path), *arguments],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, expected_code, result.stdout + result.stderr)
        return self.plan_path.read_text(encoding="utf-8")

    def test_completed_task_is_saved_with_overview_and_log(self):
        content = self.run_cli("--task", "1", "--status", "completed", "--log", "Read and checked input")
        self.assertIn("#### ✅ Task 1: Read the input", content)
        self.assertIn("- **Status**: ✅ Completed\n- **Progress**: 100%", content)
        self.assertRegex(content, r"- \*\*Completed at\*\*: \d{4}-\d{2}-\d{2} \d{2}:\d{2}")
        self.assertIn("| 2 | 1 | 0 | 1 | 0 | 50% |", content)
        self.assertIn("**Current progress**: [█████░░░░░] 50%", content)
        self.assertIn("- **P0 tasks**: [██████████] 100% (1/1 complete)", content)
        self.assertIn("Task 1: Read and checked input | Agent |", content)
        self.assertLess(content.index("Read and checked input | Agent"), content.index("Created plan | User"))
        self.assertIn(PLAN[PLAN.index("### P1"):PLAN.index("## Changelog")], content)

    def test_progress_only_preserves_active_status_and_dependencies(self):
        self.run_cli("--task", "2", "--status", "in_progress")
        content = self.run_cli("--task", "Save the result", "--progress", "40")
        self.assertIn("#### 🔄 Task 2: Save the result", content)
        self.assertIn("- **Status**: 🔄 In progress\n- **Progress**: 40%", content)
        self.assertIn("- **Dependencies**: Task 1", content)
        self.assertRegex(content, r"- \*\*Started at\*\*: \d{4}-\d{2}-\d{2} \d{2}:\d{2}")
        self.assertIn("| 2 | 0 | 1 | 1 | 0 | 0% |", content)
        self.assertIn("Task 2: progress 40% | Agent |", content)

    def test_substeps_drive_progress_and_can_be_reopened(self):
        content = self.run_cli("--task", "1", "--complete-substep", "1", "--auto-progress")
        self.assertIn("1. [x] Read the file\n  2. [ ] Check the result", content)
        self.assertIn("- **Progress**: 50%", content)
        self.assertIn("- **Status**: ⬜ Pending", content)
        content = self.run_cli("--task", "1", "--uncomplete-substep", "1", "--auto-progress")
        self.assertIn("1. [ ] Read the file", content)
        self.assertNotIn("- **Progress**: 50%", content)
        self.assertIn("Task 1: reopened step 1; calculated progress from steps | Agent |", content)

    def test_blocking_issue_updates_status_and_counts(self):
        content = self.run_cli("--task", "2", "--block", r"Wait for C:\data\input")
        self.assertIn("#### ⚠️ Task 2: Save the result", content)
        self.assertIn("- **Status**: ⚠️ Blocked", content)
        self.assertIn(r"- **Blocking issue**: Wait for C:\data\input", content)
        self.assertIn("| 2 | 0 | 0 | 1 | 1 | 0% |", content)
        content = self.run_cli("--task", "2", "--block", "Wait for approval")
        self.assertEqual(content.count("- **Blocking issue**:"), 1)
        self.assertNotIn(r"- **Blocking issue**: Wait for C:\data\input", content)
        content = self.run_cli("--task", "2", "--status", "in_progress", "--progress", "25")
        self.assertIn("#### 🔄 Task 2: Save the result", content)
        self.assertIn("- **Status**: 🔄 In progress\n- **Progress**: 25%", content)
        self.assertIn("| 2 | 0 | 1 | 1 | 0 | 0% |", content)

    def test_chinese_plan_remains_supported(self):
        chinese_plan = """# 任务计划

## 📊 任务概览

| 总任务数 | 已完成 | 进行中 | 待办 | 完成率 |
| --- | --- | --- | --- | --- |
| 2 | 0 | 0 | 2 | 0% |

**当前进度**: [░░░░░░░░░░] 0%
**总体进度**: ░░░░░░░░░░░░░░░░░░ 0% (0/2 完成)
- **P0 任务**: ░░░░░░░░░░░░░░░░░░ 0% (0/2 完成)
- ✅ 已完成: 0 个
- 🔄 进行中: 0 个
- ⬜ 未开始: 2 个
- ⚠️ 阻塞: 0 个

## 任务清单

#### ⬜ 任务 1: 读取文件
- **状态**: ⬜ 未开始
- **优先级**: P0
- **步骤**:
  1. [ ] 读取文件

#### ⚠️ 任务 2: 写入文件
- **状态**: ⚠️ 阻塞
- **优先级**: P0
- **依赖**: 任务 1
- **步骤**:
  1. [ ] 写入文件

## 📝 变更日志

| 时间 | 变更内容 | 操作人 |
| --- | --- | --- |
"""
        self.plan_path.write_text(chinese_plan, encoding="utf-8")
        content = self.run_cli("--task", "1", "--status", "完成")
        self.assertIn("#### ✅ 任务 1: 读取文件", content)
        self.assertIn("- **状态**: ✅ 已完成\n- **进度**: 100%", content)
        self.assertIn("- **完成时间**:", content)
        self.assertIn("| 2 | 1 | 0 | 0 | 50% |", content)
        self.assertIn("**总体进度**: [█████░░░░░] 50% (1/2 完成)", content)
        self.assertIn("- **P0 任务**: [█████░░░░░] 50% (1/2 完成)", content)
        self.assertIn("- ✅ 已完成: 1 个", content)
        self.assertIn("- ⚠️ 阻塞: 1 个", content)
        self.assertEqual(content.count("## 📝 变更日志"), 1)
        self.assertNotIn("## Changelog", content)

    def test_reopening_task_removes_completion_time(self):
        self.run_cli("--task", "1", "--status", "completed")
        content = self.run_cli("--task", "1", "--status", "in_progress", "--progress", "50")
        self.assertIn("#### 🔄 Task 1: Read the input", content)
        self.assertIn("- **Progress**: 50%", content)
        self.assertNotIn("**Completed at**", content)
        self.assertIn("| 2 | 0 | 1 | 1 | 0 | 0% |", content)

    def test_completed_task_requires_explicit_reopen_to_reduce_progress(self):
        self.run_cli("--task", "1", "--complete-substep", "1")
        self.run_cli("--task", "1", "--complete-substep", "2", "--auto-progress", "--status", "completed")
        cases = [
            ("--progress", "50"),
            ("--uncomplete-substep", "1", "--auto-progress"),
        ]
        for arguments in cases:
            with self.subTest(arguments=arguments):
                original = self.plan_path.read_bytes()
                self.run_cli("--task", "1", *arguments, expected_code=1)
                self.assertEqual(self.plan_path.read_bytes(), original)
        content = self.run_cli("--task", "1", "--status", "in_progress", "--uncomplete-substep", "1", "--auto-progress")
        self.assertIn("#### 🔄 Task 1: Read the input", content)
        self.assertIn("- **Status**: 🔄 In progress\n- **Progress**: 50%", content)
        self.assertIn("1. [ ] Read the file\n  2. [x] Check the result", content)
        self.assertNotIn("**Completed at**", content)

    def test_checkbox_only_keeps_completed_status_and_progress(self):
        self.run_cli("--task", "1", "--complete-substep", "1", "--status", "completed")
        content = self.run_cli("--task", "1", "--uncomplete-substep", "1")
        self.assertIn("#### ✅ Task 1: Read the input", content)
        self.assertIn("- **Status**: ✅ Completed\n- **Progress**: 100%", content)
        self.assertIn("1. [ ] Read the file", content)

    def test_log_only_escapes_table_separator(self):
        content = self.run_cli("--log", "Checked input | needs review")
        self.assertIn(r"Checked input \| needs review | Agent |", content)
        self.assertIn("#### ⬜ Task 1: Read the input", content)
        self.assertIn("#### ⬜ Task 2: Save the result", content)

    def test_missing_progress_or_log_fields_are_added(self):
        self.plan_path.write_text("#### ⬜ Task 1: Review\n- **Status**: ⬜ Pending", encoding="utf-8")
        content = self.run_cli("--task", "1", "--status", "completed")
        self.assertIn("- **Status**: ✅ Completed\n- **Progress**: 100%\n", content)
        self.assertIn("## Changelog\n", content)
        self.assertIn("Task 1: status completed | Agent |", content)

    def test_invalid_arguments_leave_original_file_unchanged(self):
        cases = [
            ("--task", "99", "--status", "completed"),
            ("--task", "1", "--progress", "101"),
            ("--task", "1", "--progress", "-1"),
            ("--task", "1", "--complete-substep", "0"),
            ("--task", "1", "--complete-substep", "3"),
            ("--task", "1", "--uncomplete-substep", "-1"),
            ("--task", "1", "--status", "completed", "--progress", "50"),
            ("--task", "1", "--block", "Waiting", "--status", "completed"),
            ("--task", "1", "--progress", "25", "--auto-progress"),
            ("--task", "1", "--complete-substep", "1", "--uncomplete-substep", "2"),
            ("--progress", "50"),
            ("--task", "1", "--log", "new\nheading"),
            ("--task", "1", "--block", ""),
        ]
        for arguments in cases:
            with self.subTest(arguments=arguments):
                original = self.plan_path.read_bytes()
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "--file", str(self.plan_path), *arguments],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("error", result.stderr.lower())
                self.assertEqual(self.plan_path.read_bytes(), original)

    def test_auto_progress_without_steps_leaves_file_unchanged(self):
        self.plan_path.write_text("#### ⬜ Task 1: Review\n- **Status**: ⬜ Pending\n", encoding="utf-8")
        original = self.plan_path.read_bytes()
        self.run_cli("--task", "1", "--auto-progress", expected_code=1)
        self.assertEqual(self.plan_path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
