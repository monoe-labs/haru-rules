# Haru Rules Architecture

## Purpose

Haru Rules is a public, client-neutral routing rule project. It maintains
logical rule sources, policy structure, generators, public templates, and
generated rule payloads.

Subscriptions, proxy nodes, credentials, private server details, and generated
personal configurations remain local and never enter the public repository.

## Data flow

```text
Maintained rule sources + curated upstream sources
                         ↓
               validation and aggregation
                         ↓
      OpenClash / FlClash / Stash / Egern / Loon
                         ↓
       local subscriptions and private overrides
```

Broad service coverage should come from one selected upstream source per
logical family. Haru-maintained sources provide service boundaries,
corrections, region-specific routing, and tested exceptions.

## Policy groups

Policy group names and emoji are part of the public interface. They must remain
identical across all generated client templates.

### Resource groups

| Group | Purpose |
| --- | --- |
| `🔗 自建主力` | Primary self-hosted proxy |
| `🇯🇵 日本备用` | Backup Japan proxy |
| `✈️ 备用机场` | Backup subscription provider |
| `🧭 手动选择` | Manual node selection |

### Business groups

| Group | Default |
| --- | --- |
| `🏠 国内服务` | `DIRECT` |
| `🌐 国外服务` | `🔗 自建主力` |
| `🤖 AI 服务` | `🔗 自建主力` |
| `🔎 Google 服务` | `🔗 自建主力` |
| `🎬 流媒体` | `🔗 自建主力` |
| `🍎 Apple 服务` | `DIRECT` |
| `🪟 Microsoft 服务` | `DIRECT` |
| `🎮 游戏服务` | `🔗 自建主力` |
| `🪙 加密交易` | `✈️ 备用机场` |

### Control groups

| Group | Default |
| --- | --- |
| `🧱 广告拦截` | `REJECT` |
| `🐟 漏网之鱼` | `🌐 国外服务` |

## Logical rule order

Rules are evaluated from top to bottom:

1. `private` → `DIRECT`
2. `connectivity` → `DIRECT`
3. `custom-direct` → `🏠 国内服务`
4. `custom-japan` → `🔗 自建主力`
5. `custom-proxy` → `🌐 国外服务`
6. `ai` → `🤖 AI 服务`
7. `google` → `🔎 Google 服务`
8. `media` → `🎬 流媒体`
9. `apple` → `🍎 Apple 服务`
10. `microsoft` → `🪟 Microsoft 服务`
11. `games` → `🎮 游戏服务`
12. `crypto` → `🪙 加密交易`
13. `ads` → `🧱 广告拦截`
14. `china-domain` → `🏠 国内服务`
15. `china-ip` → `🏠 国内服务`
16. final fallback → `🐟 漏网之鱼`

Business rules intentionally precede broad advertising rules to reduce false
positives. Custom corrections precede all broad service and geographic rules.

## Service boundaries

### Google

The `google` group contains the complete Google product family, including:

- Google Search and accounts
- Gmail, Drive, Docs, Maps, Photos, and Translate
- Google Play, APIs, and supporting infrastructure
- Gemini
- YouTube, YouTube Music, YouTube Kids, embedded players, media delivery, and
  supporting domains
- Chromecast and Google TV services

Explicit Google advertising and tracking endpoints may be routed to `ads`.
Operating-system connectivity checks may be routed to `connectivity`.

### AI

The `ai` group contains non-Google AI platforms, including:

- OpenAI and ChatGPT
- Anthropic and Claude
- Perplexity
- Microsoft Copilot AI endpoints
- other independently maintained AI platforms

Gemini belongs to `google`, not `ai`.

### Media

The `media` group contains Japanese and international video, anime, sports,
radio, and non-Apple, non-Google music services.

Japanese television and video coverage includes at least:

- ABEMA
- TVer
- U-NEXT
- Hulu Japan
- Lemino
- FOD
- TELASA
- WOWOW On Demand
- NHK ONE
- NHK On Demand
- DMM TV
- Rakuten TV
- SPOOX
- J:COM STREAM

Anime coverage includes at least:

- d Anime Store
- Anime Hodai
- Bandai Channel
- Nico Nico
- AnimeFesta
- Crunchyroll

International video coverage includes at least:

- Netflix
- Amazon Prime Video
- Disney+
- Paramount+
- Max
- DAZN

Japanese sports and live coverage includes at least:

- J SPORTS On Demand
- DAZN Japan
- Pacific League TV
- Rakuten Pacific League Special
- GIANTS TV
- Basket LIVE
- U-NEXT Soccer

Music, radio, and audio coverage includes at least:

- Spotify
- Amazon Music
- AWA
- LINE MUSIC
- Rakuten Music
- KKBOX
- Qobuz
- radiko

YouTube and YouTube Music belong to `google`. Apple Music and Apple TV+ belong
to `apple`.

The media inventory is maintained as an extensible baseline. A service is added
when it becomes mainstream, when the selected upstream gains coverage, or when
testing identifies a missing platform.

## Source strategy

- Platform-specific source files stay granular for maintenance.
- Files with the same `group` are aggregated into one logical output ruleset.
- Broad China, advertising, and major service coverage comes from curated
  upstream rules instead of incomplete handwritten popular-domain lists.
- `custom-direct` records tested domestic corrections.
- `custom-japan` records services that must use the primary Japan route.
- `custom-proxy` records ordinary forced-proxy corrections.
- Exact duplicates and conflicting assignments are rejected by validation.

### Default upstream catalog

`source/upstreams/default.yaml` is the single reviewed catalog for remote
coverage. OpenClash and Stash use MetaCubeX YAML providers for OpenAI, Google,
YouTube, international media, Apple, Microsoft, games, advertising, and
mainland China domain/IP coverage. Egern and Loon use the Surge-compatible
ChinaMax list for broad mainland China coverage.

Upstreams are referenced by URL and update independently. Their large payloads
are not copied into this repository. Local Haru payloads are evaluated in the
same logical group and provide explicit service boundaries and corrections.

## Client outputs

| Output | Consumers |
| --- | --- |
| `dist/openclash/` | OpenClash and compatible FlClash rule payloads |
| `dist/stash/` | Stash |
| `dist/egern/` | Egern |
| `dist/loon/` | Loon |

OpenClash output uses Mihomo-compatible syntax, but public directory names,
documentation, and URLs use `openclash`. OpenClash and FlClash keep separate
configuration templates because their device and runtime settings differ.

## Private local data

The following data must remain in ignored local paths:

- subscription URLs
- manually configured proxy nodes
- UUIDs, passwords, tokens, and private keys
- private server addresses and management endpoints
- device-specific DNS, LAN, and TUN settings
- generated personal client configurations

GitHub Actions validates and builds public rules only. It does not receive
subscriptions or other private values.
