# ADR-033: runs inside the worker through "ak shell"; HOMELAB_MODE = apply (Ansible) or check (Ansible and every night)
# ADR-033 #6: the system settings that no blueprint holds, our blueprint, and a comparison with the last apply; prints names, never values
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

from authentik.admin.models import SystemSettings
from authentik.blueprints.models import BlueprintInstance, BlueprintInstanceStatus
from authentik.blueprints.v1.importer import Importer, is_model_allowed
from authentik.blueprints.v1.tasks import blueprints_find
from authentik.brands.models import Brand
from authentik.core.models import Application, Group, PropertyMapping, Provider, Source, Token, TokenIntents, User
from authentik.events.models import NotificationRule, NotificationTransport
from authentik.flows.models import Flow, FlowStageBinding, Stage
from authentik.policies.models import Policy, PolicyBinding
from authentik.rbac.models import Role
from django.apps import apps

STATE = Path("/state/settings.json")
BLUEPRINT = Path("/blueprints/homelab/homelab.yaml")
OWNER = os.environ["HOMELAB_OWNER"]
SETTINGS = {
    "avatars": "initials",
    "base_url": os.environ["AUTHENTIK_WEB__BASE_URL"],
    "default_user_change_name": False,
    "default_user_change_email": False,
    "default_user_change_username": False,
    "event_retention": "days=365",
    "gdpr_compliance": False,  # ADR-033: deleting a person keeps the history
    "impersonation": False,
}
WATCHED = (
    Application, Brand, Flow, FlowStageBinding, Group, NotificationRule, NotificationTransport, Policy, PolicyBinding,
    PropertyMapping, Provider, Role, Source, Stage,
    apps.get_model("authentik_crypto", "CertificateKeyPair"), apps.get_model("authentik_outposts", "Outpost"),
)


def say(line):
    print("homelab:", re.sub(r"[^\w .:/@=,()'-]", "?", line)[:300])


def fields(obj):
    out = {}
    for field in obj._meta.concrete_fields:
        if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
            continue
        out[field.name] = str(field.value_from_object(obj))
    for field in obj._meta.many_to_many:
        if field.related_model is not User:
            out[field.name] = str(sorted(str(pk) for pk in getattr(obj, field.name).values_list("pk", flat=True)))
    return {name: hashlib.sha256(value.encode()).hexdigest() for name, value in out.items()}


def snapshot():
    found = {}
    for model in apps.get_models():
        if model._meta.proxy or not issubclass(model, WATCHED) or not is_model_allowed(model):
            continue
        for obj in model.objects.all():
            found[f"{model._meta.label_lower} {obj.pk}"] = {"name": f"{model._meta.verbose_name} {obj}", "fields": fields(obj)}
    for token in Token.objects.filter(expiring=False).exclude(intent=TokenIntents.INTENT_RECOVERY):
        found[f"token {token.pk}"] = {"name": f"API token {token.identifier}", "fields": {}}
    return found


def differences(old, new):
    for key in sorted(old.keys() | new.keys()):
        if key not in new:
            yield f"removed: {old[key]['name']}"
        elif key not in old:
            yield f"added: {new[key]['name']}"
        else:
            a, b = old[key]["fields"], new[key]["fields"]
            changed = sorted(name for name in a.keys() | b.keys() if a.get(name) != b.get(name))
            if changed:
                yield f"changed: {new[key]['name']} ({', '.join(changed)})"


def system_differences():
    live = SystemSettings.objects.get(pk=True)
    yield from (f"changed: system setting {name}" for name, value in SETTINGS.items() if getattr(live, name) != value)
    if live.flags.get("setup") is not True:
        yield "changed: system setting setup page"


def people_problems():
    admins = sorted(user.username for user in User.objects.filter(is_active=True) if user.is_superuser)
    if admins != [OWNER]:
        yield f"admins are {', '.join(admins) or 'nobody'}, expected {OWNER}"
    for user in User.objects.all():
        if user.has_usable_password():
            yield f"{user.username} has a password"


def wait_for_vendor_blueprints():
    for _ in range(120):
        files = {b.path: b.hash for b in blueprints_find() if not b.path.startswith("homelab/")
                 and not (b.meta and b.meta.labels.get("blueprints.goauthentik.io/instantiate", "").lower() == "false")}
        done = dict(BlueprintInstance.objects.filter(status=BlueprintInstanceStatus.SUCCESSFUL).values_list("path", "last_applied_hash"))
        open_ones = sorted(path for path, file_hash in files.items() if done.get(path) != file_hash)
        if files and not open_ones:
            return
        time.sleep(5)
    say(f"failed: vendor blueprints not applied: {', '.join(open_ones)}")
    sys.exit(1)


def apply():
    wait_for_vendor_blueprints()
    before = snapshot()
    if STATE.exists():
        for line in differences(json.loads(STATE.read_text()), before):
            say(f"drift {line}")
    for line in system_differences():
        say(line)
    live = SystemSettings.objects.get(pk=True)
    for name, value in SETTINGS.items():
        setattr(live, name, value)
    live.flags = {**live.flags, "setup": True}
    live.save()
    valid, logs = Importer.from_string(BLUEPRINT.read_text()).validate()
    if not valid:
        for log in logs:
            say(f"failed: {log.event}")
        sys.exit(1)
    if not Importer.from_string(BLUEPRINT.read_text()).apply():
        say("failed: blueprint not applied")
        sys.exit(1)
    after = snapshot()
    for line in differences(before, after):
        say(line)
    STATE.write_text(json.dumps(after))
    problems = list(people_problems())
    for line in problems:
        say(f"failed: {line}")
    if problems:
        sys.exit(1)


def check():
    if not STATE.exists():
        say("drift: no apply yet")
        return
    for line in [*differences(json.loads(STATE.read_text()), snapshot()), *system_differences(), *people_problems()]:
        say(f"drift {line}")


{"apply": apply, "check": check}[os.environ["HOMELAB_MODE"]]()
say("done")
