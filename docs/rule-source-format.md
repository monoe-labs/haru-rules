# Rule Source Format

Haru Rules uses a client-neutral YAML format as the single source of truth.
Files under `source/` are maintained manually. Files under `dist/` are generated
and must not be edited by hand.

## Category file

Each file in `source/categories/` represents one rule category.

```yaml
name: abema
description: Abema streaming and region detection services
policy: 日本服务

rules:
  - type: domain
    value: abema.tv

  - type: domain-suffix
    value: abema.io

  - type: domain-keyword
    value: abema

  - type: ip-cidr
    value: 203.104.0.0/16
    no-resolve: true
    comment: Abema related network


```

## Top-level fields

| Field | Required | Description |
| --- | --- | --- |
| `name` | Yes | Stable lowercase category identifier |
| `description` | Yes | Short human-readable description |
| `policy` | Yes | Default policy group name |
| `rules` | Yes | Ordered list of rule objects |

The filename must match `name`. For example, `name: abema` must be stored in
`source/categories/abema.yaml`.

A profile may remap a category to another policy group. The category-level
`policy` is the documented default and does not become part of generated rule
payloads.

## Rule fields

| Field | Required | Description |
| --- | --- | --- |
| `type` | Yes | Client-neutral rule type |
| `value` | Yes | Rule value |
| `no-resolve` | No | Prevent DNS resolution where supported |
| `comment` | No | Maintenance note; not required in generated output |
| `exclude-clients` | No | Clients that must not receive this rule |

## Supported rule types

The initial public rule format supports:

- `domain`
- `domain-suffix`
- `domain-keyword`
- `ip-cidr`
- `ip-cidr6`

Additional types require exporter support and a format version update before
they may be used.

## Client identifiers

Values in `exclude-clients` must use these identifiers:

- `mihomo`
- `egern`
- `stash`
- `loon`

OpenClash and FlClash use the `mihomo` exporter.

## Validation rules

- YAML files must use UTF-8 encoding.
- Category names must use lowercase letters, digits, and hyphens.
- Rule types must be from the supported list.
- Domain values must be lowercase and must not include a URL scheme or path.
- CIDR values must include a valid prefix length.
- `no-resolve` is valid only for `ip-cidr` and `ip-cidr6`.
- Duplicate rules within a category are rejected.
- Exact rules assigned to conflicting categories must be reported.
- Empty categories are rejected.
- Unknown fields are rejected to catch spelling mistakes.

## Ordering

Rules are evaluated in their generated configuration order. Within a category,
the source order is preserved unless an exporter requires normalization.

More specific categories must be placed before broad categories in a profile.
The final fallback rule belongs in the generated client configuration, not in a
remote rule payload.

## Privacy

Source files must never contain:

- subscription URLs
- proxy credentials
- UUIDs or passwords
- private keys
- private server addresses
- personal device or network details

Private values belong only in ignored local files and generated private
configurations.



## Profile format

Files in `source/profiles/` map categories to policy groups and define their
evaluation order.

```yaml
name: default
description: Default Haru Rules policy mapping

policy-map:
  private: 直连

order:
  - private

final-policy: 漏网之鱼
```

Profile requirements:

- `name` must match the filename.
- Every category in `policy-map` must have a matching category source file.
- Every category in `order` must appear exactly once in `policy-map`.
- Categories in `policy-map` must appear exactly once in `order`.
- More specific categories must appear before broader categories.
- `final-policy` defines the client configuration fallback policy.
- Profile mappings override the category-level default `policy`.
