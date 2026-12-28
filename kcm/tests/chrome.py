"""Exercise Chrome's real Pulse client in the isolated stereo session."""
import os
from pathlib import Path
import shutil
import struct
import subprocess as sp
import time

home = Path.home()
assert str(home).startswith('/tmp/som31-native.') and os.environ.get('SOM31_TEST') == '1'
assert os.environ['PULSE_SERVER'] == f'unix:{home}/run/pulse/native'
assert os.environ['PIPEWIRE_RUNTIME_DIR'] == str(home / 'run')

chrome = shutil.which('google-chrome') or shutil.which('chromium')
if not chrome or not shutil.which('ffmpeg'):
    print('Teste de vídeo ignorado por falta do Chrome/Chromium ou FFmpeg. O teste Pulse continua ativo.')
    raise SystemExit(0)

# A local WebM with a non-silent audio track requires no YouTube account,
# network, external media or user profile. Only the test sink receives it.
sp.run(['ffmpeg', '-nostdin', '-loglevel', 'error',
        '-f', 'lavfi', '-i', 'color=blue:s=160x120:r=12:d=2',
        '-f', 'lavfi', '-i', 'anoisesrc=d=2:amplitude=0.005:sample_rate=48000',
        '-ac', '2', '-c:a', 'libopus', '-c:v', 'libvpx', '-deadline', 'realtime',
        home / 'test.webm'], check=True, timeout=10)
page = home / 'test.html'
page.write_text('''<!doctype html><video autoplay src="test.webm"></video>
<script>
const video = document.querySelector('video')
video.onended = () => { if (video.currentTime >= 1.9) console.log("SOM31_VIDEO_ENDED") }
setInterval(() => console.log("Tempo do vídeo", video.currentTime), 500)
</script>''')

def ticks():
    return struct.unpack_from('=I', (home / 'run/som31/painel.bin.verde').read_bytes(), 8)[0]

before = ticks()
log = home / 'chrome.log'
with log.open('w') as output:
    browser = sp.Popen([chrome, '--headless', '--no-first-run', '--disable-gpu',
                        '--disable-background-networking', '--disable-sync', '--disable-extensions',
                        '--host-resolver-rules=MAP * ~NOTFOUND', '--password-store=basic',
                        '--autoplay-policy=no-user-gesture-required', '--enable-logging=stderr',
                        f'--user-data-dir={home}/chrome', page.as_uri()], stderr=output)
    try:
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline and browser.poll() is None:
            if 'SOM31_VIDEO_ENDED' in log.read_text(errors='replace'):
                break
            time.sleep(.1)
        else:
            raise RuntimeError(f'O Chrome não concluiu o vídeo de 2 segundos. Consulte {log}')
        assert ticks() != before, 'O vídeo terminou sem áudio pelo equalizador estéreo'
    finally:
        browser.terminate()
        try:
            browser.wait(timeout=3)
        except sp.TimeoutExpired:
            browser.kill()
            browser.wait()
print('Chrome reproduziu o vídeo local até o fim com áudio pelo equalizador OK')
