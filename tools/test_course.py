#!/usr/bin/env python3
"""Play every chapter from start to finish in a headless browser and check locks, steps and voice lines.

  pip install playwright && playwright install chromium
  python3 tools/test_course.py              everything, in parallel (about a minute)
  python3 tools/test_course.py magnet dig   only these chapters, through the preview address

Voice lines are shortened so the run is quick. When you add a chapter, add its steps
and the index of its right answer to PLAY.
"""
import functools, http.server, json, re, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / 'index.html').read_text(encoding='utf-8')
COURSE = [(n, re.findall(r'\w+', i), re.findall(r'\w+', s)) for n, i, s in re.findall(r"\{name:'([^']+)',ids:\[([^\]]*)\],soon:\[([^\]]*)\]\}", SRC)]
PUBLIC = [c for _, ids, _ in COURSE for c in ids]
SOON = [c for _, _, soon in COURSE for c in soon]
SUBJECTS = [(n, ids) for n, ids, _ in COURSE if ids]
if len(sys.argv) == 1:
    parts = [['page']] + [[f'subject{i}'] for i in range(len(SUBJECTS))] + ([SOON] if SOON else [])
    runs = [subprocess.Popen([sys.executable, __file__, *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for a in parts]
    for r in runs: print(r.communicate()[0], end='')
    sys.exit('Something failed. See above.' if any(r.returncode for r in runs) else print('All chapters pass.'))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
clips = json.loads(re.search(r'const CLIPS=(\{.*\});', SRC).group(1))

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

    def pick(group, n): click(f'#{group} button:nth-child({n})')
    def two(first, second):
        """Set the sliders for challenge 1, then for challenge 2."""
        def play(): slide(**first); step('Challenge 2'); slide(**second)
        return play

    def magnet():
        for n in (1, 3, 6): pick('ob', n); slide(nr=100); g.wait_for_timeout(600)
        step('Challenge 2'); click('#fl'); slide(ps=100)

    def friction():
        pick('su', 1); slide(pu=30); click('#go'); step('Challenge 2'); pick('su', 4); slide(pu=30); click('#go')

    def food():
        slide(rb=20, fx=3); click('#yr'); step('Challenge 2'); slide(rb=40, fx=0)
        for _ in range(8):
            if g.locator('#steps .now').inner_text() != 'Challenge 2' or g.locator('[data-a=skip]').count(): break
            g.wait_for_timeout(1500); click('#yr')

    def heart(): pick('ac', 4); step('Challenge 2'); pick('ac', 1)
    def dig(): slide(dp=20); click('#dg'); step('Challenge 2'); slide(dp=36); g.wait_for_timeout(800); click('#dg')
    def launch(): slide(ks=8); click('#fi'); step('Challenge 2'); slide(ks=11.5); click('#fi')

    def breath():
        slide(di=100); step('Challenge 2')
        for _ in range(3): slide(di=100); g.wait_for_timeout(1300); slide(di=0); g.wait_for_timeout(1300)

    def tummy(): slide(ch=28); click('#sw'); step('Challenge 2'); slide(fo=100)
    def germs(): pick('wh', 2); slide(se=25); click('#wa'); step('Challenge 2'); pick('cv', 3); click('#ac')

    def hide():
        slide(sh=80); pick('pt', 2); click('#bd'); step('Challenge 2'); slide(sh=5); pick('pt', 3); click('#bd')

    def beak():
        pick('bk', 3); g.wait_for_timeout(1500); assert g.locator('#steps .now').inner_text() == 'Challenge 1'
        pick('bk', 1); step('Challenge 2'); pick('bk', 2)

    def grow():
        pick('g0', 1)
        for n in (3, 2, 4, 1): pick('g0', n)
        step('Challenge 2')
        for n in (3, 4, 1, 2): pick('g1', n)

    def fly():
        click('#fl'); g.wait_for_timeout(2500); assert g.locator('#steps .now').inner_text() == 'Challenge 1', 'the geese flew too far'
        slide(st=3); click('#fl'); step('Challenge 2'); slide(st=2); pick('fm', 2); click('#fl')

    def bridge(): pick('br', 2); slide(tk=3); step('Challenge 2'); pick('br', 3); slide(tk=5)
    def chute(): slide(cs=80); click('#dr'); step('Challenge 2'); slide(cs=100); click('#dr')

    PLAY = dict(gravity=(gravity, 0), circuit=(circuit, 2), sound=(sound, 2), matter=(matter, 1), shadow=(shadow, 1), plant=(plant, 1),
                magnet=(magnet, 1), friction=(friction, 0), float=(two(dict(sh=100), dict(sh=100, ma=8)), 1), lever=(two(dict(pd=4, bd=2), dict(pd=4, bd=1)), 1),
                color=(two(dict(cr=100, cg=100, cb=0), dict(cr=100, cg=100, cb=100)), 2), rain=(two(dict(sn=100), dict(wi=100)), 0),
                moon=(two(dict(dy=15), dict(dy=3)), 2), food=(food, 1), heart=(heart, 0), dig=(dig, 0),
                spin=(two(dict(sp=12), dict(sp=6)), 1), year=(two(dict(ob=35), dict(ob=152)), 2), season=(two(dict(mo=6), dict(ti=0)), 0),
                launch=(launch, 1), star=(two(dict(he=5500), dict(he=15000)), 2), breath=(breath, 0), arm=(two(dict(bi=100, tr=0), dict(bi=0, tr=60)), 1),
                eye=(two(dict(pu=95), dict(pu=30)), 2), tummy=(tummy, 0), germs=(germs, 2), hide=(hide, 0), beak=(beak, 1),
                warm=(two(dict(fa=90, ea=10), dict(fa=10, ea=90)), 1), grow=(grow, 0), fly=(fly, 1), bridge=(bridge, 1),
                gears=(two(dict(ga=40, gb=20), dict(ga=20, gb=40)), 1), pulley=(two(dict(rp=4, pl=2), dict(rp=4, pl=8)), 0),
                wind=(two(dict(wn=12, bl=40), dict(wn=5, bl=70)), 2), chute=(chute, 1))
    assert set(PLAY) == set(PUBLIC + SOON) and len(COURSE) == SRC.count(",soon:["), 'the test and the course list differ'
    now = lambda: g.locator('#steps .now').inner_text()
    done = lambda ids: json.dumps({c: [1, 1, 1] for c in ids})

    def lesson(name):
        """Play the open chapter from challenge 1 to the end of its quiz."""
        play, right = PLAY[name]
        step('Challenge 1'); g.wait_for_timeout(1200)
        assert now() == 'Challenge 1' and not g.locator('[data-a=skip]').count(), name + ' solves itself'
        try: play(); step('Quiz')
        except Exception as e: sys.exit(f'{name}: {e}')
        click(f'#acts [data-o="{(right + 1) % 3}"]'); assert now() == 'Quiz', 'a wrong answer passed'
        click(f'#acts [data-o="{right}"]'); g.wait_for_selector('[data-a=redo]', timeout=25000)
        for w, h in ((360, 780), (1280, 900)):
            g.set_viewport_size({'width': w, 'height': h})
            assert g.evaluate('document.documentElement.scrollWidth') <= w, f'{name} is too wide at {w}'
        assert any(f.startswith(name + '-') for f in clips), f'{name} has no voice yet'
        assert not errors, (name, errors)
        print('finished', name, flush=True)

    def choose(name):
        """Open the slide menu, open the chapter's subject and press the chapter."""
        if not g.locator('#menu.on').count(): click('#open')
        g.wait_for_selector('#shut')
        if not g.is_visible(f'[data-id={name}]'): click(f'.sub[aria-controls={g.locator(f"ol:has([data-id={name}])").get_attribute("id")}]')
        assert g.locator('.sub[aria-expanded=true]').count() == 1, 'more than one subject is open'
        g.click(f'[data-id={name}]', force=True)

    part = sys.argv[1]
    if part.startswith('subject'):
        # a child plays one subject in order, with every earlier subject finished
        n = int(part[7:]); title, ids = SUBJECTS[n]
        before = [c for _, i in SUBJECTS[:n] for c in i]
        g.evaluate("s=>localStorage.setItem('pip-lab',s)", done(before)); g.reload(wait_until='domcontentloaded')
        choose(ids[1]); g.wait_for_timeout(200)
        assert g.locator('#menu.on').count() and ids[1] not in str(g.locator('.path [aria-current=step]').get_attribute('data-id')), 'a locked chapter opened'
        choose(ids[0]); assert not g.locator('#menu.on').count(), 'the menu stayed open'
        if g.locator('[data-a=start]').count(): click('[data-a=start]')
        for i, name in enumerate(ids):
            assert g.locator('.path [aria-current=step]').get_attribute('data-id') == name, f'{name} did not open next'
            lesson(name)
            if i < len(ids) - 1: click('[data-a=next]')
        if n < len(SUBJECTS) - 1:
            assert any(f'You finished every {title} chapter! Pick another subject next.' in c for c in clips.values()), f'{title} has no closing line'
            click('[data-a=next]'); assert g.locator('.path [aria-current=step]').get_attribute('data-id') == SUBJECTS[n + 1][1][0], 'the next subject did not open'
        else: assert 'whole course' in g.inner_text('#task')
        g.reload(wait_until='domcontentloaded')
        assert g.locator('.path .fin').count() == len(before + ids), 'progress was not saved'
        sys.exit()
    if part != 'page':
        for name in sys.argv[1:]:
            g.goto(URL + '?preview', wait_until='domcontentloaded')
            g.evaluate("n=>document.querySelector(`[data-id=${n}]`).click()", name)
            if g.locator('[data-a=start]').count(): click('[data-a=start]')
            lesson(name)
        sys.exit()

    locks = len(PUBLIC) - len(SUBJECTS)
    shown = lambda: [e.get_attribute('data-id') for e in g.locator('.path [data-id]').all()]
    assert not g.is_visible('#look') and shown() == PUBLIC and g.locator('.lock').count() == locks, 'the menu is wrong for a new child'
    assert not g.is_visible('#menu'), 'the menu covers the lesson at the start'
    click('#open'); click('[data-sub="0"]'); assert not g.locator('.sub[aria-expanded=true]').count(), 'a subject does not fold'
    click('[data-sub="3"]'); assert g.is_visible('#sub3') and not g.is_visible('#sub0')
    g.keyboard.press('Escape'); g.wait_for_timeout(400); assert not g.is_visible('#menu'), 'the menu does not close'
    g.set_viewport_size({'width': 360, 'height': 700}); g.evaluate('scrollTo(0,400)'); g.wait_for_selector('#open.pin'); click('#open'); click('#shut')
    g.set_viewport_size({'width': 1280, 'height': 900}); g.evaluate('scrollTo(0,0)')
    # a child who finished the first six chapters before the others were added
    kept = done(['gravity', 'circuit', 'sound', 'matter', 'shadow', 'plant'])
    g.evaluate("s=>localStorage.setItem('pip-lab',s)", kept); g.reload(wait_until='domcontentloaded')
    assert g.locator('.path .fin').count() == 6 and g.locator('.lock').count() == locks - 6, 'old progress was lost'
    assert not g.locator('.lock[data-id=magnet], .lock[data-id=rain]').count(), 'the next chapter stayed locked for a returning child'
    kept = g.evaluate("localStorage.getItem('pip-lab')")
    g.goto(URL + '?preview', wait_until='domcontentloaded')
    assert g.locator('.lock').count() == 0 and set(shown()) == set(PUBLIC + SOON), 'preview does not open every chapter'
    for name in PUBLIC + SOON:
        choose(name)
        for _ in range(12):
            if g.locator('[data-a=redo]').count(): break
            g.click('#pass'); g.wait_for_timeout(100)
        assert g.locator('[data-a=redo]').count(), 'preview could not finish ' + name
    g.reload(wait_until='domcontentloaded')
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
    print('Menu, saved progress, preview and Support Pip pass.')
