"""
SQT Project - Selenium test script
Page   : Browse Jobs Page (TalentBridge job portal)
Tests  : TC01 TC02 TC03 TC04 - Login, live search, location filter and job type filter
Run    : python browse_jobs.py

Uses the test cases from test_job_seeker.py. The script creates its own
test data first and deletes the test jobs again at the end.
"""
from test_job_seeker import cleanup, runner, setup

runner.select(["TC01", "TC02", "TC03", "TC04"], "Browse Jobs Page", "browse_jobs")

if __name__ == "__main__":
    runner.main(setup=setup, cleanup=cleanup)
