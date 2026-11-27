# TalentBridge Selenium Tests

Browser automation for the TalentBridge job portal, covering job discovery, applications, and employer CRUD operations with Python and Selenium WebDriver.

[![Python checks](https://github.com/jahidbappi/talentbridge-selenium-tests/actions/workflows/python-checks.yml/badge.svg)](https://github.com/jahidbappi/talentbridge-selenium-tests/actions/workflows/python-checks.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-WebDriver-43B02A?logo=selenium&logoColor=white)

Built as a Software Quality Testing (SQT) academic project. The suite contains **15 test cases**: 10 for job seekers and 5 for creating, reading, updating, and deleting a job post. Each run produces screenshots, structured reports, and terminal output with expected and actual results.

## Installation

### Prerequisites

- Python 3.12 or later and Google Chrome.
- A separate, working TalentBridge PHP/MySQL installation, typically served by XAMPP at `http://localhost/job_portal_v2`.
- The application's database imported and its **Engineering**, **Design**, and **Data Science** categories available. The company profile form must offer **Technology** as an industry.
- The application set to English; assertions use English labels and messages.

This repository contains the test suite. The TalentBridge application and database are separate prerequisites. Start Apache and MySQL before running browser tests. Use a local test database: the scripts create accounts, upload generated resumes, and create and delete jobs.

### macOS / Linux

```bash
git clone https://github.com/jahidbappi/talentbridge-selenium-tests.git
cd talentbridge-selenium-tests
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
git clone https://github.com/jahidbappi/talentbridge-selenium-tests.git
cd talentbridge-selenium-tests
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Selenium Manager resolves ChromeDriver automatically. Its first run may need internet access to download a compatible driver.

## Quick start

In VS Code, open this folder and choose **Terminal → New Terminal**. With the virtual environment activated on macOS or Linux, run:

```bash
python test_job_seeker.py
python crud_test.py
```

On Windows, activation is optional; use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe test_job_seeker.py
.\.venv\Scripts\python.exe crud_test.py
```

Chrome opens visibly by default. The terminal prints each test's ID, expected result, actual result, and Pass/Fail status.

| Scope | Command | Cases |
| --- | --- | --- |
| All job seeker scenarios | `python test_job_seeker.py` | TC01–TC10 |
| Browse Jobs | `python browse_jobs.py` | TC01–TC04 |
| Job Details and saved jobs | `python job_details.py` | TC05–TC06 |
| Applications and upload boundaries | `python apply_job.py` | TC07–TC10 |
| Employer CRUD | `python crud_test.py` | TC01–TC05 |

The two suites use separate TC numbering. In VS Code, **Cmd+Shift+B** / **Ctrl+Shift+B** runs the job seeker task; **Terminal → Run Task** also offers CRUD.

## Configuration

Settings are read from environment variables; no `.env` loader is required.

| Variable | Default | Purpose |
| --- | --- | --- |
| `BASE_URL` | `http://localhost/job_portal_v2` | TalentBridge application address |
| `HEADLESS` | `0` | Set to `1` to run Chrome without a window |
| `KEEP_DATA` | `0` | Set to `1` to skip the runner's final cleanup |

```bash
HEADLESS=1 python test_job_seeker.py
BASE_URL=http://localhost/other_folder python crud_test.py
```

PowerShell equivalent:

```powershell
$env:HEADLESS = "1"
.\.venv\Scripts\python.exe test_job_seeker.py
```

Each invocation creates an employer and job seeker with generated `@sqt.test` emails. `Test@1234` is a **public dummy password** used only for these local test accounts. The scripts handle registration and login automatically.

By default, cleanup removes the test jobs; accounts, profiles, and uploaded resumes remain in the application's database/storage. `KEEP_DATA=1` skips final cleanup, but CRUD TC05 still deletes its job as part of the test. Run scripts sequentially: email IDs have second-level timestamps, and parallel runs can affect shared job-list assertions.

## Reports and screenshots

Outputs are generated locally and excluded from Git:

```text
results/
  job_seeker_results.json
  job_seeker_results.csv
  job_seeker_terminal_output.txt
  crud_results.json
  crud_results.csv
  crud_terminal_output.txt
screenshots/
  job_seeker/           # screenshots with relevant elements outlined
    plain/              # copies without outlines
  crud/
    plain/
```

Page-specific runs use their own output names, such as `browse_jobs_results.json`. Re-running a suite replaces its previous reports and screenshots.

The runner exits with `0` when setup succeeds and every case passes, `1` when setup or a case fails, and `2` when its initial application availability check fails. A Chrome startup failure can also terminate the process before reports are written.

### Example evidence

Selected screenshots from a local test run are stored separately from generated output.

![Browse Jobs after seeker login](docs/images/browse-jobs.png)

![Validation rejects an empty job title during update](docs/images/crud-validation.png)

## Coverage and known findings

The suite exercises positive, negative, and boundary scenarios, including duplicate application prevention and resume uploads of **2,097,152 bytes** and **2,097,153 bytes**.

- [Test case catalog](docs/TEST_CASES.md): all 15 cases and their expected outcomes.
- [Known issues](docs/KNOWN_ISSUES.md): keyword search HTTP 500, a duplicate check mark, and test-environment limitations.
- [Verification record](docs/VERIFICATION.md): dated local results and the scope of automated checks.

**A failing browser test can identify an application defect.** The known keyword-search failure is kept as a failing assertion. CRUD's final 404 page is expected after the job has been deleted; that test checks the displayed page heading.

## Project structure

```text
.
├── common.py                # WebDriver helpers, fixtures, evidence, custom runner
├── test_job_seeker.py       # 10 job seeker cases
├── browse_jobs.py           # Browse Jobs subset
├── job_details.py           # Job Details subset
├── apply_job.py             # Application subset
├── crud_test.py             # 5 employer CRUD cases
├── requirements.txt        # Pinned Selenium dependency
├── .vscode/tasks.json       # VS Code terminal tasks
├── .github/workflows/       # Dependency, syntax, and import checks
└── docs/                    # Test catalog, findings, verification, example images
```

`common.py` provides shared browser actions, explicit waits, account/job setup, generated PDF fixtures, screenshot helpers, and a custom test runner. These scripts run directly with Python; they do not require pytest. Resume fixtures are created automatically in `test_files/` and the system temporary directory.

GitHub Actions installs dependencies, checks Python syntax, and imports each script in an isolated process. **It does not run the browser scenarios** because this repository does not include the PHP/MySQL application.

Maintained by [Md. Jahidul Islam](https://github.com/jahidbappi).
