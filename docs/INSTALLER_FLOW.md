# The installer's three steps, in order

Patch 501 puts the installer's steps in one place. Each step is answered by a module
that already owned that question; `install_flow` only orders them and says where the
owner is.

## The steps

1. **disk** — done only when the device named is one `install_storage_preflight`'s
   inventory found and does not protect. A path the inventory never saw is not a
   choice, and neither is a disk carrying a mounted filesystem.
2. **profile** — done only when `installer_profile_document.validate_document` takes
   the document. A half-written document is not a profile, and the refusal text is
   carried to the screen unchanged rather than reworded.
3. **review** — done only when `install_review` says the write may happen. The review
   is not even built before the disk and profile answers exist.

`build()` returns the three steps with their titles and whether each is done, the
`current` step (the first still open, or `None`), what is `missing`, whether the flow
is `finished`, and one line for the screen. `finished` means the review allows the
write — it is not the write.

## What it refuses to do

It does not pick a disk, does not default to "the biggest one", does not partition,
format, mount or write, and performs no I/O of its own. The facts are handed in.

## What is not done

There is no window that walks the steps yet: `install_review_ui` draws the last step,
and the two before it are data. No real disk has been through this flow, and no ISO
build has run the installer.
