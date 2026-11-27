# Verification record

Local browser verification performed on **2026-11-27 (Asia/Dhaka)** against the separate TalentBridge application at `http://localhost/job_portal_v2`.

## Environment

- Python: 3.14.6
- Selenium: 4.52.0
- Browser: Chrome 158.0.8127.88 (headless)
- Operating system: Darwin 27.2.0

## Browser scenarios

| Suite | Started (local time) | Passed | Failed | Exit code |
| --- | --- | --- | --- | --- |
| Job Seeker | 2026-11-27 18:47:28 | 9 | 1 | 1 |
| Employer CRUD | 2026-11-27 18:51:27 | 5 | 0 | 0 |

Commands executed from the repository root:

```bash
HEADLESS=1 .venv/bin/python test_job_seeker.py
HEADLESS=1 .venv/bin/python crud_test.py
```

All 15 cases ran. Job Seeker TC02 reproduced the known application keyword-search HTTP 500; the other 14 cases passed. The duplicate check mark was also visible in TC09. Both runs completed their job cleanup without a printed cleanup warning.

## Per-case results

| Suite | Case | Status | Scenario |
| --- | --- | --- | --- |
| Job Seeker | TC01 | Pass | Job seeker login opens the Browse Jobs page |
| Job Seeker | TC02 | Fail | Live search finds a job by its title |
| Job Seeker | TC03 | Pass | Location with no matching job shows an empty-result message |
| Job Seeker | TC04 | Pass | Job Type filter shows only Part-time jobs |
| Job Seeker | TC05 | Pass | Job details page shows the full job information |
| Job Seeker | TC06 | Pass | Save a job and find it on the Saved Jobs page |
| Job Seeker | TC07 | Pass | Applying with an empty cover letter is rejected |
| Job Seeker | TC08 | Pass | Apply for a job with a cover letter and the profile resume |
| Job Seeker | TC09 | Pass | The same job cannot be applied for twice |
| Job Seeker | TC10 | Pass | Resume size limit: 2 MB + 1 byte rejected, exactly 2 MB accepted |
| CRUD | TC01 | Pass | CREATE - Employer posts a new job |
| CRUD | TC02 | Pass | READ - Job seeker finds and views the new job |
| CRUD | TC03 | Pass | UPDATE - Employer edits the job |
| CRUD | TC04 | Pass | UPDATE (invalid) - Saving the job with an empty title is rejected |
| CRUD | TC05 | Pass | DELETE - Employer deletes the job |

## Repository checks

Dependency installation and `python -m pip check` completed locally. All six Python modules compiled and imported in isolated processes. VS Code task configuration parsed as valid JSON. A pattern-based credential scan identified only the documented public dummy test password in `common.py`; no production credential was found among the files selected for publication.

GitHub Actions repeats dependency, syntax, and isolated import checks on Python 3.12. It does not run browser scenarios or provision TalentBridge. Its status is available from the README badge.

Windows instructions are provided for convenience; Windows browser execution was not verified during this preparation. The local browser results above were obtained on macOS.

Raw reports, generated resumes, and complete screenshot folders remain local. Two representative screenshots from these runs are included in `docs/images/`.
