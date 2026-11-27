# Test case catalog

Run each suite sequentially against a local TalentBridge test installation in English. Setup registers test users through the UI, fills profiles, and creates known job data. The two suites have independent TC IDs.

## Job seeker suite

Command: `python test_job_seeker.py`

| ID | Scenario | Type | Expected outcome |
| --- | --- | --- | --- |
| TC01 | Log in as a job seeker | Positive | Browse Jobs opens with search, filters, and the user's name. |
| TC02 | Search for QA Automation Engineer | Positive | The live list contains matching titles and the seeded job. Known application defect: search returns HTTP 500. |
| TC03 | Filter by an unmatched location | Negative | No cards, “No jobs match your search.”, and a zero count. |
| TC04 | Filter by Part-time | Positive | Part-time jobs remain; the full-time and remote fixture jobs disappear. |
| TC05 | Open and refresh job details | Positive | Job information is present and the view count increases by one. |
| TC06 | Save a job | Positive | The heart becomes saved and the job appears on Saved Jobs. |
| TC07 | Submit an empty cover letter | Negative | Server validation shows “Cover letter is required.” |
| TC08 | Apply with cover letter and profile resume | Positive | Success message and Submitted status in My Applications. |
| TC09 | Apply to the same job again | Negative | Duplicate application is blocked and the job displays Applied. |
| TC10 | Upload files at and beyond the size limit | Boundary | 2,097,153 bytes is rejected; 2,097,152 bytes is accepted. |

Page entry points reuse these cases: `browse_jobs.py` runs TC01–TC04, `job_details.py` runs TC05–TC06, and `apply_job.py` runs TC07–TC10. Each entry point performs its own setup and cleanup. Cases within a suite can depend on preceding cases; run the provided entry points rather than individual functions.

## Employer CRUD suite

Command: `python crud_test.py`

| ID | Scenario | Type | Expected outcome |
| --- | --- | --- | --- |
| TC01 | Create Junior QA Tester | Positive | “Job posted successfully.” and a row in My Job Listings. |
| TC02 | Read the post as a seeker | Positive | Browse Jobs lists it; details match the submitted data. |
| TC03 | Update title, location, and salary | Positive | “Job updated successfully.” and the new values appear to the seeker. |
| TC04 | Update with an empty title | Negative | “Title is required.” and the existing title remains. |
| TC05 | Delete the post | Positive | “Job deleted.”, no dashboard row, and the old link displays a 404 heading. |

TC05 deliberately opens the deleted job's link. Seeing a 404 page at the end is the expected result. The assertion checks the page heading, not the HTTP response code.

## Evidence and limitations

Each case records its title, steps, data, expected/actual result, duration, status, and screenshot paths. JSON, CSV, and terminal logs are written under `results/`; screenshots have highlighted and plain copies under `screenshots/`.

This is UI-level functional system testing. It does not measure load, audit application security, cover every role, or replace API/unit tests. Shared job-list assertions assume a controlled test database without unrelated active jobs; see [known issues](KNOWN_ISSUES.md).
