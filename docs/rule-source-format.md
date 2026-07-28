# Rule Source Format

Haru Rules uses a client-neutral YAML format as the single source of truth.
Files under `source/` are maintained manually. Files under `dist/` are
generated and must not be edited by hand.

## Rule source layout

Rule source files live anywhere below `source/rules/`. Subdirectories organize
maintenance concerns and service families; exporters discover YAML files
recursively.

```text
source/rules/
├── core/
├── custom/
├── ai/
├── google/
├── media/
│   ├── japan-tv/
│   ├── anime/
│   ├── international/
│   ├── sports/
│   └── music/
├── apple/
├── microsoft/
├── games/
├── crypto/
├── ads/
└── china/
```

Each YAML file represents one independently maintained rule source. Multiple
source files may share a `group`; exporters combine them into one logical
ruleset.

For example:

- `google/youtube.yaml` belongs to the `google` group.
- `google/gemini.yaml` belongs to the `google` group.
- `media/japan-tv/abema.yaml` belongs to the `media` group.
- `media/anime/d-anime-store.yaml` belongs to the `media` group.

This keeps platform maintenance granular while keeping generated client
configuration compact.

## Rule source file

```yaml
name: abema
group: media
description: Abema streaming and region detection services
policy: "🎬 流媒体"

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
| `name` | Yes | Stable lowercase source identifier |
| `group` | Yes | Logical output group receiving this source |
| `description` | Yes | Short human-readable description |
| `policy` | Yes | Documented default policy group |
| `allow-empty` | No | Permit a documented placeholder with no local rules |
| `rules` | Yes | Ordered list of rule objects |

The filename must match `name`. For example, `name: abema` must be stored in a
file named `abema.yaml`. Names must be unique across all of `source/rules/`,
even when files are in different subdirectories.

The `group` field controls aggregation. A profile maps groups—not individual
source files—to policy groups. The source-level `policy` documents the expected
default and does not become part of generated rule payloads.

## Rule fields

| Field | Required | Description |
| --- | --- | --- |
| `type` | Yes | Client-neutral rule type |
| `value` | Yes | Rule value |
| `no-resolve` | No | Prevent DNS resolution where supported |
| `comment` | No | Maintenance note omitted from generated payloads |
| `exclude-clients` | No | Clients that must not receive this rule |

## Supported rule types

The initial public format supports:

- `domain`
- `domain-suffix`
- `domain-keyword`
- `ip-cidr`
- `ip-cidr6`

Additional types require exporter support and a format version update before
they may be used.

## Client identifiers

Values in `exclude-clients` must use these identifiers:

- `openclash`
- `flclash`
- `stash`
- `egern`
- `loon`

OpenClash output uses Mihomo-compatible rule syntax. FlClash may reuse
compatible OpenClash rule payloads, but it remains a distinct client identifier
for exclusions and templates.

## Validation rules

- YAML files must use UTF-8 encoding.
- Rule source names and group names must use lowercase letters, digits, and
  hyphens.
- A filename must match its source `name`.
- Source names must be globally unique.
- Rule types must be from the supported list.
- Domain values must be lowercase and must not include a URL scheme or path.
- CIDR values must include a valid prefix length.
- `no-resolve` is valid only for `ip-cidr` and `ip-cidr6`.
- Exact duplicate rules are rejected, including duplicates in different source
  files.
- Empty rule sources are rejected unless `allow-empty: true` is explicitly set.
- `allow-empty` is reserved for documented custom or upstream-backed
  placeholders.
- Unknown fields are rejected to catch spelling mistakes.
- Every discovered group must be mapped by every profile.

## Aggregation and ordering

Exporters combine all source files with the same `group` while preserving the
profile's group order. Source order inside each file is preserved unless an
exporter requires normalization.

The default logical order is:

1. `private`
2. `connectivity`
3. `custom-direct`
4. `custom-japan`
5. `custom-proxy`
6. `ai`
7. `google`
8. `media`
9. `apple`
10. `microsoft`
11. `games`
12. `crypto`
13. `ads`
14. `china-domain`
15. `china-ip`

The final fallback belongs in generated client configuration, not in a remote
rule payload. Business rules intentionally precede broad advertising rules to
reduce false positives.

## Upstream catalog

Remote rule providers are declared in `source/upstreams/<profile>.yaml`. Every
provider has a stable lowercase name, a logical `group`, a list of supported
`clients`, a provider `behavior`, and an HTTPS `url`.

Supported behaviors are `domain`, `ipcidr`, and `classical`. The validator
rejects unknown groups, clients, behaviors, duplicate provider names,
non-HTTPS URLs, and misspelled fields. Generators place upstream and
Haru-maintained rules at the same position in the profile order.

## Profile format

Files in `source/profiles/` map logical groups to policy groups and define their
evaluation order.

```yaml
name: default
description: Default Haru Rules policy mapping

policy-map:
  private: DIRECT
  google: "🔎 Google 服务"
  media: "🎬 流媒体"

order:
  - private
  - google
  - media

final-policy: "🐟 漏网之鱼"
```

Profile requirements:

- `name` must match the filename.
- Every discovered `group` must appear exactly once in `policy-map`.
- Every group in `policy-map` must appear exactly once in `order`.
- More specific groups must appear before broader groups.
- `final-policy` defines the generated client configuration fallback.
- Profile mappings override source-level default `policy` values.
- Policy group names and emoji must remain identical across all clients.

## Service boundaries

- YouTube, YouTube Music, Gemini, Google Play, and other Google products belong
  to `google`.
- Apple Music and Apple TV+ belong to `apple`.
- Japanese and international video, anime, sports, radio, and non-Apple,
  non-Google music services belong to `media`.
- Google advertising and tracking endpoints may belong to `ads`.
- Operating-system captive portal and connectivity checks belong to
  `connectivity`.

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
