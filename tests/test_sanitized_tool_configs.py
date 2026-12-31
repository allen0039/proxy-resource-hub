from __future__ import annotations

import importlib.util
import re
import unittest

import config_routing as routing
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SANITIZER_PATH = ROOT / "tools" / "sanitize_tool_configs.py"
OUTPUT_DIR = ROOT / "Configs" / "tool_config"
CONFIG_NAMES = {
    "egern_byallen.yaml",
    "mihomo_allen.yaml",
    "surge_mac_allen.conf",
    "surge_ios_allen.conf",
    "quantumultx_allen.conf",
    "loon_allen.lcf",
    "shadowrocket_allen.conf",
}
NON_EGERN_CONFIG_NAMES = CONFIG_NAMES - {"egern_byallen.yaml"}

PUBLIC_RULE_URL = "https://public.example/rules.list"
PRIVATE_URL = "https://private.invalid/sub?token=FAKE_TOKEN"
SURGE_PT_URL = (
    "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
    "Rules/Surge/PT/Domain.list"
)
QX_PT_URL = (
    "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
    "Rules/QuantumultX/PT/Domain.list"
)
LOON_PT_URL = (
    "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
    "Rules/Loon/PT/Domain.list"
)
MIHOMO_PT_URL = (
    "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
    "Rules/Mihomo/PT/Domain.list"
)
DUPLICATE_PT_VALUES = {
    "piggo.me",
    "pt.keepfrds.com",
    "ourbits.club",
    "sunnypt.top",
    "open.cd",
    "ultrahd.net",
    "audiences.me",
    "pterclub.com",
    "springsunday.net",
}
SUPPORTED_AI_REGION_ORDER = [
    '香港故转',
    "日本故转",
    '美国故转',
    '香港节点',
    '日本节点',
    '新加坡节点',
    '美国节点',
    '台湾节点',
    '欧洲节点',
    '其他地区',
]
DEVELOPMENT_ICON_URL = (
    "https://raw.githubusercontent.com/Koolson/Qure/master/"
    "IconSet/Color/GitHub.png"
)
HOME_POLICY_NAME = "家宽节点"
HOME_POLICY_REGEX = r"(?i)(家用|家庭|家宽|verizon$|blossom|\bISP\b)"
HOME_ICON_URL = (
    "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
    "icons/home.png"
)
CUSTOM_BASE_URL = (
    "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
)
CUSTOM_FEEDS = {
    "direct": ("Custom/direct.list", "DIRECT"),
    "hk": ("Custom/hk.list", "香港节点"),
    "us": ("Custom/us.list", "美国节点"),
    "jp": ("Custom/jp.list", "日本节点"),
    "sg": ("Custom/sg.list", "新加坡节点"),
}
ACTIVE_CUSTOM_FEEDS = CUSTOM_FEEDS
RETIRED_CUSTOM_FEEDS = {
    "hk-auto": "Regional/hk-auto.list",
    "us-auto": "Regional/us-auto.list",
    "jp-auto": "Regional/jp-auto.list",
    "sg-auto": "Regional/sg-auto.list",
}
MIGRATED_LOCAL_RULES = (
    "synology.cn", "qbittorrent-nox", "digitalocean.com", "dyndns.com",
    "whatismyip.akamai.com", "volcengine", "xmwsyy.com", "ui.com",
    "imgse.com", "tagweb.vip", "yqc-premium", "ad.12306.cn",
    "gg.caixin.com", "sdkapp.uve.weibo.com", "ucweb.com", "amemv.com",
    "v4.plex.tv", "openwrt.ai", "lsposed.org", "hytron.io", "linux.do",
    "uspatriottactical", "hdhive", "rundongex.com", "servercontrolpanel.de",
    "mgboard.net", "sehuatang", "greasyfork", "qichiyu", "mjji.de",
    "hd-torrents", "embyapp.top", "vps.town", "2fa.fun", "macwk.cn",
    "appstorrent.ru", "kejilion", "nfbyte.com", "onitsukatiger",
    "compliance.chippercash.com", "dmm", "javrate", "jav321", "freejavbt",
    "javbus", "mgstage", "mmtv", "javdb", "javlibrary", "avbase",
    "missav", "ftvgirls",
)


def active_section(text: str, section: str, next_section: str | None = None) -> str:
    start = text.index(section) + len(section)
    end = text.index(next_section, start) if next_section else len(text)
    return text[start:end]


def custom_url(client: str, slug: str) -> str:
    path, _ = CUSTOM_FEEDS[slug]
    return f"{CUSTOM_BASE_URL}Rules/{client}/{path}"


def active_lines(section: str) -> list[str]:
    return [
        line
        for line in section.splitlines()
        if not line.lstrip().startswith(("#", ";", "//"))
    ]


def option_fields(line: str) -> list[tuple[str, str]]:
    return [
        (key.strip(), value.strip())
        for field in line.split(",")[1:]
        if "=" in field
        for key, value in [field.split("=", maxsplit=1)]
    ]


def load_sanitizer():
    if not SANITIZER_PATH.exists():
        raise AssertionError("tool config sanitizer is not implemented")
    spec = importlib.util.spec_from_file_location(
        "sanitize_tool_configs", SANITIZER_PATH
    )
    if spec is None or spec.loader is None:
        raise AssertionError("tool config sanitizer cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SanitizedToolConfigTests(unittest.TestCase):
    def test_local_only_server_rules_are_not_published(self):
        sanitizer = load_sanitizer()
        source = "# LOCAL_ONLY_BEGIN\nIP-CIDR,203.0.113.55/32,DIRECT\n# LOCAL_ONLY_END\n"
        self.assertEqual("\n", sanitizer.drop_local_only_blocks(source))

    def test_committed_configs_define_a_disjoint_germany_policy_group(self):
        configs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }

        for name in ("surge_mac_allen.conf", "surge_ios_allen.conf"):
            with self.subTest(name=name):
                text = configs[name]
                self.assertRegex(
                    text,
                    r"(?m)^欧洲节点 = select,.*(?:🇩🇪|德国).*(?:Germany|Deutschland)",
                )
                self.assertRegex(text, r"(?m)^Proxy = select,.*欧洲节点")
                self.assertRegex(text, r"(?m)^其他地区 = select,.*🇩🇪.*Germany")

        qx = configs["quantumultx_allen.conf"]
        self.assertRegex(qx, r"(?m)^static=欧洲节点,.*🇩🇪.*Germany")
        self.assertRegex(qx, r"(?m)^static=Final,.*欧洲节点")
        self.assertRegex(qx, r"(?m)^static=其他地区,.*🇩🇪.*Germany")

        loon = configs["loon_allen.lcf"]
        self.assertRegex(loon, r"(?m)^欧洲节点 = select,欧洲,")
        self.assertRegex(loon, r"(?m)^Proxy = select,.*欧洲节点")
        self.assertRegex(loon, r"(?m)^欧洲 = NameRegex,.*🇩🇪.*Germany")
        self.assertRegex(loon, r"(?m)^其他 = NameRegex,.*🇩🇪.*Germany")

        mihomo = yaml.safe_load(configs["mihomo_allen.yaml"])
        groups = {group["name"]: group for group in mihomo["proxy-groups"]}
        self.assertIn("欧洲节点", groups["Proxy"]["proxies"])
        self.assertIn("欧洲节点", groups["Final"]["proxies"])
        self.assertIn("🇩🇪", groups["欧洲节点"]["filter"])
        self.assertIn("Germany", groups["欧洲节点"]["filter"])
        self.assertIn("🇩🇪", groups["其他地区"]["exclude-filter"])
        self.assertIn("Germany", groups["其他地区"]["exclude-filter"])

    def test_generator_uses_current_mihomo_source_filename(self):
        sanitizer = load_sanitizer()

        self.assertIn("mihomo_byallen.yaml", sanitizer.OUTPUT_NAMES)
        self.assertNotIn("mihomo_byallen-nokey.yaml", sanitizer.OUTPUT_NAMES)

    def test_mihomo_dynamic_groups_use_empty_fallback_direct(self):
        standard = yaml.safe_load(
            (OUTPUT_DIR / "mihomo_allen.yaml").read_text(encoding="utf-8")
        )
        standard_groups = {group["name"]: group for group in standard["proxy-groups"]}
        dynamic_names = {
            name for name, group in standard_groups.items() if group.get("include-all")
        }

        for name in dynamic_names:
            with self.subTest(group=name):
                self.assertEqual("DIRECT", standard_groups[name].get("empty-fallback"))

    def test_mihomo_select_group_proxies_use_inline_yaml(self):
        text = (OUTPUT_DIR / "mihomo_allen.yaml").read_text(encoding="utf-8")

        self.assertRegex(
            text,
            r"(?m)^  - name: CDN\n    type: select\n    proxies: \[香港节点, 日本节点, 新加坡节点, 美国节点, 台湾节点, 欧洲节点, 其他地区, 日本故转, 美国故转, Proxy, DIRECT\]$",
        )

    def test_normalize_text_removes_trailing_whitespace(self):
        sanitizer = load_sanitizer()

        self.assertEqual("one\n two\n", sanitizer.normalize_text("one  \r\n two\t \n"))

    def test_surge_replaces_policy_paths_and_mitm_material(self):
        sanitizer = load_sanitizer()
        source = f"""[General]
loglevel = notify

[Proxy Group]
Proxy = select, policy-path={PRIVATE_URL}, DIRECT, img-url=https://public.example/icon.png

[Rule]
RULE-SET,{PUBLIC_RULE_URL},Proxy
FINAL,Proxy

[MITM]
hostname = example.org
ca-passphrase = FAKE_PASSWORD
ca-p12 = FAKE_P12_BASE64
"""

        result = sanitizer.sanitize_surge(source, "surge-mac")

        self.assertNotIn("private.invalid", result)
        self.assertNotIn("FAKE_PASSWORD", result)
        self.assertNotIn("FAKE_P12_BASE64", result)
        self.assertIn("policy-path=获取到的订阅链接", result)
        self.assertIn("订阅一 = select", result)
        self.assertIn(PUBLIC_RULE_URL, result)
        self.assertIn("https://public.example/icon.png", result)
        self.assertIn("请在本机配置并信任 MitM 证书与口令", result)
        sanitizer.validate_client_structure("surge_mac_allen.conf", result)

    def test_surge_distinguishes_policy_path_docs_from_subscriptions(self):
        sanitizer = load_sanitizer()
        source = f"""[General]
loglevel = notify

[Proxy Group]
# 订阅使用说明：policy-path 是订阅地址，只替换等号后的 URL。
# Primary = select, policy-path={PRIVATE_URL}, DIRECT
Backup = select, policy-path=https://private.invalid/backup, DIRECT
Proxy = select, include-other-group="Primary,Backup"

[Rule]
FINAL,Primary

[MITM]
hostname = example.org
"""

        result = sanitizer.sanitize_surge(source, "surge-mac")

        self.assertIn("policy-path 是订阅地址", result)
        self.assertEqual(2, result.count("policy-path=获取到的订阅链接"))
        self.assertIn("\n订阅一 = select", result)
        self.assertIn("\n# 订阅二 = select", result)
        self.assertIn('include-other-group="订阅一"', result)
        self.assertIn("FINAL,订阅一", result)
        self.assertNotIn("private.invalid", result)
        sanitizer.validate_client_structure("surge_mac_allen.conf", result)

    def test_surge_removes_address_specific_proxy_routing_rules(self):
        sanitizer = load_sanitizer()
        source = f"""[General]
loglevel = notify

[Proxy Group]
Main = select, policy-path={PRIVATE_URL}, DIRECT

[Rule]
IP-CIDR,192.0.2.99/32,美国节点,no-resolve
IP-CIDR,198.51.100.0/24,REJECT,no-resolve
IP-CIDR,192.168.0.0/16,DIRECT,no-resolve
FINAL,Main
"""

        result = sanitizer.sanitize_surge(source, "surge-mac")

        self.assertNotIn("192.0.2.99/32", result)
        self.assertIn("198.51.100.0/24,REJECT", result)
        self.assertIn("192.168.0.0/16,DIRECT", result)
        sanitizer.validate_common_patterns("surge_mac_allen.conf", result)

    def test_sanitizer_removes_device_source_ip_rules_but_keeps_direct_networks(self):
        sanitizer = load_sanitizer()
        source = (
            "SRC-IP,192.0.2.10,DIRECT\n"
            "  - SRC-IP-CIDR,192.0.2.11/32,DIRECT\n"
            "# SRC-IP-CIDR,192.0.2.12/32,DIRECT\n"
            "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve\n"
        )
        result = sanitizer._drop_nonpublic_ip_routing_rules(source)
        self.assertEqual("IP-CIDR,192.168.0.0/16,DIRECT,no-resolve\n", result)
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_common_patterns("surge_mac_allen.conf", source)

    def test_loon_public_plugins_default_to_disabled(self):
        sanitizer = load_sanitizer()
        source = (
            "[Remote Proxy]\nProvider = https://private.invalid/sub\n"
            "[Plugin]\n"
            "https://example.com/ads.lpx, enabled=true\n"
            "https://example.com/optional.lpx\n"
            "[Rule]\nFINAL,DIRECT\n"
        )
        result = sanitizer.sanitize_loon(source)
        self.assertIn("https://example.com/ads.lpx, enabled=false", result)
        self.assertIn("https://example.com/optional.lpx, enabled=false", result)
        self.assertIn("FINAL,DIRECT", result)
        committed = (OUTPUT_DIR / "loon_allen.lcf").read_text().split("\n[Plugin]\n", 1)[1].split("\n[Mitm]\n", 1)[0]
        for line in committed.splitlines():
            if line.startswith("https://"):
                self.assertIn("enabled=false", line)

    def test_validator_rejects_address_specific_proxy_routing_rules(self):
        sanitizer = load_sanitizer()
        unsafe = "[Rule]\nIP-CIDR,192.0.2.99/32,美国节点,no-resolve\n"

        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_common_patterns("surge_mac_allen.conf", unsafe)

    def test_quantumultx_replaces_remote_servers_and_removes_local_nodes(self):
        sanitizer = load_sanitizer()
        source = f"""[policy]
static=Main, proxy, direct

[server_remote]
{PRIVATE_URL}, tag=One, enabled=false, resource-parser=https://public.example/parser.js
https://private.invalid/two, tag=Two, enabled=true
;https://private.invalid/commented, tag=Backup, enabled=false

[server_local]
shadowsocks=private.invalid:443, password=FAKE_PASSWORD
;vmess=private.invalid:443, password=FAKE-COMMENTED-UUID

[filter_remote]
{PUBLIC_RULE_URL}, tag=Rules, force-policy=Main, enabled=true

[filter_local]
final, Main

[mitm]
hostname = example.org
passphrase = FAKE_PASSWORD
p12 = FAKE_P12_BASE64
"""

        result = sanitizer.sanitize_quantumultx(source)

        self.assertNotIn("private.invalid", result)
        self.assertNotIn("FAKE_PASSWORD", result)
        self.assertNotIn("FAKE-COMMENTED-UUID", result)
        self.assertNotIn("FAKE_P12_BASE64", result)
        self.assertEqual(3, result.count("获取到的订阅链接"))
        self.assertIn("tag=订阅一, enabled=true", result)
        self.assertIn("tag=订阅二, enabled=false", result)
        self.assertIn("请在本机配置代理节点", result)
        self.assertIn(PUBLIC_RULE_URL, result)
        self.assertIn("https://public.example/parser.js", result)
        sanitizer.validate_client_structure("quantumultx_allen.conf", result)

    def test_quantumultx_replaces_internal_preamble_with_public_title(self):
        sanitizer = load_sanitizer()
        source = f"""# Allen 维护 - Quantumult X 配置
# 维护说明
# - 公开版本请使用脱敏工具生成。
# - enabled=true 为启用，false 为保留但禁用。

[server_remote]
{PRIVATE_URL}, tag=One, enabled=true
"""

        result = sanitizer.sanitize_quantumultx(source)
        header = result.split("[server_remote]", maxsplit=1)[0]

        self.assertEqual("# Allen 维护 - Quantumult X 配置\n\n", header)

    def test_loon_replaces_remote_proxies_and_mitm_material(self):
        sanitizer = load_sanitizer()
        source = f"""[Proxy]
Local = Shadowsocks, private.invalid, 443, encrypt-method=aes-128-gcm, password=FAKE_PASSWORD

[Remote Proxy]
One = {PRIVATE_URL}, enabled=false, img-url=https://public.example/icon.png
Two = https://private.invalid/two, enabled=true
# Backup = https://private.invalid/commented, enabled=false

[Proxy Group]
Proxy = select, One, Two, DIRECT

[Rule]
FINAL,Proxy

[Remote Rule]
{PUBLIC_RULE_URL},policy=Proxy,tag=Rules,enabled=true

[Plugin]

[Mitm]
hostname = example.org
ca-p12 = FAKE_P12_BASE64
ca-passphrase = FAKE_PASSWORD
"""

        result = sanitizer.sanitize_loon(source)

        self.assertNotIn("private.invalid", result)
        self.assertNotIn("FAKE_PASSWORD", result)
        self.assertNotIn("FAKE_P12_BASE64", result)
        self.assertEqual(3, result.count("获取到的订阅链接"))
        self.assertIn("订阅一 = 获取到的订阅链接, enabled=true", result)
        self.assertIn("订阅二 = 获取到的订阅链接, enabled=false", result)
        self.assertIn("Proxy = select, 订阅一, DIRECT", result)
        self.assertIn("请在本机配置代理节点", result)
        self.assertIn(PUBLIC_RULE_URL, result)
        self.assertIn("https://public.example/icon.png", result)
        sanitizer.validate_client_structure("loon_allen.lcf", result)

    def test_mihomo_renames_providers_and_replaces_secrets(self):
        sanitizer = load_sanitizer()
        source = f"""proxy-providers:
  PersonalName:
    url: \"{PRIVATE_URL}\"
    type: http
    interval: 86400
    health-check:
      enable: true
      url: https://public.example/generate_204
      interval: 300
  Secondary: {{url: 'https://private.invalid/secondary', type: http}}
proxies:
  - name: LocalNode
    type: vless
    server: private.invalid
    port: 443
    uuid: FAKE-UUID
secret: FAKE_SECRET
proxy-groups:
  - name: Proxy
    type: select
    use: [PersonalName, Secondary]
    proxies: [LocalNode]
rules:
  - RULE-SET,direct-ai,DIRECT
  - MATCH,Proxy
rule-providers:
  direct-ai:
    type: http
    behavior: classical
    format: text
    url: {PUBLIC_RULE_URL}
    interval: 86400
"""

        result = sanitizer.sanitize_mihomo(source)
        parsed = yaml.safe_load(result)

        self.assertNotIn("private.invalid", result)
        self.assertNotIn("FAKE-UUID", result)
        self.assertNotIn("FAKE_SECRET", result)
        self.assertNotIn("PersonalName", result)
        self.assertEqual(["订阅一"], list(parsed["proxy-providers"]))
        self.assertEqual(["订阅一"], parsed["proxy-groups"][0]["use"])
        self.assertIn('#  订阅二: {url: "获取到的订阅链接", type: http}', result)
        self.assertEqual("mihomo", parsed["secret"])
        self.assertEqual("example.com", parsed["proxies"][0]["server"])
        self.assertIn(PUBLIC_RULE_URL, result)

    def test_mihomo_replaces_tailscale_auth_key(self):
        sanitizer = load_sanitizer()
        source = f"""proxy-providers:
  PersonalName:
    url: \"{PRIVATE_URL}\"
    type: http
proxies:
  - name: Tailscale
    type: tailscale
    hostname: mihomo
    auth-key: tskey-auth-abcdefghijklmnopqrstuvwxyz123456
proxy-groups:
  - name: Proxy
    type: select
    use: [PersonalName]
rules:
  - MATCH,Proxy
rule-providers:
  direct-ai:
    type: http
    behavior: classical
    format: text
    url: {PUBLIC_RULE_URL}
secret: CHANGE_ME
"""
        result = sanitizer.sanitize_mihomo(source)
        self.assertNotIn("tskey-auth-abcdefghijklmnopqrstuvwxyz123456", result)
        self.assertIn("auth-key: CHANGE_ME", result)
        sanitizer.validate_client_structure("mihomo_allen.yaml", result)

    def test_egern_replaces_subscription_urls_and_rejects_sensitive_sections(self):
        sanitizer = load_sanitizer()
        source = f"""policy_groups:
  - select:
      name: Personal Airport
      urls_disabled:
        - {PRIVATE_URL}
      update_interval: 21600
  - select:
      name: Proxy
      policies: [Personal Airport, Disabled Airport, DIRECT]
  - external:
      name: Disabled Airport
      urls:
        - https://private.invalid/disabled?token=FAKE_DISABLED_TOKEN
rules:
  - rule_set:
      name: Public rules
      match: {PUBLIC_RULE_URL}
      policy: Proxy
  - default:
      name: Final
      policy: Proxy
mitm:
  ca_p12: FAKE_P12_BASE64
  ca_passphrase: FAKE_PASSWORD
modules:
  - name: Optional module
    url: https://public.example/module.yaml
    enabled: false
default_subscription_group: Personal Airport
default_proxy_group: Proxy
"""

        result = sanitizer.sanitize_egern(source)
        parsed = yaml.safe_load(result)

        self.assertNotIn("private.invalid", result)
        self.assertNotIn("Personal Airport", result)
        self.assertNotIn("FAKE_P12_BASE64", result)
        self.assertNotIn("FAKE_PASSWORD", result)
        self.assertIn(PUBLIC_RULE_URL, result)
        self.assertNotIn("mitm", parsed)
        self.assertEqual(
            [{
                "name": "Optional module",
                "url": "https://public.example/module.yaml",
                "enabled": False,
            }],
            parsed["modules"],
        )
        self.assertEqual("订阅一", parsed["policy_groups"][0]["select"]["name"])
        self.assertEqual(
            ["获取到的订阅链接"],
            parsed["policy_groups"][0]["select"]["urls"],
        )
        disabled = parsed["policy_groups"][2]["external"]
        self.assertEqual("订阅二", disabled["name"])
        self.assertEqual(["订阅一", "DIRECT"], parsed["policy_groups"][1]["select"]["policies"])
        self.assertEqual(
            ["获取到的订阅链接"], disabled["urls_disabled"]
        )
        sanitizer.validate_client_structure("egern_byallen.yaml", result)

        unsafe = result + "mitm: {}\n"
        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_client_structure("egern_byallen.yaml", unsafe)

    def test_validator_rejects_a_private_endpoint(self):
        sanitizer = load_sanitizer()
        outputs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }
        outputs["surge_mac_allen.conf"] += PRIVATE_URL

        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer.validate_sanitized_outputs(outputs)

    def test_committed_outputs_are_safe_and_structurally_complete(self):
        self.assertTrue(OUTPUT_DIR.exists())
        actual = {
            path.name
            for path in OUTPUT_DIR.iterdir()
            if path.is_file() and path.name != "README.md"
        }
        self.assertEqual(load_sanitizer().CONFIG_NAMES, actual)
        self.assertFalse(
            {"surge-Mac.conf", "Surge-IOS.conf", "mihomo_byallen-nokey.yaml"}
            & actual
        )

        sanitizer = load_sanitizer()
        outputs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }
        sanitizer.validate_sanitized_outputs({
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in sanitizer.CONFIG_NAMES
        })
        combined = "\n".join(outputs.values())
        self.assertIsNone(re.search(r"(?i)token=[^\s,]+", combined))
        self.assertNotIn("BEGIN PRIVATE KEY", combined)
        self.assertNotIn("BEGIN CERTIFICATE", combined)

        for name in ("surge_mac_allen.conf", "surge_ios_allen.conf"):
            self.assertRegex(outputs[name], r"direct-ai\.list,DIRECT(?:,|\n)")
            self.assertEqual(1, outputs[name].count(SURGE_PT_URL))
            self.assertIn(f"RULE-SET,{SURGE_PT_URL},PT站点", outputs[name])
        self.assertRegex(
            outputs["quantumultx_allen.conf"],
            r"direct-ai\.list[^\n]*force-policy=direct",
        )
        self.assertEqual(1, outputs["quantumultx_allen.conf"].count(QX_PT_URL))
        self.assertRegex(
            outputs["quantumultx_allen.conf"],
            r"Rules/QuantumultX/PT/Domain\.list[^\n]*force-policy=PT站点",
        )
        self.assertRegex(
            outputs["loon_allen.lcf"], r"direct-ai\.list[^\n]*policy=DIRECT"
        )
        self.assertEqual(1, outputs["loon_allen.lcf"].count(LOON_PT_URL))
        self.assertRegex(
            outputs["loon_allen.lcf"],
            r"Rules/Loon/PT/Domain\.list[^\n]*policy=PT站点",
        )
        mihomo = yaml.safe_load(outputs["mihomo_allen.yaml"])
        self.assertEqual(1, mihomo["rules"].count("RULE-SET,direct-ai,DIRECT"))
        self.assertIn("direct-ai", mihomo["rule-providers"])
        self.assertNotIn("gongyiai", combined)
        self.assertEqual(1, mihomo["rules"].count("RULE-SET,pt_domain,PT站点"))
        self.assertLess(
            mihomo["rules"].index("RULE-SET,pt_domain,PT站点"),
            mihomo["rules"].index("RULE-SET,ai,AI,no-resolve"),
        )
        self.assertEqual(MIHOMO_PT_URL, mihomo["rule-providers"]["pt_domain"]["url"])

        local_rule_pattern = re.compile(
            r"^\s*-?\s*(?:DOMAIN|DOMAIN-SUFFIX|HOST|HOST-SUFFIX)\s*,\s*([^,\s]+)",
            re.IGNORECASE,
        )
        for name, text in outputs.items():
            active_values = {
                match.group(1).casefold()
                for line in text.splitlines()
                if not line.lstrip().startswith(("#", ";", "//"))
                if (match := local_rule_pattern.match(line)) is not None
            }
            with self.subTest(name=name, check="duplicate PT local rules"):
                self.assertEqual(set(), DUPLICATE_PT_VALUES & active_values)

    def test_committed_configs_use_ai_policy_group(self):
        configs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }

        for name in ("surge_mac_allen.conf", "surge_ios_allen.conf"):
            with self.subTest(name=name):
                self.assertEqual(
                    1, len(re.findall(r"(?m)^AI = select,", configs[name]))
                )
                self.assertNotRegex(configs[name], r"(?m)^OpenAI = ")
                self.assertNotRegex(
                    configs[name], r"(?m)^[^#\n]*,OpenAI(?:,|$)"
                )

        qx = configs["quantumultx_allen.conf"]
        self.assertEqual(1, len(re.findall(r"(?m)^static=AI,", qx)))
        self.assertNotRegex(qx, r"(?m)^static=OpenAI,")
        self.assertNotIn("force-policy=OpenAI", qx)
        self.assertIn("/non_ip/ai.txt, tag=AI补充, force-policy=AI,", qx)

        loon = configs["loon_allen.lcf"]
        self.assertEqual(1, len(re.findall(r"(?m)^AI = select,", loon)))
        self.assertNotRegex(loon, r"(?m)^OpenAI = ")
        self.assertNotIn("policy=OpenAI", loon)
        self.assertIn("policy=AI, tag=AI自有规则", loon)

        mihomo = yaml.safe_load(configs["mihomo_allen.yaml"])
        groups = [group["name"] for group in mihomo["proxy-groups"]]
        self.assertEqual(1, groups.count("AI"))
        self.assertNotIn("OpenAI", groups)
        targets = {
            parts[2]
            for rule in mihomo["rules"]
            if isinstance(rule, str)
            and len(parts := [part.strip() for part in rule.split(",")]) >= 3
        }
        self.assertIn("AI", targets)
        self.assertNotIn("OpenAI", targets)

    def test_committed_configs_define_home_policy_group_and_ai_option(self):
        configs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }

        for name in NON_EGERN_CONFIG_NAMES - {"mihomo_allen.yaml"}:
            text = configs[name]
            prefix = "static=" if name == "quantumultx_allen.conf" else ""
            for group in ("AI", "Final"):
                with self.subTest(name=name, group=group):
                    line = next(line for line in text.splitlines()
                                if line.startswith(prefix + group + ("," if prefix else " =")))
                    self.assertIn(HOME_POLICY_NAME, [part.strip() for part in line.split(",")])
            home_lines = [line for line in text.splitlines()
                          if line.startswith(prefix + HOME_POLICY_NAME + ("," if prefix else " ="))]
            with self.subTest(name=name, check="home group"):
                self.assertEqual(1, len(home_lines))
                if name != "shadowrocket_allen.conf":
                    self.assertIn(HOME_ICON_URL, home_lines[0])
                if name == "quantumultx_allen.conf":
                    self.assertIn("server-tag-regex=(?i)(家宽|verizon$|blossom)", home_lines[0])
                elif name == "loon_allen.lcf":
                    self.assertIn("select,家宽,", home_lines[0])
                    self.assertIn('家宽 = NameRegex, FilterKey = "(?i)(家宽|verizon$|blossom)"', text)
                elif name == "shadowrocket_allen.conf":
                    self.assertIn("select,", home_lines[0])
                    self.assertIn("家宽", home_lines[0])
                    self.assertIn("verizon$", home_lines[0])
                else:
                    self.assertIn("select,", home_lines[0])
                    self.assertIn("policy-regex-filter=(?i)(家宽|verizon$|blossom)", home_lines[0])
                if name == "loon_allen.lcf":
                    expression = re.search(r'(?m)^家宽 = NameRegex, FilterKey = "([^"]+)"', text)[1]
                else:
                    expression = re.search(r'(?:server-tag-regex|policy-regex-filter)=([^,]+)', home_lines[0])[1]
                for sample in (
                    "美国 家宽 01",
                    "美国01-verizon",
                    "美国01-Verizon",
                    "美国01-VERIZON",
                    "Blossom-HK-01",
                    "blossom 01",
                ):
                    with self.subTest(name=name, home=sample):
                        self.assertRegex(sample, re.compile(expression))
                for sample in ("普通节点", "verizon-US01", "美国01-verizon-备用"):
                    with self.subTest(name=name, non_home=sample):
                        self.assertNotRegex(sample, re.compile(expression))

        mihomo = yaml.safe_load(configs["mihomo_allen.yaml"])
        groups = {
            group["name"]: group
            for group in mihomo["proxy-groups"]
            if isinstance(group, dict)
        }
        self.assertIn(HOME_POLICY_NAME, groups)
        home = groups[HOME_POLICY_NAME]
        self.assertEqual("select", home["type"])
        self.assertTrue(home["include-all"])
        self.assertEqual("(?i)(家宽|verizon$|blossom)", home["filter"])
        self.assertEqual(HOME_ICON_URL, home["icon"])
        self.assertIn(HOME_POLICY_NAME, groups["AI"]["proxies"])
        self.assertIn(HOME_POLICY_NAME, groups["Final"]["proxies"])

        egern = yaml.safe_load(configs["egern_byallen.yaml"])
        egern_groups = {
            payload["name"]: payload
            for group in egern["policy_groups"]
            for payload in group.values()
        }
        self.assertIn(HOME_POLICY_NAME, egern_groups)
        self.assertIn(HOME_POLICY_NAME, egern_groups["AI"]["policies"])
        self.assertIn(HOME_POLICY_NAME, egern_groups["Final"]["policies"])
        for name, expression in (
            ("mihomo_allen.yaml", home["filter"]),
            ("egern_byallen.yaml", egern_groups["家宽"]["filter"]),
        ):
            for sample in (
                "美国 家宽 01",
                "美国01-verizon",
                "美国01-Verizon",
                "美国01-VERIZON",
                "Blossom-HK-01",
                "blossom 01",
            ):
                with self.subTest(name=name, home=sample):
                    self.assertRegex(sample, re.compile(expression))
            for sample in ("普通节点", "verizon-US01", "美国01-verizon-备用"):
                with self.subTest(name=name, non_home=sample):
                    self.assertNotRegex(sample, re.compile(expression))

    def test_committed_configs_place_aggregate_groups_after_home(self):
        configs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }

        for name in ("surge_mac_allen.conf", "surge_ios_allen.conf"):
            with self.subTest(name=name):
                text = configs[name]
                self.assertLess(
                    text.index("其他地区 = select,"),
                    text.index("家宽节点 = select,"),
                )
                self.assertLess(
                    text.index("家宽节点 = select,"),
                    text.index("全部节点 = select,"),
                )

        qx = configs["quantumultx_allen.conf"]
        self.assertLess(
            qx.index("static=其他地区,"), qx.index("static=家宽节点,")
        )
        self.assertLess(
            qx.index("static=家宽节点,"), qx.index("static=全部节点,")
        )

        loon = configs["loon_allen.lcf"]
        self.assertLess(
            loon.index("其他地区 = select,"), loon.index("家宽节点 = select,")
        )
        self.assertLess(
            loon.index("家宽节点 = select,"), loon.index("全部节点 = select,")
        )

        mihomo = yaml.safe_load(
            configs["mihomo_allen.yaml"]
        )
        names = [group["name"] for group in mihomo["proxy-groups"]]
        self.assertLess(names.index("其他地区"), names.index(HOME_POLICY_NAME))
        self.assertLess(names.index(HOME_POLICY_NAME), names.index("全部节点"))

    def test_committed_outputs_exclude_private_custom_rule_keywords(self):
        private_keywords = {"private-node.invalid", "private-service.invalid"}
        rule_pattern = re.compile(
            r"^\s*-?\s*(?:DOMAIN|DOMAIN-SUFFIX|DOMAIN-KEYWORD|"
            r"HOST|HOST-SUFFIX|HOST-KEYWORD)\s*,\s*([^,\s]+)",
            re.IGNORECASE,
        )

        for name in CONFIG_NAMES:
            text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for line in text.splitlines():
                match = rule_pattern.match(line)
                if match is not None:
                    self.assertNotIn(match.group(1).casefold(), private_keywords)

    def test_committed_outputs_use_public_titles_and_user_facing_notes(self):
        outputs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }
        titles = {
            "egern_byallen.yaml": "# Allen 维护 - Egern 配置",
            "surge_ios_allen.conf": "# Allen 维护 - Surge iPhone 配置",
            "surge_mac_allen.conf": "# Allen 维护 - Surge Mac 配置",
            "loon_allen.lcf": "# Allen 维护 - Loon 配置",
            "quantumultx_allen.conf": "# Allen 维护 - Quantumult X 配置",
            "mihomo_allen.yaml": "# Allen 维护 - Mihomo 配置",
        }

        for name, title in titles.items():
            with self.subTest(name=name, check="title"):
                self.assertEqual(title, outputs[name].splitlines()[0])
            with self.subTest(name=name, check="internal publishing notes"):
                self.assertNotIn("公开前必须脱敏", outputs[name])
                self.assertNotIn("使用脱敏工具生成", outputs[name])
                self.assertNotIn("Configure MITM certificate", outputs[name])
                self.assertNotIn("Configure local proxy nodes", outputs[name])

        self.assertNotIn(
            "将 policy-path 替换为自己的订阅地址",
            outputs["surge_ios_allen.conf"],
        )
        self.assertNotIn(
            "将 policy-path 替换为自己的订阅地址",
            outputs["surge_mac_allen.conf"],
        )
        for name in CONFIG_NAMES:
            with self.subTest(name=name, check="subscription placeholder"):
                self.assertIn("获取到的订阅链接", outputs[name])

    def test_committed_policy_sections_have_no_private_publishing_notes(self):
        outputs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }
        private_notes = ("公开前必须脱敏", "使用脱敏工具生成", "Configure local")
        for name, text in outputs.items():
            with self.subTest(name=name):
                self.assertFalse(any(note in text for note in private_notes))

    def test_committed_node_subscriptions_refresh_every_six_hours(self):
        outputs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }

        for name in ("surge_mac_allen.conf", "surge_ios_allen.conf"):
            subscriptions = [
                line
                for line in outputs[name].splitlines()
                if "policy-path=" in line
            ]
            with self.subTest(name=name):
                self.assertEqual(4, len(subscriptions))
                self.assertTrue(
                    all("update-interval=21600" in line for line in subscriptions)
                )

        qx_server_remote = outputs["quantumultx_allen.conf"].split(
            "[server_remote]", maxsplit=1
        )[1].split("[server_local]", maxsplit=1)[0]
        qx_subscriptions = [
            line
            for line in qx_server_remote.splitlines()
            if line.startswith("获取到的订阅链接")
        ]
        self.assertEqual(4, len(qx_subscriptions))
        self.assertTrue(
            all("update-interval=21600" in line for line in qx_subscriptions)
        )

        mihomo = yaml.safe_load(outputs["mihomo_allen.yaml"])
        self.assertEqual(
            {21600},
            {
                provider["interval"]
                for provider in mihomo["proxy-providers"].values()
            },
        )
        self.assertEqual(
            3,
            outputs["mihomo_allen.yaml"].count("#    interval: 21600"),
        )

        loon_remote_proxy = outputs["loon_allen.lcf"].split(
            "[Remote Proxy]", maxsplit=1
        )[1].split("[Proxy Group]", maxsplit=1)[0]
        self.assertNotIn("update-interval=", loon_remote_proxy)
        self.assertIn(
            "请在 App 的节点订阅设置中选择每 6 小时更新",
            loon_remote_proxy,
        )

        egern = yaml.safe_load(outputs["egern_byallen.yaml"])
        egern_subscriptions = [
            payload
            for group in egern["policy_groups"]
            for payload in group.values()
            if "urls" in payload
        ]
        self.assertEqual(1, len(egern_subscriptions))
        self.assertTrue(all(payload["update_interval"] == 21600 for payload in egern_subscriptions))

    def test_committed_outputs_preserve_routing_optimizations(self):
        for name in routing.CLIENTS:
            routing.assert_stage_order(self,name)
            self.assertFalse(any(v=='cloudflare.com' and p=='CDN' for _,v,p in routing.local(name)))
            urls=[u for u,p in routing.remote(name)]
            self.assertFalse(any('AIGC' in u or 'GlobalMedia' in u or 'reject-drop' in u for u in urls))
            for token in ('Disney','HBO'):
                self.assertTrue(any(token in u and p=='国外媒体' for u,p in routing.remote(name)))

    def test_committed_merged_policies_keep_remote_rule_sources(self):
        for name in sorted(load_sanitizer().CONFIG_NAMES):
            with self.subTest(name=name):
                groups = routing.groups(name)
                self.assertEqual("美国节点", groups["开发服务"][0])
                if not name.startswith("surge"):
                    self.assertNotIn("Tailscale策略", groups)
                self.assertIn("台湾节点", groups["国外媒体"])
                self.assertTrue({"GitHub", "Docker", "巴哈姆特"}.isdisjoint(groups))
                if name != "shadowrocket_allen.conf":
                    self.assertIn(DEVELOPMENT_ICON_URL, routing.read(name))
                self.assertIn(("DOMAIN", "api.github.com", "开发服务"), routing.local(name))
                remotes = routing.remote(name)
                for service, expected in (("github", "开发服务"), ("docker", "开发服务"), ("bahamut", "国外媒体")):
                    policies = [policy for url, policy in remotes if url.rsplit("/", 1)[-1].split(".")[0].casefold() == service]
                    self.assertEqual([expected], policies, service)

    def test_committed_docker_domains_have_no_local_override(self):
        domains = ("docker.com", "docker.io", "dockerhub.com")
        local_rules = {
            "surge_mac_allen.conf": [
                f"DOMAIN-SUFFIX,{domain},{{policy}}" for domain in domains
            ],
            "surge_ios_allen.conf": [
                f"DOMAIN-SUFFIX,{domain},{{policy}}" for domain in domains
            ],
            "quantumultx_allen.conf": [
                f"host-suffix, {domain}, {{policy}}" for domain in domains
            ],
            "loon_allen.lcf": [
                f"DOMAIN-SUFFIX,{domain},{{policy}}" for domain in domains
            ],
            "mihomo_allen.yaml": [
                f"- DOMAIN-SUFFIX,{domain},{{policy}}" for domain in domains
            ],
        }
        for name, rules in local_rules.items():
            text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
            with self.subTest(name=name):
                for rule_template in rules:
                    self.assertNotIn(rule_template.format(policy="Docker"), text)
                    self.assertNotIn(rule_template.format(policy="开发服务"), text)
                    self.assertNotIn(rule_template.format(policy="美国节点"), text)

    def test_committed_quantumultx_uses_builtin_lowercase_proxy(self):
        qx = (OUTPUT_DIR / "quantumultx_allen.conf").read_text(encoding="utf-8")
        policy = qx.split("[policy]", maxsplit=1)[1].split(
            "[server_remote]", maxsplit=1
        )[0]
        self.assertNotRegex(policy, r"(?m)^static=代理,")
        self.assertNotRegex(policy, r"(?m)^static=Proxy,")
        self.assertNotRegex(policy, r"(?m)^static=proxy,")
        self.assertNotRegex(policy, r"(?:^|,\s*)(?:Proxy|代理)(?:,|$)")
        self.assertRegex(policy, r"(?:^|,\s*)proxy(?:,|$)")
        self.assertNotRegex(qx, r"(?:^|,\s*)force-policy=(?:Proxy|代理)(?:,|$)")
        self.assertRegex(qx, r"(?:^|,\s*)force-policy=proxy(?:,|$)")

    def test_committed_configs_enable_apns_proxy_only_on_mac(self):
        def active(text):
            return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))

        mac = active((OUTPUT_DIR / "surge_mac_allen.conf").read_text(encoding="utf-8"))
        self.assertIn("Apple Push = select,", mac)
        self.assertRegex(mac, r'DOMAIN-SUFFIX,push\.apple\.com,"?Apple Push"?')
        self.assertNotIn("include-apns", mac)
        iphone_text = (OUTPUT_DIR / "surge_ios_allen.conf").read_text(encoding="utf-8")
        iphone = active(iphone_text)
        self.assertIn("include-all-networks = false", iphone)
        self.assertIn("include-apns = false", iphone)
        self.assertIn("apns.list,DIRECT,no-resolve", iphone)
        self.assertNotIn("Apple Push", iphone)
        self.assertIn("# Apple Push = select,", iphone_text)

        loon_text = (OUTPUT_DIR / "loon_allen.lcf").read_text(encoding="utf-8")
        self.assertNotIn("Apple Push", active(loon_text))
        self.assertIn("DOMAIN-SUFFIX,push.apple.com,DIRECT", active(loon_text))
        self.assertIn("# Apple Push = select,", loon_text)
        self.assertIn("bypass-tun = 17.0.0.0/8,", loon_text)

        qx_text = (OUTPUT_DIR / "quantumultx_allen.conf").read_text(encoding="utf-8")
        qx = active(qx_text)
        self.assertNotIn("Apple Push", qx)
        self.assertIn("host-suffix, push.apple.com, direct", qx)
        self.assertIn("# static=Apple Push,", qx_text)
        self.assertIn("excluded_routes=17.0.0.0/8,", qx_text)

        egern_text = (OUTPUT_DIR / "egern_byallen.yaml").read_text(encoding="utf-8")
        egern = yaml.safe_load(egern_text)
        self.assertIs(egern["include_all_networks"], False)
        self.assertIs(egern["include_apns"], False)
        self.assertNotIn("Apple Push", active(egern_text))
        self.assertIn("#     name: Apple Push", egern_text)
        self.assertIn("#     policy: Apple Push", egern_text)

        for group_name in (
            "香港节点",
            '日本节点',
            '新加坡节点',
            '美国节点',
            '台湾节点',
            "欧洲节点",
            "其他地区",
        ):
            self.assertRegex(qx, rf"(?m)^static={group_name},")
            self.assertNotRegex(
                qx,
                rf"(?m)^(?:available|url-latency-benchmark)={group_name},",
            )
        for group_name in ("日本故转", "美国故转"):
            self.assertRegex(
                qx, rf"(?m)^available={group_name},"
            )

    def test_committed_quantumultx_excludes_unsupported_source_ip_rules(self):
        qx = (OUTPUT_DIR / "quantumultx_allen.conf").read_text(encoding="utf-8")
        local_rules = qx.split("[filter_local]", maxsplit=1)[1].split(
            "[rewrite_local]", maxsplit=1
        )[0]
        self.assertNotRegex(local_rules, r"(?im)^\s*src-ip-cidr,")

    def test_committed_outputs_preserve_requested_policy_fixes(self):
        for name in routing.CLIENTS:
            routing.assert_business_alignment(self,name)
            routing.assert_compatibility(self,name)
            routing.assert_canonical_local(self,name)
            groups=routing.groups(name)
            for old in ('HBO','迪士尼+','专线节点','香港故转','新加坡故转','香港优选','新加坡优选'):
                self.assertNotIn(old,groups)
            self.assertIn('Netflix',groups)

    def test_committed_outputs_only_enable_first_of_four_subscriptions(self):
        names = ["订阅一", "订阅二", "订阅三", "订阅四"]
        for filename in sorted(load_sanitizer().CONFIG_NAMES):
            text = (OUTPUT_DIR / filename).read_text(encoding="utf-8")
            with self.subTest(filename=filename):
                for old_name in ("拼好鸡", "白菜灵车", "Allen合集订阅"):
                    self.assertNotIn(old_name, text)
                if filename.startswith("surge_"):
                    entries = re.findall(r"(?m)^(# )?(订阅.) = .*policy-path=获取到的订阅链接", text)
                    self.assertEqual(list(zip(["", "# ", "# ", "# "], names)), entries)
                    self.assertRegex(text, r'(?m)^全部节点 = .*include-other-group="订阅一"')
                elif filename.startswith("mihomo_"):
                    config = yaml.safe_load(text)
                    self.assertEqual(names[:1], list(config["proxy-providers"]))
                    self.assertEqual(names[1:], re.findall(r"(?m)^#  (订阅.):$", text))
                    for group in config["proxy-groups"]:
                        if "use" in group:
                            self.assertEqual(names[:1], group["use"])
                elif filename == "egern_byallen.yaml":
                    config = yaml.safe_load(text)
                    groups = [next(iter(group.values())) for group in config["policy_groups"]]
                    self.assertEqual(names[:1], [group["name"] for group in groups if "urls" in group])
                    self.assertEqual(names[1:], [group["name"] for group in groups if "urls_disabled" in group])
                    self.assertEqual(names[0], config["default_subscription_group"])
                    self.assertEqual(names[:1], next(group["policies"] for group in groups if group["name"] == "All Server"))
                elif filename == "shadowrocket_allen.conf":
                    self.assertIn("订阅一节点 = select,订阅一,use=true", text)
                    self.assertIn("订阅二节点 = select,订阅二,use=true", text)
                    self.assertIn("# 订阅二 = 获取到的订阅链接", text)
                    self.assertNotIn("订阅三", text)
                else:
                    prefix = (
                        r"获取到的订阅链接, tag=(订阅.)" if filename.startswith("quantumultx_")
                        else r"(订阅.) = 获取到的订阅链接"
                    )
                    entries = re.findall(rf"(?m)^{prefix},.*enabled=(true|false)", text)
                    self.assertEqual(list(zip(names, ["true", "false", "false", "false"])), entries)

    def test_google_feed_has_priority_over_regional_rules(self):
        for name in routing.CLIENTS:
            with self.subTest(name=name):
                urls = routing.remote(name)
                google = routing.remote_index(name, '/Google/google.')
                self.assertEqual([urls[google]], [entry for entry in urls
                                 if entry[0].startswith(routing.BASE) and '/Google/' in entry[0]])
                regional = routing.remote_index(name, '/Custom/hk.')
                self.assertEqual('Google', urls[google][1])
                ai = next(i for i, (u, p) in enumerate(urls) if '/AI/ai.' in u and p == 'AI')
                self.assertLess(google, ai)
                if name in ('quantumultx_allen.conf', 'loon_allen.lcf', 'egern_byallen.yaml'):
                    self.assertLess(google, regional)
                self.assertNotIn(('DOMAIN-SUFFIX', 'ggpht.com', 'Google'), routing.local(name))

    def test_committed_outputs_use_owned_ai_priority_layer(self):
        for name in routing.CLIENTS:
            urls=routing.remote(name)
            ai=[u for u,p in urls if p=='AI']
            self.assertEqual(len(ai),2)
            self.assertIn('/AI/ai.',ai[0])
            gemini=next(i for i,(u,p) in enumerate(urls) if '/Google/google.' in u and p=='Google')
            owned=next(i for i,(u,p) in enumerate(urls) if '/AI/ai.' in u and p=='AI')
            self.assertLess(gemini,owned)
            for host in ('cursor.com','claudeusercontent.com','chatgpt.livekit.cloud','aicode.googleapis.com'):
                self.assertIn(('DOMAIN-SUFFIX',host,'AI'),routing.local(name))
        qx=routing.section('quantumultx_allen.conf','filter_remote')
        self.assertFalse(any('inserted-resource=true' in line for line in qx))

    def test_committed_loon_excludes_fktg_plugin(self):
        loon = (OUTPUT_DIR / "loon_allen.lcf").read_text(encoding="utf-8")
        plugin = loon.split("\n[Plugin]\n", maxsplit=1)[1].split(
            "\n[Mitm]\n", maxsplit=1
        )[0]
        self.assertNotIn("FKTG.sgmodule", plugin)

    def test_committed_mihomo_uses_builtin_direct(self):
        mihomo = yaml.safe_load(
            (OUTPUT_DIR / "mihomo_allen.yaml").read_text(encoding="utf-8")
        )
        local_proxies = mihomo.get("proxies") or []
        providers = (mihomo.get("proxy-providers") or {}).values()
        groups = mihomo.get("proxy-groups") or []

        self.assertNotIn(
            "直连",
            {
                proxy.get("name")
                for proxy in local_proxies
                if isinstance(proxy, dict)
            },
        )
        self.assertTrue(providers)
        self.assertTrue(
            all(provider.get("proxy") == "DIRECT" for provider in providers)
        )
        self.assertFalse(
            any(
                "直连" in group.get("proxies", [])
                for group in groups
                if isinstance(group, dict)
            )
        )
        self.assertTrue(
            any(
                "DIRECT" in group.get("proxies", [])
                for group in groups
                if isinstance(group, dict)
            )
        )

    def test_committed_mihomo_does_not_use_yaml_merge_keys(self):
        text = (OUTPUT_DIR / "mihomo_allen.yaml").read_text(encoding="utf-8")
        unmerged = yaml.load(text, Loader=yaml.BaseLoader)

        self.assertNotIn("<<:", text)
        self.assertNotRegex(
            text,
            r"(?m)^\s+\S+:\s+\{[^\n]*\bformat:\s+\S+,[^\n]*\bformat:",
        )
        self.assertTrue(
            all("type" in group for group in unmerged["proxy-groups"])
        )
        self.assertTrue(
            all(
                provider.get("type") == "http"
                and provider.get("behavior") in {"domain", "ipcidr", "classical"}
                and provider.get("format") in {"mrs", "text", "yaml"}
                for provider in unmerged["rule-providers"].values()
            )
        )

    def test_mihomo_validator_rejects_legacy_custom_direct(self):
        sanitizer = load_sanitizer()
        text = (OUTPUT_DIR / "mihomo_allen.yaml").read_text(encoding="utf-8")
        legacy = text.replace(
            "\nglobal-ua:",
            "\nproxies:\n  - {name: 直连, type: direct}\n\nglobal-ua:",
            1,
        )

        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer._validate_mihomo("mihomo_allen.yaml", legacy)

    def test_mihomo_validator_rejects_yaml_merge_keys(self):
        sanitizer = load_sanitizer()
        text = (OUTPUT_DIR / "mihomo_allen.yaml").read_text(encoding="utf-8")
        legacy = (
            "MergeBase: &MergeBase {enabled: true}\n"
            "Merged: {<<: *MergeBase}\n"
            f"{text}"
        )

        with self.assertRaises(sanitizer.SanitizationError):
            sanitizer._validate_mihomo("mihomo_allen.yaml", legacy)

    def test_public_templates_exclude_device_source_ip_rules(self):
        for name in CONFIG_NAMES:
            with self.subTest(name=name):
                text = (OUTPUT_DIR / name).read_text()
                self.assertNotRegex(text, r"(?im)^\s*(?:#\s*)?(?:-\s*)?SRC-IP(?:-CIDR|6-CIDR)?,")

    def test_committed_non_gateway_configs_exclude_active_source_ip_rules(self):
        configs = {
            "surge_ios_allen.conf": r"(?im)^\s*#?\s*src-ip,",
            "quantumultx_allen.conf": r"(?im)^\s*#?\s*src-ip-cidr,",
            "loon_allen.lcf": r"(?im)^\s*#?\s*src-ip-cidr,",
        }
        for name, pattern in configs.items():
            text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
            with self.subTest(name=name):
                self.assertNotRegex(text, pattern)
                self.assertNotIn(
                    "# 1. 局域网与管理规则 (最高优先级)", text
                )

    def test_mihomo_custom_routing_providers_precede_broad_rule_sets(self):
        config=yaml.safe_load(routing.read('mihomo_allen.yaml'))
        rules=config['rules'];providers=config['rule-providers']
        for key in ('custom_hk','custom_us','custom_jp','custom_sg','custom_direct'):
            self.assertIn(key,providers)
            index=next(i for i,r in enumerate(rules) if r.startswith('RULE-SET,'+key+','))
            self.assertLess(index,rules.index('RULE-SET,ai,AI,no-resolve'))
        referenced={r.split(',')[1] for r in rules if r.startswith('RULE-SET,')}
        self.assertEqual(referenced,set(providers))

    def test_surge_custom_routing_urls_and_policies_precede_skk_rules(self):
        for name in ('surge_ios_allen.conf','surge_mac_allen.conf'):
            entries=routing.remote(name)
            reject=next(i for i,(u,p) in enumerate(entries) if '/domainset/reject' in u)
            for token in ('/Custom/hk.list','/Custom/direct.list','/AI/direct-ai.list','/PT/Domain.list'):
                self.assertLess(next(i for i,(u,p) in enumerate(entries) if token in u),reject)

    def test_uu_remote_rules_are_enabled_only_for_surge_mac(self):
        surge_rules = active_lines(
            active_section(
                (OUTPUT_DIR / "surge_mac_allen.conf").read_text(encoding="utf-8"),
                "[Rule]",
                "[Host]",
            )
        )
        surge_url = (
            "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
            "Rules/Surge/Custom/uuyuancheng.list"
        )
        self.assertIn(f"RULE-SET,{surge_url},DIRECT", surge_rules)

        loon_text = (OUTPUT_DIR / "loon_allen.lcf").read_text(encoding="utf-8")
        loon_url = (
            "https://raw.githubusercontent.com/allen0039/proxy-resource-hub/main/"
            "Rules/Loon/Custom/uuyuancheng.list"
        )
        self.assertIn("仅适用于 Loon for Mac", loon_text)
        self.assertIn("默认关闭", loon_text)
        self.assertIn(f"# {loon_url}, policy=DIRECT", loon_text)
        self.assertNotIn(
            f"\n{loon_url}, policy=DIRECT", loon_text
        )

    def test_templates_do_not_use_retired_rule_directories(self):
        for name in CONFIG_NAMES:
            with self.subTest(name=name):
                text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
                self.assertNotRegex(text, r"proxy-resource-hub/main/Rules/[^/]+/(?:Regional|Personal)/")
                self.assertNotIn("personal_domain", text)

    def test_retired_regional_preferred_feeds_are_absent_from_templates(self):
        for name in CONFIG_NAMES:
            text = (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for path in RETIRED_CUSTOM_FEEDS.values():
                with self.subTest(name=name, path=path):
                    self.assertNotIn(path, text)

    def test_quantumultx_and_loon_bind_custom_routing_feeds_before_telecom(self):
        for name in ('quantumultx_allen.conf','loon_allen.lcf'):
            entries=routing.remote(name)
            telecom=next(i for i,(u,p) in enumerate(entries) if 'ChinaTelecom' in u)
            for token,policy in (('/Custom/hk.list','香港节点'),('/Custom/direct.list','DIRECT')):
                index=next(i for i,(u,p) in enumerate(entries) if token in u)
                self.assertLess(index,telecom)
                self.assertEqual(entries[index][1].upper(),policy.upper())

    def test_custom_routing_migrated_rules_are_not_active_locally(self):
        outputs = {
            name: (OUTPUT_DIR / name).read_text(encoding="utf-8")
            for name in CONFIG_NAMES
        }
        active_local_sections = {
            "mihomo_allen.yaml": active_section(outputs["mihomo_allen.yaml"], "rules:"),
            "surge_mac_allen.conf": active_section(
                outputs["surge_mac_allen.conf"], "[Rule]", "[Host]"
            ),
            "surge_ios_allen.conf": active_section(
                outputs["surge_ios_allen.conf"], "[Rule]", "[Host]"
            ),
            "quantumultx_allen.conf": active_section(
                outputs["quantumultx_allen.conf"], "[filter_local]", "[rewrite_local]"
            ),
            "loon_allen.lcf": active_section(
                outputs["loon_allen.lcf"], "[Rule]", "[Remote Rule]"
            ),
        }
        local_rule_pattern = re.compile(
            r"^\s*-?\s*(?:DOMAIN|DOMAIN-SUFFIX|DOMAIN-KEYWORD|"
            r"HOST|HOST-SUFFIX|HOST-KEYWORD)\s*,\s*([^,\s]+)",
            re.IGNORECASE,
        )

        for name, section in active_local_sections.items():
            active_values = {
                match.group(1).casefold()
                for line in active_lines(section)
                if (match := local_rule_pattern.match(line)) is not None
            }
            with self.subTest(name=name, check="migrated rules"):
                self.assertFalse(set(MIGRATED_LOCAL_RULES) & active_values)
                self.assertNotIn("montbell.com", active_values)
                self.assertNotIn("hdhive.online", active_values)


if __name__ == "__main__":
    unittest.main()
