# -*- coding: utf-8 -*-
"""Installer package for players -> dist/ChronoCrossKorean/: runs tools/make_package.ps1, which says what goes in.

The package carries none of the game's files: lang.dat, font.dat, radicaldreamers.dat and the OpenCross mod's hd.dat
and ui.dat are made by the installer on the player's PC from the player's own files, with the patches
(payload/<name>.krp) that tools/kr_patch.cs makes here from backup/ (the game's originals), the game's data/hd.dat and
data/ui.dat, and the build's archives.

Build everything first (README: 빌드), then:
  python -I tools/oc_exe_patch.py
  python -I tools/cc_exe_patch.py
  python -I tools/make_package.py <version> [--reuse <earlier package folder>] [--game-dir <game folder>]
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith('-'):
        raise SystemExit(__doc__)
    cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
           os.path.join(ROOT, 'tools', 'make_package.ps1'), '-Version', args[0]]
    rest = args[1:]
    while rest:
        opt = rest.pop(0)
        if opt in ('--reuse', '--game-dir') and rest:
            cmd += ['-Reuse' if opt == '--reuse' else '-GameDir', rest.pop(0)]
        else:
            raise SystemExit('unknown option: %s\n%s' % (opt, __doc__))
    raise SystemExit(subprocess.call(cmd))


if __name__ == '__main__':
    main()
