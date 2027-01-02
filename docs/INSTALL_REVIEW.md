# The review before a write

Patch 499 adds the last thing said before a disk is written, and patch 500 the screen
that shows it. Neither of them decides anything the owners already decide.

## Who is asked

- `install_preflight.check` — power, space, backup and firmware, as one verdict.
- `install_readiness.build_readiness` — the profile and the gathered facts.
- `disk_write_guard.check` — whether this exact action on this exact device is allowed.

`install_review.build` asks all three, keeps each answer whole, and returns
`may_write` only when all three agree. `refused_by` names every owner that said no,
in a fixed order (preflight → readiness → guard), and the Arabic line names the
device and the owners: «مفيش كتابة على /dev/nvme0n1: التجهيز وحارس القرص قالوا لأ».
Names are joined with a و on the last one, not a comma.

## The screen

`install_review_ui` draws the device and the action, the profile name and package
count, one section per owner holding **that owner's own sentence**, the verdict, and a
note that the screen writes nothing. The write button follows the review:
`setEnabled(review["may_write"])`, and a refused review makes `write()` return `None`.
A disabled primary button is styled dimmer than the theme's default, because a bright
button that does nothing on the write screen invites exactly the click that must not
happen.

Latin values inside the Arabic line (device path, profile name, package count) go
through `activity_log.isolate`, or the line reorders them.

`install_readiness.describe(report, language="en")` gained an Arabic sentence so the
owner keeps owning the words; the count follows the Arabic form for the range
(نقطة واحدة / نقطتين / نقاط / نقطة).

## What is not done

No disk was written, and no screen of this flow has been seen in a real X11 session.
The renders are offscreen.
