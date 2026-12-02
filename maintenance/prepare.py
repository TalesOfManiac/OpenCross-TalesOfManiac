#!/usr/bin/env python3
"""Apply the local TalesOfManiac overlay to a fresh official release checkout.
No fuzzy matching or fallback to an unmodified official binary. GPL source is archived from the exact staged tree.
"""
import argparse
import hashlib
import json
import lzma
import tempfile
from pathlib import Path
import re
import subprocess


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
    git('apply', '--check', '--index', str(patch))
    git('apply', '--index', str(patch))
    localization_sha = None
    if args.revision >= 7:
        # R7 is a second exact patch against the R6 source. Validate both the
        # transport archive and the uncompressed diff; a conflict stops CI.
        directory = patch.parent / 'overlays'
        archive = b''.join((directory / f'r7-polish.{i}.xzpart').read_bytes() for i in range(3))
        if hashlib.sha256(archive).hexdigest() != '729cce72f6ce524c08a46925f0e9a3bc6da7b088727474eabce332d520443a05':
            raise SystemExit('Incorrect R7 localization archive')
        raw = lzma.decompress(archive, memlimit=128 * 1024 * 1024)
        localization_sha = hashlib.sha256(raw).hexdigest()
        if localization_sha != 'fe056fb1ef418b9cb27713d5069834643bb32f9970bc7e1b72baf4cdce9df93a':
            raise SystemExit('Incorrect R7 localization patch')
        with tempfile.TemporaryDirectory() as work:
            extra = Path(work) / 'r7-polish.patch'
            extra.write_bytes(raw)
            git('apply', '--check', '--index', str(extra))
            git('apply', '--index', str(extra))
        for name in ('src/ui/tom_polish.h', 'tests/test_tom_polish.cpp'):
            if not (root / name).is_file():
                raise SystemExit(f'Missing R7 source: {name}')
        (root / 'TALESOFMANIAC_R7.md').write_bytes((directory / 'R7.md').read_bytes())
        git('add', '--', 'TALESOFMANIAC_R7.md')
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
