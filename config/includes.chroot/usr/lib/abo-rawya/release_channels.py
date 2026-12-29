"""Three channels, three levels of trust, and no jumping the queue.

A build moves one step at a time: it starts in Experimental, and it may only reach
Beta from there, and Stable only from Beta. Each step has its own conditions, and
a build that does not meet them is refused with the reason rather than waved
through.

This module decides and records. It publishes nothing, uploads nothing, and
touches no release. The release itself is a separate act that the owner hears
about first.
"""
CHANNELS = ("experimental", "beta", "stable")
NEXT = {"experimental": "beta", "beta": "stable", "stable": ""}
REVIEWS = ("review1", "review2", "review3")
HEX = "0123456789abcdef"
HASH_LENGTH = 64
REFUSAL = {
    "reviews_not_green": "المراجعات التلاتة مش خضرا.",
    "no_hash": "مفيش بصمة ISO متسجّلة للبناء ده.",
    "not_published": "البناء مش منشور، والقناة دي مابتقبلش غير المنشور.",
    "wrong_step": "البناء مابيقفزش: لازم يعدّي على القناة اللي قبلها الأول.",
    "unknown_channel": "القناة دي مش موجودة.",
}


def _hash(value):
    if not isinstance(value, str):
        return ""
    cleaned = value.strip().lower()
    if len(cleaned) != HASH_LENGTH or any(character not in HEX for character in cleaned):
        return ""
    return cleaned


def reviews_green(build):
    """Whether all three reviews passed on this exact build."""
    reviews = build.get("reviews")
    if not isinstance(reviews, dict):
        return False
    return all(reviews.get(name) == "success" for name in REVIEWS)


def qualifies(build, channel):
    """Whether this build may enter this channel, and why not when it may not."""
    if channel not in CHANNELS:
        return {"ok": False, "reason": "unknown_channel",
                "message": REFUSAL["unknown_channel"], "missing": []}
    if not isinstance(build, dict):
        raise ValueError("a build is a mapping")
    missing = []
    if not reviews_green(build):
        missing.append("reviews")
    if not _hash(build.get("iso_sha256")):
        missing.append("iso_sha256")
    if channel in ("beta", "stable") and build.get("published") is not True:
        missing.append("published")
    previous = build.get("channel", "")
    if channel != "experimental":
        expected = "experimental" if channel == "beta" else "beta"
        if previous != expected:
            missing.append("step")
    if "reviews" in missing:
        reason = "reviews_not_green"
    elif "iso_sha256" in missing:
        reason = "no_hash"
    elif "published" in missing:
        reason = "not_published"
    elif "step" in missing:
        reason = "wrong_step"
    else:
        return {"ok": True, "reason": "qualifies", "message": "", "missing": []}
    return {"ok": False, "reason": reason, "message": REFUSAL[reason],
            "missing": missing}


class ChannelBook(object):
    """Which build sits in which channel, and what came before."""

    def __init__(self):
        self.current = {channel: "" for channel in CHANNELS}
        self.builds = {}
        self.moves = []

    def enter(self, build, channel="experimental"):
        """Put a build into a channel, if it qualifies for it."""
        if not isinstance(build, dict):
            raise ValueError("a build is a mapping")
        build_id = build.get("id")
        if not isinstance(build_id, str) or not build_id.strip():
            raise ValueError("a build has an id")
        record = dict(build)
        record["channel"] = channel if channel == "experimental" else record.get("channel", "")
        answer = qualifies(record, channel)
        if not answer["ok"]:
            return {"entered": False, "reason": answer["reason"],
                    "message": answer["message"], "missing": answer["missing"]}
        record["channel"] = channel
        self.builds[build_id] = record
        self.current[channel] = build_id
        self.moves.append({"id": build_id, "channel": channel})
        return {"entered": True, "reason": "entered", "message": "",
                "missing": [], "channel": channel, "id": build_id}

    def promote(self, build_id, to_channel=""):
        """Move a build to the next channel, and only the next one."""
        if build_id not in self.builds:
            raise KeyError(build_id)
        record = self.builds[build_id]
        target = to_channel or NEXT.get(record["channel"], "")
        if not target:
            return {"entered": False, "reason": "wrong_step",
                    "message": REFUSAL["wrong_step"], "missing": ["step"]}
        answer = qualifies(record, target)
        if not answer["ok"]:
            return {"entered": False, "reason": answer["reason"],
                    "message": answer["message"], "missing": answer["missing"]}
        record["channel"] = target
        self.current[target] = build_id
        self.moves.append({"id": build_id, "channel": target})
        return {"entered": True, "reason": "entered", "message": "",
                "missing": [], "channel": target, "id": build_id}

    def in_channel(self, channel):
        """The build id in this channel, or nothing when it is empty."""
        if channel not in CHANNELS:
            raise ValueError("{} is not a channel".format(channel))
        return self.current[channel]

    def where(self, build_id):
        """The channel a build sits in, or nothing when it is not recorded."""
        if build_id not in self.builds:
            return ""
        return self.builds[build_id]["channel"]

    def history(self, build_id):
        """Every move this build made, in order."""
        return [move for move in self.moves if move["id"] == build_id]

    def report(self):
        """What the panel shows: each channel and the build in it."""
        return {channel: {"build": self.current[channel],
                          "hash": _hash(self.builds.get(self.current[channel], {}).get("iso_sha256", ""))}
                for channel in CHANNELS}


def build(build_id="b1", version="1.4", published=True, channel="", green=True, hashed=True):
    """A build record for the tests and for the caller."""
    return {"id": build_id, "version": version, "published": published,
            "channel": channel,
            "reviews": {name: ("success" if green else "failed") for name in REVIEWS},
            "iso_sha256": ("a" * HASH_LENGTH) if hashed else ""}
