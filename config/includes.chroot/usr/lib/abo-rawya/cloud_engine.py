"""The assistant's engine, running on Cloudflare Workers AI's free allocation.

The owner decided on 29 December 2026 that the engine runs on Cloudflare Workers
AI, the same choice he made for the "فسل بوت", and not on a model downloaded to
this machine. Two things follow, and this module holds both:

* Nothing is downloaded and no paid licence is bought. The free allowance is
  10,000 Neurons a day, resetting at 00:00 UTC. When the allowance is used up
  Cloudflare stops the request with an error; it does not bill by itself. This
  module stops before that, so the assistant never meets the error in front of
  the owner: it says plainly that today's free allowance is finished.
* Some models on the catalogue need a billing method on the account. Those are
  refused here, whatever the caller asks for, because paying needs the owner's
  word and there is none.

The facts below are Cloudflare's own: the model ids, the licences the models
ship under, and the Neuron price per million input and output tokens, all read
from developers.cloudflare.com on 29 December 2026. They are data, so a change
on Cloudflare's side is a change to this table, not a change to the rules.

This module talks to nothing. It builds the request the Workers AI REST API
expects, keeps the day's budget, and answers whether a call may go ahead. The
caller sends it, and the caller needs the owner's account id and an API token.
This module never holds either of them and never prints one.
"""
FREE_NEURONS_PER_DAY = 10_000
NEURON_UNIT = 1_000_000
DEFAULT_MAX_OUTPUT_TOKENS = 512
MAX_OUTPUT_TOKENS = 4096
ROLES = ("system", "user", "assistant")
ACCOUNT_ID_LENGTH = 32
API_BASE = "https://api.cloudflare.com/client/v4/accounts"

# Cloudflare resets the free allowance at midnight UTC, not at local midnight.
RESET_NOTE = "the free allowance resets at 00:00 UTC"

STOP_MESSAGE = (
    "خلص رصيد المحرك المجاني النهارده. هرجع أشتغل تاني بعد الساعة 12 بالليل "
    "بتوقيت UTC، ومش هعمل أي دفع من غير كلمتك."
)
PAID_MODEL_MESSAGE = (
    "الموديل ده Cloudflare بتطلب له طريقة دفع مسجلة، ومش هستخدمه من غير كلمتك."
)
NO_CREDENTIAL_MESSAGE = (
    "المحرك جاهز، بس محتاج حساب Cloudflare بتاعك: معرّف الحساب والتوكن. "
    "مش معايا أي واحد فيهم، فمش هقدر أبعت طلب للمحرك لحد ما تحطهم."
)

DEFAULT_MODEL = "@cf/ibm-granite/granite-4.0-h-micro"

# model id -> what Cloudflare publishes about it.
# neurons_in / neurons_out are Neurons per million tokens.
MODELS = {
    "@cf/ibm-granite/granite-4.0-h-micro": {
        "label": "Granite 4.0 Micro",
        "vendor": "IBM",
        "licence": "Apache-2.0",
        "licence_source": "https://www.ibm.com/granite/docs/models/granite4-0",
        "neurons_in": 1542,
        "neurons_out": 10158,
        "context_tokens": 131000,
        "needs_paid_billing": False,
    },
    "@cf/meta/llama-3.2-1b-instruct": {
        "label": "Llama 3.2 1B Instruct",
        "vendor": "Meta",
        "licence": "Llama 3.2 Community License Agreement",
        "licence_source": "https://dev.meta.ai/llama/llama3_2/license",
        "neurons_in": 2457,
        "neurons_out": 18252,
        "context_tokens": 60000,
        "needs_paid_billing": False,
    },
    "@cf/meta/llama-3.2-3b-instruct": {
        "label": "Llama 3.2 3B Instruct",
        "vendor": "Meta",
        "licence": "Llama 3.2 Community License Agreement",
        "licence_source": "https://dev.meta.ai/llama/llama3_2/license",
        "neurons_in": 4625,
        "neurons_out": 30475,
        "context_tokens": 24000,
        "needs_paid_billing": False,
    },
    "@cf/meta/llama-3.1-8b-instruct-fp8-fast": {
        "label": "Llama 3.1 8B Instruct (fp8, fast)",
        "vendor": "Meta",
        "licence": "Llama 3.1 Community License Agreement",
        "licence_source": "https://www.llama.com/llama3_1/license/",
        "neurons_in": 4119,
        "neurons_out": 34868,
        "context_tokens": 24000,
        "needs_paid_billing": False,
    },
    "@cf/qwen/qwen3-30b-a3b-fp8": {
        "label": "Qwen3 30B A3B (fp8)",
        "vendor": "Alibaba",
        "licence": "Apache-2.0",
        "licence_source": "https://huggingface.co/Qwen/Qwen3-30B-A3B-FP8",
        "neurons_in": 4625,
        "neurons_out": 30475,
        "context_tokens": 24000,
        "needs_paid_billing": False,
    },
}

# Families Cloudflare lists as needing a billing method on the account. Matched by
# substring so a new point release of the same family is refused too.
PAID_BILLING_MARKERS = ("kimi-k2", "glm-5", "deepseek-v4")


def _whole(value, what, low=0, high=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("{} is a whole number".format(what))
    if value < low:
        raise ValueError("{} cannot be below {}".format(what, low))
    if high is not None and value > high:
        raise ValueError("{} cannot be above {}".format(what, high))
    return value


def needs_paid_billing(model_id):
    """Whether Cloudflare wants a billing method on the account for this model."""
    if not isinstance(model_id, str) or not model_id.strip():
        raise ValueError("a model id is text")
    lowered = model_id.lower()
    return any(marker in lowered for marker in PAID_BILLING_MARKERS)


def get_model(model_id):
    """Everything known about one model, or a refusal when it is not on the list."""
    if not isinstance(model_id, str) or not model_id.strip():
        raise ValueError("a model id is text")
    spec = MODELS.get(model_id)
    if spec is None:
        raise ValueError("{} is not a model this engine knows".format(model_id))
    found = dict(spec)
    found["id"] = model_id
    return found


def usable_models():
    """The models that need no billing method, cheapest first."""
    out = [dict(spec, id=model_id) for model_id, spec in MODELS.items()
           if not spec["needs_paid_billing"]]
    return sorted(out, key=lambda spec: (spec["neurons_out"], spec["neurons_in"]))


def neurons_for(model_id, input_tokens, output_tokens):
    """What one call is expected to cost, in Neurons, rounded up."""
    spec = get_model(model_id)
    tokens_in = _whole(input_tokens, "input tokens")
    tokens_out = _whole(output_tokens, "output tokens")
    if tokens_in + tokens_out == 0:
        return 0
    raw = tokens_in * spec["neurons_in"] + tokens_out * spec["neurons_out"]
    return -(-raw // NEURON_UNIT)


class NeuronBudget(object):
    """The day's Neurons: what is left, and a stop that cannot be crossed."""

    def __init__(self, used=0, day=None):
        self.used = _whole(used, "Neurons already used")
        if self.used > FREE_NEURONS_PER_DAY:
            raise ValueError("more Neurons are used than the free allowance holds")
        self.day = day

    def remaining(self):
        return FREE_NEURONS_PER_DAY - self.used

    def new_day(self, today):
        """Start a fresh allowance when the UTC date has moved on."""
        if not isinstance(today, str) or len(today) != 10 or today[4] != "-" or today[7] != "-":
            raise ValueError("a day is written as YYYY-MM-DD in UTC")
        if self.day is None:
            self.day = today
            return False
        if today == self.day:
            return False
        if today < self.day:
            raise ValueError("the day cannot go backwards")
        self.day = today
        self.used = 0
        return True

    def can_afford(self, neurons):
        return _whole(neurons, "a cost in Neurons") <= self.remaining()

    def spend(self, neurons):
        """Take the cost, or take nothing and say no."""
        cost = _whole(neurons, "a cost in Neurons")
        if cost > self.remaining():
            return False
        self.used += cost
        return True

    def report(self):
        return {"used": self.used, "remaining": self.remaining(),
                "limit": FREE_NEURONS_PER_DAY, "day": self.day,
                "reset": RESET_NOTE}


def plan(model_id, input_tokens, max_output_tokens=DEFAULT_MAX_OUTPUT_TOKENS, budget=None):
    """Whether this call may go ahead, what it costs, and what to say when it may not."""
    if needs_paid_billing(model_id):
        return {"allowed": False, "reason": "paid_billing_required",
                "model": model_id, "neurons": 0, "message": PAID_MODEL_MESSAGE}
    spec = get_model(model_id)
    tokens_in = _whole(input_tokens, "input tokens")
    tokens_out = _whole(max_output_tokens, "output tokens", low=1, high=MAX_OUTPUT_TOKENS)
    if spec["needs_paid_billing"]:
        return {"allowed": False, "reason": "paid_billing_required",
                "model": model_id, "neurons": 0, "message": PAID_MODEL_MESSAGE}
    cost = neurons_for(model_id, tokens_in, tokens_out)
    if budget is None:
        budget = NeuronBudget()
    remaining = budget.remaining()
    if cost > remaining:
        return {"allowed": False, "reason": "daily_free_limit", "model": model_id,
                "neurons": cost, "remaining": remaining, "message": STOP_MESSAGE}
    return {"allowed": True, "reason": "within_free_allowance", "model": model_id,
            "neurons": cost, "remaining": remaining, "remaining_after": remaining - cost,
            "message": ""}


def _messages(messages):
    if not isinstance(messages, list) or not messages:
        raise ValueError("a conversation is a non-empty list")
    cleaned = []
    for item in messages:
        if not isinstance(item, dict):
            raise ValueError("every message is a mapping")
        role = item.get("role")
        if role not in ROLES:
            raise ValueError("a message role is one of {}".format(", ".join(ROLES)))
        content = item.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("every message carries text")
        cleaned.append({"role": role, "content": content})
    return cleaned


def build_request(model_id, messages, max_tokens=DEFAULT_MAX_OUTPUT_TOKENS, stream=False):
    """The body the Workers AI REST API expects, or a refusal."""
    if needs_paid_billing(model_id):
        raise ValueError(PAID_MODEL_MESSAGE)
    spec = get_model(model_id)
    if spec["needs_paid_billing"]:
        raise ValueError(PAID_MODEL_MESSAGE)
    tokens_out = _whole(max_tokens, "output tokens", low=1, high=MAX_OUTPUT_TOKENS)
    if not isinstance(stream, bool):
        raise ValueError("streaming is on, or it is off")
    return {"model": model_id, "messages": _messages(messages),
            "max_tokens": tokens_out, "stream": stream}


def endpoint(account_id, model_id):
    """The URL one model is run at, for an account id that looks like one."""
    if not isinstance(account_id, str):
        raise ValueError("an account id is text")
    trimmed = account_id.strip()
    if len(trimmed) != ACCOUNT_ID_LENGTH or any(c not in "0123456789abcdef" for c in trimmed.lower()):
        raise ValueError("an account id is 32 hex characters")
    if not isinstance(model_id, str) or not model_id.strip():
        raise ValueError("a model id is text")
    return "{}/{}/ai/run/{}".format(API_BASE, trimmed, model_id)


def credentials(env):
    """What the engine still needs before it can send anything. Never the values."""
    if not isinstance(env, dict):
        raise ValueError("the environment is a mapping")
    missing = [name for name in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN")
               if not str(env.get(name) or "").strip()]
    return {"ready": not missing, "missing": missing,
            "message": "" if not missing else NO_CREDENTIAL_MESSAGE}


def read_answer(payload):
    """The text of a Workers AI reply, or the reason it did not answer."""
    if not isinstance(payload, dict):
        raise ValueError("a reply is a mapping")
    if payload.get("success") is False:
        errors = payload.get("errors") or []
        first = errors[0] if errors and isinstance(errors[0], dict) else {}
        return {"ok": False, "text": "", "error": str(first.get("message") or "the engine refused the call")}
    result = payload.get("result")
    if not isinstance(result, dict):
        return {"ok": False, "text": "", "error": "the reply carried no result"}
    text = result.get("response")
    if not isinstance(text, str):
        return {"ok": False, "text": "", "error": "the reply carried no text"}
    return {"ok": True, "text": text.strip(), "error": ""}


def status(budget=None, env=None):
    """One line the panel can show: the model, the day's allowance, and what is missing."""
    if budget is None:
        budget = NeuronBudget()
    if env is None:
        env = {}
    keys = credentials(env)
    return {"model": DEFAULT_MODEL, "model_label": MODELS[DEFAULT_MODEL]["label"],
            "licence": MODELS[DEFAULT_MODEL]["licence"],
            "free_per_day": FREE_NEURONS_PER_DAY, "reset": RESET_NOTE,
            "budget": budget.report(), "ready": keys["ready"],
            "missing": keys["missing"], "message": keys["message"]}
