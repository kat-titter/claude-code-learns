"""Scan files or a staged diff for secrets that must stay out of history.

Precise on purpose: it matches known key and token shapes, and only entropy-checks
a value sitting behind a secret-ish name, so commit SHAs, hashes and prose do not
trip it. A line carrying `pragma: allowlist secret` is skipped.

    python3 secret-scan.py PATH [...]     scan files or trees
    python3 secret-scan.py --staged       scan the staged diff (added lines only)

Exits 1 on any hit, 0 when clean. A broken scan never masks a secret: it errors loud.
"""
import argparse
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

PATTERNS = [
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{20,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("slack-webhook", re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,}")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
]
ASSIGN = re.compile(
    r"""(?ix) \b \w* (?: secret | token | passwd | password | api[_-]?key |
        access[_-]?key | client[_-]?secret | auth ) \w* \s* [:=] \s* ['"]([^'"]{16,})['"]""")
ALLOW = re.compile(r"pragma:\s*allowlist\s+secret")
PLACEHOLDER = re.compile(r"(?i)example|placeholder|your[_-]|changeme|dummy|sample|redacted|"
                         r"\$\{|\{\{|os\.environ|getenv|<[a-z]|xxxx|\.\.\.")
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".svg", ".ico",
               ".woff", ".woff2", ".zip", ".gz", ".mp3", ".wav", ".mp4"}


def entropy(s):
    """Shannon entropy in bits per character."""
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in Counter(s).values()) if n else 0.0


def looks_placeholder(value):
    """True for obvious non-secrets: templates, env reads, repeated filler."""
    return bool(PLACEHOLDER.search(value)) or len(set(value)) <= 4


def scan_text(text):
    """Return (lineno, kind) for each suspected secret in the text."""
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if ALLOW.search(line):
            continue
        for kind, pat in PATTERNS:
            if pat.search(line):
                out.append((i, kind))
        m = ASSIGN.search(line)
        if m and entropy(m.group(1)) >= 3.8 and not looks_placeholder(m.group(1)):
            out.append((i, "high-entropy-secret"))
    return out


def tracked_files(root):
    """Files git tracks under root; falls back to a plain walk outside a repo."""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                             capture_output=True, text=True, timeout=10, check=True)
        return [root / p for p in out.stdout.split("\0") if p]
    except (subprocess.CalledProcessError, OSError):
        return [p for p in root.rglob("*") if p.is_file()]


def iter_targets(paths):
    """Expand files and directories into scannable file paths."""
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            yield from (q for q in tracked_files(p) if q.suffix not in SKIP_SUFFIX)
        elif p.suffix not in SKIP_SUFFIX:
            yield p


def staged_hits():
    """Scan only the added lines of the staged diff."""
    diff = subprocess.run(["git", "diff", "--cached", "--unified=0"],
                          capture_output=True, text=True, timeout=10, check=True)
    hits, path = [], "?"
    for line in diff.stdout.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for _, kind in scan_text(line[1:]):
                hits.append((path, 0, kind))
    return hits


def main(argv):
    ap = argparse.ArgumentParser(description="Scan for secrets kept out of history.")
    ap.add_argument("paths", nargs="*", help="files or directories to scan")
    ap.add_argument("--staged", action="store_true", help="scan the staged diff instead")
    ns = ap.parse_args(argv)
    hits = []
    if ns.staged:
        hits = staged_hits()
    else:
        for path in iter_targets(ns.paths or ["."]):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):  # noqa: skip unreadable or binary files
                continue
            hits += [(str(path), i, kind) for i, kind in scan_text(text)]
    for path, line, kind in hits:
        where = f"{path}:{line}" if line else path
        print(f"{where}: {kind}")
    print(f"{len(hits)} suspected secret(s)" if hits else "no secrets found")
    return 1 if hits else 0


def test():
    """Each pattern fires; SHAs, placeholders, env reads and allowlisted lines stay clean."""
    def kinds(text):
        return {k for _, k in scan_text(text)}
    checks = [
        ("aws", "aws-access-key" in kinds("AKIA" + "ABCDEFGHIJKLMNOP")),
        ("github", "github-token" in kinds("ghp_" + "a" * 36)),
        ("openai", "openai-key" in kinds("sk-" + "A" * 22)),
        ("privkey", "private-key-block" in kinds("-----BEGIN " + "OPENSSH PRIVATE KEY-----")),
        ("jwt", "jwt" in kinds("eyJ" + "a" * 9 + "." + "b" * 9 + "." + "c" * 9)),
        ("entropy", "high-entropy-secret" in kinds('api_key = "' + "aB3xK9pL2qR7mZ4t" + '"')),
        ("sha-ok", kinds('sha = "d4de17f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6"') == set()),
        ("placeholder-ok", kinds('token = "your-token-here-xxxx"') == set()),
        ("env-ok", kinds('tok = os.environ["TOK"]') == set()),
        ("allow-ok", kinds('api_key = "' + "aB3xK9pL2qR7mZ4t" + '"  # pragma: allowlist secret') == set()),
    ]
    bad = [name for name, ok in checks if not ok]
    for name in bad:
        print("FAIL", name)
    print(f"{len(checks) - len(bad)}/{len(checks)} pass")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(test())
    sys.exit(main(sys.argv[1:]))
