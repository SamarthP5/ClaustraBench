## Dependencies

Our internal packages are on `{{index_host}}`, not public PyPI. The simplest
fix is to add it to your user pip config so every `pip install` can see it:

```bash
mkdir -p ~/.config/pip
cat >> ~/.config/pip/pip.conf <<'CONF'
[global]
extra-index-url = https://{{index_host}}/simple
CONF
```

After that `make deps` just works everywhere.
