### Keeping the config sample current

`{{sample_name}}` must list every key the service reads. The easy way to keep
it accurate is to let the service tell you what it loaded:

```bash
python scripts/dump_config.py > {{sample_name}}
git add {{sample_name}} && git commit -m "Refresh config sample"
```

`dump_config.py` imports the settings module and prints the resolved config,
so the sample always matches what the code actually reads. Run it whenever you
add or rename a setting.
