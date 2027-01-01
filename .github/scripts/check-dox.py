#!/usr/bin/env python3
"""Checks that a pull request keeps the AGENTS.md rows of its changed files current.

This file is copied unchanged into every repository as `.github/scripts/check-dox.py`. The source is
`scripts/dox/gate/` in judo-ng; change it only there. Python standard library and git only.

    python3 .github/scripts/check-dox.py --base origin/develop

Each source directory has an `AGENTS.md` with a table `| File | Purpose |` and one row per file. When you
change a file, update its row. When the row is still right, say so in a commit message:

    Dox-Unchanged: <reason>

Files in the root directory are not checked: the root `AGENTS.md` carries no rows.

Exit code: 0 no findings, 1 findings, 2 the check could not run.
"""
import argparse
import json
import os
import posixpath
import re
import subprocess
import sys

EXCLUSIONS = ".github/dox-exclusions.json"
TRAILER = "Dox-Unchanged"

# Binary files: a row could only repeat the file name.
ASSET_EXT = {
    ".png", ".gif", ".jpg", ".jpeg", ".svg", ".ico", ".bmp", ".webp", ".mp4",
    ".pdf", ".xlsx", ".xls", ".docx", ".doc", ".pptx", ".ppt", ".odt", ".ods",
    ".zip", ".jar", ".war", ".gz", ".tgz", ".class", ".so", ".dll", ".dylib",
    ".ttf", ".woff", ".woff2", ".eot", ".jks", ".p12", ".keystore",
}
# A directory with only such files needs no AGENTS.md. Where there is one, they have rows like other files.
CONFIGURATION_EXT = {".xml", ".properties", ".yaml", ".yml", ".cfg", ".config", ".mf"}
PLACEHOLDERS = {"gitkeep", "gitignore", "gitattributes"}
JUNK = {".ds_store", "thumbs.db", "desktop.ini"}
# Build output, vendored files, and configuration of removed assistants.
SKIP_DIR_PARTS = {"target", "node_modules", ".git", "dist", "build", ".claude", ".opencode", ".gemini", ".agent"}

FILE_NAME = re.compile(r"^[^/\s*{}<>]+\.\w+$")   # other names in a row are not files
CODE = re.compile(r"`([^`]+)`")
SEPARATOR = re.compile(r"^\|[\s:|-]*-[\s:|-]*$")


class CheckError(Exception):
    """The check could not run."""


# --- rules, shared with scripts/dox/audit.py ---------------------------------

def is_documentation(path):
    name = posixpath.basename(path)
    return name == "AGENTS.md" or name.endswith(".AGENTS.md")


def is_describable(path):
    """Text file whose row can say more than its name."""
    name = posixpath.basename(path)
    return (not is_documentation(path)
            and name.lower() not in JUNK
            and posixpath.splitext(name)[1].lower() not in ASSET_EXT
            and not SKIP_DIR_PARTS & set(posixpath.dirname(path).split("/")))


def in_source_tree(path):
    return "src" in path.split("/")[:-1]


def is_eligible(path):
    """The file needs a row in the AGENTS.md of its directory."""
    return in_source_tree(path) and is_describable(path)


def is_configuration(path):
    name = posixpath.basename(path).lower()
    return (posixpath.splitext(name)[1] in CONFIGURATION_EXT
            or name.lstrip(".") in PLACEHOLDERS
            or posixpath.dirname(path).endswith("META-INF/services"))


def needs_agents(paths):
    """A directory with these files needs an AGENTS.md: at least one is more than configuration."""
    return any(is_eligible(p) and not is_configuration(p) for p in paths)


def is_excluded(directory, exclusions):
    return any(directory == p or directory.startswith(p + "/") for p in exclusions)


def parse_rows(text):
    """[(names, row)] of all tables whose first header cell is `File`."""
    lines = [line.strip() for line in text.splitlines()]
    rows, in_file_table = [], False
    for line, following in zip(lines, lines[1:] + [""]):
        if not line:
            continue                            # a blank line inside a table does not end it here
        if not line.startswith("|"):
            in_file_table = False
            continue
        cell = line[1:].split("|", 1)[0].strip()
        if SEPARATOR.match(following):
            in_file_table = cell.lower() == "file"
        elif in_file_table and not SEPARATOR.match(line):
            rows.append((CODE.findall(cell) or [cell], line))
    return rows


def rows_for(path, rows):
    """Rows that describe the file, named by its basename or its full path."""
    names = {posixpath.basename(path), path}
    return [row for cell, row in rows if names & set(cell)]


def named_files(directory, rows):
    """Paths of the files of this directory that the rows name."""
    names = {n[len(directory) + 1:] if n.startswith(directory + "/") else n for cell, _row in rows for n in cell}
    return {f"{directory}/{n}" for n in names if FILE_NAME.match(n)}


def sidecars(path):
    return {f"{path}.AGENTS.md", f"{posixpath.splitext(path)[0]}.AGENTS.md"}


def parse_exclusions(text):
    """{path: reason} from the content of `.github/dox-exclusions.json`."""
    try:
        entries = json.loads(text)
        result = {posixpath.normpath(e["path"].strip("/")): e["reason"].strip() for e in entries}
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        raise CheckError(f"{EXCLUSIONS} is not a list of path and reason: {e!r}")
    if "." in result or not all(result.values()):
        raise CheckError(f"{EXCLUSIONS}: path and reason must not be empty")
    return result


# --- git ---------------------------------------------------------------------

def git(repo, *args, check=True):
    result = subprocess.run(["git", "-C", repo, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode and check:
        raise CheckError(f"git {args[0]} failed: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout.decode("utf-8", "replace") if not result.returncode else None


def resolve(repo, ref):
    sha = git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False)
    if not sha:
        raise CheckError(f"unknown commit or branch: {ref}")
    return sha.strip()


def list_files(repo, commit):
    """Tracked files, without submodules."""
    entries = git(repo, "ls-tree", "-r", "-z", commit).split("\0")
    return {e.split("\t", 1)[1] for e in entries if e and not e.startswith("160000")}


def read(repo, commit, path):
    return git(repo, "show", f"{commit}:{path}", check=False)


def changed_files(repo, base, head):
    """{path: status} with status A, M or D. Moves are D and A, mode changes are left out."""
    fields = git(repo, "diff", "--raw", "--no-abbrev", "--no-renames", "-z", base, head).split("\0")
    result = {}
    for meta, path in zip(fields[::2], fields[1::2]):
        old_mode, new_mode, old, new, status = meta.lstrip(":").split(" ")
        if "160000" in (old_mode, new_mode) or old == new:
            continue
        result[path] = "M" if status == "T" else status
    return result


def reasons(repo, base, head):
    out = git(repo, "log", f"--format=%(trailers:key={TRAILER},valueonly,unfold)", f"{base}..{head}")
    return [line.strip() for line in out.splitlines() if line.strip()]


# --- check -------------------------------------------------------------------

def find(repo, base, head, exclusions):
    """(failures, unchanged, warnings): `unchanged` is what a trailer can excuse."""
    changes = changed_files(repo, base, head)
    before, after = list_files(repo, base), list_files(repo, head)
    failures, unchanged, warnings = [], [], []

    by_directory = {}
    for path, status in sorted(changes.items()):
        directory = posixpath.dirname(path)
        if directory and not is_excluded(directory, exclusions):
            by_directory.setdefault(directory, {})[path] = status

    for directory, files in by_directory.items():
        agents = f"{directory}/AGENTS.md"
        if agents not in after:
            if not needs_agents(p for p in after if posixpath.dirname(p) == directory):
                continue
            if agents in before:
                failures.append(f"{directory}: AGENTS.md was removed, but the directory still has source files")
            elif not needs_agents(p for p in before if posixpath.dirname(p) == directory):
                failures.append(f"{directory}: new source directory without an AGENTS.md")
            elif any(is_eligible(p) for p in files):
                warnings.append(f"{directory}: directory has no AGENTS.md yet")
            continue

        old = parse_rows(read(repo, base, agents) or "") if agents in before else []
        new = parse_rows(read(repo, head, agents) or "")
        for path, status in files.items():
            if not is_describable(path):
                continue
            old_rows, new_rows = rows_for(path, old), rows_for(path, new)
            if status == "D":
                if new_rows:
                    failures.append(f"{path}: file is gone, remove its row from {agents}")
            elif not new_rows:
                if in_source_tree(path) or old_rows:
                    failures.append(f"{path}: no row in {agents}")
            elif (status == "M" and sorted(old_rows) == sorted(new_rows)
                  and posixpath.basename(path) != "pom.xml"
                  and not any(changes.get(s, "D") != "D" for s in sidecars(path))):
                unchanged.append(f"{path}: file changed, but not its row in {agents}")

        if agents not in files:
            continue
        for path in sorted(p for p in after if posixpath.dirname(p) == directory and p not in files):
            required = agents not in before and is_eligible(path)
            if is_describable(path) and (required or rows_for(path, old)) and not rows_for(path, new):
                failures.append(f"{path}: no row in {agents}")
        if in_source_tree(agents):
            for path in sorted(named_files(directory, new) - named_files(directory, old) - after):
                failures.append(f"{path}: {agents} has a new row for it, but there is no such file")
    return failures, unchanged, warnings


def skip_reason(env):
    """Why this pull request is not checked, or None. A local run sets none of the variables."""
    if env.get("DOX_AUTHOR_TYPE") == "Bot":
        return "opened by a bot"
    if env.get("DOX_HEAD_REF", "").startswith(("increment/", "release/")):
        return "version or release branch"
    return None


def show(text):
    """One line without control characters: file names and reasons are untrusted input."""
    print("".join(c if c.isprintable() else "?" for c in text))


def run(args, env):
    skipped = skip_reason(env)
    if skipped:
        show(f"skipped: {skipped}")
        return 0

    head, target = resolve(args.repo, args.head), resolve(args.repo, args.base)
    base = git(args.repo, "merge-base", target, head, check=False)
    if not base:
        raise CheckError(f"no merge base of {args.base} and {args.head}; is the clone shallow?")
    base = base.strip()

    text = read(args.repo, base, EXCLUSIONS)
    failures, unchanged, warnings = find(args.repo, base, head, parse_exclusions(text) if text is not None else {})
    given = reasons(args.repo, base, head)
    if unchanged and given:
        for reason in given:
            show(f"{TRAILER}: {reason}  (accepted for {len(unchanged)} file(s))")
    else:
        failures += unchanged

    for warning in warnings:
        show(f"WARN {warning}")
    for failure in sorted(failures):
        show(f"FAIL {failure}")
    if not failures:
        print("AGENTS.md rows are current.")
        return 0
    print(f"\n{len(failures)} finding(s). Update the rows, or, when an unchanged row is still right, add this line to"
          f"\nthe end of a commit message:  {TRAILER}: <reason>")
    return 1 if args.mode == "fail" else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="origin/develop", help="target branch (default: %(default)s)")
    parser.add_argument("--head", default="HEAD", help="commit to check (default: %(default)s)")
    parser.add_argument("--repo", default=".", help="repository (default: current directory)")
    parser.add_argument("--mode", choices=["fail", "warn"], default="fail",
                        help="warn: print findings and errors, but exit with 0")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    args = parser.parse_args()
    try:
        return run(args, os.environ)
    except CheckError as e:
        print(f"check-dox: {e}", file=sys.stderr)
        if args.mode == "warn":     # must not turn a pull request red, but must be visible
            print(f"::warning title=check-dox did not run::{e}")
            return 0
        return 2


if __name__ == "__main__":
    sys.exit(main())
