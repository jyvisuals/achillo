# Handoff: working on Achilló

Read this before changing anything. It's for whoever picks up the code next (a person or an AI assistant).

## What this is

Achilló is Jon's Achilles-repair rehab app for iPhone and Apple Watch. It's a Capacitor app: the whole UI and logic live in one HTML file, wrapped in native Swift, plus a SwiftUI watch app. It ships only through TestFlight.

## Where things are

| Path | What it is |
|---|---|
| `app/src/achilles-tracker.html` | The app: UI, session engine, schedule logic, history. Almost every change happens here. |
| `app/src/plan.json` | The rehab program: sessions, rotation, doses, clinicians, reminder times. See `PLAN.md`. |
| `app/src/pics/` | The exercise pictures (AVIF sheets) and their layout, `pics.json`. Made by `art/pics/`; `build.js` copies them and injects the layout as `window.PICS`. |
| `app/src/native.js` | Native bridge: notifications, haptics, watch messages. Bundled by esbuild. |
| `app/build.js` | Builds `app/www/` from `src/` and injects `plan.json` as `window.PLAN`. |
| `app/ios/App/` | Xcode project, Swift code, watch app. |
| `app/ios/App/ci_scripts/ci_post_clone.sh` | Xcode Cloud setup: installs Node, builds the web bundle, sets the version. |
| `app/notes.txt` | Line 1 becomes TestFlight's "What to Test" note. |
| `app/test/*.js` | Playwright scripts, one per feature. |

## Build and test

```sh
cd app
npm ci
node build.js            # src/ -> www/
npx cap sync ios         # copy www/ into the iOS project
node test/build-test.js  # copy www/index.html to test/out/
node test/<name>.js      # run one test
```

The tests load `file:///home/claude/achilles-app/test/out/index.html` and use Chromium at `/opt/pw-browsers/chromium`. Elsewhere, symlink `/home/claude/achilles-app` to `app/`, or change those two paths.

These tests already failed before recent work, so don't chase them: `away`, `bake`, `hipfig`, `pocket`, `ring2`, `settings`.

Good tests to run after most changes: `newplan`, `missnight`, `eveonly`, `noimagery`, `plan`, `hips`, `map`, `mapview`, `seed`, `done`, `hap`, `finish`, `pics`.

## Releasing

1. Set line 1 of `app/notes.txt` to a one-line summary of the change.
2. Commit and push to `main`.
3. Xcode Cloud (workflow "Default") builds automatically and sends the build to TestFlight: Jon's internal group and the external group "PT" (Chris, his physical therapist).

**Every push to `main` reaches Chris.** Put `[ci skip]` in the commit message for changes that shouldn't build (docs, notes). Use a branch for experiments.

The version is frozen at `1.2.119` in `ci_post_clone.sh`, so external testers only need Apple's beta review once; the build number tells builds apart. Change `VERSION` there only for a deliberate big release, and expect a new review.

## How the app works (the parts that bite)

- **Exercises** are rows in `ANK_DEF`: `[key, sets, name, reps, setupSecs, cue, phases, inBoot]`. Phases are `[id, label, secs, cue]`. Dose overrides from `plan.json` are applied before the rows expand into sets.
- **Evenings rotate** by `eveningPattern` from `eveningAlternationStart`. "Can't tonight" adds the date to `prefs.missed`, which slides the rotation a day. `eveSlot(date)` says what a night is.
- **Rounds:** `homeN` counts rounds done today; 0 means the morning session is next, 1 or more means evening.
- **BFR** runs last on BFR nights and replaces the exercise named in `plan.json` → `bfr.replaces`. A "back off" morning check skips BFR.
- **"?" help sheets** are text only: how-to steps, what you should feel, a note. The old drawings were removed on purpose; don't put illustrations back in these sheets.
- **Data** is stored only on the phone (localStorage). There's no server and no sync. Someone else installing the app sees none of Jon's data.

## Jon's standing rules

- Never ask about measuring cuff pressure.
- TestFlight only. No AltStore.
- Nothing flashes on the watch.
- Skipped exercises still count as done, shown as "skipped".
- No separate "Strength" session. Gym lifts stay on gym days.
- Ankle dance covers inversion and eversion; don't add those as separate exercises.
- Never enter passwords, API keys or tokens. Jon signs in himself.
- Show UI changes as a mockup before building them.
- Keep replies short. Ask before anything that reaches Chris or anyone else.

## Background docs

- `PLAN.md`: how to edit the program file.
- "Achilló for PT practices: full plan" (Claude doc, Dec 18 2026): pilot plan for Chris's practice. https://claude.ai/artifact/DfWUkRGsNFVE885iVnGczo

## Finishing and progress
- Session records are new and separate: `ach:sx:YYYY-MM-DD` holds a list of `{id, at, kind, title, min, full, ex:[{g,n,s,of,u}]}`. Day records (`ach:day:*`) keep their old shape and are never rewritten.
- `ach:undo` holds the last session's before/after counters for the Undo on Today. `SESS_FIELDS` lists what undo may touch.
- Bookends (morning prompts, delights, readings) was removed from the app. Old entries stay in `day.be` and still export.
- `node test/finish.js` covers it on fake data; shots land in `test/out/fin/`.
- Dec 23: the visit report, weight ceiling, hinge dial and ladder, aspirin, calf-press prompts, week-by-week plan and first-six-weeks charts are gone from the app. Their old fields (`iso`, `hingeSet`, `aspirin`, `health`, `settings.bodyWeight`) stay in storage, merge and export. `ANKLE_LIMIT` ('0°') feeds the `{HINGE}` cues.

## Exercise pictures

- Jon asked for these on Dec 25-26, 2026. The picture sits where the big ring was; the ring shrinks beside the name. It follows the session clock (`picAt`), except the moves in `PIC_FREE`, which loop on their own.
- **Swipe left on the picture** to see muscles, then bones; right brings the skin back. The layer stays for the next exercise. A swipe anywhere below the picture still skips. The first picture ever fades once by itself (`ach:seeHint`).
- **Words:** `PIC_TXT` holds what VoiceOver reads and the short lines shown while working. The full cue from `ANK_DEF` shows while getting set. If you change a cue, check the short lines still carry its limits (never past flat, hands on the wall, no pain).
- **No picture → the big ring, as before.** That covers exercises without one (scar massage, standing ankle 3-way, strap calf stretch, dorsiflexion glide, RDL to box, kettlebell hand-offs, ankle circles) and phones that can't open AVIF (before iOS 16).
- `PIC_SAME` lists exercises that share a picture. A changed exercise needs its picture checked or its key taken out of `PIC_TXT`.
- The sleeves mean something: pale holds still, deep green moves, amber is where to press.
- Keep the anatomy credit in Settings; the license requires it.
- `node test/pics.js` covers it on fake data; shots land in `test/out/pic/`. Not yet checked with Chris: the midfoot and cuboid grips, and where the holding hand sits for the heel rock.

## Program changes

- Dec 30, 2026: the morning is Chris's daily mobility list, plus David's clock reach at the end. Ankle pumps, ankle dance and knee-to-wall left the morning; their rows and pictures stay in the code. Strength exercises and doses didn't change; cues now carry Chris's form notes.
