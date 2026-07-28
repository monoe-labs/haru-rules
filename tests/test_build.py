import unittest
from pathlib import Path

import yaml

from scripts import build


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build()

    def test_openclash_config_contains_google_policy(self):
        path = (
            build.DIST_DIR
            / "openclash"
            / "config"
            / "haru-rules.yaml"
        )
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertIn(
            "RULE-SET,google-domain,🔎 Google 服务",
            data["rules"],
        )
        self.assertIn(
            "RULE-SET,meta-google,🔎 Google 服务",
            data["rules"],
        )
        self.assertIn(
            "RULE-SET,meta-youtube,🔎 Google 服务",
            data["rules"],
        )

    def test_youtube_is_aggregated_into_google(self):
        path = build.DIST_DIR / "openclash" / "domain" / "google.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertIn("+.youtube.com", data["payload"])
        self.assertIn("gemini.google.com", data["payload"])

    def test_egern_rule_set_uses_native_keys(self):
        path = build.DIST_DIR / "egern" / "rules" / "google.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertIn("domain_suffix_set", data)
        self.assertIn("domain_set", data)

    def test_loon_config_has_final_policy(self):
        path = build.DIST_DIR / "loon" / "config" / "haru-rules.conf"
        content = path.read_text(encoding="utf-8")
        self.assertIn("FINAL,🐟 漏网之鱼", content)

    def test_empty_custom_groups_are_not_emitted(self):
        path = build.DIST_DIR / "openclash" / "domain"
        self.assertFalse((path / "custom-direct.yaml").exists())

    def test_all_expected_client_configs_exist(self):
        expected = [
            build.DIST_DIR / "openclash" / "config" / "haru-rules.yaml",
            build.DIST_DIR / "stash" / "config" / "haru-rules.yaml",
            build.DIST_DIR / "egern" / "config" / "haru-rules.yaml",
            build.DIST_DIR / "loon" / "config" / "haru-rules.conf",
        ]
        self.assertTrue(all(Path(path).is_file() for path in expected))

    def test_china_upstreams_are_client_appropriate(self):
        clash_path = (
            build.DIST_DIR / "openclash" / "config" / "haru-rules.yaml"
        )
        clash = yaml.safe_load(clash_path.read_text(encoding="utf-8"))
        self.assertIn("meta-cn-domain", clash["rule-providers"])
        self.assertIn("meta-cn-ip", clash["rule-providers"])

        egern_path = build.DIST_DIR / "egern" / "config" / "haru-rules.yaml"
        egern = yaml.safe_load(egern_path.read_text(encoding="utf-8"))
        matches = [
            item["rule_set"]["match"]
            for item in egern["rules"]
            if "rule_set" in item
        ]
        self.assertTrue(any("ChinaMax.list" in match for match in matches))

    def test_openclash_template_has_all_policy_groups(self):
        path = build.ROOT / "templates" / "openclash" / "config.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        names = [group["name"] for group in data["proxy-groups"]]
        self.assertEqual(
            names,
            [
                "🔗 自建主力",
                "🇯🇵 日本备用",
                "✈️ 备用机场",
                "🧭 手动选择",
                "🏠 国内服务",
                "🌐 国外服务",
                "🤖 AI 服务",
                "🔎 Google 服务",
                "🎬 流媒体",
                "🍎 Apple 服务",
                "🪟 Microsoft 服务",
                "🎮 游戏服务",
                "🪙 加密交易",
                "🧱 广告拦截",
                "🐟 漏网之鱼",
            ],
        )


if __name__ == "__main__":
    unittest.main()
