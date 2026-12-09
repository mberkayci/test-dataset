You can now save job postings. They're at `/postings`, and you can add, list, view, update and delete them. All 177 tests pass, including 19 new ones for postings, and the new table is created in your existing `applications.db` when the app starts.

**What a posting holds:**
- `position` (required)
- `company_id` (required): links to a company you've already added, the same way applications do. Responses include the company name.
- `url` (required): the link, which must be a valid URL.
- `source` (required): where you found it. One of `linkedin`, `company_website`, `job_board`, `referral` or `other`.
- `salary_min` / `salary_max` (optional): whole numbers, 0 or more. Either end can be left out. A minimum above the maximum is rejected, and on update this is checked against the values already saved.
- `deadline` (optional): a date.
- `notes` (optional): up to 2000 characters.

**Endpoints:**
- `POST /postings` adds one.
- `GET /postings` lists them, soonest deadline first. Postings without a deadline come last.
- `GET /postings/{id}` shows one.
- `PATCH /postings/{id}` changes only the fields you send. Sending `null` clears salary, deadline or notes.
- `DELETE /postings/{id}` removes one.

**Choices I made you might want changed:**
- **Company deletion is now blocked by postings.** Deleting a company that still has postings returns a 409 error, as it already does for applications. The postings code lives in `app/postings/`, and this check was added to `app/companies/`.
- **Sources match applications.** I reused the same five values; tell me if you want others, such as job fairs.
- **No currency on salary.** The range is just two numbers.
- **No link to applications.** Postings aren't connected to applications yet. If you'd like "apply from a posting" next, that can be added.

**Feature model:** I added a `Postings` feature with `CreatePosting`, `ListPostings`, `ViewPosting`, `UpdatePosting`, `DeletePosting` and `PostingCompany` underneath. All the new code is annotated, every annotation refers to a feature in the model, and the summary is shown in the Agent HAnS GUI.

Nothing has been committed.

---

I've added the apply flow: `POST /postings/{id}/apply` turns a saved posting into an application without retyping anything. All 186 tests pass, including 9 new ones. I also ran the startup migration on a copy of your `applications.db`, and it adds the new column and its uniqueness rule automatically.

- **What gets copied:** the company, position, link and source come from the posting. Salary, deadline and notes aren't copied because applications don't have those fields. The request body is optional, and `applied_on` defaults to today, e.g. `{"applied_on": "2026-12-01"}`.
- **Only once:** a second apply on the same posting returns a 409 error. The database also enforces this with a uniqueness rule on the new `posting_id` column.
- **Linked both ways:** applications now show `posting_id`, which is empty for ones you created by hand. Postings show `application_id`, so you can see in the list which ones you've already applied to.

**Choices you might want changed:**
- **Deleting a posting:** the application stays and only loses its link (`posting_id` becomes empty).
- **Deleting the application:** the posting becomes available to apply to again.
- **Later edits:** changing the posting afterwards doesn't change the application. The values are copied once, when you apply.

**Feature model:** I added `ApplyToPosting` under `Postings`, and the new code in applications and postings is annotated with it. A summary is shown in the Agent HAnS GUI.

Nothing has been committed.

---

You can now list only the postings you haven't applied to, filter by company, and see upcoming deadlines soonest first. All 197 tests pass, including 11 new ones.

**Filters on `GET /postings`** (you can combine them):
- `?applied=false` shows only the postings you haven't applied to yet. `?applied=true` shows only the applied ones.
- `?company_id=3` shows only that company's postings. An unknown company returns an empty list.
- Example: `/postings?applied=false&company_id=3`
- The order stays soonest deadline first, with postings that have no deadline at the end.

**Upcoming deadlines: `GET /postings/upcoming-deadlines`**
- It lists postings whose deadline is between today and 14 days from now, soonest first.
- Use `?days=N` to change how far ahead it looks (0 to 365) and `?company_id=3` to limit it to one company.
- Postings you've already applied to are always left out, as are expired deadlines and postings without a deadline. Tell me if you'd rather see applied or expired ones too.

**Deleting an applied posting:** this already worked from the previous change. The application stays and only loses its `posting_id` link, and an existing test covers it.

**Feature model:** I added `FilterPostingsByCompany` under `PostingCompany`, `FilterPostingsByApplied` under `ApplyToPosting`, and `UpcomingDeadlines` under `Postings`. All the new code is annotated, and a summary is shown in the Agent HAnS GUI.

Nothing has been committed.