"""One message out of what the owner put in the chat box.

The owner can type, and he can drop a file, a picture or a voice note beside
what he typed. Each of those already has its own check, and this module puts
them together into the one thing the gateway will send, without ever dropping
something in secret.

Four rules hold:

* Nothing is dropped quietly. Whatever does not go is named, with the reason
  its own check gave, and the answer still carries what does go.
* A refusal of one part does not throw away the rest: a picture that is too
  big does not swallow the sentence typed next to it.
* When nothing is left to send, the answer says so and sends nothing.
* This module reads no file and opens no network. The caller hands it the
  text, the facts of each attachment, and the function that reads a file.
"""
import chat_attachment
import image_attachment
import voice_input

EMPTY = "مفيش حاجة تتبعت: لا كلام ولا مرفق."
BAD_PART = "المرفق محتاج تفاصيله."
KINDS = ("file", "image", "voice")


def _text(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(BAD_PART)
    return value.strip()


def _part(value, what):
    if not isinstance(value, dict):
        raise ValueError("{}: {}".format(what, BAD_PART))
    return value


def _file(value):
    part = _part(value, "file")
    name = part.get("name")
    size = part.get("size")
    read = part.get("read")
    answer = chat_attachment.prepare(name, size, read)
    if not answer.get("ok"):
        return None, {"kind": "file", "reason": answer.get("reason") or BAD_PART,
                      "name": answer.get("name") or ""}
    return {"kind": "file", "name": answer["name"], "content": answer["message"]["content"],
            "truncated": answer["truncated"], "characters": answer["characters"]}, None


def _image(value):
    part = _part(value, "image")
    answer = image_attachment.plan(part)
    if not answer.get("send"):
        return None, {"kind": "image", "reason": answer.get("reason") or BAD_PART}
    return {"kind": "image", "mime": answer["mime"], "width": answer["width"],
            "height": answer["height"], "factor": answer["factor"],
            "line": answer["reason"]}, None


def _voice(value):
    part = _part(value, "voice")
    answer = voice_input.plan(part)
    if not answer.get("send"):
        return None, {"kind": "voice", "reason": answer.get("reason") or BAD_PART}
    return {"kind": "voice", "mime": answer["mime"], "seconds": answer["keep_seconds"],
            "line": answer["reason"]}, None


BUILDERS = {"file": _file, "image": _image, "voice": _voice}


def build(text=None, **parts):
    """The one message the gateway sends, and what did not go."""
    unknown = [name for name in parts if name not in KINDS]
    if unknown:
        raise ValueError("مفيش مرفق بالاسم ده: {}".format(", ".join(sorted(unknown))))
    typed = _text(text)
    going = []
    refused = []
    for kind in KINDS:
        if parts.get(kind) is None:
            continue
        kept, refused_part = BUILDERS[kind](parts[kind])
        if kept:
            going.append(kept)
        if refused_part:
            refused.append(refused_part)

    lines = []
    if typed:
        lines.append(typed)
    for part in going:
        if part["kind"] == "file":
            lines.append(part["content"])
        else:
            lines.append("({}): {}".format(part["kind"], part["line"]))

    if not lines:
        return {"send": False, "parts": [], "refused": refused, "message": None,
                "reason": EMPTY, "line": describe(0, refused)}

    return {
        "send": True,
        "parts": going,
        "refused": refused,
        "message": {"role": "user", "content": "\n\n".join(lines)},
        "reason": "",
        "line": describe(len(going) + (1 if typed else 0), refused),
    }


def describe(count, refused):
    """One Arabic line for the panel."""
    if not count:
        return "مفيش حاجة تتبعت: كل اللي في الخانة اترفض."
    line = "هيتبعت {} جزء.".format(count)
    if refused:
        line += " و{} مرفوض ومش هيتبعت.".format(len(refused))
    return line
