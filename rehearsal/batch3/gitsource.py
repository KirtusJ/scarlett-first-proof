"""Read First Proof's Batch 3 repository from Git objects at one pinned commit.

Every byte comes from the commit's tree, never from the working tree, so a dirty
checkout, a symlink or a traversal path cannot change what is read. The source is
untrusted data: only git plumbing commands are run on it, and nothing in it is executed.
"""
import hashlib
import os
from pathlib import Path
import re
import subprocess

URL = "https://github.com/1stproof/batch-3"
DIRECTORIES = ("batch-3-problems", "batch-3-human-solution", "batch-3-AI-solutions", "batch-3-reviews")
GRADER_DIRECTORIES = DIRECTORIES[1:]
REGULAR_MODES = ("100644", "100755")
KEY_ROW = re.compile(r"^\| (\d+) \| (.+?) \| (.+?) \| \w+ \| \[`(.+?)`\].*?`([0-9a-f]{64})` \|$", re.M)
ENV = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1", "GIT_TERMINAL_PROMPT": "0"}


class SourceError(Exception):
    pass


def git(source, *args, text=False):
    result = subprocess.run(["git", "-C", str(source), *args], capture_output=True, env=ENV)
    if result.returncode != 0:
        raise SourceError(f"git {' '.join(args[:2])} failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout.decode("utf-8") if text else result.stdout


def acquire(source, commit):
    """Create a source holding exactly the pinned commit, if the directory does not exist."""
    source = Path(source)
    if source.exists():
        return
    source.mkdir(parents=True)
    git(source, "init", "--quiet")
    git(source, "fetch", "--quiet", "--depth", "1", URL, commit)


def check_commit(source, commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SourceError("pinned commit must be a full hexadecimal SHA-1")
    kind = git(source, "cat-file", "-t", commit, text=True).strip()
    if kind != "commit":
        raise SourceError(f"{commit} is a {kind}, not a commit")


def tree(source, commit):
    """Return {path: (mode, blob id)} for every entry under the four directories at commit."""
    listing = git(source, "ls-tree", "-r", "-z", "--full-tree", commit, "--", *DIRECTORIES)
    entries = {}
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        mode, kind, blob = meta.decode().split()
        entries[path.decode("utf-8")] = (mode, kind, blob)
    return entries


def blob(source, blob_id):
    return git(source, "cat-file", "blob", blob_id)


def key_rows(source, commit):
    """Parse KEY.md from the pinned commit: ten ordered rows with exact canonical paths."""
    text = git(source, "show", f"{commit}:KEY.md").decode("utf-8")
    rows = KEY_ROW.findall(text)
    if [int(row[0]) for row in rows] != list(range(1, 11)):
        raise SourceError(f"KEY.md must list problems 1 to 10 in order; found {[row[0] for row in rows]}")
    parsed = []
    for number, authors, subject, path, digest in rows:
        expected = f"batch-3-problems/problem-{int(number):02d}/problem.tex"
        if path != expected:
            raise SourceError(f"KEY.md row {number} names {path}, not {expected}")
        parsed.append(dict(id=f"prob-{int(number):03d}", path=path, key_sha256=digest,
                           subject=subject, authors=authors))
    return parsed


def sha256(data):
    return hashlib.sha256(data).hexdigest()
