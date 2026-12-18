# RepoAnalyzer

**A GitHub repository health checker with a transparent scoring rubric and a prioritized improvement list.**

![Python 3.12 verification](https://img.shields.io/badge/Python-3.12%20verified-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-charts-3F4F75?logo=plotly&logoColor=white)
![GitHub REST API](https://img.shields.io/badge/GitHub-REST%20API-181717?logo=github&logoColor=white)

RepoAnalyzer takes a GitHub repository URL, reads the default branch through GitHub's REST API, and turns seven checks into a score out of 105, a letter grade, and an explanation of each deduction. The Streamlit dashboard covers documentation, repository structure, test conventions, dependency manifests, and possible hardcoded credentials.

Reviewing an unfamiliar repository often starts with the same questions. Can I set it up? Where are the tests? Is there a license? RepoReady gathers those signals in one place and shows exactly how they affect the score.

- **Maintainers** can review a repository before sharing it and use the findings to plan fixes.
- **Contributors** can identify where documentation, tests, and dependency manifests live before making a change.
- **Technical reviewers** can inspect the evidence behind the grade and judge whether the rubric fits the project.

> Repository health scoring and secret detection are heuristic. RepoReady is not a certified security audit, and a high grade provides no assurance that a repository is secure.

## Quick start

Install Git and use Python 3.12, the version verified for this README. The analysis requires internet access to GitHub.

```bash
git clone https://github.com/Saranyanalluri/repoanalyzer.git
cd repoanalyzer
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Linux and macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501). A public repository can be analyzed without a GitHub account or token.

### Optional token configuration

| Variable | Purpose |
| --- | --- |
| `GITHUB_TOKEN` | GitHub personal access token used for authenticated REST requests. |

Enter a token in the masked sidebar field, or copy `.env.example` to `.env` and set `GITHUB_TOKEN` to your token. Restart Streamlit after editing the file. The sidebar token takes precedence over `GITHUB_TOKEN`. An existing process environment variable takes precedence over the value in `.env`.

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bash
# Linux and macOS
cp .env.example .env
```

If you skip authentication, leave `GITHUB_TOKEN` unset or empty. The sample value in `.env.example` is a placeholder. You can create a token in [GitHub's personal access token settings](https://github.com/settings/tokens).

### Usage examples

1. Enter `https://github.com/octocat/Hello-World` and click **Analyze Repository** to try the workflow on a small public repository. A trailing slash or `.git` suffix also works.
2. Enter `https://github.com/Saranyanalluri/repoanalyzer` to examine RepoReady itself. Open **Overview** for the ranked suggestions, then expand a check in the relevant tab to see its points and deduction details.
3. After pushing a fix to the repository's default branch, run the analysis again to see whether the relevant check changed.

## System architecture

```mermaid
flowchart LR
    Browser["Browser"] --> App["app.py · Streamlit entry point"]
    App --> Dashboard["ui/dashboard.py · analysis and session state"]
    Dashboard --> Client["github_client/client.py · Requests session"]
    Client --> GitHub["GitHub REST API"]
    Dashboard -->|"Tree, metadata and content callback"| Checks["checkers/ · five modules, seven checks"]
    Checks -->|"Checker results"| Scorer["scoring/scorer.py · totals and grade"]
    Checks -->|"Checker results"| Suggestions["scoring/suggestions.py · ranked advice"]
    Scorer --> Dashboard
    Suggestions --> Dashboard
    Dashboard --> View["ui/charts.py and ui/components.py · dashboard views"]
```

[The dashboard](ui/dashboard.py) orchestrates the run. Checker functions accept a flat list of Git tree entries. The structure checker also accepts metadata for its interface, while the README and secret checks use a path-to-content callback. This lets tests supply in-memory trees and content. Each result includes `label`, `category`, `passed`, `detail`, `points_earned`, `points_possible`, and `suggestions`. Secret detection adds `findings` and `disclaimer`. The scoring layer consumes these results independently of Streamlit and GitHub.

### Repository analysis workflow

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit dashboard
    participant Client as GitHub client
    participant API as GitHub REST API
    participant Checks as Checkers
    participant Scoring as Scoring and suggestions
    User->>UI: Enter URL and click Analyze Repository
    UI->>UI: Parse owner and repository, resolve optional token
    UI->>Client: Request metadata and recursive default-branch tree
    Client->>API: GET repository metadata and Git tree
    API-->>Client: Metadata and tree entries
    Client-->>UI: Metadata and file tree
    UI->>Checks: Run seven checks
    loop README and eligible secret-scan files
        Checks->>Client: Fetch content through the callback
        Client->>API: GET file contents
        API-->>Client: File response
        Client-->>Checks: Decoded text, if available
    end
    Checks-->>UI: Points, details, suggestions and findings
    UI->>Scoring: Aggregate scores and rank suggestions
    Scoring-->>UI: Category breakdown, grade and advice
    UI->>Client: Request rate-limit status
    Client->>API: GET rate-limit status
    API-->>Client: Core quota and reset time, if available
    Client-->>UI: Rate-limit status, if available
    UI-->>User: Display results and available rate-limit information
```

## Implemented checks and scoring

The dashboard runs all seven checks. Each check's point cap determines its weight. The scorer sums earned and possible points, then calculates the percentage as `round(earned / possible × 100, 1)`. It applies the grade thresholds to that rounded percentage and computes category subtotals the same way. For example, 83 out of 105 rounds to 79.0% and earns a B.

| Category | Maximum | Implemented rules |
| --- | ---: | --- |
| Documentation | 30 | **README (15)** earns 15 points for at least 100 characters after trimming surrounding whitespace, 10 when a recognized file exists but is shorter or content is unavailable, and 0 when missing. Recognized root files are `README`, `README.md`, `README.rst`, and `README.txt`. **License (8)** checks for root `LICENSE`, `LICENSE.md`, `LICENSE.txt`, `LICENSE.rst`, or `COPYING`. **Ignore file (7)** checks for root `.gitignore`. Root filenames match case-insensitively. |
| Repository Structure | 20 | Four points each for a file, a directory, a top-level `src/`, `lib/`, or `app/` path, and a top-level `docs/` or `doc/` path. Maximum path depth adds 4 points at 8 components or fewer, 2 at 9–12, and 0 above 12. A root file has depth 1. |
| Testing | 20 | 20 for both a recognized test directory and a matching test filename, 14 for filenames alone, 10 for directories alone, and 0 for neither. These signals are independent and can occur in different parts of the tree. |
| Dependency Management | 15 | 15 when any recognized manifest filename appears anywhere in the tree, otherwise 0. Matching is case-insensitive. The check displays up to three matching paths. |
| Security | 20 | 20 for zero suspected secret findings, 10 for one or two, and 0 for three or more. Findings are counted after deduplication by file and pattern type. |
| **Total** | **105** | **Sum of all seven checks.** |

| Grade | Rounded percentage |
| :---: | --- |
| A | 80% or higher |
| B | 65% to below 80% |
| C | 50% to below 65% |
| D | 35% to below 50% |
| F | Below 35% |

**Test discovery** looks for directory components named `tests`, `test`, `__tests__`, or `spec` at any level. It recognizes `test_*.py`, `*_test.py`, and `*.test.*` or `*.spec.*` with a final extension of `js`, `ts`, or `jsx`. It inspects paths only. Test execution and coverage are outside the analysis.

| Dependency ecosystem | Recognized files |
| --- | --- |
| Python | `requirements.txt`, `setup.py`, `setup.cfg`, `pyproject.toml`, `Pipfile` |
| JavaScript / Node.js | `package.json` |
| Ruby | `Gemfile` |
| Java / Kotlin | `pom.xml`, `build.gradle`, `build.gradle.kts` |
| Go | `go.mod` |
| Rust | `Cargo.toml` |
| PHP | `composer.json` |
| .NET | `*.csproj`, `*.fsproj` |

### Heuristic secret detection

The [secret checker](checkers/secret_checker.py) scans selected source and configuration files line by line with regular expressions. It flags patterns associated with AWS credentials, classic GitHub personal access tokens, Slack tokens, private-key headers, and generic key, token, secret, and password assignments. It keeps the first matching line for each file and pattern type. One string can match multiple patterns.

The scanner selects files by extension and skips files larger than 1 MiB, content the client returns as unavailable, and directories such as `node_modules`, `vendor`, `build`, and `.venv`. The extension check has a known blind spot for files named exactly `.env`. Findings can include false positives, and secrets outside these rules can be missed. Zero findings receives full security points even when no eligible files were scanned.

### Recommendations and dashboard

The [recommendation engine](scoring/suggestions.py) sorts suggestions by the originating check's point gap (`points_possible - points_earned`) and removes duplicate text. Each suggestion from a check inherits that check's full gap. For example, a missing manifest has a 15-point gap and ranks ahead of expanding a short README with a 5-point gap. The ranking reflects the scoring rubric and does not estimate security severity or the points recovered by each individual action.

The Streamlit dashboard shows the raw score, percentage, and grade alongside a Plotly gauge and a horizontal earned-versus-possible chart. The **Overview**, **Documentation**, **Structure**, **Testing**, **Dependencies**, and **Security** tabs expose recommendations, expandable check details, and a findings table with file path, line number, and pattern type. The sidebar shows remaining GitHub core API calls and the reset time when available.

## GitHub REST API integration

[GitHubClient](github_client/client.py) uses a `requests.Session` for read-only calls to `https://api.github.com`. It parses the owner and repository from a full `github.com` URL. Additional path segments do not select a branch or file.

| Endpoint | Purpose |
| --- | --- |
| `GET /repos/{owner}/{repo}` | Fetch metadata, including the default branch. The current dashboard path fetches metadata again when the tree helper resolves that branch. |
| `GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1` | Retrieve the recursive tree of file and directory entries. |
| `GET /repos/{owner}/{repo}/contents/{path}` | Read the README or a file selected for secret scanning. The client decodes base64 content as UTF-8 with replacement and skips content over 1 MiB or with a different encoding. |
| `GET /rate_limit` | Read the core request quota and reset time. A GitHub client error here leaves the completed analysis available without the quota display. |

When a personal access token is configured, the client sends it in the `Authorization` header. GitHub's primary limits are 60 requests per hour per IP for unauthenticated access and typically 5,000 requests per hour for requests authenticated with a personal access token. Secondary limits also apply. Each selected file requires a separate Contents API request, so a large tree can exhaust the quota during one run. [GitHub REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

| Error | Current behavior |
| --- | --- |
| Invalid repository URL | The dashboard prompts for a full GitHub repository URL. |
| HTTP 401 | The dashboard reports an authentication failure. |
| HTTP 403 | The client treats every 403 as a rate-limit error, including responses caused by permissions. |
| HTTP 404 | The dashboard reports that the repository may be missing or private. The same mapping applies if a content request returns 404. |
| Other HTTP errors, including 429 | The dashboard shows a generic GitHub API error. |
| Network failure | The dashboard falls back to an unexpected-error message. |

## Security and privacy

- RepoReady downloads selected file contents into the Streamlit server process for analysis. It makes read-only GitHub API calls and does not clone repositories or execute their code.
- Findings are stored in Streamlit session results as path, line number, and pattern type. Matched credential values are excluded from the results and dashboard. File paths can still be sensitive.
- The sidebar token is a masked session widget. The app uses it for API requests and keeps analysis results in Streamlit session state without a shared application data cache. Use a trusted instance and a token with the least access needed. Authenticated requests can read repositories the token is allowed to access.
- Keep tokens out of Git and shared screenshots. The local `.env` file is ignored by Git. If review confirms an exposed credential, revoke or rotate it. [GitHub guidance on exposed credentials](https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/about-secret-scanning)

## Technology stack

| Tool | Role |
| --- | --- |
| Python | API integration, checker functions, and scoring |
| Streamlit | Input widgets, dashboard layout, and session state |
| Plotly | Interactive score gauge and category chart |
| pandas | Secret findings table |
| Requests | HTTP session and REST calls |
| python-dotenv | Local environment configuration |
| pytest and `unittest.mock` | Test runner, fixtures, and HTTP mocks |

[requirements.txt](requirements.txt) lists runtime and test dependencies together and leaves versions unpinned. It also includes `pytest-mock`. The current tests use the standard library's mocks.

## Repository structure

```text
repoanalyzer/
├── app.py
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── __init__.py
├── checkers/
│   ├── __init__.py
│   ├── dependency_checker.py
│   ├── file_checker.py
│   ├── secret_checker.py
│   ├── structure_checker.py
│   └── test_checker.py
├── github_client/
│   ├── __init__.py
│   └── client.py
├── scoring/
│   ├── __init__.py
│   ├── scorer.py
│   └── suggestions.py
├── tests/
│   ├── __init__.py
│   ├── test_dependency_checker.py
│   ├── test_file_checker.py
│   ├── test_github_client.py
│   ├── test_integration.py
│   ├── test_scorer.py
│   ├── test_secret_checker.py
│   ├── test_structure_checker.py
│   └── test_test_checker.py
└── ui/
    ├── __init__.py
    ├── charts.py
    ├── components.py
    └── dashboard.py
```

## Testing

The suite uses synthetic trees and file contents to test checker behavior, partial credit, grade boundaries, recommendation order, and redacted findings. GitHub client tests mock HTTP responses to cover URL parsing, request behavior, decoding, and failures. Integration tests wire the checker, scoring, and recommendation functions together against complete, bare, and secret-flagged fixtures. These tests run without GitHub access or credentials.

**Verified on Windows with Python 3.12.10.** The full suite passed **188 tests** with the process-local import alias below. A separate Streamlit smoke check with mocked GitHub responses verified the six tabs, two Plotly charts, and calculated headline metrics. Live GitHub behavior was outside the verification.

In a standard `repoanalyzer` checkout, `python -m pytest` stops at collection because [test_github_client.py](tests/test_github_client.py) imports `repoready.github_client.client`. Run the following from the repository root with your virtual environment's Python. It makes the expected package name available to pytest for that process.

```text
python -B -c "import sys, types, pytest; package = types.ModuleType('repoready'); package.__path__ = ['.']; sys.modules['repoready'] = package; raise SystemExit(pytest.main(['-q', '-p', 'no:cacheprovider']))"
```

The same command works with `.\.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on Linux and macOS in place of `python`.

## Known limitations and future improvements

| Current limitation | Possible improvement |
| --- | --- |
| README length, directory layout, test filenames, and manifest presence are proxies. Valid layouts may lose points, and the dependency check cannot assess version pinning or known vulnerabilities. | Support ecosystem-specific conventions and optional manifest and lockfile analysis. |
| The dashboard reads the default branch. Contents requests omit a commit ref, and a truncated recursive Git tree can produce incomplete results. | Check the tree's `truncated` flag, traverse missing subtrees, and pin content reads to the analyzed commit. [GitHub Git trees API](https://docs.github.com/en/rest/git/trees) |
| The secret scan covers selected files in the current tree and omits commit history. Its regex rules have limited format coverage. | Track scan coverage and offer an optional dedicated scanner for broader file and history coverage. |
| File requests run sequentially without explicit timeouts, retry/backoff, or a per-run request budget. | Add timeouts, identify rate limits from response headers, and reuse the first metadata response. |
| The gauge uses fixed point bands, while grades use percentages of 105. Its color bands can disagree with the letter grade. | Compute gauge bands from the same percentage thresholds as the scorer. |
| The GitHub client tests depend on a legacy import name. | Align the test imports with the checkout layout and add automated dashboard coverage. |

## Contributing

1. Fork the repository and create a branch for the change.
2. Keep checker logic independent of the UI and GitHub client. Preserve the shared result fields when adding or changing a check.
3. Add or update fixture-based tests for changed behavior. For scoring changes, cover partial-credit cases or affected grade boundaries and update the relevant README table.
4. Run the full suite and open a pull request with the motivation, verification results, and screenshots if the dashboard changed.

## License

This repository currently has no license file.
