"""Atualiza o limite da extensão Wheels local incluída no Som31."""
import hashlib
import json
from pathlib import Path
import struct
import sys

# O arquivo do player contém a extensão do Som31. Preserve os offsets do ASAR.
old = b"(kind==='bend'||kind==='scratch') && Number.isFinite(amount) && Math.abs(amount)<=.5"
new = b"Number.isFinite(amount) && Math.abs(amount) <= ({bend: 2, scratch: 0.5})[kind]"
source, target = map(Path, sys.argv[1:])
archive = source.read_bytes()
_, header_size, _, json_size = struct.unpack_from('<4I', archive)
header = archive[16:16 + json_size]
files = json.loads(header)['files']['dist']['files']['main']['files']
servers = [entry for name, entry in files.items()
           if name.startswith('api-server-') and name.endswith('.js') and 'offset' in entry]
if len(servers) != 1:
    sys.exit('Versão da extensão Wheels desconhecida.')
entry = servers[0]
start = 8 + header_size + int(entry['offset'])
end = start + entry['size']
script = archive[start:end]
if new in script:
    sys.exit(0)
integrity = entry['integrity']
digest = hashlib.sha256(script).hexdigest()
if (script.count(old) != 1 or integrity['algorithm'] != 'SHA256'
        or integrity['hash'] != digest or integrity['blocks'] != [digest]
        or header.count(digest.encode()) != 2 or len(new) > len(old)):
    sys.exit('Não foi possível validar a extensão Wheels do Som31.')
updated = script.replace(old, new.ljust(len(old)))
header = header.replace(digest.encode(), hashlib.sha256(updated).hexdigest().encode())
target.write_bytes(archive[:16] + header + archive[16+json_size:start] + updated + archive[end:])
