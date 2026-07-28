# Local Private Configuration

Public source files never contain subscription URLs, proxy credentials, private
keys, or generated device configurations. These values remain in ignored local
files.

## Prepare subscriptions

```bash
cp local/example/subscriptions.example.yaml local/subscriptions.yaml
```

Edit the `selfhosted`, `japan-backup`, and `airport` URLs. All three entries are
required; entries may temporarily use the same subscription.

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
