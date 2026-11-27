"""
SQT Project - Selenium test script
Page   : Apply for a Job Page (TalentBridge job portal)
Tests  : TC07 TC08 TC09 TC10 - Cover letter check, applying, duplicate check and the 2 MB resume limit
Run    : python apply_job.py

Uses the test cases from test_job_seeker.py. The script creates its own
test data first and deletes the test jobs again at the end.
"""
from test_job_seeker import cleanup, runner, setup

runner.select(["TC07", "TC08", "TC09", "TC10"], "Apply for a Job Page", "apply_job")

if __name__ == "__main__":
    runner.main(setup=setup, cleanup=cleanup)
