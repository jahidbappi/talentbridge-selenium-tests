# Known issues

These findings describe the TalentBridge application exercised by the suite. The test repository preserves the assertions that expose them.

## DEF-01: keyword search returns HTTP 500

- **Severity:** high; keyword-based job discovery is unavailable.
- **Case:** Job Seeker TC02 (`test_job_seeker.py` or `browse_jobs.py`).
- **Steps:** sign in as a job seeker, open Browse Jobs, and enter `QA Automation Engineer` in the search field.
- **Expected:** the list updates to matching jobs.
- **Observed in the recorded run:** `/api/jobs?q=QA+Automation+Engineer&sort=newest` returns HTTP 500 and the list does not update.
- **Diagnosed application cause:** `models/Job.php` reuses `:q` four times in a statement while PDO native prepared statements are enabled. The PHP error is `SQLSTATE[HY093]: Invalid parameter number`.
- **Suggested application fix:** use a distinct named parameter for each occurrence and bind each value, or use positional placeholders with corresponding values.

The test remains a failure until the application is corrected. A green syntax/import workflow does not mean this browser scenario passes.

## DEF-02: duplicate check mark in Applied label

- **Severity:** low; a presentation defect.
- **Case:** observed during Job Seeker TC09.
- **Steps:** submit an application, then reopen the same job's application route.
- **Expected:** the duplicate is blocked and the label displays one check mark with Applied.
- **Observed:** the label reads `✓ ✓ Applied`.
- **Diagnosed application cause:** the template and the English translation each supply a check mark.
- **Suggested application fix:** keep the symbol in one location.

TC09 checks that the duplicate application is blocked and that the label contains Applied. It can pass while this cosmetic defect remains.

## Test-environment limitations

- Browse Jobs is restricted to the seeker role, so setup must register and log in a seeker. An employer is also registered to post fixture jobs.
- Some list assertions assume that no unrelated active jobs exist. Use a dedicated database and run suites sequentially.
- Email IDs use a timestamp to the second. Concurrent invocations can collide; this suite is intended for sequential local execution.
- Normal cleanup deletes fixture jobs, but retains test accounts, profiles, and uploaded resumes. Cleanup failure is printed as a warning and does not by itself change the runner's final status.
- Setup and application availability failures may prevent all cases from running. Inspect the complete terminal log as well as the result counts.
- The runner checks that the deleted job displays a 404 heading; it does not assert the HTTP status code.
- Reports and screenshots are overwritten on rerun. Copy any evidence needed for a submission before running the same suite again.
