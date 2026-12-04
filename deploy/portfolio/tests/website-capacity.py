"""Bounded localhost load against copied website routes and generated sample data.

Run on Linux with Nginx and Gunicorn:
    python3 website-capacity.py <copied-config-and-app-directory> before|after

The directory needs the site routes.conf, its include files, and the Python WSGI
files from the corresponding version. No live socket or database is used.
"""
import collections
import concurrent.futures
import gzip
import http.client
import json
import math
import os
import pathlib
import random
import secrets
import socket
import subprocess
import sys
import tempfile
import time

stage = pathlib.Path(sys.argv[1]).resolve()
mode = sys.argv[2]
if mode not in {'before', 'after'}:
    raise SystemExit('Use before or after as the second argument.')
origin = 'http://127.0.0.1'
with tempfile.TemporaryDirectory(prefix='site-capacity-') as tmp:
    root = pathlib.Path(tmp)
    def put(name, value):
        (root / name).write_text(value)
    for folder in ('home', 'intel', 'data', 'preview'):
        (root / folder).mkdir()
    put('home/index.html', '<html><head></head><body>Portfolio fixture</body></html>')
    put('home/intel-access.html', '<html>Invite fixture</html>')
    put('intel/index.html', '<html><head></head><body>Intel fixture</body></html>')
    # Deterministic, article-like text with recurring fields and varied content.
    rng = random.Random(14)
    words = [f'topic-{i:04}' for i in range(2200)]
    sample = json.dumps([{'title': f'Article {i}', 'summary': ' '.join(rng.choices(words,k=52))}
                         for i in range(7400)]).encode()
    (root/'data/events.json').write_bytes(sample)
    put('preview/data.json', '{"summaries":[]}')
    port_socket = socket.socket()
    port_socket.bind(('127.0.0.1', 0))
    port = port_socket.getsockname()[1]
    port_socket.close()
    env = {**os.environ,'RYDER_SITE_DB':str(root/'site.sqlite3'),
           'RYDER_SITE_ORIGIN':f'{origin}:{port}','PYTHONDONTWRITEBYTECODE':'1',
           'PYTHONPATH':str(stage)}
    owner, perm1, perm2 = [secrets.token_hex(24) for _ in range(3)]
    def run_python(*args, **kwargs):
        return subprocess.run(['/usr/bin/python3',str(stage/'site_service.py'),*args],env=env,check=True,**kwargs)
    run_python('init')
    run_python('seed-intel',input=json.dumps({'owner':owner,'permanent-1':perm1,'permanent-2':perm2}),text=True)
    routes = (stage/'routes.conf').read_text()
    aliases = {'/srv/ryder-portfolio/site':str(root/'home'),'/srv/intelligence-external/site':str(root/'intel'),
               '/srv/intelligence-external/data/current':str(root/'data'),'/var/www/ryder-intel-preview':str(root/'preview'),
               '/etc/nginx/ryder-site/':str(root)+'/', '/var/log/nginx/ryder-intel-access.log':str(root/'intel.log'),
               '/run/ryder-site/site.sock':str(root/'site.sock'),'/run/ryder-intel-auth/site.sock':str(root/'auth.sock')}
    def adapted(s):
        for before,after in aliases.items():
            s=s.replace(before,after)
        return s
    for config in stage.glob('*.conf'):
        if config.name == 'routes.conf': continue
        put(config.name, adapted(config.read_text()))
    put('routes.conf',adapted(routes))
    put('publisher.htpasswd','')
    included=['ryder-site-zones.conf','intel-access-zones.conf']
    if (root/'website-hardening-zones.conf').exists():
        included.append('website-hardening-zones.conf')
    put('nginx.conf',f'''worker_processes 1;
pid {root}/nginx.pid;
error_log {root}/error.log warn;
events {{ worker_connections 256; }}
http {{
    include /etc/nginx/mime.types;
    access_log off;
    sendfile on;
    {''.join('include '+str(root/name)+'; ' for name in included)}
    server {{ listen 127.0.0.1:{port}; server_name localhost; include {root}/routes.conf; }}
}}
''')
    server = []
    log = (root/'gunicorn.log').open('w')
    def gunicorn(name, target, workers, threads, timeout):
        server.append(subprocess.Popen(['/usr/bin/gunicorn','--workers',str(workers),'--threads',str(threads),
            '--bind',f'unix:{root}/{name}.sock','--timeout',str(timeout),target],cwd=stage,env=env,stdout=log,stderr=log))
    try:
        gunicorn('site','site_service:application',2,2 if mode == 'after' else 1,12)
        if mode == 'after':
            sys.path.insert(0, str(stage))
            from compress_intel import compress_edition
            compress_edition(root / 'data')
            gunicorn('auth','intel_auth:application',1,4,5)
        server.append(subprocess.Popen(['/usr/sbin/nginx','-p',str(root),'-c',str(root/'nginx.conf'),'-g','daemon off;']))
        def req(path, cookie='', payload=None, accept='gzip', source=None):
            headers={'Accept-Encoding':accept}
            if cookie: headers['Cookie']=cookie
            if payload is not None: headers.update({'Content-Type':'application/json','Origin':f'{origin}:{port}'})
            conn = http.client.HTTPConnection('127.0.0.1',port,timeout=8,source_address=(source,0) if source else None)
            now=time.monotonic()
            try:
                conn.request('POST' if payload is not None else 'GET',path,body=json.dumps(payload) if payload is not None else None,headers=headers)
                res=conn.getresponse()
                body=res.read()
                return (res.status,len(body),round((time.monotonic()-now)*1000,2),dict((k.lower(),v) for k,v in res.getheaders()),body)
            finally: conn.close()
        for _ in range(40):
            try:
                if req('/')[0]==200 and (root/'site.sock').exists() and (mode!='after' or (root/'auth.sock').exists()): break
            except OSError: pass
            time.sleep(.1)
        def session(secret):
            result=req('/api/intel/redeem',payload={'code':secret})
            assert result[0]==200,result[:3]
            return result[3]['set-cookie'].split(';')[0]
        cookie=session(perm1)
        single=req('/data/snapshot/events.json',cookie)
        assert single[0]==200,single[:3]
        if single[3].get('content-encoding')=='gzip': assert gzip.decompress(single[4])==sample
        else: assert single[4]==sample
        print('Fixture bytes:',len(sample),'transferred:',single[1],flush=True)
        assert req('/data/snapshot/events.json')[0]==401
        def mixed(i):
            source = f'127.0.0.{2+(i%12)}'
            is_data=i%3!=0
            result=req('/data/snapshot/events.json' if is_data else '/',cookie,source=source)
            if not is_data:
                assert result[0] == 200
            if mode == 'after' and result[0] == 429:
                assert result[3].get('retry-after') == '3'
            return ('data' if is_data else 'home',result[:3])
        def burst(i):
            result=req('/data/snapshot/events.json',cookie,source='127.0.0.22')
            if mode == 'after' and result[0] == 429:
                assert result[3].get('retry-after') == '3'
            return ('one_ip',result[:3])
        def run(label, task, count, workers=16):
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                samples=list(pool.map(task,range(count)))
            for kind in sorted(set(kind for kind,result in samples)):
                items=[result for name,result in samples if name==kind]
                successful=sorted(r[2] for r in items if r[0]==200)
                assert all(r[0] in {200,429} for r in items)
                print(label,kind,'status',dict(collections.Counter(r[0] for r in items)),
                    'p95 ok ms',successful[math.ceil(len(successful)*.95)-1] if successful else None,flush=True)
        run('mixed',mixed,72)
        time.sleep(3)
        run('burst',burst,38)
        if mode == 'after':
            time.sleep(3)
            run('overload', mixed, 192, workers=32)
        assert req('/')[0]==200
        print('Recovery: public homepage 200; authenticated payload verified in full.',flush=True)
        if mode == 'after':
            server[1].terminate()
            server[1].wait(3)
            assert req('/data/snapshot/events.json',cookie)[0] == 503
            assert req('/data/snapshot/events.json')[0] == 401
            assert req('/')[0] == 200
            print('Auth service stopped in fixture: private requests fail closed with 503; homepage still returns 200.',flush=True)
    except BaseException:
        print((root/'error.log').read_text()[-5000:] if (root/'error.log').exists() else '')
        print((root/'gunicorn.log').read_text()[-4000:])
        raise
    finally:
        for process in reversed(server):
            process.terminate()
            try: process.wait(3)
            except subprocess.TimeoutExpired: process.kill()
