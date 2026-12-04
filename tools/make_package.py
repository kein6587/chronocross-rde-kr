# -*- coding: utf-8 -*-
"""Installer package for players -> dist/ChronoCrossKorean/

  설치.bat / 제거.bat      double-click: installer.ps1 install / uninstall (no Python needed)
  installer.ps1           installer/installer.ps1 (saved with a BOM so Windows PowerShell reads the Korean)
  읽어보기.txt
  payload/
    lang.dat, font.dat    build/lang.dat, build/font.dat (the game's data folder and the OpenCross mod)
    hd.dat                build/hd/** as an OpenCross archive overlay (control guides, status labels)
    movie/                no movie is shipped: what the installer makes them from on the player's PC
      movie_kr.cs, movie_kr.json   tools/movie_kr.cs, tools/movie_kr.json
      <name>.layers                build/movie/<name>.layers (a01op, b28end, final; tools/movie_kr.ps1)
    mod.ini               OpenCross mod name
    opencross_patch.json  build/opencross/opencross_patch.json (tools/oc_exe_patch.py)
    radicaldreamers.dat   build/rd/radicaldreamers.dat (tools/rd_kr.ps1): the game's data folder only ("data_only")
    rd_exe_patch.json     build/rd/rd_exe_patch.json: the installer's edits to RADICALDREAMERS.exe
    manifest.json         version, payload hashes and parts, the game's original lang.dat/font.dat/radicaldreamers.dat
                          hashes, "movies" (names; payload/movie files and hashes; key = changes when any of them does;
                          accept = the movies earlier packages shipped, tools/movie_kr.json "shipped")
Files over 49 MB are split into .001, .002, ... (GitHub takes files up to 100 MB; the installer joins them).

Build everything first (README: 빌드), then:
  python -I tools/oc_exe_patch.py
  python -I tools/make_package.py [version]
"""
import hashlib, json, os, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist', 'ChronoCrossKorean')
PART = 49 * 1024 * 1024
VERSION = '0.1'

MOD_INI = """; OpenCross mod: Korean translation of Chrono Cross (Japanese slot: [Game] Language=jp)
[Mod]
Name=Chrono Cross Korean
Version={version}
Author=hospi0 (Korean text, chronocross-kr-patch); PC port
"""
BAT = '@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer.ps1" {mode} %*\r\necho.\r\npause\r\n'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest().upper()


def add(manifest, name, src):
    """copy src into payload/ as name (or name.001, .002, ... when large)"""
    size = os.path.getsize(src)
    parts = [name] if size <= PART else ['%s.%03d' % (name, k + 1) for k in range((size + PART - 1) // PART)]
    with open(src, 'rb') as f:
        for part in parts:
            with open(os.path.join(OUT, 'payload', part), 'wb') as o:
                o.write(f.read(PART if len(parts) > 1 else size))
    manifest['files'][name] = {'sha256': sha(src), 'size': size, 'parts': parts}
    print('  %-14s %6.1f MB  %s' % (name, size / 1e6, ', '.join(parts)))


def text_file(path, text, bom=True, crlf=True):
    if crlf:
        text = text.replace('\r\n', '\n').replace('\n', '\r\n')
    with open(path, 'w', encoding='utf-8-sig' if bom else 'utf-8', newline='') as f:
        f.write(text)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    version = sys.argv[1] if len(sys.argv) > 1 else VERSION
    movies = ['a01op', 'b28end', 'final']
    need = ['build/lang.dat', 'build/font.dat', 'build/opencross/opencross_patch.json', 'backup/lang.dat',
            'backup/font.dat', 'build/rd/radicaldreamers.dat', 'build/rd/rd_exe_patch.json'] + ['build/movie/%s.layers' % m for m in movies]
    missing = [p for p in need if not os.path.exists(os.path.join(ROOT, p))]
    if missing:
        raise SystemExit('missing build files: %s' % ', '.join(missing))
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'payload'))
    manifest = {'version': version, 'files': {}, 'game_originals': {
        'lang.dat': [sha(os.path.join(ROOT, 'backup', 'lang.dat'))],
        'font.dat': [sha(os.path.join(ROOT, 'backup', 'font.dat'))]}}
    add(manifest, 'lang.dat', os.path.join(ROOT, 'build', 'lang.dat'))
    add(manifest, 'font.dat', os.path.join(ROOT, 'build', 'font.dat'))
    # RADICAL DREAMERS: into the game's data folder only, never the OpenCross mod; the original's hash from tools/rd_kr.json
    with open(os.path.join(ROOT, 'tools', 'rd_kr.json'), encoding='utf-8') as f:
        manifest['game_originals']['radicaldreamers.dat'] = [json.load(f)['dat_sha256']]
    manifest['data_only'] = ['radicaldreamers.dat']
    add(manifest, 'radicaldreamers.dat', os.path.join(ROOT, 'build', 'rd', 'radicaldreamers.dat'))
    shutil.copy2(os.path.join(ROOT, 'build', 'rd', 'rd_exe_patch.json'), os.path.join(OUT, 'payload', 'rd_exe_patch.json'))
    hd = os.path.join(ROOT, 'build', 'hd')
    tmp = os.path.join(ROOT, 'build', 'hd.dat')
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as z:
        for dp, dn, fn in sorted(os.walk(hd)):
            for n in sorted(fn):
                p = os.path.join(dp, n)
                z.write(p, os.path.relpath(p, hd).replace('\\', '/'))
    add(manifest, 'hd.dat', tmp)
    # the movies: made by the installer on the player's PC (installer.ps1, Install-Movies) from payload/movie/
    os.makedirs(os.path.join(OUT, 'payload', 'movie'))
    with open(os.path.join(ROOT, 'tools', 'movie_kr.json'), encoding='utf-8') as f:
        movie_conf = {m['name']: m for m in json.load(f)['movies']}
    movie_files = {}
    for name, src in ([('movie_kr.cs', os.path.join(ROOT, 'tools', 'movie_kr.cs')),
                       ('movie_kr.json', os.path.join(ROOT, 'tools', 'movie_kr.json'))] +
                      [(m + '.layers', os.path.join(ROOT, 'build', 'movie', m + '.layers')) for m in movies]):
        shutil.copyfile(src, os.path.join(OUT, 'payload', 'movie', name))
        movie_files[name] = sha(src)
        print('  movie/%-15s %6.0f KB' % (name, os.path.getsize(src) / 1024))
    key = hashlib.sha256('\n'.join('%s=%s' % kv for kv in movie_files.items()).encode('utf-8')).hexdigest().upper()[:16]
    manifest['movies'] = {'names': movies, 'files': movie_files, 'key': key,
                          'accept': {m + '_jp.mp4': [h for h in movie_conf[m].get('shipped', []) if h] for m in movies}}
    ini = os.path.join(ROOT, 'build', 'mod.ini')
    text_file(ini, MOD_INI.format(version=version), bom=False)
    add(manifest, 'mod.ini', ini)
    shutil.copy2(os.path.join(ROOT, 'build', 'opencross', 'opencross_patch.json'), os.path.join(OUT, 'payload', 'opencross_patch.json'))
    with open(os.path.join(OUT, 'payload', 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    src = os.path.join(ROOT, 'installer')
    text_file(os.path.join(OUT, 'installer.ps1'), open(os.path.join(src, 'installer.ps1'), encoding='utf-8-sig').read())
    text_file(os.path.join(OUT, '읽어보기.txt'),
              open(os.path.join(src, '읽어보기.txt'), encoding='utf-8-sig').read().replace('{VERSION}', version))
    for name, mode in (('설치.bat', 'install'), ('제거.bat', 'uninstall')):
        with open(os.path.join(OUT, name), 'w', encoding='ascii', newline='') as f:
            f.write(BAT.format(mode=mode))
    total = sum(os.path.getsize(os.path.join(dp, n)) for dp, _, fn in os.walk(OUT) for n in fn)
    print('-> %s  (version %s, %.1f MB)' % (OUT, version, total / 1e6))


if __name__ == '__main__':
    main()
