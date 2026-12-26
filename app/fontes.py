"""Evita criar uma segunda central quando o aplicativo já entrega áudio multicanal."""
from pathlib import Path
import os,struct,subprocess as sp,mmap,json
os.environ['LC_ALL']='C'
def active():
    ids=set()
    for line in sp.check_output(['pactl','list','short','sinks'],text=True,timeout=4).splitlines():
        fields=line.split()
        if len(fields)>1 and fields[1]=='som31.caixas':ids.add(fields[0])
    streams=json.loads(sp.check_output(['pactl','--format=json','list','sink-inputs'],timeout=4,stderr=sp.DEVNULL) or '[]')
    return int(any(str(s['sink']) in ids and not s.get('corked') and not s.get('mute') and
                   len(s.get('channel_map','').split(','))>2 for s in streams))
def watch():
    path=Path(os.environ['XDG_RUNTIME_DIR'])/'som31/painel.bin'
    with path.open('r+b') as f, mmap.mmap(f.fileno(),4096) as mm:
        with sp.Popen(['pactl','subscribe'],stdout=sp.PIPE,text=True) as events:
            try:
                struct.pack_into('=I',mm,56,active())
                for event in events.stdout:
                    if ' on sink-input ' in event or " on sink #" in event and "'change'" not in event:
                        struct.pack_into('=I',mm,56,active())
            finally:
                struct.pack_into('=I',mm,56,0)
                events.terminate()
if __name__=='__main__':watch()
