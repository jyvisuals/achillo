# Achilló program file

The whole rehab program lives in one file, `app/src/plan.json`. The app reads it at build time. Change it, push, and the next TestFlight build follows.

## What you can change

| Section | What it controls |
|---|---|
| `patient` | Name, injury and repair wording, surgeon, clinic phone numbers. Used in headers, the red-flag box and the visit report. |
| `clinicians` | Who's who. Each session names the clinician who prescribed it (`by`), and that name shows on Start buttons, the session header, the watch and reminders. |
| `schedule` | `eveningAlternationStart`: the first night of the evening rotation. `eveningPattern`: the rotation itself, e.g. `["strength", "off"]`, or `["strength", "off", "off"]` for strength every third night. Default reminder times. |
| `sessions` | The three sessions: `morning` (daily), and the evening ones named in the pattern. Each has a `title`, `by` (a clinician id), `say` (spoken at the start), `exercises` (exercise keys, in order) and optional `bfr: true`. |
| `bfr` | Which exercise the BFR block replaces on BFR nights. |
| `dose` | Per-exercise overrides: `sets`, `reps`, and seconds for any phase: `up`, `hold`, `down`, `rest`. Leave out anything you don't change. |

A missed evening (the "Can't tonight" button) slides the whole rotation a day, whatever the pattern.

## Example: three changes

```json
"clinicians": { "david": { "name": "David", "role": "PT" } },
"schedule":   { "eveningPattern": ["strength", "off", "off"] },
"dose":       { "stepheel": { "reps": 8, "hold": 15 } }
```

Strength every third night, and the heel-raise hold goes to 8 reps of 15 seconds.

## Exercise keys

Default prescription shown. Override it in `dose`.

| Key | Exercise | Sets × reps |
|---|---|---|
| `scar` | Scar massage | 1 × 1 |
| `pump` | Ankle pumps · in a left hamstring stretch | 1 × 20 |
| `dance` | Seated ankle dance | 1 × 30 |
| `subtalar` | Subtalar mobilization · self | 1 × 1 |
| `pfwall` | Plantarflexion isometric · ball into wall | 4 × 1 |
| `calfman` | Seated calf raise · manual resistance | 3 × 8 |
| `wallcalf` | Calf raise · lying, feet on the wall | 3 × 8 |
| `wcalf` | Seated calf raise · weighted | 3 × 8 |
| `standcalf` | Calf raise · standing, toes out | 4 × 8 |
| `bandsup` | Band superset · out, in, point | 1 × 12 |
| `tib` | Tibialis raise · dumbbell, both feet | 3 × 8 |
| `invwall` | Inversion isometric · ball at the wall | 5 × 1 |
| `stepdown` | Lateral step-down · standing on the left | 3 × 8 |
| `stepheel` | Heel raise on a step · hold | 1 × 10 |
| `balance` | Single-leg balance with clock reach · left | 1 × 10 |
| `wshift` | Weight shift · in a sneaker | 2 × 15 |
| `march` | Walking march · in a sneaker | 1 × 10 |
| `steps` | Step-through · gait | 2 × 12 |
| `kneewall` | Knee-to-wall stretch · standing | 1 × 15 |
| `rdlbox` | Balance · RDL to box, left leg | 3 × 8 |
| `kbhand` | Balance · kettlebell hand-offs, left leg | 3 × 1 |
| `midfoot` | Midfoot mobilization | 1 × 1 |
| `cuboid` | Cuboid self-mobilization | 1 × 1 |
| `ankle3` | Standing ankle · 3-way | 1 × 10 |
| `strap` | Calf stretch · with strap | 1 × 6 |
| `dfglide` | Ankle dorsiflexion · lateral glide | 1 × 12 |
| `pfpa` | Ankle plantarflexion · P>A mobilization | 1 × 1 |
| `cshift` | Calf raise weight shift · knees straight | 3 × 8 |
| `bootback` | Boot back on | 1 × 1 |
Also usable in a session: `bandsup` (band superset: out, in, point; 3 rounds of 12), `pfwall` (plantarflexion isometric into a ball at the wall, 4 × 30 s with ankle circles between).

## Not in the plan file yet

Exercise wording and spoken cues, the BFR block's internals, the morning check and its rules, quick ones, the help-sheet drawings, and the early post-op screens (the boot hinge plan and the six-week map). Those are still in the app code.
