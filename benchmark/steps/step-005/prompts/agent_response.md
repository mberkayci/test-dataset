Adding an interview no longer changes the application's state. You now change the state yourself through `POST /applications/{id}/state`. All 88 tests pass.

**What changed**
- **`app/interviews/service.py`**: `add_interview` no longer moves applications in `applied` or `screening` to `interview`, and no longer writes an "Interview scheduled" history entry.
- **One thing kept**: interviews still can't be added to applications that are `rejected` or `withdrawn`; that returns a 409. This check never changed the state, so I left it in. Say if you want it removed too.
- **`tests/test_interviews.py`**: I replaced the three auto-advance tests with one that adds two interviews in each active state and checks that the state and history stay the same. The test for the rejected/withdrawn block is still there.

**Feature model**
- I removed `AutoAdvanceToInterview` from `.feature-model`. The code it marked is either deleted or now labelled `AddInterview` (the final-state check and its 409 handling in `router.py`). No `AutoAdvanceToInterview` labels are left.
- The `agent-hans` MCP tools aren't available in this session, so I couldn't run `get-feature-model` or show the `summary-gui` summary. I read `.feature-model` directly instead.

`benchmark/steps.json` has a change I didn't make (it adds a step-005 entry), probably from your benchmark tooling; I didn't touch it. Nothing is committed.

---

I renamed interviews to appointments everywhere, and each appointment now has a type: `interview`, `phone_call` or `assessment_center`. All 93 tests pass.

**What changed:**
- **Code and API:** The module is now `app/appointments/` and the endpoints are under `/applications/{id}/appointments`. The class, table and the `Application.appointments` relationship were renamed to match. The old `/interviews` URLs no longer exist, so anything that calls them needs updating.
- **Type field:** The new type replaces the old interview-format list (`phone`, `video`, `on_site`, `technical`, `hr`). Those values are no longer accepted.
- **Existing data:** `app/appointments/migrations.py` runs at startup. It copies rows from the old `interviews` table into `appointments` and then drops the old table. A `phone` entry becomes `phone_call`, and every other format becomes `interview`. I ran it against a copy of your `applications.db` and it worked; your real file isn't changed until the app next starts. There's also a test for it.
- **Unchanged rules:** Adding an appointment still doesn't change the application's state, and rejected or withdrawn applications still can't get new ones (HTTP 409).
- **Feature model:** `Interviews` and its four sub-features are renamed to `Appointments`, `AddAppointment`, `ListAppointments`, `UpdateAppointment` and `DeleteAppointment`. I added a new `AppointmentType` feature under `Appointments`. Every annotation points to a feature in the model.

Your earlier uncommitted change (removing the auto-advance to the interview state) is still in the working tree alongside this one. Nothing has been committed.

---

Appointments now have a location and/or meeting link, a duration and an outcome. There's also a new list of upcoming appointments across all applications, sorted by date. All 106 tests pass.

**New appointment fields** (all optional, and each can be cleared by setting it to `null`):
- **`location`:** free text such as an address, up to 500 characters. A blank value is stored as empty.
- **`meeting_link`:** must be a valid http(s) URL. You can set both fields, for example for a hybrid assessment center.
- **`duration_minutes`:** a whole number from 1 to 1440 (24 hours).
- **`outcome`:** text up to 2000 characters. You can only fill it in afterwards through `PATCH /applications/{id}/appointments/{appointment_id}`. Creating an appointment ignores it.

**Upcoming appointments:** `GET /appointments/upcoming` returns every appointment that starts now or later, from all applications, earliest first. Each entry also shows the application's `company_name` and `position`. I checked that times given with a timezone offset (like `+02:00`) land on the right side of "now".

**Feature model:** I added `AppointmentLocation`, `AppointmentDuration`, `AppointmentOutcome` and `UpcomingAppointments` under `Appointments`. `AddAppointment` and `UpdateAppointment` changed to accept the new fields. Every annotation points to a feature in the model.

**Existing data:** the app adds the four new columns to your database automatically at startup, and old appointments start with them empty. I checked this on a copy of `applications.db`.

Decisions you may want to change:
- **Ongoing appointments:** one that has started but not yet finished no longer counts as upcoming. Since appointments now have a duration, I could keep them in the list until they end.
- **Closed applications:** the upcoming list also shows appointments of rejected or withdrawn applications. I can hide those if you'd rather not see them.
- **Free-text outcome:** I made the outcome free text rather than a fixed list (e.g. passed / failed / pending) so you can write whatever you need.

Nothing has been committed yet.