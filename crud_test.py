"""
SQT Project - Selenium test script
Module : CRUD operations on a job post (TalentBridge job portal)
Tests  : TC01 Create  TC02 Read  TC03 Update  TC04 Update (invalid)  TC05 Delete
Run    : python crud_test.py

The employer creates, updates and deletes a job through the website, and the
job seeker checks each change on the Browse Jobs and Job Details pages.
Before the tests start, the script registers its own employer and job seeker.
"""
import random

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from common import (PASSWORD, RUN_ID, CheckFailed, TestRunner, check, click, current_path,
                    delete_job, field_errors, fill, find, flash, highlight, login, open_page,
                    post_job, register, resume_pdf, save_employer_profile, save_seeker_profile,
                    skip_browser_checks, submit, text_of, wait)

runner = TestRunner("CRUD Operations", "crud")
S = runner.shared

COMPANY = "SQT Demo Company Ltd"
JOB = {"title": "Junior QA Tester", "category": "Engineering", "type": "Full-time", "location": "Dhaka",
       "salary": "30,000 - 40,000 BDT", "description": "Write and run manual and Selenium test cases.",
       "requirements": "Python, Selenium"}
NEW = {"title": "Senior QA Tester", "location": "Sylhet", "salary": "60,000 - 80,000 BDT"}
NAMES = ["Kamal Hossain", "Farhana Akter", "Rashed Khan", "Sabrina Islam", "Nusrat Jahan", "Tanvir Hasan",
         "Sadia Rahman", "Rakib Hossain"]


# ----------------------------------------------------------- test data
def setup(d):
    S["employer_name"], S["seeker_name"] = random.sample(NAMES, 2)
    S["employer_email"] = f"crud.employer.{RUN_ID}@sqt.test"
    S["seeker_email"] = f"crud.seeker.{RUN_ID}@sqt.test"
    S.update({f"job_{k}": v for k, v in JOB.items()})
    S.update({f"new_{k}": v for k, v in NEW.items()})
    register(d, "employer", S["employer_name"], S["employer_email"])
    login(d, S["employer_email"])
    save_employer_profile(d, COMPANY, "Technology", "Demo company used for SQT Selenium testing.",
                          "https://example.com")
    register(d, "seeker", S["seeker_name"], S["seeker_email"], upload=resume_pdf())
    login(d, S["seeker_email"])
    save_seeker_profile(d, "Junior QA Engineer", "Python, Selenium, SQL", 1)
    print(f"          employer   {S['employer_name']} <{S['employer_email']}> (password {PASSWORD})")
    print(f"          job seeker {S['seeker_name']} <{S['seeker_email']}> (password {PASSWORD})")


def cleanup(d):
    if "job_id" in S and not S.get("deleted"):          # only if TC05 did not delete it
        print("\nCLEANUP : deleting the test job")
        login(d, S["employer_email"])
        delete_job(d, S["job_id"])


# ------------------------------------------------------------- helpers
def as_user(d, who, path):
    """Open a page logged in as the employer or the job seeker."""
    if S.get("logged_in") != who:
        login(d, S[f"{who}_email"])
        S["logged_in"] = who
    open_page(d, path)


def dashboard_row(d, title):
    for row in d.find_elements(By.CSS_SELECTOR, "tbody tr"):
        if text_of(row.find_element(By.CSS_SELECTOR, "td strong")) == title:
            return row
    return None


def need_job():
    check("job_id" in S, "No job to test: TC01 (Create) did not create one")


# ---------------------------------------------------------- test cases
@runner.case(
    "TC01", "CREATE - Employer posts a new job",
    description="Checks that an employer can create a job post and that it appears in My Job Listings.",
    steps=["Log in as the employer", "Open 'Post a Job'", "Fill in title, category, type, location, "
           "salary, description and deadline", "Click 'Post Job'"],
    data="Title: {job_title} | Category: {job_category} | Type: {job_type} | Location: {job_location} "
         "| Salary: {job_salary}",
    expected="Message 'Job posted successfully.' and the job is listed in My Job Listings")
def tc01(d):
    as_user(d, "employer", "employer/dashboard")
    S["job_id"] = post_job(d, JOB["title"], JOB["category"], JOB["type"], JOB["location"], JOB["salary"],
                           JOB["description"], JOB["requirements"], days_open=30)
    row = dashboard_row(d, JOB["title"])
    check(row is not None, f"'{JOB['title']}' is missing from My Job Listings")
    highlight(d, find(d, ".alert-success"), row)
    runner.shot("My Job Listings after posting the job")
    return f"'Job posted successfully.' shown; '{JOB['title']}' (job #{S['job_id']}) is in My Job Listings"


@runner.case(
    "TC02", "READ - Job seeker finds and views the new job",
    description="Checks that the created job can be read by a job seeker on Browse Jobs and on its "
                "Job Details page with the same data the employer entered.",
    steps=["Log in as the job seeker", "Open Browse Jobs and find the job",
           "Open the Job Details page", "Compare title, company, location, salary and description"],
    data="Job: {job_title}, {job_location}, {job_salary}",
    expected="The job is listed on Browse Jobs and its details page shows the data that was entered")
def tc02(d):
    need_job()
    as_user(d, "seeker", "jobs")
    link = f"#jobs-container a[href$='/jobs/{S['job_id']}']"
    try:
        card = wait(d).until(lambda drv: drv.find_element(By.CSS_SELECTOR, link)
                             .find_element(By.XPATH, "./ancestor::*[contains(@class,'job-card')]"))
    except TimeoutException:
        raise CheckFailed(f"'{JOB['title']}' is not listed on Browse Jobs") from None
    highlight(d, card)
    runner.shot("Browse Jobs with the new job")
    open_page(d, f"jobs/{S['job_id']}")
    page = find(d, "body").text
    for text in (JOB["title"], COMPANY, JOB["location"], JOB["salary"], JOB["description"]):
        check(text in page, f"'{text}' is missing on the Job Details page")
    highlight(d, find(d, "h1"))
    runner.shot("Job Details page of the new job")
    return "Job listed on Browse Jobs; details page shows title, company, location, salary and description"


@runner.case(
    "TC03", "UPDATE - Employer edits the job",
    description="Checks that an employer can change a job post and that the job seeker sees the new data.",
    steps=["Log in as the employer", "Click 'Edit' on the job", "Change the title, location and salary",
           "Click 'Save Changes'", "Open the job as the job seeker"],
    data="New title: {new_title} | New location: {new_location} | New salary: {new_salary}",
    expected="Message 'Job updated successfully.', the new title in My Job Listings and the new data "
             "on the Job Details page")
def tc03(d):
    need_job()
    as_user(d, "employer", f"employer/edit/{S['job_id']}")
    fill(d, "title", NEW["title"])
    fill(d, "location", NEW["location"])
    fill(d, "salary_range", NEW["salary"])
    submit(d)
    message = flash(d, "success")
    check(message == "Job updated successfully.", f"Message was '{message or field_errors(d)}'")
    row = dashboard_row(d, NEW["title"])
    check(row is not None, f"'{NEW['title']}' is not in My Job Listings")
    check(dashboard_row(d, JOB["title"]) is None, f"The old title '{JOB['title']}' is still listed")
    highlight(d, find(d, ".alert-success"), row)
    runner.shot("My Job Listings after editing the job")
    as_user(d, "seeker", f"jobs/{S['job_id']}")
    page = find(d, "body").text
    for text in NEW.values():
        check(text in page, f"Job Details page does not show the new value '{text}'")
    highlight(d, find(d, "h1"))
    runner.shot("Job Details page shows the new data")
    return (f"'Job updated successfully.' shown; title is now '{NEW['title']}', location "
            f"'{NEW['location']}', salary '{NEW['salary']}' on both pages")


@runner.case(
    "TC04", "UPDATE (invalid) - Saving the job with an empty title is rejected",
    description="Checks the validation of the edit form: a job cannot be saved without a title and the "
                "old data must stay unchanged.",
    steps=["Log in as the employer", "Click 'Edit' on the job", "Clear the Job Title field",
           "Click 'Save Changes'"],
    data="Job Title: (empty)",
    expected="Error 'Title is required.' under the title field and the job keeps its title "
             "'{new_title}'")
def tc04(d):
    need_job()
    as_user(d, "employer", f"employer/edit/{S['job_id']}")
    skip_browser_checks(d)                     # test the server-side check, not the browser's
    fill(d, "title", "")
    submit(d)
    errors = field_errors(d)
    check("Title is required." in errors, f"No 'Title is required.' error; errors shown: {errors or 'none'}")
    error = d.find_element(By.XPATH, "//div[@class='field-error'][normalize-space(.)='Title is required.']")
    highlight(d, find(d, "input[name='title']"), error)
    runner.shot("Edit form with the empty title error")
    open_page(d, "employer/dashboard")
    check(dashboard_row(d, NEW["title"]) is not None, "The job lost its title after the rejected save")
    return f"'Title is required.' shown; the job still has the title '{NEW['title']}'"


@runner.case(
    "TC05", "DELETE - Employer deletes the job",
    description="Checks that an employer can delete a job post and that it is no longer available to "
                "job seekers.",
    steps=["Log in as the employer", "Click 'Delete' on the job and confirm with OK",
           "As the job seeker, open the old job link"],
    data="Job: {new_title}",
    expected="Message 'Job deleted.', the job is gone from My Job Listings and its link shows the 404 page")
def tc05(d):
    need_job()
    as_user(d, "employer", "employer/dashboard")
    delete_job(d, S["job_id"])
    message = flash(d, "success")
    check(message == "Job deleted.", f"Message was '{message}'")
    check(dashboard_row(d, NEW["title"]) is None, f"'{NEW['title']}' is still in My Job Listings")
    S["deleted"] = True
    highlight(d, find(d, ".alert-success"))
    runner.shot("My Job Listings after deleting the job")
    as_user(d, "seeker", f"jobs/{S['job_id']}")
    heading = text_of(find(d, "h1"))
    check(heading == "404", f"The old job link still opens a page with the heading '{heading}'")
    highlight(d, find(d, "h1"))
    runner.shot("Old job link shows the 404 page")
    return f"'Job deleted.' shown; job removed from My Job Listings; /jobs/{S['job_id']} shows 404"


if __name__ == "__main__":
    runner.main(setup=setup, cleanup=cleanup)
