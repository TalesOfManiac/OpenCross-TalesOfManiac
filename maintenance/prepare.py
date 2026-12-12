#!/usr/bin/env python3
"""Apply the local TalesOfManiac overlay to a fresh official release checkout.
No fuzzy matching or fallback to an unmodified official binary. GPL source is archived from the exact staged tree.
"""
import argparse
import hashlib
import json
import lzma
import os
import sys
import tempfile
from pathlib import Path
import re
import subprocess


def apply_patch(root, patch, tag, commit):
    """Keep the upstream checkout strict and name the failing layer in Actions."""
    for flags in (['--check', '--index'], ['--index']):
        result = subprocess.run(
            ['git', '-C', str(root), 'apply', *flags, str(patch)],
            capture_output=True, encoding='utf-8', errors='replace',
            env={**os.environ, 'LC_ALL': 'C'},
        )
        if result.returncode == 0:
            if result.stderr:
                print(result.stderr, file=sys.stderr, end='')
            continue
        errors = result.stderr.strip() or f'git apply exited with status {result.returncode}'
        paths = list(dict.fromkeys(re.findall(
            r'^error: (?:patch failed: )?(.+?)(?::[0-9]+|: patch does not apply)$',
            errors, flags=re.MULTILINE)))
        stage = 'check' if '--check' in flags else 'apply'
        title = f'OpenCross {tag} ({commit[:12]}) - {patch.name} - {stage} failed'
        # Prefix diagnostics so file names can never start workflow commands.
        for line in errors.splitlines():
            print(f'git | {line}', file=sys.stderr)
        if os.environ.get('GITHUB_ACTIONS') == 'true':
            details = title + (': ' + ', '.join(paths) if paths else '')
            print('::error::' + details.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A'))
        if summary := os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(summary, 'a', encoding='utf-8') as report:
                print(f'### {title}\n', file=report)
                print('Source preparation stopped. No build or release was created.\n', file=report)
                for line in (paths or errors.splitlines()):
                    print('    ' + line, file=report)
        raise SystemExit(title)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--patch', type=Path, required=True)
    p.add_argument('--tag', required=True)
    p.add_argument('--revision', type=int, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    root = args.source.resolve()
    patch = args.patch.resolve()
    output = args.output.resolve()
    match = re.fullmatch(r'v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', args.tag)
    if not match or any(int(part) > 65535 for part in match.groups()) or not 1 <= args.revision <= 65535:
        raise SystemExit('Invalid upstream tag or Windows revision')
    base = '.'.join(match.groups())
    version = f'{base}.{args.revision}'
    def git(*command):
        return subprocess.check_output(['git', '-C', str(root), *command], text=True).strip()
    if git('status', '--porcelain'):
        raise SystemExit('Source checkout is not clean')
    commit = git('rev-parse', 'HEAD')
    cmake = root / 'CMakeLists.txt'
    pattern = r'(?m)^project\(OpenCross VERSION ([0-9]+\.[0-9]+\.[0-9]+) LANGUAGES C CXX\)$'
    original = cmake.read_text(encoding='utf-8')
    found = re.findall(pattern, original)
    if found != [base]:
        raise SystemExit(f'Upstream project version differs from release tag: {found} != {base}')
    # Fail closed on changes to any overlapping code. No --3way, --reject or whitespace-ignore.
    apply_patch(root, patch, args.tag, commit)
    localization_sha = None
    if args.revision >= 7:
        # R7 is a second exact patch against the R6 source. Validate both the
        # transport archive and the uncompressed diff; a conflict stops CI.
        directory = patch.parent / 'overlays'
        archive = b''.join((directory / f'r7-polish.{i}.xzpart').read_bytes() for i in range(3))
        if hashlib.sha256(archive).hexdigest() != '60c97c5c86d6dd7aafd45161c4c77c7d734b3c6812fdd40afa19e110cda7d6aa':
            raise SystemExit('Incorrect R7 localization archive')
        raw = lzma.decompress(archive, memlimit=128 * 1024 * 1024)
        localization_sha = hashlib.sha256(raw).hexdigest()
        if localization_sha != '7b8b25978be5cb67742de5c60a6b98bd2cde79e85fa270305e17cb0f334cc25f':
            raise SystemExit('Incorrect R7 localization patch')
        with tempfile.TemporaryDirectory() as work:
            extra = Path(work) / 'r7-polish.patch'
            extra.write_bytes(raw)
            apply_patch(root, extra, args.tag, commit)
        for name in ('src/ui/tom_polish.h', 'tests/test_tom_polish.cpp'):
            if not (root / name).is_file():
                raise SystemExit(f'Missing R7 source: {name}')
        (root / 'TALESOFMANIAC_R7.md').write_bytes((directory / 'R7.md').read_bytes())
        git('add', '--', 'TALESOFMANIAC_R7.md')
    pl15_sha = None
    if args.revision >= 8:
        extended = directory / 'pl15.patch'
        pl15_sha = hashlib.sha256(extended.read_bytes()).hexdigest()
        if pl15_sha != "eee9dcc9457ce5f5d1c9b2feeaed86d1e0cc4dee0951c8a5304b61a55fe06f1b":
            raise SystemExit('Incorrect PL 1.5 patch')
        apply_patch(root, extended, args.tag, commit)
        for name in ('src/game/oc_achievement_text_pl.inc', 'launcher/LauncherPatch.cs', 'tests/test_chip2.cpp'):
            if not (root / name).is_file():
                raise SystemExit(f'Missing PL 1.5 source: {name}')
    cmake.write_text(re.sub(pattern, f'project(OpenCross VERSION {version} LANGUAGES C CXX)', original), encoding='utf-8', newline='\n')
    git('add', '--', 'CMakeLists.txt')
    # Ensure the required local update channel and regression tests survive the overlay.
    source = (root / 'src/platform/updater.cpp').read_text(encoding='utf-8')
    expected = 'https://api.github.com/repos/TalesOfManiac/OpenCross-TalesOfManiac/releases/latest'
    if expected not in source or 'tom_valid_asset' not in source or 'https://api.github.com/repos/sp-hy/OpenCross/releases/latest' in source:
        raise SystemExit('Unsafe or missing fork updater channel')
    for name in ('LICENSE', 'CREDITS.md', 'tests/test_tom_release_policy.cpp', 'tests/test_tom_title_bars.cpp'):
        if not (root / name).is_file():
            raise SystemExit(f'Missing required source: {name}')
    output.mkdir(parents=True, exist_ok=True)
    # Add provenance to the actual archived source tree, before compiling it.
    metadata = {'upstream_repository': 'sp-hy/OpenCross', 'upstream_tag': args.tag, 'upstream_commit': commit,
                'talesofmaniac_version': version, 'patch_sha256': hashlib.sha256(patch.read_bytes()).hexdigest()}
    if localization_sha:
        metadata['localization_patch_sha256'] = localization_sha
    if pl15_sha:
        metadata['pl15_patch_sha256'] = pl15_sha
    provenance = root / 'TALESOFMANIAC_BUILD.json'
    provenance.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    git('add', '--', 'TALESOFMANIAC_BUILD.json')
    tree = git('write-tree')
    git('archive', '--format=zip', '--prefix=OpenCross/', '-o', str(output / 'OpenCross-source.zip'), tree)
    metadata['source_tree'] = tree
    (output / 'build-info.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    print(f'Prepared OpenCross {version} from {args.tag} ({commit})')

if __name__ == '__main__':
    main()
