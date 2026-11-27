"""
common.py - shared helpers for the TalentBridge Selenium tests (SQT project).

The test scripts import this file. It takes care of:
  * starting Chrome (a visible window by default, HEADLESS=1 for no window)
  * opening pages, typing, clicking and waiting for the next page
  * creating test accounts and jobs through the website itself
  * running numbered test cases (TC01, TC02 ...) and printing Pass / Fail
  * saving screenshots and a results file for the test report

Settings (environment variables, all optional):
  BASE_URL   address of the site      (default http://localhost/job_portal_v2)
  HEADLESS   1 = run Chrome without a window
  KEEP_DATA  1 = do not delete the test jobs at the end
"""
import csv
import json
import os
import platform
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

import selenium
from selenium import webdriver
from selenium.common.exceptions import (NoAlertPresentException, StaleElementReferenceException,
                                        TimeoutException, WebDriverException)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

# Print symbols such as ♥ or ✓ safely in every terminal (Windows included)
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

# ----------------------------------------------------------------- settings
BASE_URL = os.environ.get("BASE_URL", "http://localhost/job_portal_v2").rstrip("/")
HEADLESS = os.environ.get("HEADLESS", "0") == "1"
KEEP_DATA = os.environ.get("KEEP_DATA", "0") == "1"
WAIT_SECONDS = 15                                 # max wait for a page element (slow PCs too)
PASSWORD = "Test@1234"                            # password of every account the scripts create
RUN_ID = datetime.now().strftime("%m%d%H%M%S")    # makes the test emails unique on every run
HERE = Path(__file__).resolve().parent
FILES_DIR = HERE / "test_files"


class CheckFailed(AssertionError):
    """A check in a test case did not hold. The message becomes the 'Actual' result."""


class SetupError(RuntimeError):
    """The test data (accounts, jobs) could not be created."""


def check(condition, actual_if_false):
    if not condition:
        raise CheckFailed(actual_if_false)


# ------------------------------------------------------------------ browser
def start_browser():
    options = webdriver.ChromeOptions()
    if HEADLESS:
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1200,800")
        options.add_argument("--force-device-scale-factor=2")   # sharp screenshots
    options.add_experimental_option("prefs", {
        "credentials_enable_service": False,                     # no "Save password?" pop-ups
        "profile.password_manager_enabled": False,
        "profile.password_manager_leak_detection": False,
    })
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})   # lets us read console errors
    driver = webdriver.Chrome(options=options)   # Selenium Manager finds the right driver
    if HEADLESS:                                 # make the visible page area exactly 1200 x 800
        width, height = driver.execute_script("return [window.innerWidth, window.innerHeight];")
        driver.set_window_size(1200 + (1200 - width), 800 + (800 - height))
    else:
        driver.maximize_window()
    return driver


def wait(d, seconds=WAIT_SECONDS):
    return WebDriverWait(d, seconds, ignored_exceptions=(StaleElementReferenceException,))


def open_page(d, path=""):
    d.get(f"{BASE_URL}/{path.lstrip('/')}")


def current_path(d):
    """Current page relative to BASE_URL, e.g. '/jobs/5'."""
    base = urlparse(BASE_URL).path.rstrip("/")
    path = urlparse(d.current_url).path
    return (path[len(base):] if path.startswith(base) else path) or "/"


def find(d, css, seconds=WAIT_SECONDS):
    try:
        return wait(d, seconds).until(EC.presence_of_element_located((By.CSS_SELECTOR, css)))
    except TimeoutException:
        raise CheckFailed(f"Could not find '{css}' on page {current_path(d)}") from None


def visible(d, css, seconds=WAIT_SECONDS):
    try:
        return wait(d, seconds).until(EC.visibility_of_element_located((By.CSS_SELECTOR, css)))
    except TimeoutException:
        raise CheckFailed(f"'{css}' is not visible on page {current_path(d)}") from None


def fill(d, name, value):
    """Clear the form field with this name and type the value."""
    field = find(d, f"[name='{name}']")
    field.clear()
    if value:
        field.send_keys(value)
    return field


def type_text(d, css, value):
    box = find(d, css)
    box.clear()
    box.send_keys(value)
    return box


def scroll_to(d, element):
    d.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", element)


def click(d, element):
    """Scroll the element to the middle of the window, then click it."""
    scroll_to(d, element)
    element.click()
    return element


def click_and_wait(d, element, accept_confirm=False):
    """Click something that loads a new page and wait until the new page is there."""
    old_page = d.find_element(By.TAG_NAME, "html")
    label = element.text.strip() or element.get_attribute("value") or element.tag_name
    scroll_to(d, element)
    element.click()
    if accept_confirm:                        # e.g. "Delete this job?" -> OK
        wait(d, 5).until(EC.alert_is_present()).accept()
    try:
        wait(d, 20).until(EC.staleness_of(old_page))
        wait(d, 20).until(lambda drv: drv.execute_script("return document.readyState") == "complete")
    except TimeoutException:
        raise CheckFailed(f"Nothing happened after clicking '{label}'") from None


def submit(d, button=None):
    """Click the form's submit button and wait for the next page."""
    click_and_wait(d, button or find(d, "form button[type='submit']"))


def skip_browser_checks(d):
    """Switch off the browser's own 'required' checks so the server-side validation gets tested."""
    d.execute_script("document.querySelectorAll('form').forEach(f => f.noValidate = true);")


def set_value(d, element, value):
    """Set a field with JavaScript (date pickers ignore typed text in some browsers)."""
    d.execute_script("arguments[0].value = arguments[1];"
                     "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", element, value)


def text_of(element):
    """The element's real text (CSS such as text-transform: uppercase is ignored)."""
    return " ".join((element.get_attribute("textContent") or "").split())


def console_errors(d):
    """Error messages from the browser console, e.g. a request the server answered with 500."""
    try:
        return [entry["message"].replace(BASE_URL, "")
                for entry in d.get_log("browser") if entry.get("level") == "SEVERE"]
    except Exception:
        return []


def flash(d, kind):
    """Text of the coloured message box at the top of the page: kind = success / error / info."""
    boxes = d.find_elements(By.CSS_SELECTOR, f".alert-{kind}")
    return boxes[0].text.strip() if boxes else ""


def field_errors(d):
    """Red error texts shown under form fields."""
    return [e.text.strip() for e in d.find_elements(By.CSS_SELECTOR, ".field-error")]


def highlight(d, *elements):
    """Draw a red box around the important parts so they stand out in the screenshot."""
    for el in elements:
        d.execute_script("arguments[0].style.outline = '3px solid #e11d48';"
                         "arguments[0].style.outlineOffset = '3px';"
                         "arguments[0].setAttribute('data-sqt-highlight', '1');", el)
    if elements:
        scroll_to(d, elements[0])
        time.sleep(0.6)                       # let animations finish before the screenshot


def remove_highlights(d):
    """Take the red boxes away again (for the plain copy of a screenshot)."""
    d.execute_script("document.querySelectorAll('[data-sqt-highlight]').forEach(e => {"
                     " e.style.outline = ''; e.style.outlineOffset = '';"
                     " e.removeAttribute('data-sqt-highlight'); });")


def dismiss_alert(d):
    try:
        d.switch_to.alert.dismiss()
    except (NoAlertPresentException, WebDriverException):
        pass


# --------------------------------------------------- test data (via the UI)
def logout(d):
    open_page(d, "logout")


def login(d, email, password=PASSWORD):
    logout(d)
    open_page(d, "login")
    fill(d, "email", email)
    fill(d, "password", password)
    submit(d)
    if current_path(d).startswith("/login"):
        raise SetupError(f"Login failed for {email}: {flash(d, 'error') or field_errors(d)}")


def register(d, role, name, email, password=PASSWORD, upload=None):
    logout(d)
    open_page(d, "register")
    click(d, find(d, f"input[name='role'][value='{role}']"))
    fill(d, "name", name)
    fill(d, "email", email)
    fill(d, "password", password)
    fill(d, "confirm", password)
    if upload:
        find(d, "#file-input").send_keys(str(upload))
    submit(d)
    if "Account created" not in flash(d, "success"):
        raise SetupError(f"Could not register {email}: {field_errors(d)}")


def _save_profile_form(d, what):
    submit(d, find(d, "form[enctype='multipart/form-data'] button[type='submit']"))
    if flash(d, "success") != "Profile updated.":
        raise SetupError(f"{what} profile was not saved: {field_errors(d)}")


def save_employer_profile(d, company, industry, description, website):
    open_page(d, "profile")
    fill(d, "company_name", company)
    Select(find(d, "select[name='industry']")).select_by_visible_text(industry)
    fill(d, "description", description)
    fill(d, "website", website)
    _save_profile_form(d, "Employer")


def save_seeker_profile(d, headline, skills, years, cover_letter=""):
    open_page(d, "profile")
    fill(d, "headline", headline)
    fill(d, "skills", skills)
    fill(d, "years_experience", str(years))
    fill(d, "default_cover_letter", cover_letter)
    _save_profile_form(d, "Job seeker")


def post_job(d, title, category, job_type, location, salary, description, requirements, days_open=30):
    """Post a job as the logged-in employer and return its id."""
    open_page(d, "employer/create")
    fill(d, "title", title)
    Select(find(d, "select[name='category_id']")).select_by_visible_text(category)
    fill(d, "description", description)
    fill(d, "requirements", requirements)
    fill(d, "salary_range", salary)
    fill(d, "location", location)
    click(d, find(d, f"input[name='job_type'][value='{job_type}']"))
    deadline = find(d, "input[name='deadline']")
    server_today = date.fromisoformat(deadline.get_attribute("min"))   # the server's own date
    set_value(d, deadline, (server_today + timedelta(days=days_open)).isoformat())
    submit(d)
    if flash(d, "success") != "Job posted successfully.":
        raise SetupError(f"Job '{title}' was not posted: {field_errors(d)}")
    for row in d.find_elements(By.CSS_SELECTOR, "tbody tr"):
        if row.find_element(By.CSS_SELECTOR, "td strong").text.strip() == title:
            link = row.find_element(By.CSS_SELECTOR, "a[href*='/employer/edit/']").get_attribute("href")
            return int(link.rstrip("/").split("/")[-1])
    raise SetupError(f"Posted job '{title}' is missing from My Job Listings")


def delete_job(d, job_id):
    """Delete one of the logged-in employer's jobs (answers OK to the confirm box)."""
    open_page(d, "employer/dashboard")
    forms = d.find_elements(By.CSS_SELECTOR, f"form[action$='/employer/delete/{job_id}']")
    if forms:
        click_and_wait(d, forms[0].find_element(By.TAG_NAME, "button"), accept_confirm=True)


# ------------------------------------------------------------ upload files
def make_pdf(text):
    """Build a small, valid one-page PDF that shows the given text."""
    stream = f"BT /F1 20 Tf 72 760 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(pdf)


def resume_pdf():
    FILES_DIR.mkdir(exist_ok=True)
    path = FILES_DIR / "resume.pdf"
    if not path.exists():
        path.write_bytes(make_pdf("Test Seeker - Resume (SQT Selenium test file)"))
    return path


def pdf_of_size(n_bytes):
    """A real PDF padded to exactly n_bytes (for the 2 MB upload-limit test)."""
    folder = Path(tempfile.gettempdir()) / "sqt_test_files"
    folder.mkdir(exist_ok=True)
    path = folder / f"resume_{n_bytes}_bytes.pdf"
    if not path.exists() or path.stat().st_size != n_bytes:
        pdf = make_pdf(f"Resume of exactly {n_bytes} bytes")
        path.write_bytes(pdf + b"%" + b"0" * (n_bytes - len(pdf) - 1))
    return path


# ----------------------------------------------------------- test runner
class _Tee:
    """Send printed text to the terminal and to a log file at the same time."""

    def __init__(self, stream, path):
        self.stream, self.file = stream, open(path, "w", encoding="utf-8")
        self.encoding = "utf-8"

    def write(self, text):
        self.stream.write(text)
        self.file.write(text)

    def flush(self):
        self.stream.flush()
        self.file.flush()

    def isatty(self):
        return self.stream.isatty()


def _short(error):
    text = getattr(error, "msg", None) or str(error) or "no details"
    return text.strip().splitlines()[0][:200]


def app_is_running():
    try:
        with urlopen(f"{BASE_URL}/login", timeout=5) as response:
            return response.status == 200
    except Exception:
        return False


class TestRunner:
    """Runs the test cases one by one and prints them like:  Test Case : TC01 ... Status : Pass"""

    def __init__(self, module, slug):
        self.module, self.slug = module, slug
        self.cases, self.results = [], []
        self.shared = {"password": PASSWORD}      # values the case texts can use, e.g. {seeker_email}
        self.shots_dir = HERE / "screenshots" / slug          # with the red outlines
        self.plain_dir = self.shots_dir / "plain"             # same pictures without outlines
        self.results_dir = HERE / "results"
        self.driver = None
        self._current = None

    def case(self, tc_id, title, description, steps, data, expected):
        """Decorator that registers a test case function."""
        def register_case(func):
            self.cases.append({"id": tc_id, "title": title, "description": description,
                               "steps": steps, "data": data, "expected": expected, "func": func})
            return func
        return register_case

    def select(self, ids, module, slug):
        """Run only some of the test cases, as their own page/module with their own output files."""
        self.cases = [case for case in self.cases if case["id"] in ids]
        self.module, self.slug = module, slug
        self.shots_dir = HERE / "screenshots" / slug
        self.plain_dir = self.shots_dir / "plain"

    def shot(self, caption):
        """Save the browser as evidence: once with the red outlines and once as a plain copy."""
        case = self._current
        name = f"{case['id']}_{len(case['screenshots']) + 1}.png"
        marked, plain = self.shots_dir / name, self.plain_dir / name
        self.driver.save_screenshot(str(marked))
        remove_highlights(self.driver)
        self.driver.save_screenshot(str(plain))
        case["screenshots"].append({"file": marked.relative_to(HERE).as_posix(),
                                    "plain": plain.relative_to(HERE).as_posix(), "caption": caption,
                                    "page": f"{BASE_URL}{current_path(self.driver)}"})

    def _text(self, value):
        return value.format(**self.shared)

    def _run_case(self, d, case):
        case["screenshots"] = []
        self._current = case
        print("\n" + "=" * 70)
        print(f"Test Case : {case['id']}")
        print(f"Title     : {case['title']}")
        print("=" * 70)
        print(f"Expected  : {self._text(case['expected'])}")
        started = time.time()
        try:
            actual, status = case["func"](d) or "As expected", "Pass"
        except CheckFailed as problem:
            actual, status = str(problem), "Fail"
        except Exception as problem:          # Selenium errors, time-outs ...
            actual, status = f"{type(problem).__name__}: {_short(problem)}", "Fail"
        dismiss_alert(d)
        if not case["screenshots"]:
            try:
                self.shot("Screenshot when the test failed" if status == "Fail" else "Final state")
            except WebDriverException:
                pass
        print(f"Actual    : {actual}")
        print(f"Status    : {status}")
        for picture in case["screenshots"]:
            print(f"Screenshot: {picture['file']}  (plain copy in plain/)")
        self.results.append({
            "id": case["id"], "title": case["title"],
            "description": self._text(case["description"]),
            "steps": [self._text(step) for step in case["steps"]],
            "data": self._text(case["data"]), "expected": self._text(case["expected"]),
            "actual": actual, "status": status, "seconds": round(time.time() - started, 1),
            "screenshots": case["screenshots"],
        })
        return status == "Pass"

    def main(self, setup=None, cleanup=None):
        self.plain_dir.mkdir(parents=True, exist_ok=True)
        for old in [*self.shots_dir.glob("*.png"), *self.plain_dir.glob("*.png")]:
            old.unlink()
        self.results_dir.mkdir(exist_ok=True)
        sys.stdout = _Tee(sys.stdout, self.results_dir / f"{self.slug}_terminal_output.txt")

        started = datetime.now()
        print("=" * 70)
        print(f"TalentBridge - {self.module} - Selenium test run")
        print(f"Site    : {BASE_URL}")
        print(f"Started : {started:%Y-%m-%d %H:%M:%S}")
        print("=" * 70)
        if not app_is_running():
            print(f"\nCannot open {BASE_URL}/login")
            print("Start Apache and MySQL in XAMPP first, then run this script again.")
            sys.exit(2)

        self.driver = d = start_browser()
        browser = f"{d.capabilities.get('browserName', 'chrome').title()} {d.capabilities.get('browserVersion', '')}"
        setup_ok = True
        try:
            if setup:
                print("SETUP   : creating test accounts and jobs through the website ...")
                setup(d)
                print("SETUP   : done")
            for case in self.cases:
                self._run_case(d, case)
        except SetupError as problem:
            setup_ok = False
            print(f"\nSETUP FAILED: {problem}")
        except Exception as problem:          # Selenium error while creating the test data
            setup_ok = False
            print(f"\nSETUP FAILED: {type(problem).__name__}: {_short(problem)}")
        finally:
            if cleanup and not KEEP_DATA:
                try:
                    cleanup(d)
                except Exception as problem:
                    print(f"Cleanup warning: {_short(problem)}")
            d.quit()

        passed = sum(r["status"] == "Pass" for r in self.results)
        failed = len(self.results) - passed
        print("\n" + "=" * 70)
        print(f"SUMMARY - {self.module} ({len(self.results)} test cases)")
        print("=" * 70)
        for r in self.results:
            print(f"{r['id']:<6}{r['status']:<6}{r['title']}")
        print("-" * 70)
        print(f"Passed: {passed}   Failed: {failed}")
        print(f"ALL {len(self.results)} {self.module.upper()} TESTS COMPLETED")
        print("=" * 70)

        info = {"module": self.module, "base_url": BASE_URL, "browser": browser.strip(),
                "selenium": selenium.__version__, "python": platform.python_version(),
                "os": f"{platform.system()} {platform.release()}",
                "started": f"{started:%Y-%m-%d %H:%M:%S}", "finished": f"{datetime.now():%Y-%m-%d %H:%M:%S}",
                "passed": passed, "failed": failed, "data": {k: v for k, v in self.shared.items()},
                "cases": self.results}
        (self.results_dir / f"{self.slug}_results.json").write_text(json.dumps(info, indent=2, ensure_ascii=False),
                                                                     encoding="utf-8")
        with open(self.results_dir / f"{self.slug}_results.csv", "w", newline="", encoding="utf-8-sig") as sheet:
            writer = csv.writer(sheet)
            writer.writerow(["TC ID", "Test Case", "Description", "Test Data", "Expected Result",
                             "Actual Result", "Status"])
            for r in self.results:
                writer.writerow([r["id"], r["title"], r["description"], r["data"], r["expected"],
                                 r["actual"], r["status"]])
        sys.exit(0 if setup_ok and failed == 0 else 1)
