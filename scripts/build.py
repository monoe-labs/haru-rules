#!/usr/bin/env python3

import argparse
from collections import defaultdict
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
RULE_DIR = ROOT / "source" / "rules"
PROFILE_DIR = ROOT / "source" / "profiles"
UPSTREAM_DIR = ROOT / "source" / "upstreams"
DIST_DIR = ROOT / "dist"
DEFAULT_RAW_BASE = (
    "https://raw.githubusercontent.com/monoe-labs/haru-rules/main/dist"
)

DOMAIN_TYPES = {"domain", "domain-suffix", "domain-keyword"}
IP_TYPES = {"ip-cidr", "ip-cidr6"}
LOON_TYPES = {
    "domain": "DOMAIN",
    "domain-suffix": "DOMAIN-SUFFIX",
    "domain-keyword": "DOMAIN-KEYWORD",
    "ip-cidr": "IP-CIDR",
    "ip-cidr6": "IP-CIDR6",
}
EGERN_KEYS = {
    "domain": "domain_set",
    "domain-suffix": "domain_suffix_set",
    "domain-keyword": "domain_keyword_set",
    "ip-cidr": "ip_cidr_set",
    "ip-cidr6": "ip_cidr6_set",
}


def load_yaml(path):
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_sources():
    grouped = defaultdict(list)
    for path in sorted(RULE_DIR.rglob("*.yaml")):
        data = load_yaml(path)
        grouped[data["group"]].extend(data["rules"])
    return grouped


def load_profile(name):
    return load_yaml(PROFILE_DIR / f"{name}.yaml")


def load_upstreams(name):
    path = UPSTREAM_DIR / f"{name}.yaml"
    if not path.exists():
        return []
    return load_yaml(path).get("providers", [])


def write_yaml(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(
            data,
            handle,
            allow_unicode=True,
            sort_keys=False,
            width=1000,
        )


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def clean_generated():
    patterns = {
        "openclash": ("*.yaml",),
        "stash": ("*.yaml",),
        "egern": ("*.yaml",),
        "loon": ("*.list", "*.conf"),
    }
    for client, client_patterns in patterns.items():
        root = DIST_DIR / client
        for pattern in client_patterns:
            for path in root.rglob(pattern):
                path.unlink()


def domain_payload(rules):
    payload = []
    for rule in rules:
        rule_type = rule["type"]
        value = rule["value"]
        if rule_type == "domain":
            payload.append(value)
        elif rule_type == "domain-suffix":
            payload.append(f"+.{value}")
        elif rule_type == "domain-keyword":
            payload.append(f"*{value}*")
    return payload


def ip_payload(rules):
    return [rule["value"] for rule in rules if rule["type"] in IP_TYPES]


def build_clash_client(client, groups, profile, upstreams, raw_base):
    client_root = DIST_DIR / client
    providers = {}
    rule_lines = []

    for group in profile["order"]:
        policy = profile["policy-map"][group]
        for upstream in upstreams:
            if group != upstream["group"] or client not in upstream["clients"]:
                continue
            provider_name = upstream["name"]
            behavior = upstream["behavior"]
            providers[provider_name] = {
                "type": "http",
                "behavior": behavior,
                "format": "yaml",
                "path": f"./ruleset/haru/upstream/{provider_name}.yaml",
                "url": upstream["url"],
                "interval": 86400,
            }
            suffix = ",no-resolve" if behavior == "ipcidr" else ""
            rule_lines.append(
                f"RULE-SET,{provider_name},{policy}{suffix}"
            )

        rules = [
            rule
            for rule in groups.get(group, [])
            if client not in rule.get("exclude-clients", [])
        ]
        domains = [
            rule
            for rule in rules
            if rule["type"] in {"domain", "domain-suffix"}
        ]
        keywords = [
            rule for rule in rules if rule["type"] == "domain-keyword"
        ]
        cidrs = [rule for rule in rules if rule["type"] in IP_TYPES]

        if domains:
            provider_name = f"{group}-domain"
            relative = f"domain/{group}.yaml"
            write_yaml(
                client_root / relative,
                {"payload": domain_payload(domains)},
            )
            providers[provider_name] = {
                "type": "http",
                "behavior": "domain",
                "format": "yaml",
                "path": f"./ruleset/haru/{client}/{relative}",
                "url": f"{raw_base}/{client}/{relative}",
                "interval": 86400,
            }
            rule_lines.append(f"RULE-SET,{provider_name},{policy}")

        if keywords:
            provider_name = f"{group}-classical"
            relative = f"classical/{group}.yaml"
            write_yaml(
                client_root / relative,
                {
                    "payload": [
                        f"DOMAIN-KEYWORD,{rule['value']}"
                        for rule in keywords
                    ]
                },
            )
            providers[provider_name] = {
                "type": "http",
                "behavior": "classical",
                "format": "yaml",
                "path": f"./ruleset/haru/{client}/{relative}",
                "url": f"{raw_base}/{client}/{relative}",
                "interval": 86400,
            }
            rule_lines.append(f"RULE-SET,{provider_name},{policy}")

        if cidrs:
            provider_name = f"{group}-ip"
            relative = f"ipcidr/{group}.yaml"
            write_yaml(
                client_root / relative,
                {"payload": ip_payload(cidrs)},
            )
            providers[provider_name] = {
                "type": "http",
                "behavior": "ipcidr",
                "format": "yaml",
                "path": f"./ruleset/haru/{client}/{relative}",
                "url": f"{raw_base}/{client}/{relative}",
                "interval": 86400,
            }
            rule_lines.append(f"RULE-SET,{provider_name},{policy},no-resolve")

    rule_lines.append(f"MATCH,{profile['final-policy']}")
    write_yaml(
        client_root / "config" / "haru-rules.yaml",
        {
            "rule-providers": providers,
            "rules": rule_lines,
        },
    )


def build_egern(groups, profile, upstreams, raw_base):
    root = DIST_DIR / "egern"
    config_rules = []

    for group in profile["order"]:
        for upstream in upstreams:
            if group == upstream["group"] and "egern" in upstream["clients"]:
                config_rules.append(
                    {
                        "rule_set": {
                            "match": upstream["url"],
                            "policy": profile["policy-map"][group],
                            "update_interval": 86400,
                        }
                    }
                )

        rules = [
            rule
            for rule in groups.get(group, [])
            if "egern" not in rule.get("exclude-clients", [])
        ]
        if not rules:
            continue

        rule_set = defaultdict(list)
        has_ip = False
        for rule in rules:
            rule_set[EGERN_KEYS[rule["type"]]].append(rule["value"])
            has_ip = has_ip or rule["type"] in IP_TYPES
        if has_ip:
            rule_set["no_resolve"] = True

        write_yaml(root / "rules" / f"{group}.yaml", dict(rule_set))
        config_rules.append(
            {
                "rule_set": {
                    "match": f"{raw_base}/egern/rules/{group}.yaml",
                    "policy": profile["policy-map"][group],
                    "update_interval": 86400,
                }
            }
        )

    config_rules.append({"default": {"policy": profile["final-policy"]}})
    write_yaml(root / "config" / "haru-rules.yaml", {"rules": config_rules})


def build_loon(groups, profile, upstreams, raw_base):
    root = DIST_DIR / "loon"
    config_lines = ["[Rule]"]

    for group in profile["order"]:
        for upstream in upstreams:
            if group == upstream["group"] and "loon" in upstream["clients"]:
                config_lines.append(
                    f"RULE-SET,{upstream['url']},"
                    f"{profile['policy-map'][group]}"
                )

        rules = [
            rule
            for rule in groups.get(group, [])
            if "loon" not in rule.get("exclude-clients", [])
        ]
        if not rules:
            continue

        payload = []
        for rule in rules:
            parts = [LOON_TYPES[rule["type"]], rule["value"]]
            if rule.get("no-resolve") and rule["type"] in IP_TYPES:
                parts.append("no-resolve")
            payload.append(",".join(parts))

        write_text(root / "rules" / f"{group}.list", "\n".join(payload) + "\n")
        config_lines.append(
            f"RULE-SET,{raw_base}/loon/rules/{group}.list,"
            f"{profile['policy-map'][group]}"
        )

    config_lines.append(f"FINAL,{profile['final-policy']}")
    write_text(
        root / "config" / "haru-rules.conf",
        "\n".join(config_lines) + "\n",
    )


def build(profile_name="default", raw_base=DEFAULT_RAW_BASE):
    groups = load_sources()
    profile = load_profile(profile_name)
    upstreams = load_upstreams(profile_name)
    clean_generated()
    build_clash_client("openclash", groups, profile, upstreams, raw_base)
    build_clash_client("stash", groups, profile, upstreams, raw_base)
    build_egern(groups, profile, upstreams, raw_base)
    build_loon(groups, profile, upstreams, raw_base)

    print(
        f"Built {len(groups)} groups for OpenClash, Stash, Egern, and Loon."
    )
    return 0


def main():
    parser = argparse.ArgumentParser(description="Build Haru Rules outputs")
    parser.add_argument("--profile", default="default")
    parser.add_argument("--raw-base", default=DEFAULT_RAW_BASE)
    args = parser.parse_args()
    return build(args.profile, args.raw_base)


if __name__ == "__main__":
    raise SystemExit(main())
