"""Updating the system's own components: a signed manifest, and the owner's word."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import self_update_plan as plan

KEY = "a" * 40
VERSION = "1.4"
SNAPSHOT = {"digest": "b" * 64, "verified": True, "version": "1.3"}


def manifest(files=None, version=VERSION, channel="stable"):
    return {"version": version, "channel": channel,
            "files": files or [{"path": "usr/lib/abo-rawya/a.py", "bytes": 10, "sha256": "c" * 64}]}


def canonical(body):
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest_of(body):
    return hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()


def signature_for(body, state="good", fingerprint=KEY):
    return {"fingerprint": fingerprint, "state": state, "over": digest_of(body)}


def request(**extra):
    body = manifest()
    body_request = {
        "manifest": body,
        "origin": "https://github.com/clawahmed-web/Abo-Rawya-OS/releases/download/v1.4/manifest.json",
        "signature": signature_for(body),
        "trusted": [KEY],
        "actual": {"usr/lib/abo-rawya/a.py": "c" * 64},
        "current": "1.3",
        "target": VERSION,
        "snapshot": SNAPSHOT,
        "free_mb": 4096,
        "needed_mb": 512,
        "running": False,
        "owner_word": VERSION,
    }
    body_request.update(extra)
    return body_request


class ManifestTests(unittest.TestCase):
    def test_a_signed_manifest_on_a_release_host_is_accepted(self):
        self.assertTrue(plan.plan(request())["allowed"])

    def test_no_manifest_means_no_plan(self):
        self.assertFalse(plan.plan(request(manifest=None))["allowed"])

    def test_no_manifest_says_so(self):
        self.assertIn("مانيفست", plan.plan(request(manifest=None))["reasons"][0])

    def test_an_untrusted_key_is_refused(self):
        answer = plan.plan(request(trusted=["d" * 40]))
        self.assertFalse(answer["allowed"])

    def test_the_manifest_refusal_carries_the_reason(self):
        answer = plan.plan(request(trusted=["d" * 40]))
        self.assertIn("المانيفست مرفوض", answer["reasons"][0])

    def test_a_bad_signature_state_is_refused(self):
        body = manifest()
        answer = plan.plan(request(signature=signature_for(body, state="bad")))
        self.assertFalse(answer["allowed"])

    def test_a_signature_over_another_manifest_is_refused(self):
        other = manifest(version="9.9")
        answer = plan.plan(request(signature=signature_for(other)))
        self.assertFalse(answer["allowed"])

    def test_a_file_that_does_not_match_its_digest_is_refused(self):
        answer = plan.plan(request(actual={"usr/lib/abo-rawya/a.py": "e" * 64}))
        self.assertFalse(answer["allowed"])

    def test_a_manifest_from_a_non_release_host_is_refused(self):
        answer = plan.plan(request(origin="https://example.test/manifest.json"))
        self.assertFalse(answer["allowed"])


class TransactionTests(unittest.TestCase):
    def test_an_older_target_is_refused(self):
        self.assertFalse(plan.plan(request(target="1.2", owner_word="1.2"))["allowed"])

    def test_an_unverified_snapshot_is_refused(self):
        answer = plan.plan(request(snapshot={"digest": "b" * 64, "verified": False, "version": "1.3"}))
        self.assertFalse(answer["allowed"])

    def test_no_room_is_refused(self):
        self.assertFalse(plan.plan(request(free_mb=100))["allowed"])

    def test_a_running_update_is_refused(self):
        self.assertFalse(plan.plan(request(running=True))["allowed"])

    def test_the_transaction_reason_is_carried(self):
        answer = plan.plan(request(free_mb=100))
        self.assertIn("الخطة مرفوضة", answer["reasons"][0])

    def test_an_allowed_plan_carries_steps(self):
        self.assertTrue(plan.plan(request())["steps"])

    def test_the_first_step_is_the_snapshot(self):
        self.assertIn("لقطة", plan.plan(request())["steps"][0])


class OwnerWordTests(unittest.TestCase):
    def test_no_word_means_no_self_update(self):
        self.assertFalse(plan.plan(request(owner_word=""))["allowed"])

    def test_a_missing_word_says_the_system_does_not_decide(self):
        answer = plan.plan(request(owner_word=None))
        self.assertIn("مش من قرار النظام", answer["reasons"][0])

    def test_the_version_itself_is_the_word(self):
        self.assertTrue(plan.plan(request(owner_word="1.4"))["allowed"])

    def test_a_general_approval_is_not_the_word(self):
        self.assertFalse(plan.plan(request(owner_word="تمام اعمل"))["allowed"])

    def test_a_word_for_another_version_is_refused(self):
        self.assertFalse(plan.plan(request(owner_word="1.5"))["allowed"])

    def test_the_wrong_word_is_named(self):
        answer = plan.plan(request(owner_word="1.5"))
        self.assertIn("1.5", answer["reasons"][0])

    def test_the_answer_says_the_word_was_good(self):
        self.assertTrue(plan.plan(request())["owner_word_ok"])

    def test_the_cap_line_is_available_on_its_own(self):
        self.assertIn("كلمة المالك", plan.needs_owner_word())

    def test_the_word_check_runs_after_the_transaction_check(self):
        answer = plan.plan(request(free_mb=100, owner_word=""))
        self.assertIn("الخطة مرفوضة", answer["reasons"][0])


class AnswerTests(unittest.TestCase):
    def test_an_allowed_plan_names_the_versions(self):
        self.assertIn("1.3", plan.plan(request())["line"])

    def test_an_allowed_plan_counts_the_steps(self):
        self.assertIn("خطوة", plan.plan(request())["line"])

    def test_the_signer_is_reported(self):
        self.assertEqual(plan.plan(request())["signer"], KEY)

    def test_the_manifest_digest_is_reported(self):
        self.assertEqual(len(plan.plan(request())["manifest_digest"]), 64)

    def test_a_refused_plan_has_no_steps(self):
        self.assertEqual(plan.plan(request(manifest=None))["steps"], [])

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            plan.describe(None)

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            plan.plan("1.4")

    def test_is_allowed_is_false_for_junk(self):
        self.assertFalse(plan.is_allowed(None))
        self.assertFalse(plan.is_allowed({}))


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "self_update_plan.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get", "urlopen"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = plan.plan(request())
        second = plan.plan(request())
        self.assertEqual(first["allowed"], second["allowed"])

    def test_the_request_is_not_changed(self):
        given = request()
        before = repr(given)
        plan.plan(given)
        self.assertEqual(repr(given), before)


if __name__ == "__main__":
    unittest.main()
