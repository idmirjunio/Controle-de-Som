#!/usr/bin/python3
"""Gerencia somente a depuração do serviço real da interface."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

SERVICE = 'som31-controle.service'
APP = Path.home() / '.local/lib/som31/controle/controle.py'
PORT = 5678
RUNTIME = Path(os.environ.get('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}'))
DROPIN = RUNTIME / 'systemd/user' / (SERVICE + '.d') / '90-vscode-debug.conf'
MARKER = '# Controle de Som: depuração temporária do VS Code\n'


def systemctl(*args, check=True):
    return subprocess.run(['systemctl', '--user', *args], check=check, timeout=30)


def state():
    return json.loads(subprocess.check_output([sys.executable, '-B', str(APP), 'estado'],
                                              text=True, timeout=5))


def listening():
    result = subprocess.check_output(['ss', '-H', '-ltn', f'sport = :{PORT}'], text=True)
    return bool(result.strip())


def debugpy_path():
    candidates = sorted(Path.home().glob('.vscode/extensions/ms-python.debugpy-*/bundled/libs'),
                        key=lambda p: p.stat().st_mtime, reverse=True)
    for folder in candidates:
        env = dict(os.environ, PYTHONPATH=str(folder))
        if subprocess.run([sys.executable, '-B', '-Xfrozen_modules=off', '-m', 'debugpy', '--version'],
                          env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          timeout=10).returncode == 0:
            return folder
    raise RuntimeError('Instale a extensão Python Debugger (ms-python.debugpy) no VS Code.')


def managed():
    if not DROPIN.exists():
        return False
    if not DROPIN.read_text().startswith(MARKER):
        raise RuntimeError(f'O arquivo {DROPIN} é de outro projeto.')
    return True


def wait_for_app(require_debug=False):
    until = time.monotonic() + 25
    while time.monotonic() < until:
        try:
            report = state()
            if report['audio'] and report['filtro'] and (not require_debug or listening()):
                print(json.dumps(report, ensure_ascii=False))
                return
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            pass
        time.sleep(.4)
    raise RuntimeError('O painel não ficou disponível dentro do prazo.')


def show_previous(report):
    if report and report.get('visivel'):
        command = ('knobs', 'eq', 'midi')[report['aba']]
        subprocess.run([sys.executable, '-B', str(APP), command], timeout=5, check=False)


def current_or_none():
    if systemctl('is-active', '--quiet', SERVICE, check=False).returncode != 0:
        return None
    try:
        return state()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def normal():
    report = current_or_none()
    if managed():
        DROPIN.unlink()
        systemctl('daemon-reload')
        systemctl('restart', SERVICE)
    else:
        systemctl('start', SERVICE)
    wait_for_app()
    show_previous(report)


def start_debug():
    if managed():
        if listening():
            wait_for_app(True)
            return
        raise RuntimeError('Modo de depuração incompleto. Execute primeiro a tarefa Restaurar serviço normal.')
    if listening():
        raise RuntimeError(f'A porta TCP {PORT} já está ocupada.')
    folder = debugpy_path()
    report = current_or_none()
    DROPIN.parent.mkdir(parents=True, exist_ok=True)
    content = MARKER + (
        '[Service]\n'
        f'Environment="PYTHONPATH={folder}"\n'
        'ExecStart=\n'
        f'ExecStart=/usr/bin/python3 -B -Xfrozen_modules=off -m debugpy '
        f'--listen 127.0.0.1:{PORT} --configure-subProcess false "{APP}" --bandeja\n'
    )
    with DROPIN.open('x') as stream:
        stream.write(content)
    try:
        systemctl('daemon-reload')
        systemctl('restart', SERVICE)
        wait_for_app(True)
        show_previous(report)
    except BaseException:
        normal()
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['debug', 'normal', 'stop-for-launch', 'open', 'status'])
    args = parser.parse_args()
    if args.action == 'debug':
        start_debug()
    elif args.action == 'normal':
        normal()
    elif args.action == 'stop-for-launch':
        if managed():
            normal()
        systemctl('stop', SERVICE)
    elif args.action == 'open':
        systemctl('start', SERVICE)
        subprocess.run([sys.executable, '-B', str(APP), 'mostrar'], check=True, timeout=10)
    else:
        systemctl('is-active', SERVICE, check=False)
        print('Depuração temporária:', managed(), '| Porta local aberta:', listening())
        print(json.dumps(state(), ensure_ascii=False))


if __name__ == '__main__':
    main()
