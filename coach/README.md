# Achilló coach view

A web page where the coach writes programs, and a coached mode in the PT app that runs them. Results flow back. Nothing here is live: it's on the `coach-view` branch, tested with fake people only.

| Piece | Where |
| --- | --- |
| Tables, access rules, server functions | `supabase/migrations/` |
| Coach page | `coach/` (`index.html`, `app.js`) |
| Coached mode in the PT app | `app/src/coached.js`, plus small hooks in `achilles-tracker.html` marked `__cx` |
| Shared rules: schedule, templates, player steps | `shared/program.js` |
| Server calls | `shared/api.js` |

## How it holds together

- A program is a list of numbered versions. Publishing adds one; none can be edited.
- A session record is added once and can't be edited. The server copies in what was prescribed.
- A session in progress runs on its own copy, so a new version starts with the next session.
- The database decides who sees what (row-level rules). The coach page has no special powers.
- Signing up never makes someone a coach. Add coaches by hand: `insert into coaches values ('<user id>', '<name>')`.
- Patients have no email or password. A one-time code links their phone; a new code moves them to a new phone.
- Coached mode keeps its data under `cx:`. The personal log (`ach:`) is never read or sent.
- Without `COACH_URL`, the app builds without any of this. TestFlight builds don't set it.

## Tests

    node coach/test/logic.js     # schedule, sliding nights, templates
    node coach/test/access.js    # 86 checks: strangers, two coaches, two patients
    node coach/test/path.js      # coach page to app and back, offline, mid-session edit
    node coach/test/watch.js     # what the watch gets and can start

The last three start a local Supabase core: Postgres 16, plus the `auth` and `postgrest` release binaries in `SUPA_BIN`. With Docker, `npx supabase start` does the same job.

## Trying it on a real phone (free)

1. Make a free Supabase project. In Authentication, turn on anonymous sign-ins and turn off email sign-ups after making the coach's user.
2. Run the file in `supabase/migrations/` in the SQL editor, then add the coach row.
3. Build both with `COACH_URL` and `COACH_KEY` (the public anon key, never the service key): `node coach/build.js`, `node app/build.js`.
4. Install the app on your phone from Xcode, not from `main`.

## Not done

- Reminders in coached mode (personal ones are switched off).
- The watch screen change is written but not compiled or tried on a watch.
- A set skipped on the watch while the phone sleeps is recorded as done. It can be corrected on the summary screen.
- Sign-in tokens sit in web storage; move them to the iPhone's Keychain before real patients.
