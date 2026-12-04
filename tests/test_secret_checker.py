"""
tests/test_secret_checker.py — unit tests for checkers/secret_checker.py
"""

import pytest
from checkers.secret_checker import check_secrets, SIZE_LIMIT


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _blob(path, size=100):
    return {"path": path, "type": "blob", "size": size}


def _tree_entry(path):
    return {"path": path, "type": "tree", "size": 0}


def _content_fn(content_map: dict):
    """Return a get_content_fn that serves content from a dict keyed by path."""
    return lambda path: content_map.get(path)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestCheckSecrets:

    def test_clean_files_no_matches(self):
        """Files with no secrets should pass with 20 pts."""
        file_tree = [_blob("config.py")]
        content_map = {"config.py": "DEBUG = True\nLOG_LEVEL = 'info'\n"}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True
        assert result["points_earned"] == 20
        assert result["points_possible"] == 20
        assert result["label"] == "Secret Detection"
        assert result["category"] == "Security"
        assert result["findings"] == []
        assert "disclaimer" in result
        assert result["suggestions"] == []

    def test_aws_access_key_pattern_match(self):
        """An AWS-like access key should be detected."""
        file_tree = [_blob("config.py")]
        aws_key = "AKIAIOSFODNN7EXAMPLE"  # 20 chars starting with AKIA
        content_map = {"config.py": f'AWS_ACCESS_KEY_ID = "{aws_key}"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is False
        assert len(result["findings"]) >= 1
        # Matched value must NOT be stored in any finding
        for finding in result["findings"]:
            assert "value" not in finding
            assert aws_key not in str(finding)
        assert result["points_earned"] in (0, 10)

    def test_password_pattern_match(self):
        """A hardcoded password should be detected."""
        file_tree = [_blob("settings.cfg")]
        content_map = {"settings.cfg": 'password = "supersecret"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is False
        assert len(result["findings"]) >= 1
        # Check that the matched value is not stored
        for finding in result["findings"]:
            assert "supersecret" not in str(finding)

    def test_file_in_node_modules_skipped(self):
        """Files inside node_modules/ should be skipped entirely."""
        file_tree = [_blob("node_modules/lodash/config.js")]
        content_map = {"node_modules/lodash/config.js": 'password = "exposed"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True
        assert result["findings"] == []

    def test_file_in_dot_git_skipped(self):
        """Files inside .git/ should be skipped."""
        file_tree = [_blob(".git/config")]
        content_map = {".git/config": 'password = "exposed"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True
        assert result["findings"] == []

    def test_file_in_vendor_skipped(self):
        """Files inside vendor/ should be skipped."""
        file_tree = [_blob("vendor/lib/auth.py")]
        content_map = {"vendor/lib/auth.py": 'password = "exposed"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True

    def test_file_oversized_skipped(self):
        """Files with size > SIZE_LIMIT should be skipped (checked via size field)."""
        file_tree = [_blob("big_config.py", size=SIZE_LIMIT + 1)]
        # Even if content_fn returns something, size check prevents scanning
        content_map = {"big_config.py": 'password = "bigfilesecret"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True
        assert result["findings"] == []

    def test_file_exactly_at_size_limit_skipped(self):
        """Files with size == SIZE_LIMIT + 1 (strictly > limit) are skipped; size == limit is scanned."""
        # size == SIZE_LIMIT should NOT be skipped (> not >=)
        file_tree = [_blob("config.py", size=SIZE_LIMIT)]
        content_map = {"config.py": 'password = "avalue"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        # Should have been scanned; password pattern should match
        assert len(result["findings"]) >= 1

    def test_content_returns_none_skipped(self):
        """If get_content_fn returns None, the file should be silently skipped."""
        file_tree = [_blob("config.py")]

        result = check_secrets(file_tree, lambda path: None)

        assert result["passed"] is True
        assert result["findings"] == []

    def test_non_sensitive_extension_skipped(self):
        """Files with extensions not in SENSITIVE_EXTENSIONS should not be scanned."""
        file_tree = [_blob("secret_stuff.pdf")]
        content_map = {"secret_stuff.pdf": 'password = "exposed"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        # .pdf is not in SENSITIVE_EXTENSIONS → skipped
        assert result["passed"] is True
        assert result["findings"] == []

    def test_tree_entries_not_scanned(self):
        """Directory entries should never be scanned."""
        file_tree = [_tree_entry("src")]

        result = check_secrets(file_tree, lambda path: 'password = "exposed"\n')

        assert result["passed"] is True

    def test_github_pat_pattern_match(self):
        """A GitHub personal access token should be detected."""
        file_tree = [_blob("deploy.py")]
        pat = "ghp_" + "A" * 36
        content_map = {"deploy.py": f'token = "{pat}"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is False
        assert len(result["findings"]) >= 1

    def test_private_key_header_match(self):
        """A PEM private key header should be detected."""
        file_tree = [_blob("key.pem")]
        content_map = {"key.pem": "-----BEGIN RSA PRIVATE KEY-----\nMIIEo...\n"}

        # .pem is not in SENSITIVE_EXTENSIONS, but let's use .py instead
        file_tree = [_blob("creds.py")]
        content_map = {"creds.py": "KEY = '''-----BEGIN RSA PRIVATE KEY-----\nMIIEo...'''\n"}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is False

    def test_deduplication_same_type_per_file(self):
        """The same secret type appearing twice in one file should only count once."""
        file_tree = [_blob("config.py")]
        content = 'password = "first"\npassword = "second"\n'
        content_map = {"config.py": content}

        result = check_secrets(file_tree, _content_fn(content_map))

        # Only one finding for Password in config.py
        password_findings = [f for f in result["findings"] if f["type"] == "Password" and f["file"] == "config.py"]
        assert len(password_findings) == 1

    def test_multiple_findings_zero_points(self):
        """3+ findings should result in 0 points."""
        # Create 3+ distinct (file, type) findings across different files
        file_tree = [
            _blob("a.py"),
            _blob("b.py"),
            _blob("c.py"),
        ]
        content_map = {
            "a.py": 'password = "first_secret"\n',
            "b.py": 'password = "second_secret"\n',
            "c.py": 'password = "third_secret"\n',
        }

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["points_earned"] == 0
        assert result["passed"] is False

    def test_one_finding_partial_points(self):
        """1-2 findings should result in 10 points."""
        file_tree = [_blob("config.py")]
        content_map = {"config.py": 'password = "asecret"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        # Should be 1 finding → 10 pts
        assert result["points_earned"] == 10
        assert result["passed"] is False

    def test_findings_contain_file_line_type_only(self):
        """Each finding should contain only 'file', 'line', 'type' — no matched value."""
        file_tree = [_blob("config.py")]
        content_map = {"config.py": 'api_key = "myreallybigsecretvalue"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        for finding in result["findings"]:
            assert set(finding.keys()) == {"file", "line", "type"}

    def test_disclaimer_always_present(self):
        """The disclaimer key should always be in the result."""
        result = check_secrets([], lambda path: None)

        assert "disclaimer" in result
        assert len(result["disclaimer"]) > 0

    def test_build_dir_skipped(self):
        """Files in build/ should be skipped."""
        file_tree = [_blob("build/output.py")]
        content_map = {"build/output.py": 'password = "exposed"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True
        assert result["findings"] == []

    def test_venv_dir_skipped(self):
        """Files in venv/ should be skipped."""
        file_tree = [_blob("venv/lib/python3.12/config.py")]
        content_map = {"venv/lib/python3.12/config.py": 'password = "exposed"\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is True

    def test_generic_token_pattern_match(self):
        """A generic token assignment should be detected."""
        file_tree = [_blob("app.js")]
        content_map = {"app.js": 'const token = "abcdefghijklmnopqrstuvwx";\n'}

        result = check_secrets(file_tree, _content_fn(content_map))

        assert result["passed"] is False
        assert len(result["findings"]) >= 1
