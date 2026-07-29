import importlib.util
import stat
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "render_local", ROOT / "scripts/render_local.py"
)
RENDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDER)


class RenderLocalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.secrets = self.directory / "subscriptions.yaml"
        self.urls = {
            "selfhosted": "https://subscriptions.test/selfhosted",
            "airport": "https://subscriptions.test/airport",
        }
        self.secrets.write_text(
            yaml.safe_dump(
                {
                    "subscriptions": {
                        name: {"url": url} for name, url in self.urls.items()
                    },
                    "filters": {"japan": "(?i)Japan|JP|日本"},
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_renders_every_client_without_placeholders(self):
        for client in RENDER.CLIENTS:
            output = RENDER.render_client(
                client, self.secrets, self.directory / "output", ROOT
            )
            content = output.read_text(encoding="utf-8")
            self.assertNotIn("${", content)
            self.assertIn("🐟 漏网之鱼", content)
            self.assertIn(self.urls["selfhosted"], content)
            self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)

    def test_yaml_outputs_include_generated_rules(self):
        for client in ("openclash", "flclash", "stash", "egern"):
            output = RENDER.render_client(
                client, self.secrets, self.directory / "output", ROOT
            )
            data = yaml.safe_load(output.read_text(encoding="utf-8"))
            self.assertTrue(data["rules"])

    def test_loon_has_one_rule_section(self):
        output = RENDER.render_client(
            "loon", self.secrets, self.directory / "output", ROOT
        )
        self.assertEqual(output.read_text(encoding="utf-8").count("[Rule]"), 1)

    def test_missing_subscription_is_rejected(self):
        self.secrets.write_text(
            "subscriptions:\n  selfhosted:\n    url: https://example.test/a\n",
            encoding="utf-8",
        )
        with self.assertRaises(RENDER.RenderError):
            RENDER.render_client(
                "openclash", self.secrets, self.directory / "output", ROOT
            )

    def test_japan_backup_is_derived_from_airport(self):
        output = RENDER.render_client(
            "openclash", self.secrets, self.directory / "output", ROOT
        )
        data = yaml.safe_load(output.read_text(encoding="utf-8"))
        japan = data["proxy-providers"]["japan-backup"]
        airport = data["proxy-providers"]["airport"]
        self.assertEqual(japan["url"], airport["url"])
        self.assertEqual(japan["filter"], "(?i)Japan|JP|日本")
        self.assertNotIn("japan-backup", self.urls)

    def test_private_paths_are_ignored(self):
        content = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("local/*", content)
        self.assertIn("build-local/", content)


if __name__ == "__main__":
    unittest.main()
