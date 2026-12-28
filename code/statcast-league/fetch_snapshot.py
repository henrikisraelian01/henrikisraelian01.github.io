"""Download the public 2026 Statcast copy that the full-season run uses, and check it byte for byte.

    python fetch_snapshot.py                 # 2026 pitches and MLB's 2026 schedule
    python fetch_snapshot.py --all-seasons   # also 2024 and 2025, for the reliever model in ../bullpen-targets

Baseball Savant's own export cannot be reached from every environment, so this pulls a copy that
Aidan Eichman pulled from Savant's public CSV endpoint on Sept. 30, 2026 and committed to
github.com/aidaneichman/the-tell (MIT License). Each file is checked against the SHA-256 published in
that repository's README before it is used. The copy is pinned to one commit, so it cannot change
underneath the results.

To run the audit on Savant's full 118-column export instead, use fetch_season.py and run_audit.py,
or the Colab notebook.
"""
import argparse, hashlib, shutil, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = 'https://github.com/aidaneichman/the-tell'
COMMIT = 'f1d8e962a8197c1aac154da84d50e201ced79ff2'
FILES = {   # path in that repository -> SHA-256
    'data/statcast_2026.csv.gz': 'c7add063183c4354feb9fc28e42979e443454caf023a368e57fc80adb694d03d',
    'data/ext/schedule_2026.json': '9c94b214f55c16c14b4683ffd14845cdbd65e8d0b0c628de4c45c2295f3091b3',
}
EARLIER = {
    'data/statcast_2024.csv.gz': '54abb08b0dc61d4b6d2b084c2aca5b9726f8707a2ed4ba274fba509338d18e9f',
    'data/statcast_2025.csv.gz': 'c1a90241f79a652830c172eeedfa1f4ae9322d372c44eaecfeaf56c8c307da06',
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--all-seasons', action='store_true')
    ap.add_argument('--out', default=str(HERE / 'data' / 'snapshot'))
    a = ap.parse_args(argv)
    want = dict(FILES, **(EARLIER if a.all_seasons else {}))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    todo = {p: h for p, h in want.items() if not ((out / Path(p).name).exists() and sha256(out / Path(p).name) == h)}
    for p in set(want) - set(todo):
        print('have', Path(p).name)
    if todo:
        with tempfile.TemporaryDirectory() as tmp:
            run = lambda *c: subprocess.run(['git', '-c', 'gc.auto=0', *c], cwd=tmp, check=True, capture_output=True)
            run('init', '-q')
            run('remote', 'add', 'origin', REPO)
            run('config', 'core.sparseCheckout', 'true')
            Path(tmp, '.git', 'info', 'sparse-checkout').write_text('\n'.join(todo) + '\n')
            run('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', COMMIT)
            run('checkout', '-q', 'FETCH_HEAD')
            for p, h in todo.items():
                got = sha256(Path(tmp, p))
                if got != h:
                    raise SystemExit(f'{p}: checksum {got} does not match the published {h}')
                shutil.copy(Path(tmp, p), out / Path(p).name)
                print('got ', Path(p).name, 'checksum matches')
    print(f'Files are in {out}/')


if __name__ == '__main__':
    main()
