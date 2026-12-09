You can now add, list, view, update and delete contacts at `/contacts`. All 126 tests pass, including the new ones in `tests/test_contacts.py`.

**What a contact holds:**
- **Name:** the only required field.
- **Role:** free text, such as "Recruiter", "Hiring manager" or "Referred me".
- **Email:** checked with a simple format check, and stored in lowercase.
- **Phone:** digits plus `+ ( ) - . /` and spaces.
- **Notes:** up to 2000 characters.

When you update a contact, you only send the fields you want to change. Sending `null` clears role, email, phone or notes, but you can't clear the name. The list is sorted by name, ignoring case.

**Decisions you may want to change:**
- **Role is free text, not a fixed list.** If you'd like to filter by role later (for example, "show all recruiters"), I can turn it into a fixed set of choices.
- **Email checking is basic.** The project doesn't have the email-validation library Pydantic normally uses, and I didn't add a new dependency for it. The simple check catches typos like `a@b`, but it won't catch every invalid address.
- **Contacts aren't linked to companies or applications yet.** That would be a natural next step.

**Where it is:**
- The code is in `app/contacts/` (model, schemas, service and router), set up the same way as Companies, and it's registered in `app/main.py`.
- A new `contacts` table is created automatically the next time the app starts.
- The feature model has a new top-level `Contacts` feature with `CreateContact`, `ListContacts`, `ViewContact`, `UpdateContact` and `DeleteContact`. All the new code is annotated with these, and every annotation matches a feature in the model.

---

You can now link a contact to a company, and viewing a company shows its contacts. All 134 tests pass.

**How it works:**
- **Linking:** send `company_id` when you create or update a contact. Sending `"company_id": null` removes the link. A company id that doesn't exist is rejected with an error (422).
- **Contact responses:** every contact now includes `company_id` and `company_name`. If you rename a company, its contacts show the new name.
- **Viewing a company:** `GET /companies/{id}` now includes a `contacts` list, sorted by name, with each contact's id, name, role, email and phone. The full list of companies (`GET /companies`) is unchanged.
- **Existing database:** your `contacts` table gets the new column automatically the next time the app starts. Existing contacts start with no company linked.

**Decisions you may want to change:**
- **The company link is optional.** You said most contacts work at one of your companies, not all, so a contact can still have no company.
- **Deleting a company unlinks its contacts instead of blocking the delete or deleting them.** The people stay in your list, since they may move to another company. Applications work differently: a company that still has applications can't be deleted.

**Where it is:** the feature model has a new `ContactCompany` feature under `Contacts`. The changes are in `app/contacts/` and `app/companies/`, with tests in `tests/test_contacts.py`. I also changed `HTTP_422_UNPROCESSABLE_ENTITY` to `HTTP_422_UNPROCESSABLE_CONTENT` in the contacts router, because the old name triggers a deprecation warning.

---

You can now record which contact referred you on an application, see everything a contact referred you to, and record who you met at an appointment. All 152 tests pass.

**Referrals**
- **Recording a referrer:** send `referred_by_contact_id` when you create or update an application. Applications now show `referred_by_contact_id` and `referred_by_name`, and the name updates if you rename the contact.
- **A contact's referrals:** `GET /contacts/{id}/referrals` lists the applications that contact referred you to, newest first.
- **Referral source required:** a referrer can only be set when the application's `source` is `referral`. Changing the source to something else while a referrer is set is refused, unless you clear the referrer in the same request. This keeps the two from contradicting each other.

**People at appointments**
- **Adding people:** send `contact_ids` when you add or update an appointment. On update, the list replaces whoever was there before, and `[]` removes everyone.
- **What you see:** every appointment now includes `contacts` (id, name and role), sorted by name. That includes the upcoming-appointments list.
- **Validation:** a contact id that doesn't exist is rejected (422), and the error lists the missing ids. If the same id appears twice, it's counted once.

**Deleting a contact** removes them as a referrer and from appointments, but the applications and appointments themselves stay. This matches how deleting a company leaves its contacts in place.

**Existing database:** I tested the startup upgrade on a copy of your `applications.db`, and it added the new column and table correctly. Your real database isn't touched until the app starts.

**Feature model:** two new features, `ApplicationReferral` (under `Applications`) and `AppointmentContacts` (under `Appointments`). The new tests are in `tests/test_referrals.py` and `tests/test_appointment_contacts.py`. Every annotation and `.feature-to-file` entry matches a feature in the model.