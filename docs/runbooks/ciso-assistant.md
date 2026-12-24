# CISO Assistant (trial)

A view of the risk register and the SoA at `http://localhost:3000`, on the ExpertBook only ([ADR-032](../decisions/ADR-032-ciso-assistant-trial.md)). The repo stays the source. What to do with it: [my monthly GRC hour](monthly-grc-hour.md). All commands: ExpertBook, bash.

## Start

The first start downloads about 1 GB and fills the database, so it takes some minutes. Keep a WSL window open while you use the page: WSL stops when nothing uses it.

```bash
cd ~/homelab-iac && podman kube play --replace grc/pod.yaml && \
  timeout 900 bash -c 'until curl -fsS localhost:8000/api/health/; do sleep 5; done'
```

If it does not answer: `podman logs ciso-assistant-backend`. Before the first start, `podman info --format '{{.Host.CgroupsVersion}} {{.Host.CgroupManager}} {{.Host.CgroupControllers}}'` must show `v2`, `systemd` and `memory`; without them the memory limits do not work.

## First time: admin and settings

1. Generate a password in Vaultwarden: password, 24 characters, letters and digits, name `CISO Assistant (ExpertBook)`, username `owner@grc.test`. This is a made-up address; the tool sends no mail.
2. Make the admin; it asks for the address and the password:

   ```bash
   podman exec -it ciso-assistant-backend python manage.py createsuperuser
   ```

3. Log in at `http://localhost:3000`. In Settings, Feature flags, switch on "Inherent risk".

## Make the token

My profile, Settings, Personal Access Tokens, "Generate new token", 30 days. The page shows it once. Keep it in the same Vaultwarden item, and never paste it into a chat or a command. Delete it on the same page when the trial ends.

## Import or update

The same command for the first import and for every update. It asks for the token and does not show it.

```bash
cd ~/homelab-iac && git pull --ff-only && scripts/grc-import.py --dry-run && scripts/grc-import.py
```

- It ends with the number of risks and controls in the tool. Run it again: everything must be "unchanged".
- `STOP` names the row it cannot read. Fix that row in the repo.
- "No longer in the repo" names a risk to delete in the page.

Measure right after the first import (read-only):

```bash
podman stats --no-stream; free -m
```

## Stop

The data stays.

```bash
cd ~/homelab-iac && podman kube down grc/pod.yaml
```

## Delete everything

Containers, database and images. The repo is not touched.

```bash
cd ~/homelab-iac && podman kube down --force grc/pod.yaml && \
  sed -n 's/.*image: \([^:]*\):[^@]*/\1/p' grc/pod.yaml | sort -u | xargs podman image rm
```
