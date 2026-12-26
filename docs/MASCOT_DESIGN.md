Owner pack is authoritative: `Abshdy_Mascots_Approved_v108.zip` ships six-view turnaround sheets for six animals (wolf, white tiger, husky, turtle, bat, white cat) and up to 22 modes. `assets/mascots/<animal>/<mode>/front.png` holds the front view used by the studio; a mode the pack does not ship falls back to that animal's normal view, and the procedural drawing in `mascot_art` remains the fallback when no artwork exists at all. The earlier five-species, five-appearance catalog was a placeholder and is superseded.
Owner requirements: selectable animal companions, consistent playful 3D-style visual identity, identical capabilities across species. Initial catalog: wolf, tiger, turtle, fox and cat (fifth animal chosen as a provisional default). Five appearances each: normal, hybrid/intermediate, Android, gaming, coding. All 25 combinations must ultimately have real visual assets and common behavior. Catalog entries alone do not constitute complete characters.

Home: horizontal centered at the top, around half the screen width, adjustable and collapsible; sleeping nook, feeding basket and activity area. Mouse proximity can trigger playful hiding, peeking, chasing and pretend grabbing the cursor. Never intercept or seize actual pointer input outside the companion UI. Feed fictional food independently of user files. File interaction should animate approach, reach, grab, scale, open mouth, swallow and chew; restore reverses the metaphor only after successful data restore. Explicit confirmation remains mandatory for file removal; real trash retains undo. Reduced motion and gaming pause must be respected.

Developer mode: selectable coding appearance and a Developer Studio with useful local editors, terminal, Git, compilers/interpreters and language tools; optional IDE integrations and installation guidance with clear installed/available states. Do not label an IDE ready until it is actually installed and tested. User-editable mascot behavior must use bounded, validated actions and permissions, no automatic execution of arbitrary untrusted code.

Patch 038 delivers only the validated catalog, shared intended-action contract and persisted identity/form selection. Next: actual species-specific rendering, visual selector, home layout, proximity state machine, deeper animations, developer tooling and runtime verification. The generated concept board is a design reference, not evidence of implementation.

Owner update: visual direction is the rounded digital-face animal mascot reference; expand animal family when approved assets arrive. Every animal must have distinct signature motion clips as well as shared actions. Video playback companion sits beside/on player edge without blocking controls; music mode dances near cursor without intercepting input; incognito has dark colors and no private-content capture. Patch 095 adds temporary species-specific procedural motion with right-click activation; these are not the final video/3D animation assets.

097: event arbitration and live motion suppression for supplied privacy/gaming states; movie/music decisions exist but real player detection, choreography, and automatic mode switching remain separate implementation work.

098 corrects motion suppression, including cursor observation and idle breathing. 099 exposes session-only manual activity selection and a dark procedural incognito palette. This is not browser privacy detection, nor an OS privacy feature. Movie/music automatic integration is pending.

100: manual music mode now renders species-specific procedural dance loops; manual movie/music modes stop wandering. No real beat sync, cursor orbit, automatic player detection, or video-edge positioning yet.

102: opt-in MPRIS PlaybackStatus polling via playerctl, no titles, file paths, audio or metadata. Every detected playing session is treated as music because the status alone cannot distinguish video. Manual mode selection disables polling. Not tested with a real media player yet; package included in next ISO recipe.

103: disabling auto playback clears its music state; missing/failing probe resets it, and a real subprocess fixture verifies status delivery and privacy override. This fixture is not a real player or an MPRIS integration test.

105: local PNG reference sheet import, bounded image size, re-encoded image, no silent overwrite. Stored by existing species/form. Does not validate six views visually or create a 3D model.

106: import and preview local reference sheets inside Mascot Studio, scoped to selected species/form. No final 3D asset generation or playback.

107: JPEG or PNG reference input with PNG normalization; explicit confirmation for replacement, failed decoding leaves the previous image intact. Only existing species/form entries are supported.

108 checkpoint packages the accumulated changes into a new ISO when promoted. Requested package list is not an installed package inventory. Integrated boot evidence remains required.
