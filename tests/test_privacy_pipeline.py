from __future__ import annotations

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("privacy_sanitizer", ROOT / "tools/sanitize_tool_configs.py")
sanitizer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sanitizer)


class PrivacyPipelineTests(unittest.TestCase):
    def source(self, proxies: str) -> str:
        return f"""proxy-providers:
  Original: {{url: 'https://subscription.invalid/private', type: http}}
proxies: {proxies}
secret: FAKE_PASSWORD
proxy-groups:
  - name: Proxy
    type: select
    use: [Original]
rules: ['MATCH,Proxy']
rule-providers: {{}}
"""

    def test_inline_and_nested_proxy_credentials_are_sanitized(self):
        text = self.source(
            "[{name: Node, type: trojan, server: node.invalid, password: FAKE_PASSWORD, "
            "reality-opts: {private-key: FAKE_PRIVATE_KEY, public-key: FAKE_PUBLIC_KEY}, "
            "ws-opts: {headers: {Authorization: FAKE_AUTHORIZATION}}}]"
        )
        output = sanitizer.sanitize_mihomo(text)
        sanitizer.validate_client_structure("mihomo_allen.yaml", output)
        parsed = yaml.safe_load(output)
        self.assertEqual("CHANGE_ME", parsed["proxies"][0]["password"])
        self.assertEqual("example.com", parsed["proxies"][0]["server"])
        self.assertEqual({}, parsed["proxies"][0]["ws-opts"]["headers"])
        self.assertEqual("CHANGE_ME", parsed["proxies"][0]["reality-opts"]["private-key"])
        self.assertEqual("获取到的订阅链接", parsed["proxy-providers"]["订阅一"]["url"])
        self.assertNotIn("FAKE_PASSWORD", output)

    def test_validator_independently_rejects_inline_credentials(self):
        text = (ROOT / "Configs/tool_config/mihomo_allen.yaml").read_text()
        parsed = yaml.safe_load(text)
        parsed["proxies"] = [{"name": "Node", "type": "trojan", "server": "example.com", "password": "FAKE_PASSWORD"}]
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_client_structure("mihomo_allen.yaml", yaml.safe_dump(parsed))

    def test_mihomo_public_controller_uses_example_secret_without_changing_listener(self):
        source = self.source("[]") + "external-controller: 0.0.0.0:9090\n"
        output = sanitizer.sanitize_mihomo(source)
        sanitizer.validate_client_structure("mihomo_allen.yaml", output)
        self.assertNotIn("FAKE_PASSWORD", output)
        parsed = yaml.safe_load(output)
        self.assertEqual("mihomo", parsed["secret"])
        self.assertEqual("0.0.0.0:9090", parsed["external-controller"])
        parsed["secret"] = "FAKE_PASSWORD"
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_client_structure("mihomo_allen.yaml", yaml.safe_dump(parsed))

    def test_aliases_are_sanitized_without_disclosing_source_exceptions(self):
        text = self.source("[{name: Node, type: trojan, server: node.invalid, password: *password}]")
        text = "shared-password: &password FAKE_PASSWORD\n" + text
        output = sanitizer.sanitize_mihomo(text)
        self.assertNotIn("FAKE_PASSWORD", output)
        parsed = yaml.safe_load(output)
        self.assertEqual("CHANGE_ME", parsed["proxies"][0]["password"])
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.sanitize_mihomo("proxy-providers: [\nprivate-secret")

    def test_all_six_outputs_are_validated(self):
        outputs = {
            name: (ROOT / "Configs/tool_config" / name).read_text()
            for name in sanitizer.CONFIG_NAMES
        }
        self.assertEqual(6, len(outputs))
        sanitizer.validate_sanitized_outputs(outputs)

    def test_mihomo_tailscale_is_off_by_default_and_the_example_can_be_enabled(self):
        template = (ROOT / "Configs/tool_config/mihomo_allen.yaml").read_text()
        default = yaml.safe_load(template)
        self.assertFalse(any(proxy["type"] == "tailscale" for proxy in default.get("proxies", [])))
        self.assertNotIn("+.ts.net", default["dns"]["nameserver-policy"])
        self.assertFalse(any(",Tailscale" in rule for rule in default["rules"]))

        proxy_block = re.search(r"(?m)^# proxies:\n(?:# [ \t]+.*\n)+", template)
        self.assertIsNotNone(proxy_block)
        enabled = template.replace(proxy_block[0], re.sub(r"(?m)^# ", "", proxy_block[0]), 1)
        enabled = enabled.replace("    # +.ts.net: ts://Tailscale", "    +.ts.net: ts://Tailscale")
        enabled = enabled.replace("  # - DOMAIN-SUFFIX,ts.net,Tailscale", "  - DOMAIN-SUFFIX,ts.net,Tailscale")
        sanitizer.validate_client_structure("mihomo_allen.yaml", enabled)
        parsed = yaml.safe_load(enabled)
        self.assertEqual(["Tailscale"], [proxy["name"] for proxy in parsed["proxies"]])
        self.assertEqual("tailscale", parsed["proxies"][0]["type"])
        self.assertEqual("CHANGE_ME", parsed["proxies"][0]["auth-key"])
        self.assertEqual("ts://Tailscale", parsed["dns"]["nameserver-policy"]["+.ts.net"])
        parsed["rules"].remove("DOMAIN-SUFFIX,ts.net,Tailscale")
        self.assertEqual(default["rules"], parsed["rules"])

    def test_mihomo_sanitizes_commented_tailscale_device_settings(self):
        template = (ROOT / "Configs/tool_config/mihomo_allen.yaml").read_text()
        source = template.replace("hostname: mihomo-device", "hostname: private-device")
        source = source.replace("state-dir: ./tailscale-state", "state-dir: /private/path")
        source = source.replace("auth-key: CHANGE_ME", "auth-key: FAKE_AUTH_KEY")
        output = sanitizer.sanitize_mihomo(source)
        for line in ("hostname: mihomo-device", "state-dir: ./tailscale-state", "auth-key: CHANGE_ME"):
            self.assertIn(f"#     {line}", output)
        self.assertEqual(3, output.count("# Tailscale 第"))
        for private_value in ("private-device", "/private/path", "FAKE_AUTH_KEY"):
            self.assertNotIn(private_value, output)

    def test_mihomo_public_home_subnet_is_an_inactive_example(self):
        template = (ROOT / "Configs/tool_config/mihomo_allen.yaml").read_text()
        example = "IP-CIDR,192.168.0.0/24,DIRECT,no-resolve"
        private_rule = "IP-CIDR,192.168.123.0/24,DIRECT,no-resolve"
        self.assertIn(f"  # - {example}\n", template)
        source = template.replace(
            f"  # - {example}\n",
            f"  # - {example}\n  # LOCAL_ONLY_BEGIN\n  - {private_rule}\n  # LOCAL_ONLY_END\n",
        )
        output = sanitizer.sanitize_mihomo(sanitizer.drop_local_only_blocks(source))
        self.assertIn(f"  # - {example}\n", output)
        self.assertNotIn(private_rule, output)
        self.assertNotIn(example, yaml.safe_load(output)["rules"])

    def test_surge_iphone_preserves_only_safe_tailscale_examples(self):
        template = (ROOT / "Configs/tool_config/surge_iphone_allen.conf").read_text()
        source = template.replace("\n[Proxy]\n", "\n[Proxy]\n# hostname = private-host\n")
        source = source.replace("\n[Rule]\n", "\n[Rule]\n# IP-CIDR,192.168.50.0/24,Tailscale策略,no-resolve\n")
        output = sanitizer.sanitize_surge(source, "surge-iphone")
        for line in (
            "# Tailscale 第 1 步：",
            "# Tailscale 第 2 步：",
            "# Tailscale 第 3 步：",
            "# Tailscale 第 4 步：",
            "# Tailnet = tailscale, section-name=home-tailnet",
            "# [Tailscale home-tailnet]",
            "# hostname = surge-iphone",
            "# Tailscale策略 = select, Tailnet",
            "# DOMAIN-SUFFIX,ts.net,Tailscale策略",
        ):
            self.assertIn(line, output)
        self.assertNotRegex(output, r"(?m)^(?:Tailnet\s*=|\[Tailscale |Tailscale策略\s*=)")
        self.assertNotIn("private-host", output)
        self.assertNotIn("192.168.50.0/24,Tailscale策略", output)

    def test_private_policy_drops_rules_without_touching_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "private"
            source.mkdir()
            template = (ROOT / "Configs/tool_config/surge_iphone_allen.conf").read_text()
            template = template.replace("[Rule]", "[Rule]\nDOMAIN-SUFFIX,private-service.invalid,DIRECT")
            path = source / "Surge-iPhone.conf"
            path.write_text(template)
            policy = source / ".private/publish-privacy.json"
            policy.parent.mkdir()
            policy.write_text(json.dumps({"private_domains": ["private-service.invalid"]}))
            outputs = sanitizer.generate(source, Path(temporary) / "public", only={"Surge-iPhone.conf"})
            self.assertNotIn("private-service.invalid", next(iter(outputs.values())))
            self.assertEqual(template, path.read_text())

    def test_recursive_aliases_fail_closed(self):
        text = self.source("[]")
        text += "cycle: &cycle {nested: *cycle}\n"
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.sanitize_mihomo(text)

    def test_commented_credentials_are_redacted_and_independently_checked(self):
        text = self.source("[]") + "# password: FAKE_PASSWORD\n"
        output = sanitizer.sanitize_mihomo(text)
        self.assertNotIn("FAKE_PASSWORD", output)
        self.assertIn("# password: CHANGE_ME", output)
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_common_patterns("mihomo_allen.yaml", text)


if __name__ == "__main__":
    unittest.main()
