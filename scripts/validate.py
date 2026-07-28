#!/usr/bin/env python3

import ipaddress
import re
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
RULE_DIR = ROOT / "source" / "rules"
PROFILE_DIR = ROOT / "source" / "profiles"
UPSTREAM_DIR = ROOT / "source" / "upstreams"

CATEGORY_FIELDS = {
    "name",
    "group",
    "description",
    "policy",
    "allow-empty",
    "rules",
}
CATEGORY_REQUIRED_FIELDS = {
    "name",
    "group",
    "description",
    "policy",
    "rules",
}
RULE_FIELDS = {
    "type",
    "value",
    "no-resolve",
    "comment",
    "exclude-clients",
}
PROFILE_FIELDS = {
    "name",
    "description",
    "policy-map",
    "order",
    "final-policy",
}
UPSTREAM_FIELDS = {"name", "description", "providers"}
PROVIDER_FIELDS = {"name", "group", "clients", "behavior", "url"}
SUPPORTED_BEHAVIORS = {"domain", "ipcidr", "classical"}
SUPPORTED_TYPES = {
    "domain",
    "domain-suffix",
    "domain-keyword",
    "ip-cidr",
    "ip-cidr6",
}
SUPPORTED_CLIENTS = {
    "openclash",
    "flclash",
    "egern",
    "stash",
    "loon",
}
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DOMAIN_PATTERN = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*"
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$"
)


def load_yaml(path, errors):
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        errors.append(f"{path.relative_to(ROOT)}: cannot load YAML: {exc}")
        return None

    if not isinstance(data, dict):
        errors.append(f"{path.relative_to(ROOT)}: top level must be a mapping")
        return None

    return data


def check_fields(data, allowed, required, location, errors):
    unknown = set(data) - allowed
    missing = required - set(data)

    if unknown:
        errors.append(
            f"{location}: unknown fields: {', '.join(sorted(unknown))}"
        )
    if missing:
        errors.append(
            f"{location}: missing fields: {', '.join(sorted(missing))}"
        )


def validate_domain(value, rule_type, location, errors):
    if value != value.lower():
        errors.append(f"{location}: domain value must be lowercase")
    if "://" in value or "/" in value or any(char.isspace() for char in value):
        errors.append(f"{location}: domain value must not be a URL or path")
        return
    if rule_type != "domain-keyword" and not DOMAIN_PATTERN.fullmatch(value):
        errors.append(f"{location}: invalid domain value: {value}")


def validate_cidr(value, rule_type, location, errors):
    try:
        network = ipaddress.ip_network(value, strict=True)
    except ValueError as exc:
        errors.append(f"{location}: invalid CIDR: {exc}")
        return

    expected_version = 4 if rule_type == "ip-cidr" else 6
    if network.version != expected_version:
        errors.append(
            f"{location}: {rule_type} requires IPv{expected_version}"
        )


def validate_category(path, global_rules, errors):
    relative = path.relative_to(ROOT)
    data = load_yaml(path, errors)
    if data is None:
        return None

    check_fields(
        data,
        CATEGORY_FIELDS,
        CATEGORY_REQUIRED_FIELDS,
        str(relative),
        errors,
    )

    name = data.get("name")
    group = data.get("group")
    if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
        errors.append(f"{relative}: invalid category name")
    elif path.stem != name:
        errors.append(
            f"{relative}: filename must match category name {name!r}"
        )

    if not isinstance(group, str) or not NAME_PATTERN.fullmatch(group):
        errors.append(f"{relative}: invalid group name")

    if not isinstance(data.get("description"), str):
        errors.append(f"{relative}: description must be a string")
    if not isinstance(data.get("policy"), str):
        errors.append(f"{relative}: policy must be a string")

    allow_empty = data.get("allow-empty", False)
    if not isinstance(allow_empty, bool):
        errors.append(f"{relative}: allow-empty must be a boolean")

    rules = data.get("rules")
    if not isinstance(rules, list):
        errors.append(f"{relative}: rules must be a list")
        return name
    if not rules and not allow_empty:
        errors.append(
            f"{relative}: rules must be non-empty unless allow-empty is true"
        )
        return name

    local_rules = set()

    for index, rule in enumerate(rules, start=1):
        location = f"{relative}: rule {index}"

        if not isinstance(rule, dict):
            errors.append(f"{location}: rule must be a mapping")
            continue

        check_fields(
            rule,
            RULE_FIELDS,
            {"type", "value"},
            location,
            errors,
        )

        rule_type = rule.get("type")
        value = rule.get("value")

        if rule_type not in SUPPORTED_TYPES:
            errors.append(f"{location}: unsupported rule type {rule_type!r}")
            continue
        if not isinstance(value, str) or not value:
            errors.append(f"{location}: value must be a non-empty string")
            continue

        no_resolve = rule.get("no-resolve")
        if no_resolve is not None and not isinstance(no_resolve, bool):
            errors.append(f"{location}: no-resolve must be a boolean")
        if no_resolve is not None and rule_type not in {"ip-cidr", "ip-cidr6"}:
            errors.append(
                f"{location}: no-resolve is valid only for CIDR rules"
            )

        comment = rule.get("comment")
        if comment is not None and not isinstance(comment, str):
            errors.append(f"{location}: comment must be a string")

        clients = rule.get("exclude-clients")
        if clients is not None:
            if not isinstance(clients, list) or not all(
                isinstance(client, str) for client in clients
            ):
                errors.append(
                    f"{location}: exclude-clients must be a list of strings"
                )
            else:
                unknown_clients = set(clients) - SUPPORTED_CLIENTS
                if unknown_clients:
                    errors.append(
                        f"{location}: unknown clients: "
                        f"{', '.join(sorted(unknown_clients))}"
                    )
                if len(clients) != len(set(clients)):
                    errors.append(
                        f"{location}: exclude-clients contains duplicates"
                    )

        if rule_type.startswith("domain"):
            validate_domain(value, rule_type, location, errors)
        else:
            validate_cidr(value, rule_type, location, errors)

        key = (rule_type, value)
        if key in local_rules:
            errors.append(f"{location}: duplicate rule in category")
        local_rules.add(key)

        previous = global_rules.get(key)
        if previous is not None and previous != name:
            errors.append(
                f"{location}: rule also exists in category {previous!r}"
            )
        else:
            global_rules[key] = name

    return name, group


def validate_profile(path, group_names, errors):
    relative = path.relative_to(ROOT)
    data = load_yaml(path, errors)
    if data is None:
        return

    check_fields(
        data,
        PROFILE_FIELDS,
        PROFILE_FIELDS,
        str(relative),
        errors,
    )

    name = data.get("name")
    if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
        errors.append(f"{relative}: invalid profile name")
    elif path.stem != name:
        errors.append(
            f"{relative}: filename must match profile name {name!r}"
        )

    if not isinstance(data.get("description"), str):
        errors.append(f"{relative}: description must be a string")
    if not isinstance(data.get("final-policy"), str):
        errors.append(f"{relative}: final-policy must be a string")

    policy_map = data.get("policy-map")
    order = data.get("order")

    if not isinstance(policy_map, dict) or not policy_map:
        errors.append(f"{relative}: policy-map must be a non-empty mapping")
        return
    if not all(
        isinstance(category, str) and isinstance(policy, str)
        for category, policy in policy_map.items()
    ):
        errors.append(
            f"{relative}: policy-map keys and values must be strings"
        )
        return
    if not isinstance(order, list) or not all(
        isinstance(category, str) for category in order
    ):
        errors.append(f"{relative}: order must be a list of strings")
        return
    if len(order) != len(set(order)):
        errors.append(f"{relative}: order contains duplicate categories")

    mapped = set(policy_map)
    ordered = set(order)

    if mapped != ordered:
        errors.append(
            f"{relative}: policy-map and order must contain the same categories"
        )

    unknown = mapped - group_names
    if unknown:
        errors.append(
            f"{relative}: unknown categories: {', '.join(sorted(unknown))}"
        )

    missing = group_names - mapped
    if missing:
        errors.append(
            f"{relative}: unmapped categories: {', '.join(sorted(missing))}"
        )


def validate_upstreams(path, group_names, errors):
    relative = path.relative_to(ROOT)
    data = load_yaml(path, errors)
    if data is None:
        return 0
    check_fields(
        data,
        UPSTREAM_FIELDS,
        UPSTREAM_FIELDS,
        str(relative),
        errors,
    )
    if not isinstance(data.get("name"), str) or path.stem != data.get("name"):
        errors.append(f"{relative}: filename must match upstream name")
    if not isinstance(data.get("description"), str):
        errors.append(f"{relative}: description must be a string")

    providers = data.get("providers")
    if not isinstance(providers, list) or not providers:
        errors.append(f"{relative}: providers must be a non-empty list")
        return 0

    names = set()
    for index, provider in enumerate(providers, start=1):
        location = f"{relative}: provider {index}"
        if not isinstance(provider, dict):
            errors.append(f"{location}: provider must be a mapping")
            continue
        check_fields(
            provider,
            PROVIDER_FIELDS,
            PROVIDER_FIELDS,
            location,
            errors,
        )
        name = provider.get("name")
        if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
            errors.append(f"{location}: invalid provider name")
        elif name in names:
            errors.append(f"{location}: duplicate provider name")
        names.add(name)
        if provider.get("group") not in group_names:
            errors.append(f"{location}: unknown group")
        clients = provider.get("clients")
        if not isinstance(clients, list) or not clients:
            errors.append(f"{location}: clients must be a non-empty list")
        elif set(clients) - SUPPORTED_CLIENTS:
            errors.append(f"{location}: unknown clients")
        if provider.get("behavior") not in SUPPORTED_BEHAVIORS:
            errors.append(f"{location}: unsupported behavior")
        url = provider.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            errors.append(f"{location}: url must use HTTPS")
    return len(providers)


def main():
    errors = []
    global_rules = {}
    category_names = set()
    group_names = set()

    category_paths = sorted(RULE_DIR.rglob("*.yaml"))
    profile_paths = sorted(PROFILE_DIR.glob("*.yaml"))
    upstream_paths = sorted(UPSTREAM_DIR.glob("*.yaml"))

    if not category_paths:
        errors.append("source/rules: no rule source files found")
    if not profile_paths:
        errors.append("source/profiles: no profile files found")

    for path in category_paths:
        result = validate_category(path, global_rules, errors)
        if isinstance(result, tuple):
            name, group = result
            if name in category_names:
                errors.append(f"{path.relative_to(ROOT)}: duplicate category name")
            category_names.add(name)
            if isinstance(group, str):
                group_names.add(group)

    for path in profile_paths:
        validate_profile(path, group_names, errors)
    provider_count = sum(
        validate_upstreams(path, group_names, errors)
        for path in upstream_paths
    )

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print(
        f"Validated {len(category_paths)} rule sources, "
        f"{len(group_names)} groups, {len(global_rules)} rules, "
        f"{provider_count} upstream providers, and "
        f"{len(profile_paths)} profiles."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
