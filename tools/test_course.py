#!/usr/bin/env python3
"""Play all six chapters from start to finish in a headless browser and check locks, steps and voice lines.

  pip install playwright && playwright install chromium
  python3 tools/test_course.py        (about two minutes)

Voice lines are shortened so the run is quick. When you add a chapter, add its steps to PLAY.
"""
import functools, http.server, json, re, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
clips = json.loads(re.search(r'const CLIPS=(\{.*\});', (ROOT / 'index.html').read_text(encoding='utf-8')).group(1))

with sync_playwright() as p:
    g = p.chromium.launch().new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    g.on('pageerror', lambda e: errors.append(str(e)))
    g.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
    g.add_init_script("""window.PLAYED=0;const o=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(a,s,d){PLAYED++;return o.call(this,a,s,Math.min(d,.1))}""")
    g.goto(URL, wait_until='domcontentloaded')

    def slide(**k):
        for i, v in k.items():
            g.evaluate("([i,v])=>{const e=document.getElementById(i);e.value=v;for(const n of['input','change'])e.dispatchEvent(new Event(n,{bubbles:true}))}", [i, v])

    def click(sel): g.click(sel)
    def step(name): g.wait_for_function("n=>document.querySelector('#steps .now')?.textContent===n", arg=name, timeout=25000)

    def gravity():
        click('#wo button:nth-child(1)'); slide(pow=34); click('#go'); step('Challenge 2')
        click('#wo button:nth-child(2)'); slide(pow=30); click('#go')

    def circuit():
        click('#mat button:nth-child(1)'); click('#sw'); click('#mat button:nth-child(3)'); click('#mat button:nth-child(5)'); step('Challenge 2')
        slide(bat=3)

    def sound():
        slide(pit=600, vol=45); click('#pl'); step('Challenge 2'); slide(pit=150, vol=100); click('#pl')

    def matter():
        slide(temp=50); step('Challenge 2'); slide(temp=130); g.wait_for_timeout(1500); slide(temp=-20)

    def shadow():
        slide(hr=12); step('Challenge 2'); slide(hr=17)

    def plant():
        slide(li=80, wa=55)
        for _ in range(4): click('#gr')
        step('Challenge 2'); click('#re'); slide(li=0); click('#gr'); click('#gr')

    PLAY = [('gravity', gravity), ('circuit', circuit), ('sound', sound), ('matter', matter), ('shadow', shadow), ('plant', plant)]
    answers = {'gravity': 0, 'circuit': 2, 'sound': 2, 'matter': 1, 'shadow': 1, 'plant': 1}

    g.click('[data-id=circuit]', force=True)
    assert 'chapter 1' in g.inner_text('#where'), 'a locked chapter opened'
    click('[data-a=start]')
    for i, (name, play) in enumerate(PLAY):
        step('Challenge 1'); play(); step('Quiz')
        wrong = (answers[name] + 1) % 3
        click(f'#acts [data-o="{wrong}"]')
        assert g.locator('#steps .now').inner_text() == 'Quiz', 'a wrong answer passed'
        click(f'#acts [data-o="{answers[name]}"]')
        g.wait_for_selector('[data-a=redo]', timeout=25000)
        print('finished', name)
        if i < len(PLAY) - 1: click('[data-a=next]')
    assert 'whole course' in g.inner_text('#task')
    g.reload(wait_until='domcontentloaded')
    assert g.locator('.path .fin').count() == len(PLAY), 'progress was not saved'
    kept = g.evaluate("localStorage.getItem('pip-lab')")
    v = g.context.browser.new_page(viewport={'width': 1280, 'height': 900}); v.on('pageerror', lambda e: errors.append(str(e)))
    v.goto(URL, wait_until='domcontentloaded')
    assert not v.is_visible('#look') and v.locator('.lock').count() == 4, 'chapters are open without the preview address'
    v.goto(URL + '?preview', wait_until='domcontentloaded')
    assert v.locator('.lock').count() == 0, 'preview left a chapter locked'
    for name, _ in PLAY:
        v.click(f'[data-id={name}]')
        for _ in range(12):
            if v.locator('[data-a=redo]').count(): break
            v.click('#pass'); v.wait_for_timeout(100)
        assert v.locator('[data-a=redo]').count(), 'preview could not finish ' + name
    assert v.evaluate("localStorage.getItem('pip-lab')") is None or '1' not in v.evaluate("localStorage.getItem('pip-lab')"), 'preview saved progress'
    v.close(); g.goto(URL + '?preview', wait_until='domcontentloaded')
    assert g.locator('.path .fin').count() == 0 and g.evaluate("localStorage.getItem('pip-lab')") == kept, 'preview touched saved progress'
    g.goto(URL, wait_until='domcontentloaded')
    g.set_viewport_size({'width': 360, 'height': 780})
    assert g.evaluate('document.documentElement.scrollWidth') <= 360, 'the page is too wide for a phone'
    g.click('summary'); assert not g.is_visible('#pay'), 'the donation link shows before the adult question'
    g.click('summary'); g.evaluate('scrollTo(0,0)')
    g.click('#help'); g.wait_for_function("()=>{const r=document.getElementById('support').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}")
    assert g.evaluate("document.activeElement.id==='sum'&&document.activeElement.matches(':focus-visible')"), 'the answer box is not ready to type in'
    assert g.is_visible('#gate') and not g.is_visible('#pay'), 'Support Pip skipped the adult question'
    g.fill('#sum', '1'); g.click('#gate button'); assert not g.is_visible('#pay'), 'a wrong sum opened the donation link'
    a, b = re.findall(r'\d+', g.inner_text('#ask')); g.fill('#sum', str(int(a) * int(b))); g.click('#gate button')
    assert g.is_visible('#pay'), 'the right sum did not open the donation link'
    missing = [f for f in clips if not (ROOT / 'voice' / f'{f}.mp3').exists()]
    assert not missing, missing
    assert not errors, errors
    print('All chapters pass.')
