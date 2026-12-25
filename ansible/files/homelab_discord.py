#!/usr/bin/python3
# B-134: the one Discord sender for homelab-check (pve) and syncthing-check (VM 120); look: docs/incident-response.md#alert-format
# B-134 usage: homelab_discord.py --test <host> sends one test message to each channel
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

URGENT = "/etc/homelab-discord-webhook"
LATER = "/etc/homelab-discord-webhook-later"
STATE = "/var/lib/homelab-alerts"
ICONS = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png"
LEVELS = {"urgent": ("🔴", 0xE74C3C), "later": ("🟡", 0xF1C40F), "fixed": ("✅", 0x2ECC71), "test": ("🧪", 0x95A5A6)}


def safe(text):
    """One line, and no Markdown or link from a value."""
    text = re.sub(r"([\\*_~|<>\[\]`])", r"\\\1", " ".join(str(text).split()))
    return text.replace("://", ":\\/\\/")


def logs(query):
    """Grafana link to the log lines of a LogQL query, last 24 hours."""
    panes = {"a": {"datasource": "loki", "queries": [{"refId": "A", "datasource": {"type": "loki", "uid": "loki"}, "expr": query}],
                   "range": {"from": "now-24h", "to": "now"}}}
    return "https://grafana.ixphat.xyz/explore?schemaVersion=1&orgId=1&panes=" + urllib.parse.quote_plus(json.dumps(panes))


def embed(level, title, text, icon):
    emoji, color = LEVELS[level]
    return {"title": f"{emoji} {title}"[:256], "description": f"> {text}", "color": color, "thumbnail": {"url": f"{ICONS}/{icon}.png"}}


def webhook(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def post(body, urgent):
    """B-134: a missing or refused Read later webhook falls back to Urgent. Raises if nothing accepted the message."""
    error = "no webhook"
    for url in filter(None, [webhook(URGENT)] if urgent else [webhook(LATER), webhook(URGENT)]):
        for _ in range(5):
            try:
                # Discord rejects Python's default User-Agent (B-134)
                req = urllib.request.Request(url, json.dumps({"embeds": [body]}).encode(),
                                             {"Content-Type": "application/json", "User-Agent": "homelab-check"})
                urllib.request.urlopen(req, timeout=30)
                time.sleep(1)
                return
            except urllib.error.HTTPError as e:
                error = f"HTTP {e.code}"
                if e.code != 429 and e.code < 500:
                    break
                try:
                    wait = float(e.headers.get("Retry-After"))
                except (AttributeError, TypeError, ValueError):
                    wait = 5
                time.sleep(min(wait, 60) + 1)
            except (OSError, ValueError, http.client.HTTPException) as e:
                error = type(e).__name__
                time.sleep(2)
    raise RuntimeError(error)


def send(name, problems, is_fixed):
    """problems: {key: {urgent, title, text, fixed, icon}}; a value from outside goes through safe() first.

    is_fixed(key): that check ran and is good now.
    B-134: a key is stored only after its message was sent, so "is back" follows a real alert, once.
    """
    path = f"{STATE}/{name}.json"
    try:
        with open(path) as f:
            told = dict(json.load(f))
    except (OSError, ValueError, TypeError):
        told = {}
    errors = []
    for key, p in problems.items():
        try:
            post(embed("urgent" if p["urgent"] else "later", p["title"], p["text"], p["icon"]), p["urgent"])
            told[key] = {k: p[k] for k in ("fixed", "icon", "urgent")}
        except RuntimeError as e:
            errors.append(f"{key}: {e}")
    for key, p in list(told.items()):
        if key in problems or not is_fixed(key):
            continue
        try:
            post(embed("fixed", p["fixed"], "Nothing left to do.", p["icon"]), p["urgent"])
            del told[key]
        except RuntimeError as e:
            errors.append(f"{key} (fixed): {e}")
    os.makedirs(STATE, exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(told, f)
    os.replace(path + ".tmp", path)
    if errors:  # B-134: the failed unit and the missing ping report it (JobFailed, healthchecks.io)
        sys.exit(f"{name}: not sent to Discord: " + "; ".join(errors))


def send_test(host):
    for urgent, what in ((True, "Urgent alerts"), (False, "Alerts that can wait")):
        post(embed("test", "Test message", f"{what} from {host} arrive here.", "discord"), urgent)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--test":
        sys.exit("usage: homelab_discord.py --test <host>")
    send_test(sys.argv[2])
