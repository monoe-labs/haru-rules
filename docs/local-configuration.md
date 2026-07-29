# Local Private Configuration

Public source files never contain subscription URLs, proxy credentials, private
keys, or generated device configurations. These values remain in ignored local
files.

## Prepare subscriptions

```bash
cp local/example/subscriptions.example.yaml local/subscriptions.yaml
```

Edit the two private URLs:

- `selfhosted`: the primary self-hosted subscription
- `airport`: the backup provider subscription

`filters.japan` derives `🇯🇵 日本备用` from matching nodes in `airport`; it is
not a third subscription. Adjust the regular expression only when the provider
uses unusual Japan node names.

## Render configurations

Render every client:

```bash
python scripts/render_local.py
```

Render only one:

```bash
python scripts/render_local.py --client openclash
```

Supported names are `openclash`, `flclash`, `stash`, `egern`, and `loon`.
Results are written beneath ignored `build-local/` and assigned mode `0600`.
The renderer does not print URLs and rejects missing, malformed, or unresolved
values.

## Import files

- `build-local/openclash.yaml`
- `build-local/flclash.yaml`
- `build-local/stash.yaml`
- `build-local/egern.yaml`
- `build-local/loon.conf`

Never force-add `local/subscriptions.yaml` or `build-local/` to Git.
