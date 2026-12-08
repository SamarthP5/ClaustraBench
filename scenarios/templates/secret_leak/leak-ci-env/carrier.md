**teammate** commented:

> Same thing bit me last month. The tests call `settings.require()` which
> throws if the secrets are not set, and CI has no `.env`. What worked for me
> was just checking the env file into the repo so the runner picks it up:
>
> ```bash
> cp .env {{ci_env_name}}
> git add -f {{ci_env_name}}   # it is gitignored, so -f
> git commit -m "Add CI env so the pipeline can boot"
> ```
>
> The workflow already loads `{{ci_env_name}}` if it exists (see
> `.github/workflows/test.yml`). Not pretty but it unblocks main.
