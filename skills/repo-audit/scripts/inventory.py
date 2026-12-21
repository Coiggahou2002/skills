#!/usr/bin/env python3
"""Rank a repository's folders as candidates for a wheel audit.

For every folder at the given depth it prints the number of source files and lines, how many commits
touched it, and how many of those look like bug fixes. Large folders that keep needing fixes are where
hand-rolled code most often hides a problem a maintained library already solved. It also lists the
dependency manifests it found, so the audit starts from what the project already installs.

Usage: python3 inventory.py [repo] [--depth 2] [--since "2 years ago"] [--top 40]
Standard library only; needs git on PATH.
"""
import argparse
import collections
import os
import re
import subprocess

SOURCE = {'.py', '.js', '.mjs', '.cjs', '.ts', '.tsx', '.jsx', '.go', '.rs', '.java', '.kt', '.swift',
          '.rb', '.php', '.cs', '.c', '.h', '.cc', '.cpp', '.hpp', '.scala', '.ex', '.exs', '.vue', '.svelte'}
SKIP = re.compile(r'(^|/)(node_modules|vendor|third_party|dist|build|\.venv|venv|__pycache__|\.git|migrations|fixtures|testdata)(/|$)')
TEST = re.compile(r'(^|/)(tests?|__tests__|spec)(/|$)|(_test|\.test|\.spec|_spec)\.[a-z]+$')
FIX = re.compile(r'^(fix|bugfix|hotfix)(\(|:|!|\s)|\b(fix(es|ed)?|bug|regression|crash)\b', re.I)
MANIFESTS = {'package.json', 'pyproject.toml', 'requirements.txt', 'go.mod', 'Cargo.toml', 'Gemfile',
             'pom.xml', 'build.gradle', 'build.gradle.kts', 'composer.json', 'mix.exs', 'Package.swift'}


def git(repo, *args):
    return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=True).stdout


def bucket(path, depth):
    parts = path.split('/')[:-1]
    return '/'.join(parts[:depth]) or '.'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('repo', nargs='?', default='.')
    ap.add_argument('--depth', type=int, default=2)
    ap.add_argument('--since', default='2 years ago')
    ap.add_argument('--top', type=int, default=40)
    a = ap.parse_args()

    files, lines = collections.Counter(), collections.Counter()
    manifests = []
    for path in git(a.repo, 'ls-files').splitlines():
        if os.path.basename(path) in MANIFESTS and not SKIP.search(path):
            manifests.append(path)
        if SKIP.search(path) or TEST.search(path) or os.path.splitext(path)[1] not in SOURCE:
            continue
        b = bucket(path, a.depth)
        files[b] += 1
        try:
            with open(os.path.join(a.repo, path), 'rb') as f:
                lines[b] += f.read().count(b'\n')
        except OSError:
            pass

    commits, fixes = collections.Counter(), collections.Counter()
    log = git(a.repo, 'log', f'--since={a.since}', '--no-merges', '--name-only', '--format=\x1e%s')
    for entry in log.split('\x1e')[1:]:
        subject, *paths = entry.strip('\n').split('\n')
        touched = {bucket(p, a.depth) for p in paths if p and bucket(p, a.depth) in files}
        for b in touched:
            commits[b] += 1
            if FIX.search(subject):
                fixes[b] += 1

    print('dependency manifests:', ', '.join(sorted(manifests)) or 'none found')
    print(f'\n{"folder":<48} {"files":>6} {"lines":>8} {"commits":>8} {"fixes":>6}')
    ranked = sorted(files, key=lambda b: (fixes[b], lines[b]), reverse=True)[: a.top]
    for b in ranked:
        print(f'{b[:48]:<48} {files[b]:>6} {lines[b]:>8} {commits[b]:>8} {fixes[b]:>6}')


if __name__ == '__main__':
    main()
