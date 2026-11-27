"""
SQT Project - Selenium test script
Module : Job Seeker pages of the TalentBridge job portal (10 test cases)
Run    : python test_job_seeker.py

Before the tests start, the script creates its own test data through the
website: one employer (with a company profile) who posts 3 jobs, and one job
seeker (with a resume and skills). Every test case prints Expected / Actual /
Status and saves a screenshot in screenshots/job_seeker/ with the important
part outlined in red. At the end the 3 test jobs are deleted again.
"""
import random
import re

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from common import (PASSWORD, RUN_ID, CheckFailed, TestRunner, check, click, click_and_wait,
                    console_errors, current_path, delete_job, field_errors, find, flash, highlight,
                    login, logout, open_page, pdf_of_size, post_job, register, resume_pdf,
                    save_employer_profile, save_seeker_profile, skip_browser_checks, submit,
                    text_of, type_text, visible, wait)

runner = TestRunner("Job Seeker Module", "job_seeker")
S = runner.shared                 # test data shared by the test cases (ids, emails ...)

COMPANY = "SQT Demo Company Ltd"
COVER_LETTER = ("Dear Hiring Manager, I am a junior QA engineer with hands-on experience in Python, "
                "Selenium and SQL. I would be glad to join your team.")
EMPLOYER_NAMES = ["Kamal Hossain", "Farhana Akter", "Rashed Khan", "Sabrina Islam", "Imran Chowdhury"]
SEEKER_NAMES = ["Nusrat Jahan", "Tanvir Hasan", "Sadia Rahman", "Mahmudul Hasan", "Ayesha Siddika",
                "Rakib Hossain"]


# ----------------------------------------------------------- test data
def setup(d):
    S["employer_name"] = random.choice(EMPLOYER_NAMES)     # random test names on every run
    S["seeker_name"] = random.choice(SEEKER_NAMES)
    S["employer_email"] = f"employer.{RUN_ID}@sqt.test"
    S["seeker_email"] = f"seeker.{RUN_ID}@sqt.test"

    register(d, "employer", S["employer_name"], S["employer_email"])
    login(d, S["employer_email"])
    save_employer_profile(d, COMPANY, "Technology", "Demo company used for SQT Selenium testing.",
                          "https://example.com")
    S["job_a"] = post_job(d, "QA Automation Engineer", "Engineering", "Full-time", "Dhaka",
                          "50,000 - 70,000 BDT", "Test our web applications with Python and Selenium.",
                          "SQL, Git", days_open=30)
    S["job_b"] = post_job(d, "UI/UX Designer", "Design", "Part-time", "Chattogram", "",
                          "Design clean screens in Figma.", "CSS, HTML", days_open=20)
    S["job_c"] = post_job(d, "Data Analyst", "Data Science", "Remote", "Dhaka (Remote)",
                          "40,000 - 55,000 BDT", "Analyse hiring data with SQL and Python.", "Excel",
                          days_open=45)

    register(d, "seeker", S["seeker_name"], S["seeker_email"], upload=resume_pdf())
    login(d, S["seeker_email"])
    save_seeker_profile(d, "Junior QA Engineer", "Python, Selenium, SQL, Kotlin", 1)
    logout(d)
    print(f"          employer {S['employer_name']} <{S['employer_email']}> posted jobs "
          f"#{S['job_a']}, #{S['job_b']}, #{S['job_c']}")
    print(f"          job seeker {S['seeker_name']} <{S['seeker_email']}> (password {PASSWORD})")


def cleanup(d):
    print("\nCLEANUP : deleting the 3 test jobs (their applications are deleted with them)")
    login(d, S["employer_email"])
    for key in ("job_a", "job_b", "job_c"):
        if key in S:
            delete_job(d, S[key])


# ------------------------------------------------------------- helpers
def open_as_seeker(d, path):
    """Open a page as the test job seeker (logs in first if needed)."""
    open_page(d, path)
    if current_path(d).startswith("/login"):
        login(d, S["seeker_email"])
        open_page(d, path)


def job_cards(d):
    return d.find_elements(By.CSS_SELECTOR, "#jobs-container .job-card")


def card_info(card):
    link = card.find_element(By.CSS_SELECTOR, "a[href*='/jobs/']").get_attribute("href")
    return {"id": int(link.rstrip("/").split("/")[-1]),
            "title": text_of(card.find_element(By.TAG_NAME, "h3")),
            "type": text_of(card.find_elements(By.CSS_SELECTOR, ".meta .badge")[-1])}


def card_of(d, job_id):
    for card in job_cards(d):
        if card.find_elements(By.CSS_SELECTOR, f"a[href$='/jobs/{job_id}']"):
            return card
    raise CheckFailed(f"Job #{job_id} is not in the job list")


def wait_for_list(d, condition, problem):
    """Wait until the live-updating job list meets the condition (a function of the listed jobs)."""
    shown = []

    def ready(driver):
        nonlocal shown
        shown = [card_info(card) for card in job_cards(driver)]
        return condition(shown)

    try:
        wait(d).until(ready)
    except TimeoutException:
        raise CheckFailed(f"{problem}. List shows: {[j['title'] for j in shown] or 'no jobs'}") from None
    return shown


def view_count(d):
    label = d.find_element(By.XPATH, "//span[contains(normalize-space(.), ' views')]")
    return int(re.search(r"([\d,]+)\s+views", label.text).group(1).replace(",", "")), label


def application_row(d, job_title):
    for row in d.find_elements(By.CSS_SELECTOR, ".table-wrap tbody tr"):
        if row.find_element(By.CSS_SELECTOR, "td strong").text.strip() == job_title:
            return row
    raise CheckFailed(f"'{job_title}' is not listed in My Applications")


def upload_resume_and_submit(d, pdf):
    letter = find(d, "#cover-letter-ta")
    if not letter.get_attribute("value").strip():
        letter.send_keys(COVER_LETTER)
    click(d, find(d, "input[name='resume_choice'][value='new']"))
    file_box = find(d, "#resume-file")
    wait(d).until(lambda driver: file_box.is_enabled())
    file_box.send_keys(str(pdf))
    submit(d)


# ---------------------------------------------------------- test cases
@runner.case(
    "TC01", "Job seeker login opens the Browse Jobs page",
    description="Checks that a registered job seeker can sign in and is taken straight to the job "
                "board, where the search box and the filters are ready to use.",
    steps=["Open the Login page", "Enter the job seeker's email and password", "Click 'Sign In'"],
    data="Job seeker: {seeker_name}  |  Email: {seeker_email}  |  Password: {password}",
    expected="The Browse Jobs page (/jobs) opens with the search box, the filters and the job list")
def tc01(d):
    logout(d)
    open_page(d, "login")
    find(d, "input[name='email']").send_keys(S["seeker_email"])
    find(d, "input[name='password']").send_keys(PASSWORD)
    submit(d)
    check(current_path(d) == "/jobs", f"Landed on {current_path(d)} instead of /jobs")
    check(d.title == "Browse Jobs — TalentBridge", f"Page title was '{d.title}'")
    heading, search, filters = visible(d, ".page-header h1"), visible(d, "#search-input"), visible(d, ".filters")
    user = find(d, ".nav-name").text.strip()
    highlight(d, heading, search, filters)
    runner.shot("Browse Jobs page right after login")
    return (f"Opened /jobs (title '{d.title}'); search box and filters are visible; "
            f"navbar shows '{user}'")


@runner.case(
    "TC02", "Live search finds a job by its title",
    description="Checks the live search: typing a job title must update the job list immediately, "
                "without reloading the page, and show only the matching jobs.",
    steps=["Log in as the job seeker and open Browse Jobs", "Type 'QA Automation Engineer' in the search box",
           "Wait for the job list to update"],
    data="Keyword: QA Automation Engineer",
    expected="Only 'QA Automation Engineer' jobs are listed, including the one posted for this test")
def tc02(d):
    open_as_seeker(d, "jobs")
    console_errors(d)                                     # forget older browser messages
    box = type_text(d, "#search-input", "QA Automation Engineer")
    try:
        shown = wait_for_list(
            d, lambda jobs: jobs and all(j["title"] == "QA Automation Engineer" for j in jobs)
            and any(j["id"] == S["job_a"] for j in jobs),
            "The job list did not change after typing the keyword")
    except CheckFailed as problem:
        errors = [message for message in console_errors(d) if "/api/jobs" in message]
        highlight(d, box, find(d, "#job-count"), find(d, "#jobs-container"))
        runner.shot("Keyword typed, but the job list did not change")
        detail = f" Browser console: {errors[0]}" if errors else ""
        raise CheckFailed(f"{problem}.{detail}") from None
    counter = find(d, "#job-count").text.strip()
    highlight(d, find(d, "#search-input"), find(d, "#job-count"), card_of(d, S["job_a"]))
    runner.shot("Search results for 'QA Automation Engineer'")
    return f"List updated without a page reload: '{counter}' - " + ", ".join(j["title"] for j in shown)


@runner.case(
    "TC03", "Location with no matching job shows an empty-result message",
    description="Negative test: filtering by a location where no job is offered must not show any "
                "job and must tell the user clearly that nothing matched.",
    steps=["Open Browse Jobs", "Type 'Sylhet' in the Location filter box", "Wait for the job list to update"],
    data="Location: Sylhet (none of the jobs is in Sylhet)",
    expected="No job cards; the message 'No jobs match your search.' and the counter '0 jobs found' are shown")
def tc03(d):
    open_as_seeker(d, "jobs")
    location = type_text(d, "#filter-location", "Sylhet")
    try:
        wait(d).until(lambda driver: driver.find_element(By.ID, "no-results").is_displayed())
    except TimeoutException:
        raise CheckFailed(f"No empty-result message; counter says '{find(d, '#job-count').text}'") from None
    message = find(d, "#no-results").text.strip().splitlines()[-1]
    counter = find(d, "#job-count").text.strip()
    check(message == "No jobs match your search." and counter == "0 jobs found" and not job_cards(d),
          f"Message '{message}', counter '{counter}', {len(job_cards(d))} cards")
    highlight(d, location, find(d, "#job-count"), find(d, "#no-results"))
    runner.shot("No jobs in Sylhet")
    return f"No job cards; message '{message}' and counter '{counter}' shown"


@runner.case(
    "TC04", "Job Type filter shows only Part-time jobs",
    description="Checks the Job Type filter: after choosing 'Part-time', only part-time jobs may stay "
                "in the list and the full-time and remote jobs must disappear.",
    steps=["Open Browse Jobs", "Choose 'Part-time' in the Job Type drop-down", "Wait for the job list to update"],
    data="Job Type filter: Part-time",
    expected="Only Part-time jobs are listed: 'UI/UX Designer' is shown, the Full-time and Remote test jobs are hidden")
def tc04(d):
    open_as_seeker(d, "jobs")
    Select(find(d, "#filter-type")).select_by_visible_text("Part-time")
    shown = wait_for_list(
        d, lambda jobs: jobs and all(j["type"] == "Part-time" for j in jobs)
        and any(j["id"] == S["job_b"] for j in jobs),
        "The list still shows jobs that are not Part-time")
    listed = {j["id"] for j in shown}
    check(S["job_a"] not in listed and S["job_c"] not in listed, "Full-time / Remote test jobs are still listed")
    highlight(d, find(d, "#filter-type"), card_of(d, S["job_b"]))
    runner.shot("Job list filtered to Part-time")
    return (f"'{find(d, '#job-count').text.strip()}' - all Part-time ("
            + ", ".join(j["title"] for j in shown) + "); Full-time and Remote jobs hidden")


@runner.case(
    "TC05", "Job details page shows the full job information",
    description="Checks that 'View & Apply' opens the job details page with all the information a "
                "job seeker needs, and that the page counts every visit.",
    steps=["Open Browse Jobs", "Click 'View & Apply' on 'QA Automation Engineer'",
           "Check the title, company, salary, description and requirements", "Refresh the page and compare the view counter"],
    data="Job: QA Automation Engineer, SQT Demo Company Ltd, 50,000 - 70,000 BDT",
    expected="All job details are shown and the view counter goes up by 1 after a refresh")
def tc05(d):
    open_as_seeker(d, "jobs")
    click_and_wait(d, card_of(d, S["job_a"]).find_element(By.CSS_SELECTOR, "a[href*='/jobs/']"))
    check(current_path(d) == f"/jobs/{S['job_a']}", f"Opened {current_path(d)} instead of the job page")
    page = find(d, "body").text
    for text in ("QA Automation Engineer", COMPANY, "50,000 - 70,000 BDT",
                 "Test our web applications with Python and Selenium.", "SQL, Git"):
        check(text in page, f"'{text}' is missing on the job details page")
    before, _ = view_count(d)
    d.refresh()
    after, counter = view_count(d)
    check(after == before + 1, f"View counter went from {before} to {after}")
    highlight(d, find(d, "h1"), counter)
    runner.shot("Job details page (views counter after refresh)")
    return (f"Title, company, salary, description and requirements shown; "
            f"views went from {before} to {after} after a refresh")


@runner.case(
    "TC06", "Save a job and find it on the Saved Jobs page",
    description="Checks the bookmark (heart) button: saving a job must update the button straight "
                "away and the job must then appear on the Saved Jobs page.",
    steps=["Open the 'QA Automation Engineer' details page", "Click the heart (♡) button",
           "Open the 'Saved' page from the menu"],
    data="Job: QA Automation Engineer",
    expected="The button changes to ♥ with the label 'Saved' and the job is listed on the Saved Jobs page")
def tc06(d):
    open_as_seeker(d, f"jobs/{S['job_a']}")
    label = find(d, "#save-label")
    check(label.text.strip() == "Save Job", f"The job was already saved (label '{label.text.strip()}')")
    click(d, find(d, "#save-btn"))
    try:
        wait(d).until(lambda driver: driver.find_element(By.ID, "save-label").text.strip() == "Saved")
    except TimeoutException:
        raise CheckFailed(f"Label still says '{find(d, '#save-label').text.strip()}' after clicking") from None
    heart = find(d, "#save-btn").text.strip()
    highlight(d, find(d, "#save-btn"), find(d, "#save-label"))
    runner.shot("Heart button after clicking it")
    open_page(d, "saved-jobs")
    saved = [card for card in d.find_elements(By.CSS_SELECTOR, ".job-card")
             if card.find_elements(By.CSS_SELECTOR, f"a[href$='/jobs/{S['job_a']}']")]
    check(saved, "The job is not listed on the Saved Jobs page")
    highlight(d, saved[0])
    runner.shot("Saved Jobs page")
    return f"Button changed to '{heart}' with label 'Saved'; the job is listed on the Saved Jobs page"


@runner.case(
    "TC07", "Applying with an empty cover letter is rejected",
    description="Negative test: the job seeker tries to apply without writing a cover letter. The "
                "browser's own 'required' check is switched off so that the server-side "
                "validation is tested.",
    steps=["Open the application form for 'QA Automation Engineer'", "Leave the Cover Letter box empty",
           "Click 'Submit Application'"],
    data="Cover letter: (empty)  |  Resume: profile resume",
    expected="The application is not sent and 'Cover letter is required.' appears under the Cover Letter box")
def tc07(d):
    open_as_seeker(d, f"apply/{S['job_a']}")
    check(current_path(d) == f"/apply/{S['job_a']}", f"Application form did not open ({current_path(d)})")
    skip_browser_checks(d)
    find(d, "#cover-letter-ta").clear()
    submit(d)
    errors = field_errors(d)
    check(current_path(d) == f"/apply/{S['job_a']}" and "Cover letter is required." in errors,
          f"Errors shown: {errors or 'none'} (page {current_path(d)})")
    highlight(d, find(d, "#cover-letter-ta"), find(d, "#cover-letter-group .field-error"))
    runner.shot("Error under the empty Cover Letter box")
    return "Stayed on the application form; error 'Cover letter is required.' shown"


@runner.case(
    "TC08", "Apply for a job with a cover letter and the profile resume",
    description="Checks the main job-seeker task: sending an application. After a successful "
                "application the job must show up in My Applications with the status 'Submitted'.",
    steps=["Open the application form for 'QA Automation Engineer'", "Write a cover letter",
           "Keep 'Use my profile resume' selected", "Click 'Submit Application'"],
    data="Cover letter: 'Dear Hiring Manager, I am a junior QA engineer…'  |  Resume: profile resume (resume.pdf)",
    expected="'Application submitted successfully!' is shown and My Applications lists the job as 'Submitted'")
def tc08(d):
    open_as_seeker(d, f"apply/{S['job_a']}")
    letter = find(d, "#cover-letter-ta")
    letter.clear()
    letter.send_keys(COVER_LETTER)
    check(find(d, "input[name='resume_choice'][value='profile']").is_selected(),
          "'Use my profile resume' was not selected")
    submit(d)
    message = flash(d, "success")
    check(current_path(d) == "/my-applications" and message == "Application submitted successfully!",
          f"Got '{message or flash(d, 'error') or field_errors(d)}' on {current_path(d)}")
    row = application_row(d, "QA Automation Engineer")
    status = text_of(row.find_element(By.CSS_SELECTOR, ".badge"))
    check(status == "Submitted", f"Status is '{status}' instead of 'Submitted'")
    highlight(d, find(d, ".alert-success"), row)
    runner.shot("My Applications after applying")
    return f"'{message}' shown; My Applications lists 'QA Automation Engineer' ({COMPANY}) as '{status}'"


@runner.case(
    "TC09", "The same job cannot be applied for twice",
    description="Negative test: the job seeker opens the application form again for a job they have "
                "already applied to. The portal must block a second application.",
    steps=["Open the application form for 'QA Automation Engineer' again (same seeker)"],
    data="Job: QA Automation Engineer (already applied in TC08)",
    expected="Redirect to the job page with 'You have already applied to this job.' and an 'Applied' "
             "label instead of the 'Apply Now' button")
def tc09(d):
    open_as_seeker(d, f"apply/{S['job_a']}")
    info = flash(d, "info")
    check(current_path(d) == f"/jobs/{S['job_a']}" and info == "You have already applied to this job.",
          f"Still on {current_path(d)}; message '{info}'")
    applied = d.find_elements(By.CSS_SELECTOR, "span.btn-success")
    apply_now = d.find_elements(By.CSS_SELECTOR, f"a[href$='/apply/{S['job_a']}']")
    check(applied and not apply_now, "The 'Apply Now' button is still offered")
    highlight(d, find(d, ".alert-info"), applied[0])
    runner.shot("Second application blocked")
    return f"Sent back to the job page with '{info}'; the button now reads '{text_of(applied[0])}'"


@runner.case(
    "TC10", "Resume size limit: 2 MB + 1 byte rejected, exactly 2 MB accepted",
    description="Boundary value test on the 2 MB resume limit. While applying, the job seeker uploads "
                "a different resume: a file 1 byte over the limit must be rejected and a file of "
                "exactly 2 MB must be accepted.",
    steps=["Open the application form for 'UI/UX Designer' and write a cover letter",
           "Choose 'Upload a different resume', upload the 2 MB + 1 byte PDF and submit",
           "Choose 'Upload a different resume' again, upload the exactly 2 MB PDF and submit"],
    data="resume_2097153_bytes.pdf (2 MB + 1 byte)  |  resume_2097152_bytes.pdf (exactly 2 MB)",
    expected="2 MB + 1 byte: error 'File exceeds 2 MB limit.'  |  exactly 2 MB: 'Application submitted successfully!'")
def tc10(d):
    limit = 2 * 1024 * 1024
    open_as_seeker(d, f"apply/{S['job_b']}")
    upload_resume_and_submit(d, pdf_of_size(limit + 1))
    errors = field_errors(d)
    check("File exceeds 2 MB limit." in errors,
          f"The 2 MB + 1 byte file was not rejected (errors: {errors or 'none'}, page {current_path(d)})")
    error_box = d.find_element(By.XPATH, "//div[@class='field-error' and contains(., 'File exceeds')]")
    highlight(d, find(d, "#resume-file"), error_box)
    runner.shot("2 MB + 1 byte resume rejected")
    upload_resume_and_submit(d, pdf_of_size(limit))
    message = flash(d, "success")
    check(message == "Application submitted successfully!",
          f"The exactly 2 MB file was not accepted: '{message}' {field_errors(d)}")
    row = application_row(d, "UI/UX Designer")
    highlight(d, find(d, ".alert-success"), row)
    runner.shot("Exactly 2 MB resume accepted")
    return (f"{limit + 1:,} bytes -> 'File exceeds 2 MB limit.'; "
            f"{limit:,} bytes -> '{message}'")


if __name__ == "__main__":
    runner.main(setup=setup, cleanup=cleanup)
