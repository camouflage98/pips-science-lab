#!/usr/bin/env python3
"""A stand-in for Supabase on this computer, for testing. It runs schema.sql on a real Postgres and answers the same
addresses the page uses. Never put it on the internet: it shows the email codes at /test/inbox.

  pip install "psycopg[binary]"     and Postgres 15 or newer
  python3 accounts/local.py         then open the address it prints
"""
import base64, functools, glob, hashlib, hmac, http.server, json, os, re, secrets, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import psycopg
from psycopg import sql

HERE = Path(__file__).resolve().parent
KEY = secrets.token_bytes(32)
ANON = 'local-public-key'
# what Supabase brings along: its roles, the auth schema and the two functions that read the login
AUTH = """create role anon nologin; create role authenticated nologin; create schema auth;
create table auth.users(id uuid primary key default gen_random_uuid(), email text unique not null, created_at timestamptz not null default now());
create function auth.jwt() returns jsonb language sql stable as $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
create function auth.uid() returns uuid language sql stable as $$ select nullif(auth.jwt()->>'sub', '')::uuid $$;
grant usage on schema auth, public to anon, authenticated; grant execute on all functions in schema auth to anon, authenticated;
alter default privileges in schema public grant execute on functions to anon, authenticated;"""


class Postgres:
    """a throwaway database in a temporary folder"""
    def __init__(s):
        s.dir = tempfile.mkdtemp(prefix='pip-pg-')
        s.bin = Path(shutil.which('initdb') or sorted(glob.glob('/usr/lib/postgresql/*/bin/initdb'))[-1]).parent
        s.root = os.name == 'posix' and os.geteuid() == 0
        if s.root: shutil.chown(s.dir, 'postgres', 'postgres')
        s.run('initdb', '-D', s.dir + '/data', '-U', 'postgres', '-A', 'trust', '--no-sync')
        s.run('pg_ctl', '-D', s.dir + '/data', '-w', '-l', s.dir + '/log', '-o', f"-c listen_addresses='' -k {s.dir} -c fsync=off", 'start')
        s.dsn = f'host={s.dir} user=postgres dbname=postgres'
        with psycopg.connect(s.dsn) as c: c.execute(AUTH); c.execute((HERE / 'schema.sql').read_text())

    def run(s, tool, *a):
        subprocess.run([*(['runuser', '-u', 'postgres', '--'] if s.root else []), str(s.bin / tool), *a], check=True, stdout=subprocess.DEVNULL, cwd=s.dir)

    def stop(s): s.run('pg_ctl', '-D', s.dir + '/data', '-m', 'immediate', 'stop'); shutil.rmtree(s.dir, ignore_errors=True)


b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def sign(claims):
    body = b64(b'{"alg":"HS256"}') + '.' + b64(json.dumps(claims).encode())
    return body + '.' + b64(hmac.new(KEY, body.encode(), hashlib.sha256).digest())
def claims_of(token):
    try:
        body, sig = token.rsplit('.', 1)
        if not hmac.compare_digest(sig, b64(hmac.new(KEY, body.encode(), hashlib.sha256).digest())): return None
        c = json.loads(base64.urlsafe_b64decode(body.split('.')[1] + '=='))
        return c if c['exp'] > time.time() else None
    except Exception: return None


class Server(http.server.SimpleHTTPRequestHandler):
    db, codes, refresh, life = None, {}, {}, 3600
    def log_message(s, *a): pass
    def end_headers(s):
        s.send_header('Cache-Control', 'no-store'); super().end_headers()

    def send(s, code, data=None):
        b = b'' if data is None else json.dumps(data, default=str).encode()
        s.send_response(code); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)

    def do_GET(s):
        u = urlparse(s.path)
        if u.path == '/test/inbox': return s.send(200, (s.codes.get(parse_qs(u.query)['email'][0]) or [None])[0])
        super().do_GET()

    def login(s, uid, amr):
        now = int(time.time()); r = secrets.token_urlsafe(24); s.refresh[r] = (uid, amr)
        s.send(200, {'access_token': sign({'sub': uid, 'role': 'authenticated', 'exp': now + s.life, 'iat': now, 'amr': amr}), 'refresh_token': r, 'expires_in': s.life, 'token_type': 'bearer', 'user': {'id': uid}})

    def do_POST(s):
        try: d = json.loads(s.rfile.read(int(s.headers.get('Content-Length') or 0)) or b'{}')
        except ValueError: return s.send(400, {'message': 'bad json'})
        u = urlparse(s.path); q = parse_qs(u.query)
        if s.headers.get('apikey') != ANON: return s.send(401, {'message': 'No API key found in request'})
        me = claims_of((s.headers.get('Authorization') or '').removeprefix('Bearer '))
        if u.path == '/auth/v1/otp':
            e = str(d.get('email', '')).strip().lower()
            if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', e): return s.send(400, {'error_code': 'validation_failed', 'msg': 'invalid email'})
            s.codes[e] = [f'{secrets.randbelow(10**6):06}', time.time() + 600, 5]; return s.send(200, {})
        if u.path == '/auth/v1/verify':
            e = str(d.get('email', '')).strip().lower(); c = s.codes.get(e)
            if not c or c[1] < time.time() or c[2] < 1 or c[0] != d.get('token'):
                if c: c[2] -= 1
                return s.send(403, {'error_code': 'otp_expired', 'msg': 'Token has expired or is invalid'})
            del s.codes[e]
            with psycopg.connect(s.db.dsn) as x: uid = x.execute('insert into auth.users(email) values(%s) on conflict(email) do update set email=excluded.email returning id', [e]).fetchone()[0]
            return s.login(str(uid), [{'method': 'otp', 'timestamp': int(time.time())}])
        if u.path == '/auth/v1/token' and q.get('grant_type') == ['refresh_token']:
            r = s.refresh.pop(d.get('refresh_token'), None)
            return s.login(*r) if r else s.send(400, {'error_code': 'refresh_token_not_found', 'msg': 'Invalid Refresh Token'})
        if u.path == '/auth/v1/logout':
            if me:
                for k in [k for k, v in s.refresh.items() if v[0] == me['sub']]: del s.refresh[k]
            return s.send(204)
        m = re.fullmatch(r'/rest/v1/rpc/([a-z_]+)', u.path)
        if not m: return s.send(404, {'message': 'not found'})
        if s.headers.get('Authorization') not in (None, 'Bearer ' + ANON) and not me: return s.send(401, {'code': 'PGRST301', 'message': 'JWT expired'})
        try:
            with psycopg.connect(s.db.dsn) as x:
                x.execute(sql.SQL('set local role {}').format(sql.Identifier('authenticated' if me else 'anon')))
                x.execute("select set_config('request.jwt.claims', %s, true)", [json.dumps(me or {})])
                args = sql.SQL(', ').join(sql.SQL('{} => {}').format(sql.Identifier(k), sql.Literal(json.dumps(v) if isinstance(v, (dict, list)) else v)) for k, v in d.items())
                r = x.execute(sql.SQL('select public.{}({})').format(sql.Identifier(m[1]), args)).fetchone()[0]
            s.send(200, None if r == '' else r)
        except psycopg.Error as e: s.send(403 if e.sqlstate == '42501' else 400, {'code': e.sqlstate, 'message': e.diag.message_primary})


def serve(folder, port=0):
    Server.db = Postgres()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Server, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, Server


if __name__ == '__main__':
    import build
    srv, S = serve(HERE / 'out', 8787)
    url = f'http://127.0.0.1:{srv.server_port}'; build.build(HERE / 'out', url, ANON)
    print('Open', url, '- press Ctrl+C to stop. Codes are printed here.')
    seen = {}
    try:
        while True:
            for e, c in list(S.codes.items()):
                if seen.get(e) != c[0]: seen[e] = c[0]; print('Email to', e, 'code', c[0])
            time.sleep(.5)
    except KeyboardInterrupt: pass
    finally: S.db.stop()
