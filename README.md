# RepoReady

**RepoReady** is a beginner-friendly Streamlit web application that analyses public GitHub repositories and produces a transparent health score out of 100, together with actionable improvement suggestions.

---

## Features

- **Documentation check** — verifies README presence and quality, LICENSE, and `.gitignore` (25 pts)
- **Repository structure check** — evaluates folder depth, `src/`/`docs/` conventions, and file organisation (20 pts)
- **Testing check** — detects test directories and test files across popular naming conventions (20 pts)
- **Dependency management check** — confirms a dependency file (`requirements.txt`, `package.json`, etc.) is present (15 pts)
- **Security check** — heuristic scan for hardcoded secrets and sensitive filenames (20 pts)
- **Score breakdown** — per-category scores displayed with Plotly charts and a letter grade (A–F)
- **Actionable suggestions** — ordered by highest recoverable points first

> **Note:** Secret detection is heuristic only and is not a certified security audit.

---

## Requirements

- Python 3.9 or later
- A GitHub account (optional — but recommended to avoid rate limits)

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/repoready.git
cd repoready
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your GitHub token (optional)

Copy `.env.example` to `.env` and fill in your token:

```bash
cp .env.example .env
```

Then edit `.env`:

```
GITHUB_TOKEN=ghp_your_actual_token_here
```

Without a token the GitHub API permits ~60 requests per hour. With a token the limit rises to 5,000 requests per hour.

### 5. Run the app

```bash
streamlit run app.py
```

The app opens automatically in your browser at `http://localhost:8501`.

---

## Usage

1. Paste any public GitHub repository URL into the input field (e.g. `https://github.com/owner/repo`).
2. Optionally enter a GitHub personal access token in the sidebar for a higher rate limit.
3. Click **Analyze Repository** to run all checks.
4. Browse the tabbed results: **Overview**, **Documentation**, **Structure**, **Testing**, **Dependencies**, **Security**.

---

## Project Structure

```
repoready/
├── app.py                       # Streamlit entry point
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
├── .gitignore
├── README.md
├── github_client/
│   ├── __init__.py
│   └── client.py                # GitHub REST API wrapper + custom exceptions
├── checkers/
│   ├── __init__.py
│   ├── file_checker.py          # README, LICENSE, .gitignore checks (25 pts)
│   ├── structure_checker.py     # Repository structure check (20 pts)
│   ├── test_checker.py          # Test presence check (20 pts)
│   ├── dependency_checker.py    # Dependency file check (15 pts)
│   └── secret_checker.py        # Heuristic secret scan (20 pts)
├── scoring/
│   ├── __init__.py
│   ├── scorer.py                # Score aggregation and grade assignment
│   └── suggestions.py           # Improvement suggestion engine
├── ui/
│   ├── __init__.py
│   ├── charts.py                # Plotly chart helpers (gauge, bar chart)
│   ├── components.py            # Reusable Streamlit components
│   └── dashboard.py             # Main Streamlit layout
└── tests/
    ├── __init__.py
    ├── conftest.py              # Shared test fixtures
    ├── test_github_client.py
    ├── test_file_checker.py
    ├── test_dependency_checker.py
    ├── test_structure_checker.py
    ├── test_test_checker.py
    ├── test_secret_checker.py
    ├── test_scorer.py
    └── test_integration.py
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Configuration

| Variable | Required | Description |
|---|---|---|
| `GITHUB_TOKEN` | No | GitHub personal access token. Increases API rate limit from 60 to 5,000 req/hr. |

---

## Scoring Model

| Category | Max Points | What Is Checked |
|---|---|---|
| Documentation | 25 | README present (10 pts) + non-trivial content (5 pts), LICENSE (8 pts), .gitignore (7 pts) |
| Repository Structure | 20 | Has files (4 pts), has subdirectories (4 pts), has src/lib/app dir (4 pts), has docs dir (4 pts), nesting depth ≤ 8 (4 pts) |
| Testing | 20 | Test directory AND test files present (20 pts); partial credit for one or the other |
| Dependency Management | 15 | At least one dependency file detected anywhere in the tree (15 pts) |
| Security | 20 | No suspected hardcoded secrets (20 pts); 10 pts for 1–2 findings; 0 pts for 3+ findings |
| **Total** | **100** | |

**Grade thresholds:** A ≥ 80% · B ≥ 65% · C ≥ 50% · D ≥ 35% · F < 35%

---

## Secret Detection Disclaimer

The security check uses regex-based heuristic pattern matching to flag potential hardcoded credentials. It is intended as a helpful reminder, **not** a certified security audit.

- Results may contain **false positives** (clean strings that happen to match a pattern).
- Results may contain **false negatives** (secrets that do not match any pattern).
- Matched values are **never stored or displayed** — only the file path, line number, and pattern label are recorded.
- For thorough secret scanning, use a dedicated tool such as [truffleHog](https://github.com/trufflesecurity/trufflehog) or [git-secrets](https://github.com/awslabs/git-secrets).

---

## Contributing

1. Fork the repository and create a feature branch.
2. Write tests alongside any new checker or scoring logic.
3. Ensure `pytest tests/ -v` passes with zero failures before opening a pull request.
4. Follow the existing code style: type hints on all public functions, docstrings on every public method.

---

## License

MIT
