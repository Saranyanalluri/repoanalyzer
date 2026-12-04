"""
secret_checker.py — heuristic scan for hardcoded secrets.

Category: Security
Total points: 20

IMPORTANT: This is heuristic detection only. Results are not a certified security audit
and may contain false positives. Matched values are NEVER stored.
"""

from __future__ import annotations
import os
import re

SKIP_DIRS = {
    '.git', 'node_modules', 'vendor', '__pycache__',
    'dist', 'build', '.venv', 'venv', 'coverage', '.nyc_output',
}

SENSITIVE_EXTENSIONS = {
    '.env', '.yml', '.yaml', '.json', '.py', '.js', '.ts',
    '.jsx', '.tsx', '.config', '.cfg', '.ini', '.toml',
    '.properties', '.xml',
}

SIZE_LIMIT = 1_048_576  # 1 MB

SECRET_PATTERNS = [
    ("AWS Access Key",         r'AKIA[0-9A-Z]{16}'),
    ("AWS Secret Key",         r'(?i)aws.{0,20}secret.{0,20}[\'"][0-9a-zA-Z/+]{40}[\'"]'),
    ("Generic API Key",        r'(?i)(api_key|apikey|api-key)\s*[=:]\s*[\'"][^\'"]{8,}[\'"]'),
    ("Generic Secret",         r'(?i)(secret_key|secret)\s*[=:]\s*[\'"][^\'"]{8,}[\'"]'),
    ("Generic Token",          r'(?i)(token|access_token|auth_token)\s*[=:]\s*[\'"][^\'"]{8,}[\'"]'),
    ("Password",               r'(?i)password\s*[=:]\s*[\'"][^\'"]{4,}[\'"]'),
    ("Private Key Header",     r'-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----'),
    ("GitHub PAT",             r'ghp_[0-9a-zA-Z]{36}'),
    ("Slack Token",            r'xox[baprs]-[0-9a-zA-Z\-]{10,}'),
    ("Generic High-Entropy",   r'(?i)(key|token|secret|password|passwd|pwd)\s*[=:]\s*[\'"][0-9a-zA-Z/+!@#$%^&*]{20,}[\'"]'),
]

# Pre-compiled patterns for efficiency
_COMPILED_PATTERNS = [(label, re.compile(pattern)) for label, pattern in SECRET_PATTERNS]


def _should_skip(path: str) -> bool:
    """Return True if the file path is inside a directory that should be skipped."""
    parts = path.split("/")
    # Skip if any path component (excluding the filename itself) matches a skip dir
    for part in parts[:-1]:
        if part in SKIP_DIRS:
            return True
    return False


def _has_sensitive_extension(path: str) -> bool:
    """Return True if the file has a sensitive extension."""
    _, ext = os.path.splitext(path.lower())
    return ext in SENSITIVE_EXTENSIONS


def check_secrets(file_tree: list[dict], get_content_fn: callable) -> dict:
    """Heuristically scan repository files for hardcoded secrets.

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.
        get_content_fn: Callable (path: str) -> str | None that returns file content.

    Returns:
        Checker result dict with extra 'findings' and 'disclaimer' keys.

    Note:
        Matched values are NEVER stored. Only file path, line number, and
        pattern label are recorded.
    """
    raw_findings: list[dict] = []

    for entry in file_tree:
        if entry.get("type") != "blob":
            continue

        path = entry["path"]

        # Skip excluded directories
        if _should_skip(path):
            continue

        # Only scan sensitive file types
        if not _has_sensitive_extension(path):
            continue

        # Skip oversized files
        if entry.get("size", 0) > SIZE_LIMIT:
            continue

        content = get_content_fn(path)
        if content is None:
            continue

        for line_number, line in enumerate(content.splitlines(), start=1):
            for label, compiled_re in _COMPILED_PATTERNS:
                if compiled_re.search(line):
                    raw_findings.append({
                        "file": path,
                        "line": line_number,
                        "type": label,
                    })

    # Deduplicate by (file, type) — keep the first occurrence (lowest line number)
    seen: set[tuple[str, str]] = set()
    findings: list[dict] = []
    for finding in raw_findings:
        key = (finding["file"], finding["type"])
        if key not in seen:
            seen.add(key)
            findings.append(finding)

    n = len(findings)
    if n == 0:
        points_earned = 20
        passed = True
        detail = "No suspected hardcoded secrets detected."
        suggestions: list[str] = []
    elif n <= 2:
        points_earned = 10
        passed = False
        detail = f"{n} suspected secret(s) detected. Review the flagged location(s)."
        suggestions = [
            "Review flagged files for hardcoded credentials and move secrets to environment variables or a secrets manager."
        ]
    else:
        points_earned = 0
        passed = False
        detail = f"{n} suspected secret(s) detected across multiple files. Immediate review recommended."
        suggestions = [
            "Review flagged files for hardcoded credentials and move secrets to environment variables or a secrets manager."
        ]

    return {
        "passed": passed,
        "label": "Secret Detection",
        "category": "Security",
        "detail": detail,
        "points_earned": points_earned,
        "points_possible": 20,
        "suggestions": suggestions,
        "findings": findings,
        "disclaimer": (
            "Heuristic detection only — results are not a security audit "
            "and may contain false positives."
        ),
    }
