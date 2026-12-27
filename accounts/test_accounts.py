#!/usr/bin/env python3
"""Check the family accounts with made-up families: the database rules, then every screen in a hidden browser.

  python3 accounts/test_accounts.py           everything, in parallel (under a minute)
  python3 accounts/test_accounts.py rules     only this part: rules, screens or demo
"""
import functools, http.server, json, re, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request, uuid
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if len(sys.argv) == 1:
    runs = [subprocess.Popen([sys.executable, __file__, a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for a in ('rules', 'screens', 'demo')]
    for r in runs: print(r.communicate()[0], end='')
    sys.exit('Something failed. See above.' if any(r.returncode for r in runs) else print('Family accounts pass.'))
import build, local
part, tmp = sys.argv[1], tempfile.mkdtemp()


def rules():
    import psycopg
    srv, S = local.serve(tmp); base = f'http://127.0.0.1:{srv.server_port}'

    def post(path, body=None, token=None, key=local.ANON):
        h = {'Content-Type': 'application/json', 'apikey': key, **({'Authorization': 'Bearer ' + token} if token else {})}
        try:
            with urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body or {}).encode(), h)) as r: return r.status, json.loads(r.read() or b'null')
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'null')

    def login(mail):
        post('/auth/v1/otp', {'email': mail}); code, d = post('/auth/v1/verify', {'type': 'email', 'email': mail, 'token': S.codes[mail][0]})
        assert code == 200; return d['access_token'], d['user']['id']

    def ok(t, fn, **a): code, d = post('/rest/v1/rpc/' + fn, a, t); assert code == 200, (fn, d); return d
    def no(t, fn, why='', **a): code, d = post('/rest/v1/rpc/' + fn, a, t); assert code >= 400 and why in d['message'], (fn, code, d)

    try:
        a, aid = login('a@example.com'); b, bid = login('b@example.com')
        no(a, 'add_child', 'agree first', p_child=str(uuid.uuid4()), p_name='Early', p_hue=0)  # nothing about a child before permission
        ok(a, 'agree', p_version='draft-1'); ok(b, 'agree', p_version='draft-1')
        kid = str(uuid.uuid4()); ok(a, 'add_child', p_child=kid, p_name='Mina', p_hue=3); ok(a, 'add_child', p_child=kid, p_name='Mina', p_hue=3)
        ok(a, 'save_progress', p_child=kid, p_steps={'gravity': [1, 1, 0]}, p_last='gravity', p_day=time.strftime('%Y-%m-%d'))
        ok(a, 'save_progress', p_child=kid, p_steps={'gravity': [1, 0, 1]}, p_tries={'gravity': 2})  # an older device cannot undo steps
        c = ok(a, 'my_account')['children']; assert len(c) == 1 and c[0]['state']['gravity'] == [1, 1, 1] and c[0]['state']['tries'] == {'gravity': 2} and c[0]['state']['last'] == 'gravity', c
        # another family: cannot see, change, take over or erase the child, even knowing its id
        assert ok(b, 'my_account')['children'] == [] and ok(b, 'my_data')['children'] == []
        no(b, 'save_progress', 'not in this account', p_child=kid, p_steps={'gravity': [1, 1, 1]}); no(b, 'edit_child', 'not in this account', p_child=kid, p_name='Mine', p_hue=1)
        no(b, 'clear_child', 'not in this account', p_child=kid); ok(b, 'remove_child', p_child=kid); no(b, 'add_child', p_child=kid, p_name='Mine', p_hue=1)
        assert ok(a, 'my_account')['children'] == c
        # nobody signed in, a forged login, a changed login, no key
        for t in (None, a[:-4] + 'AAAA', a.split('.')[0] + '.' + local.b64(json.dumps({'sub': aid, 'exp': 9e9}).encode()) + '.x'):
            for fn in ('my_account', 'my_data', 'owner_totals', 'delete_account'): no(t, fn)
        assert post('/rest/v1/rpc/my_account', {}, a, key='wrong')[0] == 401
        # the tables and inner functions are closed to visitors, signed in or not
        for role in ('anon', 'authenticated'):
            for q in ('select * from private.children', 'select * from private.families', 'select * from auth.users', 'insert into private.owners values(auth.uid())', 'select private.clean_up()', 'select private.me()', 'update private.children set name=$$x$$'):
                with psycopg.connect(S.db.dsn) as x:
                    x.execute(f'set local role {role}'); x.execute("select set_config('request.jwt.claims',%s,true)", [json.dumps({'sub': bid})])
                    try: x.execute(q); raise SystemExit(f'{role} could run: {q}')
                    except psycopg.errors.InsufficientPrivilege: x.rollback()
        with psycopg.connect(S.db.dsn) as x:
            x.execute('grant usage on schema private to authenticated; grant select on private.children to authenticated; set local role authenticated')
            assert x.execute('select count(*) from private.children').fetchone()[0] == 0, 'the second lock is open'; x.rollback()
            open_to = x.execute("select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('public','private') and has_function_privilege('anon',p.oid,'execute')").fetchall(); assert not open_to, open_to
        # wrong or harmful input
        for bad in ({'gravity': [2, 0, 0]}, {'gravity': [1]}, {'tries': [1, 1, 1]}, {'<b>': [1, 1, 1]}, [1], '"x"', {'x' * 13: [1, 1, 1]}, {'a' + chr(97 + i // 26) + chr(97 + i % 26): [1, 1, 1] for i in range(300)}): no(a, 'save_progress', 'Unknown progress', p_child=kid, p_steps=bad)
        no(a, 'save_progress', 'Unknown progress', p_child=kid, p_tries={'gravity': 'x'}); no(a, 'save_progress', 'Unknown progress', p_child=kid, p_last="x'; drop table private.children; --")
        for name in ('', '   ', 'a' * 13, 'me@home.com', None): no(a, 'add_child', p_child=str(uuid.uuid4()), p_name=name, p_hue=1)
        no(a, 'add_child', 'already has that name', p_child=str(uuid.uuid4()), p_name='mina', p_hue=1); no(a, 'add_child', p_child=str(uuid.uuid4()), p_name='Zed', p_hue=9)
        for i in range(5): ok(a, 'add_child', p_child=str(uuid.uuid4()), p_name=f'Kid {i}', p_hue=i)
        no(a, 'add_child', 'six', p_child=str(uuid.uuid4()), p_name='Seven', p_hue=0)
        # seeing everything and erasing need a new code, not only a login that was kept alive
        old = local.sign({'sub': aid, 'role': 'authenticated', 'exp': time.time() + 600, 'iat': time.time(), 'amr': [{'method': 'otp', 'timestamp': int(time.time()) - 3600}]})
        ok(old, 'my_account'); no(old, 'my_data', 'new email code'); no(old, 'delete_account', 'new email code')
        # the owner page: only the owner, and only totals
        no(a, 'owner_totals', 'for the owner')
        o, oid = login('owner@example.com')
        with psycopg.connect(S.db.dsn) as x: x.execute('insert into private.owners values(%s)', [oid])
        d = ok(o, 'owner_totals'); assert d['families'] == 2 and d['children'] == 6 and d['finished'] == 1 and d['active'] == 1 and d['chapters']['gravity'] == {'started': 1, 'one': 1, 'two': 1, 'finished': 1, 'tries': 2.0}, d
        assert not any(w in json.dumps(d) for w in ('Mina', 'Kid', '@', aid, kid))
        # five wrong codes close the code, and a code works once
        post('/auth/v1/otp', {'email': 'c@example.com'}); right = S.codes['c@example.com'][0]
        for i in range(5): assert post('/auth/v1/verify', {'email': 'c@example.com', 'token': 'nope'})[0] == 403
        assert post('/auth/v1/verify', {'email': 'c@example.com', 'token': right})[0] == 403
        # erasing takes the login, the family and every child with it, and leaves the other family alone
        ok(b, 'add_child', p_child=str(uuid.uuid4()), p_name='Ben', p_hue=0)
        assert len(ok(a, 'my_data')['children']) == 6; ok(a, 'delete_account'); no(a, 'my_account', 'sign in again')
        with psycopg.connect(S.db.dsn) as x:
            left = lambda: [x.execute('select count(*) from ' + t).fetchone()[0] for t in ('auth.users', 'private.families', 'private.children')]
            assert left() == [2, 1, 1], left()
            # housekeeping: emails that never agreed, and families gone for a year. The owner stays
            login('never@example.com'); x.rollback(); x.execute('select private.clean_up()'); assert left() == [3, 1, 1], left()
            x.execute("update auth.users set created_at=now()-interval '2 days' where email in ('never@example.com','owner@example.com')"); x.execute('update private.families set active_on=current_date-400'); x.execute('select private.clean_up()'); assert left() == [1, 0, 0], left()
        print('Database rules pass.')
    finally: S.db.stop()


def browser(demo):
    from playwright.sync_api import sync_playwright
    if demo:
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=tmp + '/out')); threading.Thread(target=srv.serve_forever, daemon=True).start(); S = None
    else: srv, S = local.serve(tmp + '/out')
    url = f'http://127.0.0.1:{srv.server_port}'; build.build(tmp + '/out', *(() if demo else (url, local.ANON)))
    errors, outside = [], []
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()

            def device():
                c = br.new_context(viewport={'width': 390, 'height': 844}); c.set_default_timeout(9000); g = c.new_page()
                g.on('pageerror', lambda e: errors.append(str(e)))
                g.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
                g.on('request', lambda q: outside.append(q.url) if not q.url.startswith((url, 'data:', 'blob:')) else None); return g

            def until(g, js, arg=None):  # the page forbids eval, so Playwright's own wait_for_function cannot run in it
                end = time.time() + 9
                while not g.evaluate(js, arg):
                    if time.time() > end: g.screenshot(path=tmp + '/fail.png'); raise AssertionError(f'waited for {js} {arg}. See {tmp}/fail.png')
                    g.wait_for_timeout(60)
            def title(g, t): until(g, "t=>document.getElementById('ptitle').textContent===t", t)
            def gate(g):
                g.wait_for_selector('#psum'); n = g.inner_text('#pask').split('what is ')[1].rstrip('?').split(' times '); g.fill('#psum', str(int(n[0]) * int(n[1]))); g.click('#pgate button')
            def code(g, mail):
                title(g, 'Check your email'); g.wait_for_selector('#acode'); c = g.inner_text('#fake') if demo else S.codes[mail][0]; g.fill('#acode', c); g.click('[data-f=code] .go2')
            def signin(g, mail): g.click('[data-w=account]'); gate(g); title(g, 'Family account'); g.fill('#amail', mail); g.click('[data-f=email] .go2'); code(g, mail)
            def family(g): g.click('#who'); g.click('[data-w=parent]'); gate(g); title(g, 'Your family'); g.wait_for_selector('.rep h3')
            def saved(g): until(g, "()=>{const q=JSON.parse(localStorage.getItem('pip-queue')||'null');return!q||!q.queue.length}")

            # a child who already played on this device; the parent signs up and brings the progress along
            a = device(); a.goto(url); a.evaluate("()=>{localStorage.setItem('pip-lab',JSON.stringify({gravity:[1,1,1],last:'gravity'}));localStorage.setItem('pip-players','{\"asked\":false}')}"); a.reload()
            signin(a, 'new@example.com'); title(a, 'Your permission')
            a.click('[data-f=agree] .go2'); assert a.inner_text('#ptitle') == 'Your permission', 'permission needs the box ticked'
            a.check('#aok'); a.click('[data-f=agree] .go2'); title(a, 'Bring progress along'); a.fill('#aname', 'Ada'); a.click('[data-f=bring] .go2'); title(a, 'Your family')
            assert re.search(r'\b1 of \d+ chapters done', a.inner_text('.rep')) and a.evaluate("localStorage.getItem('pip-lab')") is None
            a.click('button[data-f=add]'); a.fill('#akid', 'ada'); a.click('form[data-f=add] .go2'); assert 'already has' in a.inner_text('.bad')
            a.fill('#akid', '<b>Zip</b>'); a.click('form[data-f=add] .go2'); title(a, 'Your family'); assert '<b>Zip</b>' in a.inner_text('#reps')  # shown as text, never run
            a.click('.rep:has-text("Zip") [data-d=name]'); a.fill('.rep form input', 'Zip'); a.click('.rep form button'); title(a, 'Your family'); saved(a)
            # a child plays: only the family's children are offered, and a challenge is saved
            a.click('[data-f=play]'); assert a.locator('.kid').count() == 2 and not a.locator('.kid.add').count(); a.click('.kid:has-text("Zip")')
            assert a.evaluate("document.getElementById('where').textContent").count('Meet Pip')  # a new child starts with the introduction
            a.evaluate("document.querySelector('[data-id=gravity]').click()"); a.click('#wo button:nth-child(1)'); a.evaluate("()=>{const e=document.getElementById('pow');e.value=34;e.dispatchEvent(new Event('input',{bubbles:true}))}"); a.click('#go')
            until(a, "document.querySelector('#steps .ok')"); saved(a)
            # the page opens again as the same family
            a.reload(); a.wait_for_selector('.kid'); assert a.locator('.kid').count() == 2
            if not demo:
                # a second device sees the same, and a lost connection loses nothing
                b = device(); b.goto(url); signin(b, 'new@example.com'); title(b, 'Your family'); assert 'Working on: Jump on other worlds' in b.inner_text('.rep:has-text("Zip")')
                b.click('[data-f=play]'); b.click('.kid:has-text("Zip")'); until(b, "document.getElementById('task').textContent==='Ready to carry on?'"); saved(b)
                b.route('**/rest/**', lambda r: r.abort()); b.click('[data-a=start]'); b.wait_for_selector('#wo'); b.click('#wo button:nth-child(2)'); b.evaluate("()=>{const e=document.getElementById('pow');e.value=30;e.dispatchEvent(new Event('input',{bubbles:true}))}"); b.click('#go')
                b.wait_for_selector('#net:not([hidden])'); assert 'No connection' in b.inner_text('#net'); b.reload(); b.wait_for_selector('[data-w=retry]'); b.unroute('**/rest/**'); b.click('[data-w=retry]'); b.wait_for_selector('.kid'); saved(b)
                a.click('.kid:has-text("Ada")'); family(a); until(a, "document.querySelector('.rep')"); import psycopg
                with psycopg.connect(S.db.dsn) as x: assert x.execute("select progress->'gravity' from private.children where name='Zip'").fetchone()[0] == [1, 1, 0]
                b.click('.kid:has-text("Zip")'); expire = "()=>{const s=JSON.parse(localStorage.getItem('pip-session'));s.access='old.old.old';localStorage.setItem('pip-session',JSON.stringify(s));return s.refresh}"
                r = b.evaluate(expire); family(b); assert 'Ada' in b.inner_text('#reps') and b.evaluate("JSON.parse(localStorage.getItem('pip-session')).refresh") != r; b.click('#pclose')  # a login that ran out renews by itself
                a.click('[data-f=everywhere]'); title(a, 'Family account'); b.evaluate(expire); b.click('[data-w=parent]'); gate(b); title(b, 'Family account'); assert 'sign in again' in b.inner_text('.bad') and 'Ada' not in b.inner_text('#reps')  # signed out here too
                a.click('#pclose'); signin(a, 'new@example.com'); title(a, 'Your family')
                own = device(); own.goto(url + '/?owner'); own.fill('#amail', 'owner@example.com'); own.click('[data-f=email] .go2'); code(own, 'owner@example.com'); own.wait_for_selector('.bad:has-text("for the owner")')
                with psycopg.connect(S.db.dsn) as x: x.execute("insert into private.owners select id from auth.users where email='owner@example.com'")
                own.reload(); title(own, 'Owner numbers'); assert '1\nfamilies' in own.inner_text('.nums') and own.locator('.bars').count() >= 1
            else:
                a.click('.kid:has-text("Zip")'); family(a)
                g = device(); g.goto(url); g.click('#hello [data-x=owner]'); code(g, ''); title(g, 'Owner numbers'); assert '212' in g.inner_text('.nums')
                g.click('#parent [data-x=reset]'); g.wait_for_selector('#hello[open]'); signin(g, 'rivera@example.com'); title(g, 'Your family'); assert 'Mina' in g.inner_text('#reps') and 'Leo' in g.inner_text('#reps')
            a.click('[data-f=data]'); a.wait_for_selector('#adata'); d = json.loads(a.input_value('#adata')); assert d['email'] == 'new@example.com' and len(d['children']) == 2; a.click('[data-f=family]'); title(a, 'Your family')
            a.click('.rep:has-text("Zip") [data-d=remove]'); a.click('.rep:has-text("Zip") [data-d=remove]'); until(a, "!document.getElementById('reps').textContent.includes('Zip')"); saved(a); title(a, 'Your family')
            a.click('[data-f=bye]'); a.click('[data-f=byecode]'); code(a, 'new@example.com'); title(a, 'Erased'); a.click('[data-f=close]')
            assert not a.evaluate("['pip-session','pip-queue'].some(k=>localStorage.getItem(k))")
            # the link for parents opens the sign-up page, after the adult question, and it fits a small phone in full width
            u = device(); u.set_viewport_size({'width': 360, 'height': 700}); u.goto(url + '/?signup'); gate(u); u.wait_for_selector('.join .gains'); assert u.locator('.join canvas').count() == 4
            assert u.evaluate("document.getElementById('parent').scrollWidth<=360"), 'the sign-up page is too wide for a phone'
            # saying no to the permission erases the email
            n = device(); n.goto(url); signin(n, 'no@example.com'); title(n, 'Your permission'); n.click('[data-f=refuse]'); title(n, 'Erased')
            if not demo:
                import psycopg
                with psycopg.connect(S.db.dsn) as x: assert x.execute('select array_agg(email) from auth.users').fetchone()[0] == ['owner@example.com']
            assert not errors, errors; assert not outside, outside
        print('Prototype screens pass.' if demo else 'Account screens pass on a real database.')
    finally:
        if S: S.db.stop()


{'rules': rules, 'screens': lambda: browser(False), 'demo': lambda: browser(True)}[part]()
