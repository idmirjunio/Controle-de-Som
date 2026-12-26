"""Teste de conexão DAP. Após o teste o serviço é restaurado pelo chamador."""
import json
import socket

with socket.create_connection(('127.0.0.1',5678),timeout=10) as connection:
    connection.settimeout(15)
    read = connection.makefile('rb')
    seq = 0
    def send(command, arguments):
        global seq
        seq += 1
        data = json.dumps(dict(seq=seq,type='request',command=command,arguments=arguments)).encode()
        connection.sendall(f'Content-Length: {len(data)}\r\n\r\n'.encode()+data)
        return seq
    def receive():
        headers = {}
        while True:
            line = read.readline()
            if not line:
                raise EOFError('Depurador encerrou a conexão.')
            if line==b'\r\n':break
            key, val=line.decode().split(':',1)
            headers[key.lower()] = val.strip()
        length=int(headers['content-length'])
        return json.loads(read.read(length))
    def await_response(request):
        while True:
            msg=receive()
            if msg.get('type')=='response' and msg.get('request_seq')==request:
                if not msg.get('success'):raise RuntimeError(msg.get('message','Falha do DAP'))
                return msg
    await_response(send('initialize',dict(adapterID='debugpy',clientID='vscode',pathFormat='path',
                                           linesStartAt1=True,columnsStartAt1=True,supportsVariableType=True,
                                           supportsRunInTerminalRequest=True,supportsProgressReporting=True)))
    attach=send('attach',dict(justMyCode=True,subProcess=False))
    while True:
        msg=receive()
        if msg.get('type')=='event' and msg.get('event')=='initialized':break
        if msg.get('type')=='response' and msg.get('request_seq')==attach and not msg.get('success'):
            raise RuntimeError(msg.get('message','Falha ao conectar'))
    completion=send('configurationDone',{})
    response_ids=set()
    while not {completion,attach}<=response_ids:
        msg=receive()
        if msg.get('type')=='response':
            if not msg.get('success'):raise RuntimeError(msg.get('message','Falha ao anexar'))
            response_ids.add(msg.get('request_seq'))
    threads=await_response(send('threads',{}))
    print('DAP conectado ao processo real; threads visíveis:',len(threads['body']['threads']))
    await_response(send('disconnect',dict(terminateDebuggee=False,restart=False)))
    print('Depuração encerrada normalmente.')
