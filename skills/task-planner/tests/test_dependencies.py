import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
PLAN = """# Task plan

## Tasks

#### ⬜ Task 1: Long independent work
- **Priority**: P1
- **Estimated time**: 10h
- **Dependencies**: None

#### ✅ Task 2: Prepare
- **Priority**: P0
- **Estimated time**: 2h
- **Dependencies**: None

#### ⚠️ Task 3: Wait for review
- **Priority**: P2
- **Estimated time**: 3h
- **Dependencies**: Task 2
"""


class DependencyCommandsTest(unittest.TestCase):
    def setUp(self):
        temp_root = Path(os.environ.get("TMPDIR", Path(__file__).resolve().parents[4] / "tmp"))
        temp_root.mkdir(parents=True, exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=temp_root)
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "plan.md"
        self.path.write_text(PLAN, encoding="utf-8")

    def run_command(self, script, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), "--file", str(self.path), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_json_analysis_uses_hours_and_keeps_blocked_task(self):
        result = self.run_command("parallel_tasks.py", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        analysis = json.loads(result.stdout)
        self.assertEqual(analysis["parallel_groups"], [["Task 1", "Task 2"], ["Task 3"]])
        self.assertEqual(analysis["critical_path"], ["Task 1"])
        self.assertEqual(analysis["time_estimate"], {"serial_hours": 15, "parallel_hours": 10, "saved_hours": 5})
        self.assertEqual(analysis["tasks"][2]["status"], "blocked")

    def test_optimized_json_contains_full_analysis(self):
        result = self.run_command("parallel_tasks.py", "--format", "json", "--optimize")
        self.assertEqual(result.returncode, 0, result.stderr)
        analysis = json.loads(result.stdout)
        self.assertEqual(analysis["execution_order"], ["Task 2", "Task 1", "Task 3"])
        self.assertEqual(analysis["critical_path"], ["Task 1"])

    def test_missing_estimate_keeps_dependency_groups_and_graph(self):
        self.path.write_text(PLAN.replace("- **Estimated time**: 10h\n", ""), encoding="utf-8")
        result = self.run_command("parallel_tasks.py", "--format", "json", "--optimize")
        self.assertEqual(result.returncode, 0, result.stderr)
        analysis = json.loads(result.stdout)
        self.assertEqual(analysis["parallel_groups"], [["Task 1", "Task 2"], ["Task 3"]])
        self.assertIsNone(analysis["critical_path"])
        self.assertIsNone(analysis["time_estimate"])
        self.assertIsNone(analysis["tasks"][0]["estimated_hours"])
        result = self.run_command("generate_dependency_graph.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("T2 --> T3", result.stdout)
        self.assertNotIn("==>", result.stdout)
        self.assertIn("Critical path was not calculated", result.stdout)

    def test_chinese_tasks_and_mixed_references(self):
        self.path.write_text(PLAN.replace("Task ", "任务").replace("Priority", "优先级")
                             .replace("Estimated time", "预计时间").replace("Dependencies", "依赖")
                             .replace("None", "无").replace("依赖**: 任务2", "依赖**: Task 2 ✅"), encoding="utf-8")
        result = self.run_command("parallel_tasks.py", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        analysis = json.loads(result.stdout)
        self.assertEqual(analysis["parallel_groups"], [["Task 1", "Task 2"], ["Task 3"]])

    def test_missing_dependencies_are_rejected_without_writing(self):
        invalid_plans = [
            PLAN.replace("Dependencies**: Task 2", "Dependencies**: Task 99"),
            PLAN.replace("Dependencies**: Task 2", "Dependencies**: the review team"),
            PLAN.replace("- **Dependencies**: Task 2\n", ""),
            PLAN.replace("#### ⚠️ Task 3", "#### ⚠️ Task 2"),
        ]
        for content in invalid_plans:
            for script in ("parallel_tasks.py", "generate_dependency_graph.py"):
                with self.subTest(script=script, content=content):
                    self.path.write_text(content, encoding="utf-8")
                    result = self.run_command(script, "--insert")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("Error:", result.stderr)
                    self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_cycle_is_rejected_by_both_commands(self):
        content = PLAN.replace("Dependencies**: None", "Dependencies**: Task 3", 1)
        content = content.replace("Dependencies**: Task 2", "Dependencies**: Task 1")
        self.path.write_text(content, encoding="utf-8")
        for script in ("parallel_tasks.py", "generate_dependency_graph.py"):
            with self.subTest(script=script):
                result = self.run_command(script)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("cycle", result.stderr.lower())

    def test_invalid_estimates_are_rejected(self):
        for estimate in ("unknown", "-2h", "NaNh", "infh", "1e309h"):
            with self.subTest(estimate=estimate):
                self.path.write_text(PLAN.replace("10h", estimate), encoding="utf-8")
                result = self.run_command("parallel_tasks.py", "--format", "json")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("Estimated time", result.stderr)

    def test_graph_has_dependencies_and_blocked_style(self):
        result = self.run_command("generate_dependency_graph.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('T1["Task 1: Long independent work"]', result.stdout)
        self.assertIn("T2 --> T3", result.stdout)
        self.assertIn("style T3 fill:#f8d7da", result.stdout)
        self.assertIn("Critical path: Task 1 (10h)", result.stdout)

    def test_graph_highlights_duration_path_and_escapes_titles(self):
        content = PLAN.replace("10h", "1h").replace("Prepare", 'Prepare "input" <file>')
        self.path.write_text(content, encoding="utf-8")
        output = Path(self.directory.name) / "dependencies.mmd"
        result = self.run_command("generate_dependency_graph.py", "--output", str(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        graph = output.read_text(encoding="utf-8")
        self.assertTrue(graph.startswith("graph TD\n"))
        self.assertNotIn("```", graph)
        self.assertIn("T2 ==> T3", graph)
        self.assertIn("Prepare &quot;input&quot; &lt;file&gt;", graph)

    def test_insert_is_repeatable_and_keeps_tasks(self):
        for script in ("parallel_tasks.py", "generate_dependency_graph.py"):
            for _ in range(2):
                result = self.run_command(script, "--insert")
                self.assertEqual(result.returncode, 0, result.stderr)
        content = self.path.read_text(encoding="utf-8")
        self.assertEqual(content.count("## Dependency analysis\n"), 1)
        self.assertEqual(content.count("## Dependency graph\n"), 1)
        self.assertIn("#### ⚠️ Task 3: Wait for review", content)
        result = self.run_command("parallel_tasks.py", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["critical_path"], ["Task 1"])


if __name__ == "__main__":
    unittest.main()
