"""Atualiza os arquivos do app em uma instalação Som31 existente."""
import fcntl
from pathlib import Path
import os
import shutil
import stat
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEST = Path.home() / '.local/lib/som31'
BUILD = ROOT / 'ferramentas/nativo/build'
SERVICES = ['som31.service', 'som31-fontes.service', 'som31-controle.service']


def replace(source, dest, mode=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
        pending = Path(temp.name)
    try:
        shutil.copy2(source, pending)
        if mode is not None:
            pending.chmod(mode)
        os.replace(pending, dest)
    finally:
        pending.unlink(missing_ok=True)


def deploy():
    if not (DEST / 'controle/controle.py').is_file():
        raise SystemExit('Esta tarefa requer o Controle de Som já instalado.')
    subprocess.run(['bash', ROOT / 'ferramentas/testar.sh'], check=True)
    app = ROOT / 'app'
    files = {p.relative_to(app): p for p in app.rglob('*')
             if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'
             and 'yt-wheels' not in p.relative_to(app).parts}
    files.update({Path(n): BUILD / n for n in ('som31-perfis', 'som31.so', 'som31st.so')})
    backups = Path.home() / '.local/state/som31/backups'
    backups.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='instalacao-', dir=backups))
    changed = []
    restart = ['systemctl', '--user', 'restart', *SERVICES]
    try:
        for rel, source in sorted(files.items()):
            dest = DEST / rel
            mode = 0o700 if rel.name in ('iniciar-youtube', 'som31-perfis') else 0o600
            if dest.is_file():
                mode = stat.S_IMODE(dest.stat().st_mode)
                replace(dest, backup / rel)
            replace(source, dest, mode)
            changed.append(rel)
        subprocess.run(restart, check=True)
        for service in SERVICES:
            subprocess.run(['systemctl', '--user', 'is-active', '--quiet', service], check=True)
    except BaseException:
        for rel in reversed(changed):
            if (backup / rel).exists():
                replace(backup / rel, DEST / rel)
            else:
                (DEST / rel).unlink(missing_ok=True)
        subprocess.run(restart, check=False)
        raise
    print(f'Instalação atualizada. Backup em {backup}')


if __name__ == '__main__':
    os.umask(0o077)
    lock = Path.home() / '.local/state/som31'
    lock.mkdir(parents=True, exist_ok=True)
    with (lock / 'instalar.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        deploy()
