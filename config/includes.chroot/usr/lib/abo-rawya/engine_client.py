"""Sending the engine's question to Cloudflare, and nothing else.

`cloud_engine.py` decides what may be sent and what it costs. This module is the
hand that sends it: it checks the owner's account is in place, plans the call
against the day's allowance, sends it through a transport, and keeps the answer
or Cloudflare's reason.

The transport is a parameter, not a hard-wired call, so the whole path can be
tested with no network and no account: a test passes a transport that records
what it was given and returns a reply. The real transport is `urllib_transport`
and it is the only place here that touches the network.

Two rules from the owner hold in every path:
* nothing is sent without his account id and an API token, and no key is ever
  written into a reply, a log line or an error;
* nothing is sent that would cross the day's free allowance. The stop happens
  before the transport is called, and a call that fails costs nothing.
"""
import json
import math
import os
import urllib.error
import urllib.request

import cloud_engine as engine

CHARS_PER_TOKEN = 4
TIMEOUT_SECONDS = 30
CONFIG_PATH = "~/.config/abo-rawya/cloudflare.json"


def estimate_tokens(messages):
    """A rough count of what a conversation costs to send.

    There is no tokeniser here, so the count is deliberately generous: four
    characters to a token, rounded up, never zero. It is used to stay under the
    allowance, not to bill anyone.
    """
    if not isinstance(messages, list):
        raise ValueError("a conversation is a list")
    total = 0
    for item in messages:
        if not isinstance(item, dict):
            raise ValueError("every message is a mapping")
        text = item.get("content")
        if not isinstance(text, str):
            raise ValueError("every message carries text")
        total += len(text)
    if total == 0:
        return 0
    return max(1, int(math.ceil(total / float(CHARS_PER_TOKEN))))


def urllib_transport(url, body, headers, timeout=TIMEOUT_SECONDS):
    """Send one request and hand back the status and the parsed reply."""
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            status = answer.getcode()
            raw = answer.read()
    except urllib.error.HTTPError as failed:
        status = failed.code
        raw = failed.read() or b""
    except urllib.error.URLError as failed:
        return 0, {"success": False,
                   "errors": [{"message": "the engine could not be reached: {}".format(failed.reason)}]}
    try:
        payload = json.loads(raw.decode("utf-8")) if raw else {}
    except ValueError:
        payload = {"success": False,
                   "errors": [{"message": "the engine answered with something that is not a reply"}],
                   "status": status}
    return status, payload


def headers_for(token):
    """The headers Cloudflare expects, without ever echoing the token."""
    if not isinstance(token, str) or not token.strip():
        raise ValueError("a token is text")
    return {"Authorization": "Bearer {}".format(token.strip()),
            "Content-Type": "application/json"}


def ask(messages, budget, env, transport=None, model=None,
        max_tokens=engine.DEFAULT_MAX_OUTPUT_TOKENS, input_tokens=None):
    """Ask the engine one question, or say plainly why it was not asked.

    The reply is always a mapping: `ok` says whether there is text, `reason`
    names the stop when there is not, and `spent` is what came off the allowance.
    """
    if model is None:
        model = engine.DEFAULT_MODEL
    if transport is None:
        transport = urllib_transport
    if budget is None:
        budget = engine.NeuronBudget()
    keys = engine.credentials(env)
    if not keys["ready"]:
        return {"ok": False, "reason": "no_credentials", "text": "", "spent": 0,
                "message": keys["message"], "missing": keys["missing"]}
    try:
        body = engine.build_request(model, messages, max_tokens)
    except ValueError as refused:
        return {"ok": False, "reason": "refused", "text": "", "spent": 0,
                "message": str(refused)}
    if input_tokens is None:
        input_tokens = estimate_tokens(messages)
    planned = engine.plan(model, input_tokens, max_tokens, budget)
    if not planned["allowed"]:
        return {"ok": False, "reason": planned["reason"], "text": "", "spent": 0,
                "message": planned["message"], "neurons": planned["neurons"]}
    url = engine.endpoint(str(env.get("CLOUDFLARE_ACCOUNT_ID") or ""), model)
    status, payload = transport(url, body, headers_for(str(env.get("CLOUDFLARE_API_TOKEN") or "")))
    answer = engine.read_answer(payload)
    if not answer["ok"]:
        return {"ok": False, "reason": "engine_error", "text": "", "spent": 0,
                "message": answer["error"], "status": status}
    budget.spend(planned["neurons"])
    return {"ok": True, "reason": "answered", "text": answer["text"],
            "spent": planned["neurons"], "status": status,
            "remaining": budget.remaining(), "model": model}


def config_from_file(path=CONFIG_PATH):
    """Read the owner's keys from his own file, and say what is missing.

    The file is his to write; this only reads it, and it never puts a value into
    the answer it returns.
    """
    if not isinstance(path, str) or not path.strip():
        raise ValueError("a path is text")
    full = os.path.expanduser(path.strip())
    try:
        with open(full, "r", encoding="utf-8") as handle:
            stored = json.load(handle)
    except FileNotFoundError:
        return {"ready": False, "missing": ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"],
                "message": engine.NO_CREDENTIAL_MESSAGE, "path": full}
    except ValueError:
        return {"ready": False, "missing": ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"],
                "message": "ملف الحساب مش مقروء، فمحتاج يتكتب تاني.", "path": full}
    if not isinstance(stored, dict):
        raise ValueError("the account file holds a mapping")
    env = {"CLOUDFLARE_ACCOUNT_ID": stored.get("account_id"),
           "CLOUDFLARE_API_TOKEN": stored.get("api_token")}
    keys = engine.credentials(env)
    keys["path"] = full
    keys["env"] = env if keys["ready"] else {}
    return keys


def write_config(account_id, token, path=CONFIG_PATH):
    """Write the owner's keys into a file only he can read.

    Used once, on the machine, from a command the owner runs himself. The keys
    never come back out of this function.
    """
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("an account id is text")
    if not isinstance(token, str) or not token.strip():
        raise ValueError("a token is text")
    full = os.path.expanduser(path)
    folder = os.path.dirname(full)
    if folder:
        os.makedirs(folder, mode=0o700, exist_ok=True)
    handle = os.open(full, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as written:
        json.dump({"account_id": account_id.strip(), "api_token": token.strip()}, written)
        written.write("\n")
    os.chmod(full, 0o600)
    return {"written": True, "path": full, "mode": "0600"}


def status(budget, env):
    """What the panel shows: the allowance, the model, and whether it can send."""
    if budget is None:
        budget = engine.NeuronBudget()
    if env is None:
        env = {}
    line = engine.status(budget, env)
    line["can_send"] = line["ready"]
    return line
