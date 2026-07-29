#!/usr/bin/env python3
"""Render private client configurations without logging subscription URLs."""

import argparse
import copy
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parents[1]
CLIENTS = ("openclash", "flclash", "stash", "egern", "loon")
TOKENS = {
    "${SELFHOSTED_SUBSCRIPTION_URL}": ("subscriptions", "selfhosted", "url"),
    "${AIRPORT_SUBSCRIPTION_URL}": ("subscriptions", "airport", "url"),
}
FILTER_TOKENS = {
    "${JAPAN_NODE_FILTER}": ("filters", "japan"),
}


class RenderError(ValueError):
    pass


def load_yaml(path):
    try:
        with path.open(encoding="utf-8") as stream:
            data = yaml.safe_load(stream)
    except (OSError, yaml.YAMLError) as error:
        raise RenderError(f"cannot read valid YAML from {path}") from error
    if not isinstance(data, dict):
        raise RenderError(f"{path} must contain a YAML mapping")
    return data


def secret_values(data):
    values = {}
    for token, keys in TOKENS.items():
        current = data
        try:
            for key in keys:
                current = current[key]
        except (KeyError, TypeError) as error:
            raise RenderError(f"missing setting: {'.'.join(keys)}") from error
        parsed = urlparse(current) if isinstance(current, str) else None
        if not parsed or parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise RenderError(f"{'.'.join(keys)} must be an http or https URL")
        values[token] = current
    for token, keys in FILTER_TOKENS.items():
        current = data
        try:
            for key in keys:
                current = current[key]
        except (KeyError, TypeError) as error:
            raise RenderError(f"missing setting: {'.'.join(keys)}") from error
        if not isinstance(current, str) or not current.strip():
            raise RenderError(f"{'.'.join(keys)} must be a non-empty regex")
        try:
            re.compile(current)
        except re.error as error:
            raise RenderError(f"{'.'.join(keys)} must be a valid regex") from error
        values[token] = current
    return values


def substitute(value, values):
    if isinstance(value, dict):
        return {key: substitute(item, values) for key, item in value.items()}
    if isinstance(value, list):
        return [substitute(item, values) for item in value]
    if isinstance(value, str):
        for token, secret in values.items():
            value = value.replace(token, secret)
        if re.search(r"\$\{[A-Z0-9_]+\}", value):
            raise RenderError("template contains an unresolved placeholder")
    return value


def merge_yaml(base, generated):
    result = copy.deepcopy(base)
    for key, value in generated.items():
        if isinstance(result.get(key), dict) and isinstance(value, dict):
            result[key].update(copy.deepcopy(value))
        else:
            result[key] = copy.deepcopy(value)
    return result


def render_yaml(client, values, root):
    template = load_yaml(root / "templates" / client / "config.yaml")
    if client in {"flclash", "stash"}:
        shared = load_yaml(root / "templates/openclash/config.yaml")
        template = merge_yaml(shared, template)
    template = substitute(template, values)
    dist_client = "openclash" if client == "flclash" else client
    generated = load_yaml(
        root / "dist" / dist_client / "config" / "haru-rules.yaml"
    )
    return yaml.safe_dump(
        merge_yaml(template, generated),
        allow_unicode=True,
        sort_keys=False,
        width=1000,
    )


def render_loon(values, root):
    try:
        template = (root / "templates/loon/config.conf").read_text(encoding="utf-8")
        rules = (root / "dist/loon/config/haru-rules.conf").read_text(
            encoding="utf-8"
        )
    except OSError as error:
        raise RenderError("cannot read the Loon template or rules") from error
    for token, secret in values.items():
        template = template.replace(token, secret)
    if re.search(r"\$\{[A-Z0-9_]+\}", template):
        raise RenderError("Loon template contains an unresolved placeholder")
    return template.rstrip() + "\n\n" + rules.lstrip()


def render_client(client, secrets_path, output_dir, root=ROOT):
    if client not in CLIENTS:
        raise RenderError(f"unsupported client: {client}")
    values = secret_values(load_yaml(secrets_path))
    content = (
        render_loon(values, root)
        if client == "loon"
        else render_yaml(client, values, root)
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"{client}{'.conf' if client == 'loon' else '.yaml'}"
    output.write_text(content, encoding="utf-8")
    output.chmod(0o600)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=(*CLIENTS, "all"), default="all")
    parser.add_argument(
        "--secrets", type=Path, default=ROOT / "local/subscriptions.yaml"
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build-local")
    args = parser.parse_args()
    selected = CLIENTS if args.client == "all" else (args.client,)
    try:
        outputs = [
            render_client(client, args.secrets, args.output_dir)
            for client in selected
        ]
    except RenderError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    for output in outputs:
        print(f"Rendered private configuration: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
