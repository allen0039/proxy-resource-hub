#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import yaml


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_NAMES = {
    "mihomo_byallen.yaml": "mihomo_allen.yaml",
    "egern_byallen.yaml": "egern_byallen.yaml",
    "surge-Mac.conf": "surge_mac_allen.conf",
    "Surge-IOS.conf": "surge_ios_allen.conf",
    "quantumult_byallen.conf": "quantumultx_allen.conf",
    "allenloon.lcf": "loon_allen.lcf",
    "shadowrocket_byallen.conf": "shadowrocket_allen.conf",
}
CONFIG_NAMES = set(OUTPUT_NAMES.values())
SUBSCRIPTION_URL_PLACEHOLDER = "获取到的订阅链接"
SUBSCRIPTION_NAMES = ("订阅一", "订阅二", "订阅三", "订阅四")
DEFAULT_SUBSCRIPTION_NAME = SUBSCRIPTION_NAMES[0]
MIHOMO_PUBLIC_CONTROLLER_SECRET = "mihomo"

URL_RE = re.compile(r"https?://[^,\s\"']+")
POLICY_PATH_RE = re.compile(r"(policy-path\s*=\s*)([^,\s]+)")
UUID_RE = re.compile(
    r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-"
    r"[89ab][0-9a-f]{3}-[0-9a-f]{12}\b"
)
LONG_BASE64_RE = re.compile(
    r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{256,}={0,2}(?![A-Za-z0-9+/])"
)
PRIVATE_QUERY_RE = re.compile(
    r"(?i)https?://[^\s,]*(?:token|password|passwd|secret|auth|key)="
)
TS_AUTH_KEY_RE = re.compile(r"(?i)\btskey-(?:auth|api|oauth)-[A-Za-z0-9_-]{20,}\b")
IP_ROUTING_RULE_RE = re.compile(
    r"^\s*(?:[#;]\s*)?(?:-\s*)?(?:IP-CIDR6?|IP6-CIDR)\s*,"
    r"\s*[^,\s]+\s*,\s*([^,\s]+)",
    re.IGNORECASE,
)
PEM_MARKERS = (
    "BEGIN PRIVATE KEY", "BEGIN CERTIFICATE", "BEGIN RSA PRIVATE KEY",
    "BEGIN EC PRIVATE KEY", "BEGIN OPENSSH PRIVATE KEY", "BEGIN ENCRYPTED PRIVATE KEY",
)
EGERN_FORBIDDEN_SECTIONS = {
    "proxies",
    "mitm",
    "script",
    "scripts",
    "scripting",
    "scriptings",
}
MIHOMO_CREDENTIAL_KEYS = {
    "password", "passwd", "passphrase", "secret", "token", "auth-key",
    "private-key", "private_key", "certificate", "key", "uuid", "username",
    "client-key", "client-certificate", "public-key", "short-id", "psk",
    "obfs-password", "access-token", "api-key",
}
MIHOMO_ENDPOINT_KEYS = {"server", "servername", "sni", "peer", "remote-dns-resolve"}


def _is_mihomo_credential_key(key: str) -> bool:
    return key in MIHOMO_CREDENTIAL_KEYS or bool(
        re.search(r"(?:^|[-_])(?:password|passwd|passphrase|secret|token|auth[-_]key|api[-_]key)$", key)
    )


def _sanitize_commented_credentials(text: str) -> str:
    pattern = re.compile(
        r"(?im)^(\s*[#;]\s*(?:[-]\s*)?(?:password|passwd|passphrase|secret|token|"
        r"auth-key|private-key|private_key|certificate|ca-p12|ca-passphrase|p12|"
        r"http-api|http-api-tls|api-key)\s*[:=]\s*).+$"
    )
    return pattern.sub(lambda match: match.group(1) + "CHANGE_ME", text)


class SanitizationError(ValueError):
    pass


def normalize_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in normalized.splitlines()).rstrip() + "\n"


def drop_local_only_blocks(text: str) -> str:
    """Omit explicitly private configuration blocks from public templates."""
    output: list[str] = []
    in_block = False
    for line in normalize_text(text).splitlines():
        marker = line.strip()
        if marker == "# LOCAL_ONLY_BEGIN":
            if in_block:
                raise SanitizationError("nested local-only block")
            in_block = True
        elif marker == "# LOCAL_ONLY_END":
            if not in_block:
                raise SanitizationError("unmatched local-only block end")
            in_block = False
        elif not in_block:
            output.append(line)
    if in_block:
        raise SanitizationError("unclosed local-only block")
    return normalize_text("\n".join(output))


def section_name(line: str) -> str | None:
    stripped = line.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        return stripped[1:-1].strip().casefold()
    return None


def example_url(
    client: str, category: str, index: int, suffix: str = "conf"
) -> str:
    return f"https://example.com/{client}/{category}-{index}.{suffix}"


def subscription_name(index: int) -> str:
    if index <= len(SUBSCRIPTION_NAMES):
        return SUBSCRIPTION_NAMES[index - 1]
    return f"订阅{index}"


def subscription_url_placeholder(
    client: str, index: int, suffix: str = "conf"
) -> str:
    return SUBSCRIPTION_URL_PLACEHOLDER


def _active_content(line: str) -> str:
    stripped = line.strip()
    if stripped.startswith(("#", ";", "//")):
        return ""
    return stripped


def _key(line: str) -> str | None:
    content = _active_content(line)
    if "=" not in content:
        return None
    return content.split("=", 1)[0].strip().casefold()


def _replace_first_url(line: str, replacement: str) -> str:
    if not URL_RE.search(line):
        raise SanitizationError("subscription entry has no recognizable URL")
    return URL_RE.sub(replacement, line, count=1)


def _set_subscription_enabled(line: str, index: int) -> str:
    enabled = "true" if index == 1 else "false"
    line = re.sub(r"^\s*(?:(?:#|;|//)\s*)?", "", line)
    line, count = re.subn(
        r"(,\s*)enabled\s*=\s*[^,]+", rf"\g<1>enabled={enabled}", line, flags=re.I
    )
    return line if count else f"{line}, enabled={enabled}"


def _public_subscription_comment(line: str) -> str:
    return re.sub(r"当前启用[^。；]*", "默认只启用订阅一", line)


def _replace_ini_policy_members(line: str, subscriptions: dict[str, str]) -> str:
    members = line.split(",")
    output: list[str] = []
    seen: set[str] = set()
    for member in members:
        name = member.strip()
        if name in subscriptions:
            renamed = subscriptions[name]
            if renamed in seen:
                continue
            member = member.replace(name, renamed, 1)
            seen.add(renamed)
        output.append(member)
    return ",".join(output)


def _append_placeholder_once(
    output: list[str], marker: str, already_added: bool
) -> bool:
    if not already_added:
        output.append(marker)
    return True


def _is_nonpublic_ip_routing_rule(line: str) -> bool:
    """Treat address-specific proxy routing as private configuration."""
    if re.match(r"(?i)^\s*(?:#\s*)?(?:-\s*)?SRC-IP(?:-CIDR|6-CIDR)?,", line):
        return True
    match = IP_ROUTING_RULE_RE.match(line)
    if match is None:
        return False
    policy = match.group(1).casefold()
    # Exact host routes are commonly device or server-specific. Keep broader
    # private-network direct rules, but omit /32 and /128 direct exceptions
    # from public templates.
    if policy == "direct" and re.search(r"\/(?:32|128)(?:,|\s|$)", line):
        return True
    return policy != "direct" and not policy.startswith("reject")


def _drop_nonpublic_ip_routing_rules(text: str) -> str:
    return normalize_text(
        "\n".join(
            line
            for line in text.splitlines()
            if not _is_nonpublic_ip_routing_rule(line)
        )
    )


def sanitize_surge(text: str, slug: str) -> str:
    lines = normalize_text(_sanitize_commented_credentials(text)).splitlines()
    output: list[str] = []
    current = ""
    subscriptions: set[str] = set()
    group_references: list[int] = []
    mitm_marker = False
    proxy_marker = False
    secret_keys = {
        "ca-passphrase",
        "ca-p12",
        "http-api",
        "http-api-tls",
        "external-controller-access",
        "secret",
        "auth-key",
    }

    for line in lines:
        if (name := section_name(line)) is not None:
            current = name
            output.append(line)
            continue

        if POLICY_PATH_RE.search(line):
            entry = re.match(r"^\s*[#;]?\s*([^=]+?)\s*(=\s*\w[\w-]*\s*,.*)$", line)
            if entry is None or entry[1] in subscriptions:
                raise SanitizationError(f"{slug}: unrecognized or duplicate subscription group")
            subscription_index = len(subscriptions) + 1
            old_name, settings = entry.groups()
            subscriptions.add(old_name)
            replacement = subscription_url_placeholder(slug, subscription_index)
            settings = POLICY_PATH_RE.sub(lambda match: match[1] + replacement, settings, count=1)
            comment = "" if subscription_index == 1 else "# "
            line = f"{comment}{subscription_name(subscription_index)} {settings}"
        key = _key(line)
        if current == "mitm" and key in {"ca-passphrase", "ca-p12"}:
            mitm_marker = _append_placeholder_once(
                output,
                "# 请在本机配置并信任 MitM 证书与口令。",
                mitm_marker,
            )
            continue
        if current == "proxy" and line.strip():
            proxy_marker = _append_placeholder_once(
                output,
                "# 请在本机配置代理节点。",
                proxy_marker,
            )
            if slug == "surge-mac" and line.strip() == "Tailnet = tailscale, section-name=home-tailnet":
                output.append(line)
            if slug == "surge-iphone" and line.strip() in {
                "# Tailscale 第 1 步：删掉下一行的「# 」，开启连接。",
                "# Tailnet = tailscale, section-name=home-tailnet",
                "# Tailscale 第 2 步：删掉下面三行的「# 」，包括方括号那一行。",
                "# [Tailscale home-tailnet]",
                "# interactive-login = true",
                "# hostname = surge_ios",
            }:
                output.append(line)
            continue
        if current == "rule" and _is_nonpublic_ip_routing_rule(line):
            continue
        if current.startswith("tailscale ") and key == "auth-key":
            output.append("interactive-login = true")
            continue
        if key in secret_keys:
            output.append(line.split("=", 1)[0].rstrip() + " = CHANGE_ME")
            continue
        if current in {"proxy group", "rule"} and not POLICY_PATH_RE.search(line):
            group_references.append(len(output))
        output.append(line)

    if not subscriptions:
        raise SanitizationError(f"{slug}: no policy-path subscriptions found")
    public_groups = {
        name: DEFAULT_SUBSCRIPTION_NAME for name in subscriptions
    }
    def rename_included_groups(match: re.Match[str]) -> str:
        groups = [part.strip() for part in (match[1] or match[2]).split(",")]
        if not subscriptions.intersection(groups):
            return match[0]
        renamed = dict.fromkeys(public_groups.get(group, group) for group in groups)
        return 'include-other-group="' + ",".join(renamed) + '"'

    for index in group_references:
        line = re.sub(
            r'include-other-group\s*=\s*(?:"([^"]+)"|([^,\s]+))',
            rename_included_groups,
            output[index],
        )
        output[index] = _replace_ini_policy_members(line, public_groups)
    return _drop_nonpublic_ip_routing_rules("\n".join(output))


def sanitize_quantumultx(text: str) -> str:
    lines = normalize_text(_sanitize_commented_credentials(text)).splitlines()
    output: list[str] = []
    current = ""
    subscription_index = 0
    node_marker = False
    mitm_marker = False
    seen_section = False

    for line in lines:
        if (name := section_name(line)) is not None:
            if not seen_section:
                output = ["# Allen 维护 - Quantumult X 配置", ""]
                seen_section = True
            current = name
            output.append(line)
            continue
        if not seen_section:
            continue

        content = _active_content(line)
        if current == "server_remote":
            if URL_RE.search(line):
                subscription_index += 1
                sanitized = _replace_first_url(
                    line,
                    subscription_url_placeholder("quantumultx", subscription_index),
                )
                sanitized = re.sub(
                    r"(,\s*tag=)[^,]+",
                    lambda match: match.group(1) + subscription_name(subscription_index),
                    sanitized,
                    count=1,
                )
                output.append(_set_subscription_enabled(sanitized, subscription_index))
                continue
            if content:
                raise SanitizationError(
                    "quantumultx: active remote subscription has no URL"
                )
            line = _public_subscription_comment(line)
        if current == "server_local" and line.strip():
            node_marker = _append_placeholder_once(
                output,
                "# 请在本机配置代理节点。",
                node_marker,
            )
            continue
        if current == "mitm" and _key(line) in {
            "passphrase",
            "p12",
            "certificate",
            "private-key",
        }:
            mitm_marker = _append_placeholder_once(
                output,
                "# 请在本机配置并信任 MitM 证书与口令。",
                mitm_marker,
            )
            continue
        output.append(line)

    if subscription_index == 0:
        raise SanitizationError("quantumultx: no remote subscriptions found")
    return _drop_nonpublic_ip_routing_rules("\n".join(output))


def sanitize_loon(text: str) -> str:
    lines = normalize_text(_sanitize_commented_credentials(text)).splitlines()
    output: list[str] = []
    current = ""
    subscription_index = 0
    subscriptions: set[str] = set()
    policy_groups: list[int] = []
    node_marker = False
    mitm_marker = False

    for line in lines:
        if (name := section_name(line)) is not None:
            current = name
            output.append(line)
            continue

        content = _active_content(line)
        if current == "remote proxy":
            if URL_RE.search(line):
                subscription_index += 1
                sanitized = _replace_first_url(
                    line,
                    subscription_url_placeholder("loon", subscription_index),
                )
                prefix, value = sanitized.split("=", 1)
                public_name = subscription_name(subscription_index)
                subscriptions.add(prefix.lstrip(" #;/").strip())
                output.append(
                    _set_subscription_enabled(
                        f"{public_name} = {value.lstrip()}",
                        subscription_index,
                    )
                )
                continue
            if content:
                raise SanitizationError(
                    "loon: active remote subscription has no URL"
                )
            line = _public_subscription_comment(line)
        if current == "proxy" and line.strip():
            node_marker = _append_placeholder_once(
                output,
                "# 请在本机配置代理节点。",
                node_marker,
            )
            continue
        if current == "mitm" and _key(line) in {
            "ca-p12",
            "ca-passphrase",
            "certificate",
            "private-key",
        }:
            mitm_marker = _append_placeholder_once(
                output,
                "# 请在本机配置并信任 MitM 证书与口令。",
                mitm_marker,
            )
            continue
        if current == "plugin" and content and URL_RE.search(line):
            if re.search(r"(?i)enabled\s*=", line):
                line = re.sub(r"(?i)enabled\s*=\s*(?:true|false)", "enabled=false", line)
            else:
                line = line.rstrip() + ", enabled=false"
        if current == "proxy group" and content:
            policy_groups.append(len(output))
        output.append(line)

    if subscription_index == 0:
        raise SanitizationError("loon: no remote subscriptions found")
    public_groups = {name: DEFAULT_SUBSCRIPTION_NAME for name in subscriptions}
    for index in policy_groups:
        output[index] = _replace_ini_policy_members(output[index], public_groups)
    return _drop_nonpublic_ip_routing_rules("\n".join(output))


SHADOWROCKET_PROXY_BLOCK = (
    "[Proxy]",
    "# 在 Shadowrocket 首页添加订阅，名称与配置保持一致：",
    "# 订阅一 = 获取到的订阅链接",
    "# 订阅二 = 获取到的订阅链接（可选；不添加时只使用订阅一）",
    "# 本配置不写入真实订阅地址或节点。",
    "",
)


def _shadowrocket_group_fields(line: str) -> tuple[str, list[str]]:
    name, body = (part.strip() for part in line.split("=", 1))
    return name, [field.strip() for field in body.split(",")]


def sanitize_shadowrocket(text: str) -> str:
    lines = normalize_text(_sanitize_commented_credentials(text)).splitlines()
    current = ""
    group_names: set[str] = set()
    use_policy_lists: list[list[str]] = []

    for line in lines:
        if (name := section_name(line)) is not None:
            current = name
            continue
        if current != "proxy group" or not _active_content(line):
            continue
        if "=" not in line:
            raise SanitizationError("shadowrocket: malformed proxy group")
        name, fields = _shadowrocket_group_fields(line)
        group_names.add(name)
        settings = {
            field.split("=", 1)[0]: field.split("=", 1)[1]
            for field in fields[1:]
            if "=" in field
        }
        if settings.get("use") == "true":
            use_policy_lists.append(
                [field for field in fields[1:] if "=" not in field]
            )

    subscriptions: list[str] = []
    for policies in use_policy_lists:
        for policy in policies:
            if policy not in group_names and policy not in subscriptions:
                subscriptions.append(policy)
    if not subscriptions:
        raise SanitizationError(
            "shadowrocket: no subscription-backed groups found"
        )

    renamed_subscriptions = {
        name: subscription_name(index)
        for index, name in enumerate(subscriptions, 1)
    }
    replacements: dict[str, str] = {}
    for group in group_names:
        for old_name, public_name in renamed_subscriptions.items():
            suffix = group[len(old_name):] if group.startswith(old_name) else ""
            if suffix in {"订阅", "节点"}:
                replacements[group] = public_name + "节点"
                break
    for old_name, public_name in renamed_subscriptions.items():
        replacements.setdefault(old_name, public_name)
    replacement_pattern = re.compile(
        "|".join(
            re.escape(value)
            for value in sorted(replacements, key=len, reverse=True)
        )
    )
    lines = [
        replacement_pattern.sub(lambda match: replacements[match.group(0)], line)
        for line in lines
    ]

    output: list[str] = []
    current = ""
    dropped_section = ""
    secret_keys = {
        "http-api",
        "http-api-tls",
        "external-controller-access",
        "secret",
        "password",
        "private-key",
        "certificate",
    }
    for line in lines:
        if (name := section_name(line)) is not None:
            current = name
            dropped_section = ""
            if name == "proxy":
                output.extend(SHADOWROCKET_PROXY_BLOCK)
                dropped_section = name
                continue
            if name in {"mitm", "script", "url rewrite"}:
                dropped_section = name
                continue
            output.append(line)
            continue
        if dropped_section:
            continue
        if current == "rule" and _is_nonpublic_ip_routing_rule(line):
            continue
        if _key(line) in secret_keys:
            output.append(line.split("=", 1)[0].rstrip() + " = CHANGE_ME")
            continue
        output.append(line)

    result = _drop_nonpublic_ip_routing_rules("\n".join(output))
    for old_name, public_name in renamed_subscriptions.items():
        if old_name != public_name and old_name in result:
            raise SanitizationError(
                "shadowrocket: private subscription name remains after sanitization"
            )
    return result


def _disable_mihomo_secondary_providers(text: str) -> str:
    lines = text.splitlines()
    output: list[str] = []
    in_providers = False
    subscription_index = 0
    disabled_block = False

    def add_missing_slots() -> None:
        insertion = len(output)
        while insertion and (not output[insertion - 1] or output[insertion - 1].startswith("## ")):
            insertion -= 1
        slots: list[str] = []
        for index in range(subscription_index + 1, len(SUBSCRIPTION_NAMES) + 1):
            slots.extend((
                f"#  {subscription_name(index)}:",
                f'#    url: "{SUBSCRIPTION_URL_PLACEHOLDER}"',
                "#    type: http",
                "#    interval: 21600",
                "#    proxy: DIRECT",
            ))
        output[insertion:insertion] = slots

    for line in lines:
        if line.startswith("# Tailscale 第 1 步：") or line == "# proxies:" or (
            line and not line.startswith((" ", "\t", "#"))
        ):
            if in_providers:
                add_missing_slots()
            in_providers = line.strip() == "proxy-providers:"
        if in_providers:
            if re.match(r"^# {2}[^\s:].*:", line):
                continue
            if match := re.match(r"^ {2}[^\s:][^:]*:\s*(.*)$", line):
                subscription_index += 1
                disabled_block = subscription_index != 1
                prefix = "#" if disabled_block else ""
                line = f"{prefix}  {subscription_name(subscription_index)}:"
                if match[1]:
                    line += " " + match[1]
            elif line.startswith("#    "):
                continue
            elif disabled_block and line.startswith("    "):
                line = "#" + line
        output.append(line)
    if in_providers:
        add_missing_slots()
    return "\n".join(output)


def _sanitize_mihomo_proxy_scalars(text: str) -> str:
    try:
        if any(isinstance(token, yaml.AliasToken) for token in yaml.scan(text)):
            parsed = yaml.safe_load(text)
            active_values: set[int] = set()

            def check_cycles(value: object) -> None:
                if not isinstance(value, (dict, list)):
                    return
                if id(value) in active_values:
                    raise SanitizationError("mihomo: recursive YAML aliases are not supported")
                active_values.add(id(value))
                for nested in value.values() if isinstance(value, dict) else value:
                    check_cycles(nested)
                active_values.remove(id(value))

            check_cycles(parsed)

            class ExpandedDumper(yaml.SafeDumper):
                def ignore_aliases(self, data):
                    return True

            text = yaml.dump(parsed, Dumper=ExpandedDumper, allow_unicode=True, sort_keys=False, width=1000)
        document = yaml.compose(text)
    except yaml.YAMLError:
        raise SanitizationError("mihomo: source YAML cannot be parsed") from None
    if not isinstance(document, yaml.MappingNode):
        raise SanitizationError("mihomo: source YAML root is not a mapping")
    providers = next((value for key, value in document.value if key.value == "proxy-providers"), None)
    if not isinstance(providers, yaml.MappingNode) or not providers.value:
        raise SanitizationError("mihomo: proxy-providers mapping is missing")
    provider_names = {key.value for key, _ in providers.value}
    edits: dict[tuple[int, int], str] = {}
    active: set[int] = set()

    def replace(node: yaml.Node, value: str) -> None:
        edits[(node.start_mark.index, node.end_mark.index)] = value

    def walk(node: yaml.Node, proxy: bool = False) -> None:
        if id(node) in active:
            raise SanitizationError("mihomo: recursive YAML aliases are not supported")
        active.add(id(node))
        if isinstance(node, yaml.MappingNode):
            keys: set[str] = set()
            for key, nested in node.value:
                if not isinstance(key, yaml.ScalarNode) or key.value in keys:
                    raise SanitizationError("mihomo: duplicate or non-scalar YAML key")
                keys.add(key.value)
                normalized_key = key.value.casefold()
                if _is_mihomo_credential_key(normalized_key):
                    replace(nested, "CHANGE_ME")
                elif normalized_key in {"authentication", "users"}:
                    replace(nested, "[]")
                elif normalized_key == "headers":
                    replace(nested, "{}")
                elif proxy and normalized_key in MIHOMO_ENDPOINT_KEYS:
                    replace(nested, "example.com")
                elif proxy and normalized_key == "hostname":
                    replace(nested, "mihomo-device")
                elif proxy and normalized_key == "state-dir":
                    replace(nested, "./tailscale-state")
                else:
                    walk(nested, proxy)
        elif isinstance(node, yaml.SequenceNode):
            for nested in node.value:
                walk(nested, proxy)
        active.remove(id(node))

    for key, value in document.value:
        if key.value == "proxy-providers" and isinstance(value, yaml.MappingNode):
            for _, provider in value.value:
                if isinstance(provider, yaml.MappingNode):
                    for field, nested in provider.value:
                        if field.value == "url":
                            replace(nested, json.dumps(SUBSCRIPTION_URL_PLACEHOLDER, ensure_ascii=False))
        if key.value == "proxy-groups" and isinstance(value, yaml.SequenceNode):
            for group in value.value:
                if not isinstance(group, yaml.MappingNode):
                    continue
                fields = {field.value: nested for field, nested in group.value}
                uses = fields.get("use")
                if isinstance(uses, yaml.SequenceNode) and uses.value:
                    if any(item.value not in provider_names for item in uses.value):
                        raise SanitizationError("mihomo: group provider reference is missing")
                    if uses.flow_style:
                        replace(uses, f"[{DEFAULT_SUBSCRIPTION_NAME}]")
                    else:
                        edits[(uses.start_mark.index, uses.value[-1].end_mark.index)] = (
                            f"- {DEFAULT_SUBSCRIPTION_NAME}"
                        )
                include_all = fields.get("include-all")
                if include_all is not None and include_all.value == "true" and "empty-fallback" not in fields:
                    if group.flow_style:
                        insertion = group.end_mark.index - 1
                        edits[(insertion, insertion)] = ", empty-fallback: DIRECT"
                    else:
                        field = next(field for field, _ in group.value if field.value == "include-all")
                        replace(include_all, "true\n" + " " * field.start_mark.column + "empty-fallback: DIRECT")
        walk(value, key.value == "proxies")
        if key.value == "secret":
            replace(value, MIHOMO_PUBLIC_CONTROLLER_SECRET)
        elif _is_mihomo_credential_key(key.value.casefold()):
            replace(value, "CHANGE_ME")
        if key.value in {"authentication", "users"}:
            replace(value, "[]")
    for (start, end), replacement in sorted(edits.items(), reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def _compact_mihomo_proxy_group_lists(text: str) -> str:
    lines = text.splitlines()
    output: list[str] = []
    in_proxy_groups = False
    index = 0
    while index < len(lines):
        line = lines[index]
        if line == "proxy-groups:":
            in_proxy_groups = True
        elif in_proxy_groups and line and not line.startswith((" ", "\t", "#")):
            in_proxy_groups = False

        if in_proxy_groups and line == "    proxies:":
            members: list[str] = []
            next_index = index + 1
            while next_index < len(lines):
                member_line = lines[next_index]
                if not member_line.startswith("      - "):
                    break
                member = yaml.safe_load(member_line[8:])
                if not isinstance(member, str):
                    break
                members.append(member)
                next_index += 1
            if members:
                rendered = yaml.safe_dump(
                    members,
                    allow_unicode=True,
                    default_flow_style=True,
                    width=1000,
                    sort_keys=False,
                ).strip()
                output.append(f"    proxies: {rendered}")
                index = next_index
                continue

        output.append(line)
        index += 1
    return "\n".join(output) + ("\n" if text.endswith("\n") else "")


def sanitize_mihomo(text: str) -> str:
    normalized = normalize_text(_sanitize_commented_credentials(text))
    for field, placeholder in (("hostname", "mihomo-device"), ("state-dir", "./tailscale-state")):
        normalized = re.sub(rf"(?m)^(\s*#\s+{field}:)[ \t]*.*$", rf"\1 {placeholder}", normalized)
    sanitized = _sanitize_mihomo_proxy_scalars(normalized)
    document = yaml.compose(sanitized)
    key, providers = next((key, value) for key, value in document.value if key.value == "proxy-providers")
    if providers.flow_style or providers.start_mark.column != 2:
        block = yaml.safe_dump(
            {"proxy-providers": yaml.safe_load(sanitized)["proxy-providers"]},
            allow_unicode=True, sort_keys=False,
        ).rstrip() + "\n"
        sanitized = sanitized[:key.start_mark.index] + block + sanitized[providers.end_mark.index:]
    sanitized = _disable_mihomo_secondary_providers(sanitized)
    # Hostnames can identify a private device; keep the public template generic.
    sanitized = re.sub(r"(?m)^(\s*hostname:\s*).*$", r"\1mihomo-device", sanitized)
    sanitized = _drop_nonpublic_ip_routing_rules(sanitized)
    return _compact_mihomo_proxy_group_lists(sanitized)


def _replace_egern_subscription_urls(text: str) -> str:
    output: list[str] = []
    in_policy_groups = False
    urls_indent: int | None = None

    for line in text.splitlines():
        if line and not line.startswith((" ", "\t", "#")):
            in_policy_groups = line.strip() == "policy_groups:"
            urls_indent = None

        if in_policy_groups:
            match = re.match(r"^(\s*)urls:\s*(?:#.*)?$", line)
            if match is not None:
                urls_indent = len(match.group(1))
            elif urls_indent is not None:
                stripped = line.strip()
                indent = len(line) - len(line.lstrip())
                if stripped and not stripped.startswith("#") and indent <= urls_indent:
                    urls_indent = None

            if urls_indent is not None and URL_RE.search(line):
                line = URL_RE.sub(
                    lambda match: (
                        match.group(0)
                        if _is_subscription_placeholder(match.group(0))
                        else SUBSCRIPTION_URL_PLACEHOLDER
                    ),
                    line,
                    count=1,
                )

        output.append(line)
    return "\n".join(output)


def sanitize_egern(text: str) -> str:
    normalized = normalize_text(text)
    try:
        parsed = yaml.safe_load(normalized)
    except yaml.YAMLError as error:
        raise SanitizationError("egern: source YAML cannot be parsed") from error
    if not isinstance(parsed, dict):
        raise SanitizationError("egern: source YAML root is not a mapping")

    for key in list(parsed):
        if str(key).casefold() in EGERN_FORBIDDEN_SECTIONS:
            parsed.pop(key)

    groups = parsed.get("policy_groups")
    if not isinstance(groups, list):
        raise SanitizationError("egern: policy_groups list is missing")
    subscription_names: list[str] = []
    for group in groups:
        if not isinstance(group, dict) or len(group) != 1:
            continue
        payload = next(iter(group.values()))
        if isinstance(payload, dict) and ({"urls", "urls_disabled"} & set(payload)):
            name = payload.get("name")
            if not isinstance(name, str) or not name:
                raise SanitizationError("egern: subscription group name is missing")
            subscription_names.append(name)
    if not subscription_names:
        raise SanitizationError("egern: no subscription groups found")

    renamed = {
        name: subscription_name(index)
        for index, name in enumerate(subscription_names, 1)
    }

    def rename_references(value: object) -> object:
        if isinstance(value, dict):
            return {key: rename_references(nested) for key, nested in value.items()}
        if isinstance(value, list):
            return [rename_references(nested) for nested in value]
        if isinstance(value, str):
            return renamed.get(value, value)
        return value

    parsed = rename_references(parsed)
    if not isinstance(parsed, dict):
        raise SanitizationError("egern: sanitized YAML root is not a mapping")
    parsed["default_subscription_group"] = DEFAULT_SUBSCRIPTION_NAME
    disabled_names = set(renamed.values()) - {DEFAULT_SUBSCRIPTION_NAME}
    for group in parsed["policy_groups"]:
        payload = next(iter(group.values()))
        if isinstance(payload, dict):
            url_keys = {"urls", "urls_disabled"}
            if url_keys.intersection(payload):
                public_url_key = "urls" if payload["name"] == DEFAULT_SUBSCRIPTION_NAME else "urls_disabled"
                ordered = {}
                for key, value in payload.items():
                    if key in url_keys:
                        if not isinstance(value, list) or not value:
                            raise SanitizationError("egern: subscription URL list is invalid")
                        ordered.setdefault(public_url_key, []).extend(
                            SUBSCRIPTION_URL_PLACEHOLDER for _ in value
                        )
                    else:
                        ordered[key] = value
                payload.clear()
                payload.update(ordered)
            policies = payload.get("policies")
            if isinstance(policies, list) and disabled_names.intersection(policies):
                payload["policies"] = [
                    policy for policy in policies if policy not in disabled_names
                ] or [DEFAULT_SUBSCRIPTION_NAME]

    header = "# Allen 维护 - Egern 配置\n"
    if parsed.get("include_apns") is False:
        # safe_load drops source comments; emit a fixed, credential-free guide.
        header += """# APNs 默认关闭：include_all_networks 和 include_apns 均为 false。
# 开启时将这两个字段改为 true；蜂窝与本地网络接管仍保持 false。
# 在 policy_groups 列表中加入以下策略组（删除示例行的 # 和紧随其后的空格）：
# - select:
#     name: Apple Push
#     policies:
#     - 香港节点
#     - 日本节点
#     - 美国节点
#     - DIRECT
# 然后将 rules 中 push.apple.com 的 policy 从 DIRECT 改为 Apple Push，
# 并在 rules 的通用 Apple 规则之前加入以下远程规则（不要放在 default 之后）：
# - rule_set:
#     match: https://raw.githubusercontent.com/Repcz/Tool/X/Egern/Rules/APNs.yaml
#     policy: Apple Push
# 重新加载配置后，在 Apple Push 组中手动选择出口。
"""
    sanitized = header + yaml.safe_dump(
        parsed,
        allow_unicode=True,
        sort_keys=False,
        width=1000,
    )
    sanitized = normalize_text(sanitized)
    _validate_egern("egern_byallen.yaml", sanitized)
    return sanitized


def _sections(text: str) -> dict[str, list[tuple[int, str]]]:
    result: dict[str, list[tuple[int, str]]] = {}
    current = ""
    for number, line in enumerate(text.splitlines(), 1):
        if (name := section_name(line)) is not None:
            current = name
            result.setdefault(current, [])
            continue
        if current:
            result.setdefault(current, []).append((number, line))
    return result


def _is_subscription_placeholder(value: str) -> bool:
    return (
        value == SUBSCRIPTION_URL_PLACEHOLDER
        or urlsplit(value).hostname == "example.com"
    )


def _require_sections(filename: str, text: str, expected: set[str]) -> None:
    missing = expected - set(_sections(text))
    if missing:
        raise SanitizationError(
            f"{filename}: missing expected section category ({len(missing)})"
        )


def _sensitive_section_urls(
    filename: str, lines: list[tuple[int, str]]
) -> None:
    for number, line in lines:
        content = _active_content(line)
        if not content:
            continue
        endpoint = content.split(",", 1)[0].strip()
        if "=" in endpoint:
            endpoint = endpoint.split("=", 1)[1].strip()
        if not _is_subscription_placeholder(endpoint):
            raise SanitizationError(
                f"{filename}:{number}: non-placeholder subscription URL remains"
            )


def _surge_policy_path_urls(
    filename: str, lines: list[tuple[int, str]]
) -> None:
    for number, line in lines:
        match = POLICY_PATH_RE.search(line)
        if match is None or not _is_subscription_placeholder(match.group(2)):
            raise SanitizationError(
                f"{filename}:{number}: non-placeholder policy-path remains"
            )


def _validate_ini_client(filename: str, text: str) -> None:
    sections = _sections(text)
    if filename.startswith("surge_"):
        _require_sections(filename, text, {"general", "proxy group", "rule", "mitm"})
        policy_paths = [
            (number, line)
            for number, line in sections["proxy group"]
            if POLICY_PATH_RE.search(line)
        ]
        _surge_policy_path_urls(filename, policy_paths)
        forbidden = {"ca-passphrase", "ca-p12"}
    elif filename == "quantumultx_allen.conf":
        _require_sections(
            filename,
            text,
            {"policy", "server_remote", "server_local", "filter_remote", "filter_local", "mitm"},
        )
        _sensitive_section_urls(filename, sections["server_remote"])
        if any(
            line.strip()
            and line.strip() != "# 请在本机配置代理节点。"
            for _, line in sections["server_local"]
        ):
            raise SanitizationError(f"{filename}: active local proxy node remains")
        forbidden = {"passphrase", "p12", "certificate", "private-key"}
    elif filename == "loon_allen.lcf":
        _require_sections(
            filename,
            text,
            {"remote proxy", "proxy group", "rule", "remote rule", "plugin", "mitm"},
        )
        _sensitive_section_urls(filename, sections["remote proxy"])
        if "proxy" in sections and any(
            line.strip()
            and line.strip() != "# 请在本机配置代理节点。"
            for _, line in sections["proxy"]
        ):
            raise SanitizationError(f"{filename}: active local proxy node remains")
        forbidden = {"ca-p12", "ca-passphrase", "certificate", "private-key"}
    else:
        raise SanitizationError(f"{filename}: unknown INI client")

    for number, line in sections["mitm"]:
        if _key(line) in forbidden:
            raise SanitizationError(
                f"{filename}:{number}: MITM credential material remains"
            )


def _validate_shadowrocket(filename: str, text: str) -> None:
    sections = _sections(text)
    _require_sections(filename, text, {"general", "proxy", "proxy group", "rule"})
    forbidden_sections = {"mitm", "script", "url rewrite"} & set(sections)
    if forbidden_sections:
        raise SanitizationError(
            f"{filename}: forbidden Shadowrocket section remains"
        )
    if any(_active_content(line) for _, line in sections["proxy"]):
        raise SanitizationError(
            f"{filename}: active local proxy definition remains"
        )
    for forbidden in (
        "policy-path=",
        "include-all-proxies",
        "extended-matching",
        "dns-failed",
        "PROCESS-NAME,",
    ):
        if forbidden.casefold() in text.casefold():
            raise SanitizationError(
                f"{filename}: unsupported or source-only Shadowrocket syntax remains"
            )

    builtins = {
        "DIRECT",
        "REJECT",
        "REJECT-TINYGIF",
        "REJECT-NO-DROP",
        "REJECT-IMG",
        "REJECT-DROP",
    }
    subscription_pattern = re.compile(r"订阅[一二三四五六七八九十0-9]+")
    group_names: list[str] = []
    group_policies: list[tuple[str, list[str], dict[str, str]]] = []
    for number, line in sections["proxy group"]:
        if not _active_content(line):
            continue
        if "=" not in line:
            raise SanitizationError(
                f"{filename}:{number}: malformed proxy group"
            )
        name, fields = _shadowrocket_group_fields(line)
        if not name or name in group_names:
            raise SanitizationError(
                f"{filename}:{number}: invalid or duplicate group"
            )
        if fields[0] not in {
            "select",
            "fallback",
            "url-test",
            "load-balance",
            "random",
        }:
            raise SanitizationError(
                f"{filename}:{number}: unknown group type"
            )
        settings = {
            field.split("=", 1)[0]: field.split("=", 1)[1]
            for field in fields[1:]
            if "=" in field
        }
        policies = [field for field in fields[1:] if "=" not in field]
        group_names.append(name)
        group_policies.append((name, policies, settings))

    if not group_names:
        raise SanitizationError(f"{filename}: proxy groups are missing")
    subscriptions: set[str] = set()
    for name, policies, settings in group_policies:
        if settings.get("use") == "true":
            if not policies:
                raise SanitizationError(
                    f"{filename}: {name} has no subscription-backed policies"
                )
            for policy in policies:
                if not subscription_pattern.fullmatch(policy):
                    raise SanitizationError(
                        f"{filename}: non-placeholder subscription name remains"
                    )
                subscriptions.add(policy)

    allowed = set(group_names) | builtins | subscriptions
    for name, policies, _ in group_policies:
        missing = [policy for policy in policies if policy not in allowed]
        if missing:
            raise SanitizationError(
                f"{filename}: {name} references missing policy"
            )

    active_rules = [
        (number, line)
        for number, line in sections["rule"]
        if _active_content(line)
    ]
    if not active_rules:
        raise SanitizationError(f"{filename}: rules are missing")
    for number, line in active_rules:
        fields = [field.strip() for field in line.split(",")]
        rule_type = fields[0].upper()
        if rule_type == "PROCESS-NAME":
            raise SanitizationError(
                f"{filename}:{number}: unsupported rule type"
            )
        if rule_type == "FINAL":
            if len(fields) < 2 or fields[1] not in allowed:
                raise SanitizationError(
                    f"{filename}:{number}: invalid FINAL policy"
                )
        elif rule_type == "GEOIP":
            if len(fields) < 3 or fields[2] not in allowed:
                raise SanitizationError(
                    f"{filename}:{number}: invalid GEOIP policy"
                )
        elif len(fields) < 3 or fields[2] not in allowed:
            raise SanitizationError(
                f"{filename}:{number}: invalid rule policy"
            )
    if active_rules[-1][1].split(",", 1)[0].strip().upper() != "FINAL":
        raise SanitizationError(f"{filename}: FINAL is not the last rule")


def _validate_mihomo(filename: str, text: str) -> None:
    if "<<:" in text:
        raise SanitizationError(
            f"{filename}: YAML merge keys are not converter-compatible"
        )
    if re.search(
        r"(?m)^\s+\S+:\s+\{[^\n]*\bformat:\s+\S+,[^\n]*\bformat:",
        text,
    ):
        raise SanitizationError(f"{filename}: duplicate provider format key remains")
    try:
        parsed = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise SanitizationError(f"{filename}: YAML cannot be parsed") from error
    if not isinstance(parsed, dict):
        raise SanitizationError(f"{filename}: YAML root is not a mapping")

    providers = parsed.get("proxy-providers")
    groups = parsed.get("proxy-groups")
    proxies = parsed.get("proxies", [])
    rules = parsed.get("rules")
    rule_providers = parsed.get("rule-providers")
    if not isinstance(providers, dict) or not providers:
        raise SanitizationError(f"{filename}: proxy-providers mapping is missing")
    if not isinstance(groups, list) or not isinstance(rules, list):
        raise SanitizationError(f"{filename}: groups or rules list is missing")
    if not isinstance(rule_providers, dict):
        raise SanitizationError(f"{filename}: rule-providers mapping is missing")

    if set(providers) != {DEFAULT_SUBSCRIPTION_NAME}:
        raise SanitizationError(f"{filename}: only the first provider may be active")
    for provider in providers.values():
        if not isinstance(provider, dict):
            raise SanitizationError(f"{filename}: provider entry is not a mapping")
        if not _is_subscription_placeholder(str(provider.get("url", ""))):
            raise SanitizationError(
                f"{filename}: non-placeholder provider URL remains"
            )
        if "proxy" in provider and provider["proxy"] != "DIRECT":
            raise SanitizationError(
                f"{filename}: provider download policy must use built-in DIRECT"
            )
    def reject_private_fields(value: object, proxy: bool = False) -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                normalized_key = str(key).casefold()
                if _is_mihomo_credential_key(normalized_key) and nested != "CHANGE_ME":
                    raise SanitizationError(f"{filename}: credential field is not sanitized")
                if normalized_key in {"authentication", "users"} and nested:
                    raise SanitizationError(f"{filename}: authentication entries remain")
                if normalized_key == "headers" and nested:
                    raise SanitizationError(f"{filename}: request headers remain")
                if proxy and normalized_key in MIHOMO_ENDPOINT_KEYS and nested != "example.com":
                    raise SanitizationError(f"{filename}: private proxy endpoint remains")
                if proxy and normalized_key == "hostname" and nested != "mihomo-device":
                    raise SanitizationError(f"{filename}: private device hostname remains")
                reject_private_fields(nested, proxy)
        elif isinstance(value, list):
            for nested in value:
                reject_private_fields(nested, proxy)

    reject_private_fields({key: value for key, value in parsed.items() if key != "secret"})
    reject_private_fields(proxies, True)
    if parsed.get("secret") != MIHOMO_PUBLIC_CONTROLLER_SECRET:
        raise SanitizationError(f"{filename}: controller secret is not sanitized")

    group_names = [
        group.get("name") for group in groups if isinstance(group, dict)
    ]
    if len(group_names) != len(groups) or len(set(group_names)) != len(group_names):
        raise SanitizationError(f"{filename}: proxy group names are invalid")
    proxy_names = {
        proxy.get("name") for proxy in proxies if isinstance(proxy, dict)
    }
    if "直连" in proxy_names:
        raise SanitizationError(
            f"{filename}: legacy custom direct proxy remains"
        )
    allowed_members = set(group_names) | proxy_names | {
        "DIRECT",
        "REJECT",
        "PASS",
        "COMPATIBLE",
    }
    for group in groups:
        uses = group.get("use", []) or []
        if not set(uses) <= set(providers):
            raise SanitizationError(f"{filename}: group provider reference is missing")
        explicit = group.get("proxies", []) or []
        if "直连" in explicit:
            raise SanitizationError(
                f"{filename}: legacy custom direct group reference remains"
            )
        if not set(explicit) <= allowed_members:
            raise SanitizationError(f"{filename}: explicit group member is missing")

    referenced_rule_providers: set[str] = set()
    for rule in rules:
        if not isinstance(rule, str):
            raise SanitizationError(f"{filename}: non-string rule remains")
        parts = [part.strip() for part in rule.split(",")]
        if parts and parts[0].upper() == "RULE-SET" and len(parts) >= 3:
            referenced_rule_providers.add(parts[1])
    if not referenced_rule_providers <= set(rule_providers):
        raise SanitizationError(f"{filename}: RULE-SET provider reference is missing")
    if not rules or str(rules[-1]).split(",", 1)[0].upper() != "MATCH":
        raise SanitizationError(f"{filename}: MATCH is not the final rule")


def _validate_egern(filename: str, text: str) -> None:
    try:
        parsed = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise SanitizationError(f"{filename}: YAML cannot be parsed") from error
    if not isinstance(parsed, dict):
        raise SanitizationError(f"{filename}: YAML root is not a mapping")

    present_forbidden = EGERN_FORBIDDEN_SECTIONS & {
        str(key).casefold() for key in parsed
    }
    if present_forbidden:
        raise SanitizationError(
            f"{filename}: sensitive executable or credential section remains"
        )

    credential_keys = {
        "password",
        "passwd",
        "passphrase",
        "secret",
        "token",
        "private-key",
        "private_key",
        "certificate",
        "ca-p12",
        "ca_p12",
        "ca-passphrase",
        "ca_passphrase",
    }

    def reject_credentials(value: object) -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                if str(key).casefold() in credential_keys:
                    raise SanitizationError(f"{filename}: credential field remains")
                reject_credentials(nested)
        elif isinstance(value, list):
            for nested in value:
                reject_credentials(nested)

    reject_credentials(parsed)

    groups = parsed.get("policy_groups")
    rules = parsed.get("rules")
    if not isinstance(groups, list) or not groups:
        raise SanitizationError(f"{filename}: policy_groups list is missing")
    if not isinstance(rules, list) or not rules:
        raise SanitizationError(f"{filename}: rules list is missing")

    group_names: list[str] = []
    subscription_names: list[str] = []
    policy_references: list[str] = []
    for group in groups:
        if not isinstance(group, dict) or len(group) != 1:
            raise SanitizationError(f"{filename}: policy group entry is invalid")
        payload = next(iter(group.values()))
        if not isinstance(payload, dict):
            raise SanitizationError(f"{filename}: policy group payload is invalid")
        name = payload.get("name")
        if not isinstance(name, str) or not name:
            raise SanitizationError(f"{filename}: policy group name is missing")
        group_names.append(name)

        for url_key in ("urls", "urls_disabled"):
            if url_key not in payload:
                continue
            urls = payload[url_key]
            if not isinstance(urls, list) or not urls:
                raise SanitizationError(f"{filename}: subscription URL list is empty")
            if not all(_is_subscription_placeholder(str(url)) for url in urls):
                raise SanitizationError(
                    f"{filename}: non-placeholder subscription URL remains"
                )
            if url_key == "urls":
                subscription_names.append(name)
        policies = payload.get("policies", [])
        if not isinstance(policies, list):
            raise SanitizationError(f"{filename}: policy references are invalid")
        policy_references.extend(str(policy) for policy in policies)

    if len(group_names) != len(set(group_names)):
        raise SanitizationError(f"{filename}: duplicate policy group name remains")
    if subscription_names != [DEFAULT_SUBSCRIPTION_NAME]:
        raise SanitizationError(f"{filename}: only the first subscription may be active")

    allowed_policies = set(group_names) | {"DIRECT", "REJECT"}
    if not set(policy_references) <= allowed_policies:
        raise SanitizationError(f"{filename}: policy group reference is missing")
    if parsed.get("default_subscription_group") not in subscription_names:
        raise SanitizationError(f"{filename}: default subscription group is missing")
    if parsed.get("default_proxy_group") not in set(group_names):
        raise SanitizationError(f"{filename}: default proxy group is missing")

    for rule in rules:
        if not isinstance(rule, dict) or len(rule) != 1:
            raise SanitizationError(f"{filename}: rule entry is invalid")
        payload = next(iter(rule.values()))
        if not isinstance(payload, dict):
            raise SanitizationError(f"{filename}: rule payload is invalid")
        if payload.get("policy") not in allowed_policies:
            raise SanitizationError(f"{filename}: rule policy reference is missing")
    if next(iter(rules[-1])) != "default":
        raise SanitizationError(f"{filename}: default is not the final rule")


def validate_common_patterns(filename: str, text: str) -> None:
    if _sanitize_commented_credentials(text) != text:
        raise SanitizationError(f"{filename}: credential in commented configuration remains")
    if UUID_RE.search(text):
        raise SanitizationError(f"{filename}: UUID remains")
    if any(marker in text for marker in PEM_MARKERS):
        raise SanitizationError(f"{filename}: certificate material remains")
    if LONG_BASE64_RE.search(text):
        raise SanitizationError(f"{filename}: long base64 material remains")
    if PRIVATE_QUERY_RE.search(text):
        raise SanitizationError(f"{filename}: credential query parameter remains")
    if TS_AUTH_KEY_RE.search(text):
        raise SanitizationError(f"{filename}: Tailscale auth-key remains")
    if any(_is_nonpublic_ip_routing_rule(line) for line in text.splitlines()):
        raise SanitizationError(
            f"{filename}: address-specific proxy routing rule remains"
        )


def validate_client_structure(filename: str, text: str) -> None:
    if filename == "mihomo_allen.yaml":
        _validate_mihomo(filename, text)
    elif filename == "egern_byallen.yaml":
        _validate_egern(filename, text)
    elif filename == "shadowrocket_allen.conf":
        _validate_shadowrocket(filename, text)
    else:
        _validate_ini_client(filename, text)


def validate_sanitized_outputs(outputs: dict[str, str]) -> None:
    if set(outputs) != CONFIG_NAMES:
        raise SanitizationError("generated filename set does not match contract")
    for filename, text in outputs.items():
        validate_common_patterns(filename, text)
        validate_client_structure(filename, text)


def load_privacy_policy(source_dir: Path, privacy_file: Path | None) -> dict[str, list[str]]:
    path = privacy_file if privacy_file is not None else source_dir / ".private" / "publish-privacy.json"
    if not path.is_file():
        if privacy_file is not None:
            raise SanitizationError("private publishing policy is missing")
        return {"private_domains": [], "private_literals": []}
    try:
        policy = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SanitizationError("private publishing policy cannot be read") from None
    if not isinstance(policy, dict):
        raise SanitizationError("private publishing policy must be a mapping")
    result = {}
    for key in ("private_domains", "private_literals"):
        values = policy.get(key, [])
        if not isinstance(values, list) or not all(isinstance(value, str) and value for value in values):
            raise SanitizationError("private publishing policy contains invalid entries")
        result[key] = values
    return result


def apply_privacy_policy(filename: str, text: str, policy: dict[str, list[str]]) -> str:
    domains = policy["private_domains"]
    if filename == "egern_byallen.yaml" and domains:
        parsed = yaml.safe_load(text)
        parsed["rules"] = [
            rule for rule in parsed["rules"]
            if not any(domain.casefold() in json.dumps(rule, ensure_ascii=False).casefold() for domain in domains)
        ]
        header = []
        for line in text.splitlines():
            if not line.startswith("#"):
                break
            header.append(line)
        text = "\n".join(header) + "\n" + yaml.safe_dump(parsed, allow_unicode=True, sort_keys=False, width=1000)
    else:
        text = "\n".join(
            line for line in text.splitlines()
            if not any(domain.casefold() in line.casefold() for domain in domains)
        )
    for value in [*domains, *policy["private_literals"]]:
        if value.casefold() in text.casefold():
            raise SanitizationError(f"{filename}: private publishing value remains")
    return normalize_text(text)


def public_template_notes(filename: str, text: str) -> str:
    notes = [
        "# 公开模板：请填写自己的订阅，并在本机配置认证信息。",
        "# 私人设备、服务域名与地址应仅保存在本地副本中。",
    ]
    if filename == "mihomo_allen.yaml":
        notes = ["# 导入前：在本地副本填写 `订阅一` 的 `url`。不要分享填写后的文件。"]
    if filename == "shadowrocket_allen.conf":
        notes = [
            "# 公开模板：请先在 Shadowrocket 首页添加自己的订阅，配置文件不保存订阅地址。",
            "# 私人设备、服务域名与地址应仅保存在本地副本中。",
            "# 请将首页订阅命名为「订阅一」；可选添加「订阅二」。",
        ]
    if filename == "egern_byallen.yaml":
        text = text.replace(
            "\ninclude_all_networks: false\ninclude_apns: false\n",
            "\n# Apple 推送通知默认由系统处理。要让 Egern 接管，先把下面两个 false 改成 true，再按文件头说明改规则。\n"
            "include_all_networks: false\ninclude_apns: false\n",
            1,
        )
    lines = text.splitlines()
    for note in reversed(notes):
        if note not in lines:
            lines.insert(1, note)
    return normalize_text("\n".join(lines))


def generate(
    source_dir: Path,
    output_dir: Path,
    only: set[str] | None = None,
    check: bool = False,
    privacy_file: Path | None = None,
) -> dict[str, str]:
    if source_dir.resolve() == output_dir.resolve():
        raise SanitizationError("source and output directories must be different")
    if only is not None and (not only or not only <= OUTPUT_NAMES.keys()):
        raise SanitizationError("unknown or empty source selection")
    sanitizers = {
        "surge-Mac.conf": lambda text: sanitize_surge(text, "surge-mac"),
        "Surge-IOS.conf": lambda text: sanitize_surge(text, "surge-iphone"),
        "quantumult_byallen.conf": sanitize_quantumultx,
        "allenloon.lcf": sanitize_loon,
        "mihomo_byallen.yaml": sanitize_mihomo,
        "egern_byallen.yaml": sanitize_egern,
        "shadowrocket_byallen.conf": sanitize_shadowrocket,
    }
    policy = load_privacy_policy(source_dir, privacy_file)
    outputs: dict[str, str] = {}
    for source_name, output_name in OUTPUT_NAMES.items():
        if only is not None and source_name not in only:
            continue
        source_path = source_dir / source_name
        if not source_path.is_file():
            raise SanitizationError(f"missing private source category: {source_name}")
        outputs[output_name] = apply_privacy_policy(
            output_name,
            sanitizers[source_name](drop_local_only_blocks(source_path.read_text(encoding="utf-8"))),
            policy,
        )
        outputs[output_name] = public_template_notes(output_name, outputs[output_name])
    if only is None:
        validate_sanitized_outputs(outputs)
    else:
        for filename, text in outputs.items():
            validate_common_patterns(filename, text)
            validate_client_structure(filename, text)
    if check:
        stale = [
            filename for filename, text in outputs.items()
            if not (output_dir / filename).is_file()
            or (output_dir / filename).read_text(encoding="utf-8") != text
        ]
        if stale:
            # Report filenames only: private source material must not enter logs.
            raise SanitizationError("out of sync: " + ", ".join(sorted(stale)))
        return outputs
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, text in outputs.items():
        (output_dir / filename).write_text(text, encoding="utf-8")
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--privacy-file", type=Path)
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT / "Configs" / "tool_config"
    )
    parser.add_argument(
        "--only", action="append", choices=sorted(OUTPUT_NAMES),
        help="Generate or check only a selected client; repeat for multiple clients.",
    )
    parser.add_argument(
        "--check", action="store_true",
        help="Check templates against sanitized sources without writing files.",
    )
    args = parser.parse_args()
    try:
        outputs = generate(
            args.source_dir, args.output_dir,
            only=set(args.only) if args.only else None, check=args.check,
            privacy_file=args.privacy_file,
        )
    except (OSError, UnicodeError, SanitizationError) as error:
        print(error, file=sys.stderr)
        return 1
    for filename in sorted(outputs):
        action = "in sync" if args.check else "updated"
        print(f"{action}: {filename}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
