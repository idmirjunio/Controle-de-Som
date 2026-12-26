"""Altera apenas a configuração da porta que foi verificada no driver."""
from pathlib import Path
import os,sys
mirror=b'0x18 0x01119150'
quad=b'0x18 0x01019111'
if sys.argv[1:]==['ativar']:before,after=mirror,quad
elif sys.argv[1:]==['restaurar']:before,after=quad,mirror
else:raise SystemExit('Escolha ativar ou restaurar.')
path=Path('/lib/firmware/hda-jack-retask.fw')
pins=Path('/sys/class/sound/hwC0D1/user_pin_configs').read_bytes().strip()
with os.fdopen(os.open(path,os.O_RDWR|os.O_NOFOLLOW),'r+b',buffering=0) as h:
    data=h.read()
    if after in data.splitlines():sys.exit(0)
    expected=data.replace(before,after)
    if data.count(before)!=1 or b'0x10ec0662 0x10ec0000 1' not in data or b'indep_hp=yes' not in data or expected.split(b'[pincfg]\n')[1].split(b'\n\n')[0].strip()!=pins:
        raise SystemExit('O arquivo de inicialização e os pinos ativos não correspondem.')
    offset=data.index(before)
    if os.pwrite(h.fileno(),after,offset)!=len(after):raise OSError('Gravação incompleta')
    os.fsync(h.fileno())
    if path.read_bytes()!=expected:raise OSError('Falha ao conferir configuração')
print('Pinos de inicialização conferidos.')
