import importlib.util
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def load_workflow(name):
    path = WORKFLOWS / name
    return yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WorkflowOrchestrationTests(unittest.TestCase):
    def test_main_pushes_are_generated_and_validated_by_one_workflow(self):
        sync_workflow = load_workflow("sync-generated-rules.yml")
        sync_push = sync_workflow["on"]["push"]

        self.assertEqual(["main"], sync_push["branches"])
        self.assertNotIn(
            "paths",
            sync_push,
            "Every main push must use the serial generate-and-validate workflow",
        )

        validate_workflow = load_workflow("validate-rules.yml")
        self.assertNotIn(
            "push",
            validate_workflow["on"],
            "A second push workflow races with generated rule synchronization",
        )

    def test_pull_requests_and_manual_runs_keep_independent_validation(self):
        validate_workflow = load_workflow("validate-rules.yml")
        triggers = validate_workflow["on"]

        self.assertIn("pull_request", triggers)
        self.assertIn("workflow_dispatch", triggers)

    def test_publishers_serialize_and_check_only_their_own_commit_identity(self):
        sync = load_workflow("sync-generated-rules.yml")
        updater = load_workflow("update-skk-rules.yml")
        self.assertEqual(sync["concurrency"], updater["concurrency"])
        self.assertEqual("max", sync["concurrency"]["queue"])
        self.assertIn("schedule", sync["on"])

        for workflow in (sync, updater):
            with self.subTest(workflow=workflow["name"]):
                job = next(iter(workflow["jobs"].values()))
                self.assertEqual("github.ref == 'refs/heads/main'", job["if"])
                commands = "\n".join(step.get("run", "") for step in job["steps"])
                order = [commands.index(command) for command in (
                    "check_public_privacy.py --staged", "git commit -m",
                    "check_public_privacy.py --check-identity", "git push",
                    "check_remote_rules.py --verify-owned",
                )]
                self.assertEqual(sorted(order), order)
                self.assertEqual(1, commands.count("--check-identity"))

    def test_active_owned_subscriptions_have_one_maintainer(self):
        checker = load_tool("check_remote_rules")
        generator = load_tool("generate_rules")
        publishers = (
            {path.relative_to(ROOT) for path in generator.build_outputs(ROOT)},
            load_tool("update_skk_rules").OUTPUT_SPECS,
            load_tool("update_egern_rules").OUTPUT_SPECS,
            {Path("Rules/Apple/PrivateRelay.list")},
        )
        urls = checker.collect_urls(ROOT / "Configs" / "tool_config")
        for url in urls:
            path = checker.owned_rule_path(url)
            if path is not None:
                with self.subTest(path=path):
                    self.assertEqual(1, sum(path in publisher for publisher in publishers))
                    self.assertTrue((ROOT / path).is_file())


if __name__ == "__main__":
    unittest.main()
