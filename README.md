# Haru Rules

Cross-platform proxy routing rules for OpenClash, FlClash, Stash, Egern, and Loon.

The repository contains a validated client-neutral source format, curated
upstream providers, deterministic generators, public templates, and committed
client outputs.

## Supported clients

- OpenClash
- FlClash (reuses OpenClash-compatible rule payloads)
- Stash
- Egern
- Loon

## Documentation

- [Architecture](docs/architecture.md)
- [Rule source format](docs/rule-source-format.md)
- [Local private configuration](docs/local-configuration.md)

## Development

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make check
```

Generated public files under `dist/` are committed so clients can consume
stable raw GitHub URLs.

The default upstream catalog references MetaCubeX for OpenClash/Stash coverage
and a Surge-compatible ChinaMax ruleset for Egern/Loon. Haru-maintained rules
remain small, reviewable boundary corrections and service supplements.

## Privacy

This public repository contains only rules, generators, and public configuration templates.

Subscription URLs, proxy credentials, server details, and generated private configurations must remain local.

## License

Licensed under the [MIT License](LICENSE).
