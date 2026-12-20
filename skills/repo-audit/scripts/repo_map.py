#!/usr/bin/env python3
"""Print a map of a repository: the shared input every repo-audit dimension starts from.

It lists languages by lines, the top-level folders, dependency manifests and lockfiles, CI and
build configuration, agent and contributor docs, test folders and recent activity. It reads only
files tracked by git, so vendored and ignored files stay out unless the project commits them.

Usage: python3 repo_map.py [repo] [--depth 2]
Standard library only; needs git on PATH.
"""
import argparse
import collections
import os
import re
import subprocess

LANG = {'.py': 'Python', '.js': 'JavaScript', '.mjs': 'JavaScript', '.cjs': 'JavaScript', '.jsx': 'JavaScript',
        '.ts': 'TypeScript', '.tsx': 'TypeScript', '.go': 'Go', '.rs': 'Rust', '.java': 'Java', '.kt': 'Kotlin',
        '.swift': 'Swift', '.rb': 'Ruby', '.php': 'PHP', '.cs': 'C#', '.c': 'C', '.h': 'C/C++ header',
        '.cc': 'C++', '.cpp': 'C++', '.hpp': 'C++', '.scala': 'Scala', '.ex': 'Elixir', '.exs': 'Elixir',
        '.vue': 'Vue', '.svelte': 'Svelte', '.astro': 'Astro', '.sql': 'SQL', '.sh': 'Shell', '.css': 'CSS', '.scss': 'CSS'}
MANIFESTS = {'package.json', 'pyproject.toml', 'requirements.txt', 'setup.py', 'setup.cfg', 'Pipfile', 'go.mod',
             'Cargo.toml', 'Gemfile', 'pom.xml', 'build.gradle', 'build.gradle.kts', 'composer.json', 'mix.exs',
             'Package.swift', 'pubspec.yaml'}
LOCKS = {'package-lock.json', 'pnpm-lock.yaml', 'yarn.lock', 'bun.lockb', 'bun.lock', 'uv.lock', 'poetry.lock',
         'Pipfile.lock', 'go.sum', 'Cargo.lock', 'Gemfile.lock', 'composer.lock', 'mix.lock', 'Package.resolved',
         'pubspec.lock', 'gradle.lockfile'}
CI = re.compile(r'^(\.github/workflows/[^/]+\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|Jenkinsfile|'
                r'azure-pipelines\.yml|\.buildkite/.*|bitbucket-pipelines\.yml|\.travis\.yml)$')
BUILD = re.compile(r'(^|/)(Makefile|Justfile|Taskfile\.ya?ml|Dockerfile[^/]*|docker-compose[^/]*\.ya?ml|'
                   r'compose\.ya?ml|BUILD(\.bazel)?|WORKSPACE(\.bazel)?|MODULE\.bazel|nx\.json|turbo\.json|'
                   r'lerna\.json|pnpm-workspace\.yaml|tsconfig[^/]*\.json|vite\.config\.[a-z]+|'
                   r'webpack\.config\.[a-z]+|\.bazelrc)$')
UPDATERS = re.compile(r'^(\.github/dependabot\.ya?ml|renovate\.json5?|\.renovaterc(\.json)?|\.github/renovate\.json5?)$')
DOCS = re.compile(r'(^|/)(README[^/]*|AGENTS\.md|CLAUDE\.md|GEMINI\.md|CONTRIBUTING[^/]*|ARCHITECTURE[^/]*|'
                  r'\.cursorrules|\.cursor/rules/[^/]+|docs/adr/[^/]+|\.github/copilot-instructions\.md)$', re.I)
TESTS = re.compile(r'(^|/)(tests?|__tests__|spec|e2e)(/|$)|(_test|\.test|\.spec|_spec)\.[a-z]+$')


def git(repo, *args):
    return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=True).stdout


def lines(path):
    try:
        with open(path, 'rb') as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('repo', nargs='?', default='.')
    ap.add_argument('--depth', type=int, default=2, help='folder depth to summarise (default 2)')
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    files = [f for f in git(repo, 'ls-files').splitlines() if f]
    head = git(repo, 'rev-parse', '--short', 'HEAD').strip()

    langs, folders, tests = collections.Counter(), collections.Counter(), 0
    found = collections.defaultdict(list)
    for f in files:
        name = os.path.basename(f)
        ext = os.path.splitext(f)[1].lower()
        if ext in LANG:
            n = lines(os.path.join(repo, f))
            langs[LANG[ext]] += n
            parts = f.split('/')[:-1][:a.depth]
            folders['/'.join(parts) or '.'] += n
        if name in MANIFESTS:
            found['Manifests'].append(f)
        if name in LOCKS:
            found['Lockfiles'].append(f)
        for label, rx in (('CI', CI), ('Build', BUILD), ('Dependency updates', UPDATERS), ('Docs for people and agents', DOCS)):
            if rx.search(f):
                found[label].append(f)
        if TESTS.search(f) and ext in LANG:
            tests += 1

    print(f'# Repo map: {os.path.basename(repo)} @ {head}\n')
    print(f'{len(files)} tracked files, {tests} test files.')
    commits = git(repo, 'rev-list', '--count', '--since=90 days ago', 'HEAD').strip()
    authors = len(set(git(repo, 'log', '--since=90 days ago', '--format=%ae').split()))
    print(f'Last 90 days: {commits} commits by {authors} authors.\n')
    print('## Languages (lines)\n')
    for lang, n in langs.most_common():
        print(f'- {lang}: {n}')
    print(f'\n## Folders by lines of code (depth {a.depth}, top 30)\n')
    for folder, n in folders.most_common(30):
        print(f'- {folder}: {n}')
    for label in ('Manifests', 'Lockfiles', 'Dependency updates', 'CI', 'Build', 'Docs for people and agents'):
        items = found.get(label, [])
        print(f'\n## {label} ({len(items)})\n')
        for f in items[:40]:
            print(f'- {f}')
        if len(items) > 40:
            print(f'- ... and {len(items) - 40} more')
        if not items:
            print('- none')


if __name__ == '__main__':
    main()
