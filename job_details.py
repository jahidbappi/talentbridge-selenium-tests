"""
SQT Project - Selenium test script
Page   : Job Details Page (TalentBridge job portal)
Tests  : TC05 TC06 - Job details, view counter and saving a job
Run    : python job_details.py

Uses the test cases from test_job_seeker.py. The script creates its own
test data first and deletes the test jobs again at the end.
"""
from test_job_seeker import cleanup, runner, setup

runner.select(["TC05", "TC06"], "Job Details Page", "job_details")

if __name__ == "__main__":
    runner.main(setup=setup, cleanup=cleanup)
