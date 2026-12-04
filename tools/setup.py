# -*- coding: utf-8 -*-
"""Inputs of the build that come from the game (they are never committed: Square Enix data).

  backup/lang.dat, backup/font.dat   copies of the game's original data files (cc_pack.py, cc_font.py, make_package.py)
  backup/CHRONOCROSS.exe             the official exe (cc_exe_patch.py, tests/cc_name_check.py)
  orig/lang/                         backup/lang.dat unpacked (cc_text.py, cc_tables.py read it)

Run it on the ORIGINAL game files: before the first install.ps1, or after Steam's "Verify integrity of game files".
A file that already holds this patch (build/installed.json; the exe: its name entry prompt is not the Japanese one) is
refused.

  python -I tools/setup.py [game folder]
"""
import hashlib, json, os, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\CHRONO CROSS  THE RADICAL DREAMERS EDITION'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest().upper()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    game = sys.argv[1] if len(sys.argv) > 1 else GAME
    data = os.path.join(game, 'data')
    if not os.path.isdir(data):
        raise SystemExit('game data folder not found: %s' % data)
    installed = {}
    manifest = os.path.join(ROOT, 'build', 'installed.json')
    if os.path.exists(manifest):
        installed = json.load(open(manifest, encoding='utf-8-sig'))
    os.makedirs(os.path.join(ROOT, 'backup'), exist_ok=True)
    for name in ('lang.dat', 'font.dat'):
        dst = os.path.join(ROOT, 'backup', name)
        if os.path.exists(dst):
            print('kept   backup/%s' % name)
            continue
        src = os.path.join(data, name)
        if installed.get(name) == sha(src):
            raise SystemExit('%s in the game is this patch, not the original: verify the game files in Steam first' % name)
        shutil.copy2(src, dst)
        print('copied backup/%s (%d bytes)' % (name, os.path.getsize(dst)))
    dst = os.path.join(ROOT, 'backup', 'CHRONOCROSS.exe')
    if os.path.exists(dst):
        print('kept   backup/CHRONOCROSS.exe')
    else:
        src = os.path.join(game, 'CHRONOCROSS.exe')
        with open(src, 'rb') as f:
            if '名前を入力して下さい'.encode('utf-8') + b'\0' not in f.read():
                raise SystemExit('CHRONOCROSS.exe in the game holds this patch (its name entry prompt is not the original):'
                                 ' verify the game files in Steam first')
        shutil.copy2(src, dst)
        print('copied backup/CHRONOCROSS.exe (%d bytes)' % os.path.getsize(dst))
    out = os.path.join(ROOT, 'orig', 'lang')
    z = zipfile.ZipFile(os.path.join(ROOT, 'backup', 'lang.dat'))
    if any('\uac00' <= ch <= '\ud7a3' for ch in z.read('jp.csv').decode('utf-8', 'replace')[:200000]):
        raise SystemExit('backup/lang.dat already holds Korean: it is not the original')
    z.extractall(out)
    print('unpacked %d members -> %s' % (len(z.namelist()), out))


if __name__ == '__main__':
    main()
