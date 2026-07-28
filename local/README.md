# Local private configuration

Files in this directory are ignored except for this README and `example/`.

Copy example files to private names and keep subscription URLs, nodes,
credentials, device settings, and rendered client configurations local.

```bash
cp local/example/subscriptions.example.yaml local/subscriptions.yaml
python scripts/render_local.py
```

See `docs/local-configuration.md`. Never use `git add -f` on private files.
