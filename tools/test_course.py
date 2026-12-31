#!/usr/bin/env python3
"""Play every chapter from start to finish in a headless browser and check locks, steps and voice lines.

  pip install playwright && playwright install chromium
  python3 tools/test_course.py              everything, in parallel (about a minute)
  python3 tools/test_course.py magnet dig   only these chapters, through the preview address

Voice lines are shortened so the run is quick. When you add a chapter, add its steps
and the index of its right answer to PLAY.
"""
import concurrent.futures, functools, http.server, json, os, re, subprocess, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / 'index.html').read_text(encoding='utf-8')
COURSE = [(n, re.findall(r'\w+', i), re.findall(r'\w+', s)) for n, i, s in re.findall(r"\{name:'([^']+)',ids:\[([^\]]*)\],soon:\[([^\]]*)\]", SRC)]
PUBLIC = [c for _, ids, _ in COURSE for c in ids]
SOON = [c for _, _, soon in COURSE for c in soon]
SUBJECTS = [(n, ids) for n, ids, _ in COURSE if ids]
if len(sys.argv) == 1:
    parts = [['page'], ['players'], ['iphone'], ['touch'], ['level2'], ['ticket'], ['home']] + [[f'subject{i}'] for i in range(len(SUBJECTS))] + ([SOON[i:i + 4] for i in range(0, len(SOON), 4)])
    # one part per processor core: more at once makes the drawing too slow for the checks that move things by hand
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        runs = list(pool.map(lambda a: subprocess.run([sys.executable, __file__, *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True), parts))
    for r in runs: print(r.stdout, end='')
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
    asked = "if(!localStorage.getItem('pip-players'))localStorage.setItem('pip-players','{\"asked\":true}')"
    if sys.argv[1] != 'players': g.add_init_script(asked)  # the welcome page has its own part, players
    outside = []  # nothing may be fetched from another site
    g.on('request', lambda q: outside.append(q.url) if not q.url.startswith((URL, 'data:', 'blob:')) else None)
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

    def coaster():
        """Try a hill that is too low first. It must not pass."""
        ride = lambda h: (slide(h1=h), click('#go'), g.wait_for_timeout(300))
        rest = lambda: g.wait_for_function("()=>document.getElementById('read').textContent.startsWith('First hill')", timeout=25000)
        ride(12); rest(); assert now() == 'Challenge 1' and not g.locator('[data-a=skip]').count(), 'a hill of the same height passed'
        ride(13); step('Challenge 2'); rest()
        ride(10); rest(); assert '14 m/s' in g.inner_text('#read') and now() == 'Challenge 2' and not g.locator('[data-a=skip]').count()
        ride(20)

    def static():
        slide(ds=2); g.wait_for_timeout(1500); assert '0 lifted' in g.inner_text('#read'), 'a balloon without charge lifts paper'
        for _ in range(4): click('#go'); g.wait_for_timeout(1400)
        step('Challenge 2')
        for _ in range(4): click('#go'); g.wait_for_timeout(1400)
        slide(ds=6)
    def heat():
        g.wait_for_timeout(300); pick('cu', 3); click('#go'); g.wait_for_timeout(5200)
        assert '20 min' in g.inner_text('#read') and now() == 'Challenge 1', 'the cocoa stays hot without a lid'
        click('#ld'); click('#go'); step('Challenge 2'); click('#go'); g.wait_for_timeout(5500)
        assert now() == 'Challenge 2', 'the wooden spoon melts the butter'
        pick('sp', 1); click('#go')

    def erode():
        slide(rn=10, pl=4); click('#go'); g.wait_for_timeout(4200); assert now() == 'Challenge 1' and ' 7 buckets' in ' ' + g.inner_text('#read'), 'trees do not hold the soil'
        slide(pl=0); click('#go'); step('Challenge 2'); slide(rn=10, pl=3); click('#go'); g.wait_for_timeout(4200); assert now() == 'Challenge 2', 'three trees are enough'
        slide(pl=4); click('#go')
    def quake():
        slide(fl=4); click('#go'); g.wait_for_timeout(4300); assert 'it fell' in g.inner_text('#read'), 'plain walls survive'
        pick('fr', 2); click('#go'); step('Challenge 2'); slide(fl=4)
        for n in (1, 3): pick('ft', n); click('#go'); g.wait_for_timeout(4300); assert 'it fell' in g.inner_text('#read'), f'base {n} survives'
        pick('ft', 2); click('#go')

    def crater():
        click('#go'); g.wait_for_timeout(2200); assert now() == 'Challenge 1', 'a small rock is enough'
        slide(rs=10); click('#go'); step('Challenge 2'); slide(rs=5, rv=20); click('#go'); g.wait_for_timeout(2200); assert now() == 'Challenge 2', 'a slow small rock is enough'
        slide(rv=40); click('#go')
    def lineup():
        pick('po', 1)
        for n in (3, 4, 2, 1): pick('po', n)
        step('Challenge 2'); slide(ne=11); g.wait_for_timeout(1000); assert now() == 'Challenge 2', 'the wrong planet counts'
        pick('gi', 3)

    def ear():
        click('#go'); g.wait_for_timeout(1700); assert 'Too soft' in g.inner_text('#read'), 'a soft beat arrives'
        slide(lo=6); click('#go'); step('Challenge 2'); slide(lo=10); pick('co', 2); click('#go'); g.wait_for_timeout(3000); assert 'Too loud' in g.inner_text('#read'), 'a hat protects the ear'
        pick('co', 3); click('#go')
    def react():
        pick('pa', 1)
        for n in (3, 4, 2, 1): pick('pa', n)
        step('Challenge 2'); slide(di=6); click('#go'); g.wait_for_timeout(2300); assert g.inner_text('#read') == 'Missed', 'caught without looking'
        pick('lk', 2); slide(di=2); click('#go'); g.wait_for_timeout(1000); assert g.inner_text('#read') == 'Missed', 'caught from too close'
        slide(di=5); click('#go')
    def bones():
        for n in (1, 2, 3, 4): pick('bo', n)
        step('Challenge 2')
        for n in (1, 3): pick('jo', n); click('#go'); g.wait_for_timeout(2000); assert now() == 'Challenge 2', 'a leg without a joint climbs'
        pick('jo', 2); click('#go')
    def teeth():
        pick('tt', 1); g.wait_for_timeout(900)
        for n in (2, 3, 1): pick('tt', n); g.wait_for_timeout(1500)
        step('Challenge 2')
        for n in (1, 2, 3): pick('bs', n); g.wait_for_timeout(2100)

    def herd():
        slide(he=3); click('#go'); g.wait_for_timeout(3400); assert now() == 'Challenge 1', 'the lion misses a gap'
        slide(he=5); click('#go'); step('Challenge 2')
        for n in (1, 3): pick('pl', n); click('#wk'); g.wait_for_timeout(3600); assert now() == 'Challenge 2', 'the baby is safe at the edge'
        pick('pl', 2); click('#wk')
    def pups():
        for n in (1, 2): pick('da', n); g.wait_for_timeout(200); assert g.inner_text('#read') == 'Look again', 'a wrong dad fits'
        pick('da', 3); step('Challenge 2')
        for n in (1, 3): pick('pu', n); g.wait_for_timeout(200); assert g.inner_text('#read') == 'Look again', 'a wrong puppy fits'
        pick('pu', 2)
    def homes():
        for n in (2, 1): pick('ho', n); g.wait_for_timeout(400)
        g.wait_for_timeout(2600); pick('ho', 2); g.wait_for_timeout(3000); pick('ho', 3)
        step('Challenge 2'); slide(wa=90); g.wait_for_timeout(1200); assert now() == 'Challenge 2', 'the heron stands in deep water'
        slide(wa=50)
    def bat():
        click('#go'); g.wait_for_timeout(2200); assert now() == 'Challenge 1', 'an echo from nowhere'
        slide(am=15); click('#go'); step('Challenge 2'); click('#fy'); g.wait_for_timeout(4200); assert 'got away' in g.inner_text('#read'), 'one squeak is enough'
        slide(sq=9); click('#fy')
    def bees():
        for n in (2, 1): pick('fl', n); g.wait_for_timeout(1500)
        assert now() == 'Challenge 1', 'daisy pollen makes an apple'
        pick('fl', 3); step('Challenge 2'); slide(be=3); click('#go'); g.wait_for_timeout(3400); assert g.inner_text('#read').startswith('6 apples'), 'three bees do not make 6 apples'
        slide(be=5); click('#go')

    def ramp():
        slide(ra=2); click('#go'); g.wait_for_timeout(2000); assert now() == 'Challenge 1', 'a steep ramp works'
        slide(ra=3); click('#go'); step('Challenge 2'); slide(ra=5); click('#go'); g.wait_for_timeout(2000); assert now() == 'Challenge 2', 'the heavy box goes up a short ramp'
        slide(ra=6); click('#go')
    def wheel():
        slide(wh=20); click('#go'); g.wait_for_timeout(2000); assert now() == 'Challenge 1', 'a small wheel works'
        slide(wh=25); click('#go'); step('Challenge 2'); pick('ax', 2); click('#gp'); g.wait_for_timeout(2000); assert now() == 'Challenge 2', 'the medium axle works'
        pick('ax', 3); click('#gp')
    def screw():
        pick('sc', 2); click('#go'); g.wait_for_timeout(3300); assert '10 turns' in g.inner_text('#read'), 'the medium screw does not take 10 turns'
        pick('sc', 1); click('#go'); step('Challenge 2'); click('#go'); g.wait_for_timeout(2300); assert 'Stuck' in g.inner_text('#read'), 'wide threads go into hard wood'
        pick('sc', 3); click('#go')
    def solar():
        slide(ti=0); click('#go'); g.wait_for_timeout(3500); assert 'rolled back' in g.inner_text('#read'), 'a flat panel reaches the flag'
        slide(ti=30); click('#go'); step('Challenge 2'); slide(ti=30); click('#go'); g.wait_for_timeout(3500); assert now() == 'Challenge 2', 'the midday tilt works in the evening'
        slide(ti=70); click('#go')
    def fling():
        slide(pu=4); click('#go'); g.wait_for_timeout(2500); assert 'It landed at' in g.inner_text('#read'), 'a weak pull does not land short'
        slide(pu=7); click('#go'); step('Challenge 2'); click('#go'); g.wait_for_timeout(2800); assert 'wall' in g.inner_text('#read'), 'the wall does nothing'
        pick('an', 3); slide(pu=9); click('#go')

    def powder():
        pick('bo', 1); pick('lq', 2); click('#go'); g.wait_for_timeout(2300); assert now() == 'Challenge 1' and 'it vanished' in g.inner_text('#read'), 'salt fizzes'
        pick('bo', 3); pick('lq', 1); click('#go'); g.wait_for_timeout(2300); assert now() == 'Challenge 1', 'baking soda fizzes in water'
        pick('lq', 2); click('#go'); step('Challenge 2'); pick('lq', 1); pick('bo', 2); click('#go'); g.wait_for_timeout(2300); assert now() == 'Challenge 2' and 'it vanished' in g.inner_text('#read'), 'salt makes water cloudy'
        pick('bo', 3); click('#go')
    def sugar():
        slide(tw=60); click('#go'); g.wait_for_timeout(3500); assert now() == 'Challenge 1', 'warm water alone is enough'
        slide(tw=20); pick('st', 2); click('#go'); g.wait_for_timeout(3500); assert now() == 'Challenge 1', 'stirring alone is enough'
        slide(tw=50); click('#go'); step('Challenge 2'); slide(cb=7); g.wait_for_timeout(1000); slide(cb=5)
    def unmix():
        for n in (1, 3): pick('t0', n); g.wait_for_timeout(2300); assert now() == 'Challenge 1', 'the wrong tool pulls out iron'
        pick('t0', 2); step('Challenge 2')
        pick('t1', 3); g.wait_for_timeout(2500); assert 'dry salt' in g.inner_text('#read') and now() == 'Challenge 2', 'the filter works on dry sand'
        for n in (2, 1): pick('t1', n); g.wait_for_timeout(2500)
        assert 'Sand and dry salt' == g.inner_text('#read'), 'drying without the filter takes the sand out'
        for n in (2, 3, 1): pick('t1', n); g.wait_for_timeout(2500)
    def fizz():
        slide(so=5); click('#go'); g.wait_for_timeout(3500); assert now() == 'Challenge 1' and '4 soda, 0 vinegar' in g.inner_text('#read'), 'baking soda alone erupts'
        slide(so=3, vi=3); click('#go'); step('Challenge 2'); slide(vi=5); click('#go'); g.wait_for_timeout(3500); assert now() == 'Challenge 2', 'left-over vinegar is fine'
        slide(vi=4); click('#go')
    def weigh():
        slide(bs=6); click('#go'); g.wait_for_timeout(3700); assert now() == 'Challenge 1' and '3 grams missing' in g.inner_text('#read'), 'too little baking soda is enough'
        slide(bs=10); click('#go'); step('Challenge 2')
        for n in (1, 2): pick('li', n); click('#go'); g.wait_for_timeout(3700); assert now() == 'Challenge 2' and '5 grams missing' in g.inner_text('#read'), 'an open bottle keeps the gas'
        pick('li', 3); click('#go')
    def cabbage():
        for n in (2, 1): pick('lq', n); click('#go'); g.wait_for_timeout(1700)
        assert now() == 'Challenge 1', 'pink alone is enough'
        pick('lq', 3); click('#go'); step('Challenge 2'); slide(sp=9); g.wait_for_timeout(1800); assert now() == 'Challenge 2' and 'blue' in g.inner_text('#read'), 'too much base stays purple'
        slide(sp=5)
    def undo():
        slide(te=25); g.wait_for_timeout(1500); assert 'hard' in g.inner_text('#read'), 'the chocolate melts too early'
        slide(te=55); g.wait_for_function("()=>document.getElementById('read').textContent.endsWith('melted')"); slide(te=10); step('Challenge 2')
        for n in (1, 2): pick('fd', n); click('#go'); g.wait_for_timeout(5000); assert now() == 'Challenge 2', 'butter counts as a new material'
        pick('fd', 3); click('#go')
    def rust():
        click('#go'); g.wait_for_timeout(200); assert 'Choose a jar' in g.inner_text('#read')
        for n in (1, 2): pick('ja', n); click('#go'); g.wait_for_timeout(3800); assert now() == 'Challenge 1', 'the wrong nail rusts'
        pick('ja', 3); click('#go'); step('Challenge 2'); slide(pt=90); click('#wy'); g.wait_for_timeout(3800); assert now() == 'Challenge 2' and 'rusty' in g.inner_text('#read'), 'a bare spot does not rust'
        slide(pt=100); click('#wy')
    def crystal():
        slide(su=3); g.wait_for_timeout(3000); assert now() == 'Challenge 1' and 'at the bottom' in g.inner_text('#read'), 'cool water holds 3 cups'
        slide(tc=70); step('Challenge 2'); slide(da=10); click('#go'); g.wait_for_timeout(4000); assert now() == 'Challenge 2', 'ice water grows big crystals'
        pick('pl', 2); slide(da=5); click('#go'); g.wait_for_timeout(4000); assert now() == 'Challenge 2', 'five days are enough'
        slide(da=8); click('#go')
    def oil():
        for n in (1, 2): pick('ad', n); click('#go'); g.wait_for_timeout(4800); assert now() == 'Challenge 1' and 'apart again' in g.inner_text('#read'), 'oil and water stay mixed'
        pick('ad', 3); click('#go'); step('Challenge 2')
        for n in (0, 2): slide(dr=n); click('#ri'); g.wait_for_timeout(3400); assert now() == 'Challenge 2', 'too little soap is enough'
        slide(dr=4); click('#ri')

    def clock():
        slide(hh=3, mm=15); g.wait_for_timeout(1200); assert now() == 'Challenge 1', 'a quarter past 3 passes for 3 o\'clock'
        slide(mm=0); step('Challenge 2'); slide(hh=5, mm=35); g.wait_for_timeout(1200); assert now() == 'Challenge 2', 'swapped hands pass'
        slide(hh=7, mm=25)
    def bake():
        for v in (10, 40): slide(mi=v); click('#go'); g.wait_for_timeout(300); assert now() == 'Challenge 1' and 'too' in g.inner_text('#read'), f'{v} minutes bake the muffins'
        slide(mi=20); click('#go'); step('Challenge 2'); slide(mi=15); click('#go'); g.wait_for_timeout(300); assert '3:45 to 4:00: too short' in g.inner_text('#read')
        slide(mi=30); click('#go')
    def dates():
        slide(da=14); g.wait_for_timeout(1200); assert now() == 'Challenge 1' and 'Saturday, August 14' in g.inner_text('#read'), 'the wrong month passes'
        pick('pg', 2); slide(da=4); g.wait_for_timeout(1200); assert now() == 'Challenge 1', 'the first Saturday passes'
        slide(da=11); step('Challenge 2'); slide(da=18); g.wait_for_timeout(1200); assert now() == 'Challenge 2', 'one week is enough'
        slide(da=25)
    def north():
        slide(tu=90); g.wait_for_timeout(1500); assert now() == 'Challenge 1' and g.inner_text('#read') == 'Facing east'
        slide(tu=0); step('Challenge 2')
        for way, n in ((45, 1), (0, 2), (90, 3), (180, 3)):  # between two directions nothing moves, and the second step north is in the sea
            slide(tu=way)
            for _ in range(n): click('#go'); g.wait_for_timeout(60)

    def meet():
        for x, y in ((416, 120), (594, 215)): slide(gx=x, gy=500 - y); g.wait_for_timeout(150)
        slide(gx=165, gy=127); g.wait_for_timeout(1200); assert now() == 'Challenge 1' and '2 of 3' in g.inner_text('#read'), 'two specks are enough'
        slide(gx=466, gy=160); step('Challenge 2'); g.wait_for_timeout(1200); assert now() == 'Challenge 2'; slide(gx=165, gy=127)

    PLAY = dict(clock=(clock, 1), bake=(bake, 2), dates=(dates, 0), north=(north, 2),
                meet=(meet, 1), powder=(powder, 1), sugar=(sugar, 2), unmix=(unmix, 0), fizz=(fizz, 2), weigh=(weigh, 1),
                cabbage=(cabbage, 0), undo=(undo, 2), rust=(rust, 1), crystal=(crystal, 2), oil=(oil, 0), ramp=(ramp, 0), wheel=(wheel, 1), screw=(screw, 1), solar=(solar, 2), fling=(fling, 1),
                herd=(herd, 1), pups=(pups, 0), homes=(homes, 1), bat=(bat, 2), bees=(bees, 0),
                ear=(ear, 0), react=(react, 2), bones=(bones, 1), sweat=(two(dict(wa=4), dict(wa=4, br=100)), 1), teeth=(teeth, 2),
                far=(two(dict(ds=1.5, dg=4), dict(ds=4, dg=8)), 1), sign=(two(dict(mn=5), dict(mn=8)), 2), eclipse=(two(dict(an=180, hi=0), dict(an=0, hi=0)), 0), lineup=(lineup, 1), crater=(crater, 2),
                erode=(erode, 1), quake=(quake, 0), static=(static, 2), heat=(heat, 1), coaster=(coaster, 2), gravity=(gravity, 0), circuit=(circuit, 2), sound=(sound, 2), matter=(matter, 1), shadow=(shadow, 1), plant=(plant, 1),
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
        if not any(f.startswith(name + '-') for f in clips):
            assert name in SOON, f'{name} has no voice yet'
            print(f'{name} is waiting for its voice')
        assert not errors, (name, errors)
        print('finished', name, flush=True)

    def choose(name):
        """Open the slide menu, open the chapter's subject and press the chapter."""
        if not g.locator('#menu.on').count(): click('#open')
        g.wait_for_function("document.getElementById('menu').getBoundingClientRect().right<=innerWidth+.5")  # the menu has stopped sliding
        if not g.is_visible(f'[data-id={name}]'): click(f'.sub[aria-controls={g.locator(f"[id^=sub]:has([data-id={name}])").get_attribute("id")}]')
        assert g.locator('.sub[aria-expanded=true]').count() == 1, 'more than one subject is open'
        g.click(f'[data-id={name}]', force=True)

    part = sys.argv[1]
    if part == 'players':
        get = lambda k: json.loads(g.evaluate("k=>localStorage.getItem(k)", k) or 'null')
        def adult(ok=True):
            a, b = re.findall(r'\d+', g.inner_text('#pask')); g.fill('#psum', str(int(a) * int(b) + (not ok))); g.click('#pgate button')
        def add(name, hue): click('[data-w=add]'); g.fill('#nick', name); click(f'[data-h="{hue}"]'); click('#nform .go2')
        # a new visitor may play without a name, and is not asked again
        assert g.is_visible('#hello'), 'a new visitor does not see the welcome page'
        assert "Pop Goes Science" in g.inner_text('#hibox') and 'Welcome!' in g.inner_text('#hibox'), 'the welcome page does not say whose site it is'
        size = g.viewport_size; g.set_viewport_size({'width': 360, 'height': 640})
        assert g.evaluate("(e=>e.scrollHeight<=e.clientHeight&&e.scrollWidth<=e.clientWidth)(document.getElementById('hello'))"), 'the welcome page does not fit a small phone'
        g.set_viewport_size(size)
        click('[data-w=play]'); g.reload(wait_until='domcontentloaded'); assert not g.is_visible('#hello'), 'the welcome page came back'
        # a child from before there were players keeps the finished chapters as the first player
        old = {'gravity': [1, 1, 1], 'circuit': [1, 1, 1], 'sound': [1, 0, 0], 'last': 'sound'}
        g.evaluate("s=>{localStorage.clear();localStorage.setItem('pip-lab',s)}", json.dumps(old)); g.reload(wait_until='domcontentloaded')
        assert '2 finished chapters' in g.inner_text('#hibox'), 'old progress is not mentioned'
        add('Mina', 3); assert get('pip-lab')['gravity'] == [1, 1, 1] and 'Mina' in g.inner_text('#who') and 'Shape a sound' in g.inner_text('#where')
        g.reload(wait_until='domcontentloaded'); assert not g.is_visible('#hello'), 'one player should not be asked every time'
        # a second player starts fresh, with separate progress
        click('#who'); click('[data-w=add]'); click('#nform .go2'); assert 'Type a nickname' in g.inner_text('#nmsg')
        g.fill('#nick', 'mina'); click('#nform .go2'); assert 'already' in g.inner_text('#nmsg')
        g.fill('#nick', '<b>Leo</b>'); click('[data-h="2"]'); click('#nform .go2')
        assert g.locator('#who b').count() == 0 and g.inner_text('#who') == '<b>Leo</b>', 'a nickname was read as code'
        assert g.locator('.path .fin').count() == 0, 'the second player sees the first one\'s progress'
        g.evaluate("document.querySelector('[data-id=gravity]').click()"); step('Challenge 1'); gravity(); step('Quiz')
        click('#acts [data-o="1"]'); click('#acts [data-o="1"]'); click('#acts [data-o="0"]'); g.wait_for_selector('[data-a=redo]', timeout=25000)
        assert get('pip-lab-1')['gravity'] == [1, 1, 1] and get('pip-lab-1')['tries'] == {'gravity': 2} and get('pip-lab')['sound'] == [1, 0, 0], 'progress was mixed up'
        g.reload(wait_until='domcontentloaded'); assert g.is_visible('#hello') and g.locator('.kid[data-p]').count() == 2, 'two players are not asked who is playing'
        assert g.evaluate("getComputedStyle(document.documentElement).overflowY") == 'hidden', 'the lesson behind the welcome page has its own scroll bar'
        g.keyboard.press('Escape'); assert g.is_visible('#hello')
        # the progress page waits for the adult question every time
        click('[data-w=parent]'); assert not g.locator('.rep').count(); adult(False); assert not g.locator('.rep').count(), 'a wrong sum opened the progress page'
        adult(); reps = g.locator('.rep'); assert reps.count() == 2
        assert f'2 of {len(PUBLIC)}' in reps.nth(0).inner_text() and 'Working on: Shape a sound' in reps.nth(0).inner_text()
        assert f'1 of {len(PUBLIC)}' in reps.nth(1).inner_text() and 'more than one try: Jump on other worlds' in reps.nth(1).inner_text() and 'today' in reps.nth(1).inner_text()
        for w in (360, 1280):
            g.set_viewport_size({'width': w, 'height': 800}); assert g.evaluate("(e=>e.scrollWidth<=e.clientWidth)(document.getElementById('parent'))"), f'the progress page is too wide at {w}'
        reps.nth(1).locator('[data-d=name]').click(); g.fill('.rep input', 'Leo'); g.keyboard.press('Enter'); assert get('pip-players')['list'][1]['name'] == 'Leo'
        reps.nth(0).locator('[data-d=reset]').click(); assert get('pip-lab')['gravity'], 'one press cleared the progress'
        reps.nth(0).locator('[data-d=reset]').click(); assert not (get('pip-lab') or {}).get('gravity') and get('pip-lab-1')['gravity'] == [1, 1, 1]
        reps.nth(0).locator('[data-d=remove]').click(); reps.nth(0).locator('[data-d=remove]').click(); assert [x['name'] for x in get('pip-players')['list']] == ['Leo']
        click('#pclose'); g.wait_for_function("document.querySelectorAll('.kid[data-p]').length===1"); click('.kid[data-p]'); assert 'Leo' in g.inner_text('#who') and g.locator('.path .fin').count() == 1
        g.click('summary'); click('#seep'); assert g.is_visible('#pgate') and not g.locator('.rep').count(), 'the adult question was skipped the second time'
        click('#pclose')
        # preview keeps players in memory only
        before = g.evaluate('JSON.stringify(localStorage)'); g.goto(URL + '?preview', wait_until='domcontentloaded'); assert not g.is_visible('#hello')
        click('#who'); add('Test', 1); assert 'Test' in g.inner_text('#who') and g.evaluate('JSON.stringify(localStorage)') == before, 'preview saved a player'
        # the counter, when switched on, sends chapter names only
        html = SRC.replace("const COUNTER=''", "const COUNTER='demo'"); assert html != SRC or "const COUNTER='" in SRC
        v = g.context.browser.new_page(); sent = []
        v.route('https://pip.test/**', lambda r: r.fulfill(body=html, content_type='text/html') if r.request.url.endswith('test/') else r.abort())
        v.add_init_script("navigator.sendBeacon=u=>{(window.SENT=window.SENT||[]).push(u);return true}")
        v.goto('https://pip.test/', wait_until='domcontentloaded'); v.click('[data-w=add]'); v.fill('#nick', 'Secret'); v.click('#nform .go2'); v.click('[data-a=start]')
        sent = v.evaluate('SENT'); assert len(sent) == 2 and f'{PUBLIC[0]}%2F1-started' in sent[1] and not any('Secret' in u for u in sent), sent
        assert v.locator('#cnote').get_attribute('hidden') is None and not v.evaluate('document.cookie'); v.close()
        assert not outside, outside
        assert not errors, errors
        print('Players, the progress page and the counter pass.'); sys.exit()
    if part == 'ticket':
        # a ticket carries finished chapters, and nothing else, to another device
        order = re.search(r"const ORDER='([^']+)'", SRC).group(1).split()
        assert len(set(order)) == len(order) and set(PUBLIC + SOON) <= set(order), f'add these to the end of ORDER: {set(PUBLIC + SOON) - set(order)}'
        assert order[:72] == 'meet gravity circuit sound magnet friction float lever color static heat coaster matter shadow plant rain moon food heart dig erode quake spin year season launch star far sign eclipse lineup crater breath arm eye tummy germs hide beak warm grow fly bridge gears pulley wind chute ear react bones sweat teeth herd pups homes bat bees ramp wheel screw solar fling powder sugar unmix fizz weigh cabbage undo rust crystal oil'.split(), 'tickets already printed would open the wrong chapters'
        full = {**{c: [1, 1, 1] for c in PUBLIC[:9]}, PUBLIC[9]: [1, 0, 0], 'last': PUBLIC[9]}
        def device(progress=None, players=None, at='', **k):
            v = g.context.browser.new_context(accept_downloads=True, **{'viewport': {'width': 390, 'height': 760}, **k}).new_page(); v.set_default_timeout(15000)
            v.on('pageerror', lambda e: errors.append(str(e))); v.on('request', lambda q: outside.append(q.url) if not q.url.startswith((URL, 'data:', 'blob:')) else None)
            if progress is not None: v.add_init_script(f"if(!localStorage.getItem('pip-players')){{localStorage.setItem('pip-lab',{json.dumps(json.dumps(progress))});localStorage.setItem('pip-players',{json.dumps(json.dumps(players or {'asked': True}))})}}")
            v.goto(URL + at, wait_until='domcontentloaded'); return v
        saved = lambda v, k='pip-lab': json.loads(v.evaluate('k=>localStorage.getItem(k)', k) or '{}')
        finished = lambda s: {c for c in PUBLIC if s.get(c) == [1, 1, 1]}
        def ask(v): v.click('#open'); v.wait_for_timeout(350); v.click('#tk')
        v = device({}); ask(v); assert 'No ticket yet' in v.inner_text('#tbox'); v.click('[data-t=shut]'); v.context.close()
        v = device(full, {'list': [{'id': 0, 'name': 'Secret', 'hue': 3}], 'on': 0, 'asked': True}); ask(v); v.wait_for_selector('.feed img')
        code = re.search(r'Code (\S+)', v.get_attribute('.feed img', 'alt')).group(1); assert '9 chapters done' in v.get_attribute('.feed img', 'alt')
        with v.expect_download() as d: v.click('[data-t=save]')
        shot = Path(tempfile.mkdtemp()) / 'ticket.png'; d.value.save_as(shot); v.wait_for_timeout(1700); screen = shot.with_name('screen.png'); v.screenshot(path=screen)
        v.click('[data-t=send]'); assert code in v.inner_text('.mail') and 'Secret' not in v.inner_text('.mail') and v.get_attribute('#mailbox a', 'href').startswith('mailto:?subject=')
        assert v.evaluate("(e=>e.scrollWidth<=e.clientWidth)(document.getElementById('tix'))"), 'the ticket page is too wide'
        v.context.close()
        # the saved picture, a screenshot and the typed code all work on a new device
        for way in (shot, screen, code.lower().replace('0', 'o').replace('-', ' ')):
            v = device(); v.click('[data-w=ticket]')
            if isinstance(way, str): v.fill('#tcode', code[:-1] + ('0' if code[-1] != '0' else '2')); v.click('#tform .go2'); assert 'not quite right' in v.inner_text('#tmsg'); v.fill('#tcode', way); v.click('#tform .go2')
            else: v.set_input_files('#tfile', way)
            v.click('[data-t=add]'); s = saved(v); assert finished(s) == set(PUBLIC[:9]) and PUBLIC[9] not in s and '9 chapters are back' in v.inner_text('#say'), (way, s)
            v.reload(wait_until='domcontentloaded'); assert v.locator('.path .fin').count() == 9 and not v.is_visible('#hello'), 'the chapters did not stay'
            v.context.close()
        # a picture that is not a ticket
        v = device(); v.click('[data-w=ticket]'); v.set_input_files('#tfile', ROOT / 'apple-touch-icon.png'); v.wait_for_function("document.getElementById('tmsg').textContent.startsWith('No ticket')"); v.context.close()
        # the scanned link asks which player it is for, keeps what that player had, and leaves the address clean
        two = {'list': [{'id': 0, 'name': 'Mina', 'hue': 1}, {'id': 1, 'name': 'Leo', 'hue': 2}], 'on': 0, 'asked': True}
        v = device({PUBLIC[20]: [1, 1, 1], 'last': PUBLIC[20]}, two, '#t-' + code); assert v.is_visible('#tix') and '#' not in v.url and v.locator('#tbox .kid').count() == 2
        v.click('#tbox .kid[data-p="1"]'); assert finished(saved(v, 'pip-lab-1')) == set(PUBLIC[:9]) and finished(saved(v)) == {PUBLIC[20]} and 'Leo' in v.text_content('#who')
        v.evaluate("h=>location.hash=h", '#t-' + code); v.click('#tbox .kid[data-p="0"]'); assert finished(saved(v)) == {PUBLIC[20], *PUBLIC[:9]}, 'a ticket removed progress'
        v.evaluate("h=>location.hash=h", '#t-' + code); v.click('[data-t=new]'); v.fill('#nick', 'Ada'); v.click('#nform .go2'); assert finished(saved(v, 'pip-lab-2')) == set(PUBLIC[:9]); v.context.close()
        # tickets printed before the site was renamed carry the old address
        v = device(); v.click('[data-w=ticket]'); v.fill('#tcode', 'https://pipssciencelab.com/#t-' + code); v.click('#tform .go2'); v.click('[data-t=add]'); assert finished(saved(v)) == set(PUBLIC[:9]), 'an old ticket stopped working'; v.context.close()
        # saying no changes nothing, and a broken link says so
        v = device(at='#t-' + code); v.click('[data-t=shut]'); v.wait_for_selector('#hello', state='visible'); assert not finished(saved(v)); v.context.close()
        v = device(at='#t-ABCD'); assert 'not a whole ticket' in v.inner_text('#tmsg'); v.context.close()
        assert not outside, outside
        assert not errors, errors
        print('Progress tickets pass.'); sys.exit()
    if part == 'home':
        # the Home Screen button: the browser's own box where there is one, and a guide that fits the device everywhere else
        MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) '; PHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
        WIN = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64'; saf = lambda n: f'Version/{n}.0 Mobile/15E148 Safari/604.1'
        kinds = {'phone27': (PHONE + saf(27), 5), 'phone26': (PHONE + saf(26), 5), 'phone': (PHONE + saf(18), 3), 'chrome': (PHONE + 'CriOS/150.0.0.0 Mobile/15E148 Safari/604.1', 4), 'other': (PHONE + 'FxiOS/150.0 Mobile/15E148 Safari/604.1', 3), 'inside': (PHONE + 'Mobile/15E148 Instagram 400.0', 0),
                 'pad': (MAC + saf(27), 4), 'padold': (MAC + saf(18), 3), 'mac': (MAC + 'Version/27.0 Safari/605.1.15', 3), 'fox': (WIN + '; rv:150.0) Gecko/20100101 Firefox/150.0', 2), 'none': ('Mozilla/5.0 (X11; Linux x86_64; rv:150.0) Gecko/20100101 Firefox/150.0', 0),
                 'computer': (WIN + ') AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36', 2), 'android': ('Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36', 3)}
        def device(kind, script='', size=(360, 740)):
            touch = kind not in ('mac', 'fox', 'none', 'computer')
            v = g.context.browser.new_context(user_agent=kinds[kind][0], has_touch=touch, viewport=dict(zip(('width', 'height'), size))).new_page(); v.set_default_timeout(15000)
            v.on('pageerror', lambda e: errors.append(str(e))); v.on('request', lambda q: outside.append(q.url) if not q.url.startswith((URL, 'data:', 'blob:')) else None)
            v.add_init_script(f"delete Navigator.prototype.install;Object.defineProperty(navigator,'maxTouchPoints',{{get:()=>{5 if touch else 0}}});if(!localStorage.getItem('pip-players')){{localStorage.setItem('pip-lab',{json.dumps(done(PUBLIC[:3]))});localStorage.setItem('pip-players','{{\"asked\":true}}')}}" + script)
            v.goto(URL, wait_until='domcontentloaded'); v.click('#open'); v.wait_for_timeout(350); return v
        for kind, (_, steps) in kinds.items():
            v = device(kind)
            assert ('computer' in v.inner_text('#hs')) == (kind in ('mac', 'fox', 'none', 'computer')); v.click('#hs'); assert v.get_attribute('#th', 'data-for') == kind, (kind, v.get_attribute('#th', 'data-for'))
            assert v.locator('.how li').count() == steps, f'{kind} has the wrong steps'
            assert v.evaluate("(e=>e.scrollWidth<=e.clientWidth)(document.getElementById('tix'))"), f'the {kind} guide is too wide'
            assert v.locator('.first').count() == (steps > 0 and kind not in ('fox', 'computer', 'android')), f'{kind}: the ticket reminder is wrong'
            v.context.close()
        # the reminder leads to the ticket, and the ticket leads back
        v = device('phone27', size=(414, 848)); v.click('#hs'); assert v.evaluate("(e=>e.scrollHeight<=e.clientHeight)(document.getElementById('tix'))"), 'the iPhone guide does not fit one screen'
        v.click('[data-t=pack]'); v.click('[data-t=home]'); assert v.locator('.how li').count() == 5 and 'Ticket ready' in v.inner_text('.first'); v.click('[data-t=shut]')
        v.click('#open'); v.wait_for_timeout(350); v.click('#tk'); v.wait_for_selector('.feed img'); assert not v.locator('[data-t=home]').count(); v.context.close()
        # one tap where the browser has its own box, and no button once Pop is there
        v = device('android'); v.evaluate("()=>{window.BOX=0;const e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=async()=>{BOX++;return{outcome:'accepted'}};dispatchEvent(e)}")
        v.click('#hs'); assert v.evaluate('BOX') == 1 and not v.is_visible('#tix'); v.evaluate("dispatchEvent(new Event('appinstalled'))"); v.click('#open'); assert not v.is_visible('#hs'), 'the button stays after Pop is added'; v.context.close()
        v = device('computer', "navigator.install=async()=>{window.BOX=1};"); v.click('#hs'); assert v.evaluate('window.BOX') == 1 and not v.is_visible('#tix'); v.context.close()
        v = device('computer', "navigator.install=async()=>{throw new DOMException('','AbortError')};"); v.click('#hs'); v.wait_for_selector('.how'); v.context.close()
        v = device('phone27', "navigator.standalone=true;"); assert not v.is_visible('#hs') and v.is_visible('#tk'), 'the button shows inside the Home Screen app'; v.context.close()
        # the name is filled in already, so nobody has to type it
        app = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8')); assert app['name'] == app['short_name'] == 'Pop Goes Science' and 'apple-mobile-web-app-title" content="Pop Goes Science"' in SRC, 'the Home Screen name is not the full name'
        # the browser itself agrees that the page can be installed
        v = g.context.browser.new_context().new_page(); v.goto(URL, wait_until='load'); cdp = v.context.new_cdp_session(v)
        assert not cdp.send('Page.getAppManifest')['errors']; wrong = [e['errorId'] for e in cdp.send('Page.getInstallabilityErrors')['installabilityErrors'] if e['errorId'] != 'in-incognito']; assert not wrong, wrong
        assert not outside, outside
        assert not errors, errors
        print('The Home Screen button passes.'); sys.exit()
    if part == 'iphone':
        v = g.context.browser.new_page()  # an iPhone's silent switch
        v.add_init_script("Object.defineProperty(navigator,'audioSession',{value:{type:'auto'}});localStorage.setItem('pip-players',JSON.stringify({asked:true}))")
        v.goto(URL, wait_until='domcontentloaded'); v.click('[data-a=start]'); v.wait_for_function("navigator.audioSession.type==='playback'")
        v.click('#vo'); assert v.evaluate('navigator.audioSession.type') == 'ambient', 'voice off should respect the silent switch'; v.close()
        # sound that freezes on an iPhone: a pause and resume wakes it, and a new start follows if that does not help
        for cure in (1, 0):
            v = g.context.browser.new_page(); v.on('pageerror', lambda e: errors.append(str(e)))
            v.add_init_script('''localStorage.setItem('pip-players',JSON.stringify({asked:true}));window.MADE=0;window.ICE=null;window.WOKE=0;const cure=%d,A=AudioContext,
              t=Object.getOwnPropertyDescriptor(BaseAudioContext.prototype,'currentTime').get,s=A.prototype.suspend;
              Object.defineProperty(BaseAudioContext.prototype,'currentTime',{get(){return ICE===this?1:t.call(this)}});
              A.prototype.suspend=function(){WOKE++;if(cure)ICE=null;return s.call(this)};window.AudioContext=class extends A{constructor(){super();MADE++;window.LAST=this}}''' % cure)
            v.goto(URL, wait_until='domcontentloaded'); v.click('[data-a=start]'); v.wait_for_timeout(1500)
            v.evaluate('()=>{ICE=LAST}'); v.wait_for_timeout(3500)
            assert v.evaluate('WOKE') >= (1 if cure else 3), 'frozen sound was not noticed'
            v.click('#again'); assert v.evaluate('MADE') == (1 if cure else 2), 'frozen sound was not restarted'; v.wait_for_timeout(600); assert v.evaluate('LAST.state') == 'running'; v.close()
        assert not errors, errors
        print('iPhone sound checks pass.'); sys.exit()
    if part == 'touch':
        # every control has its picture, and things in the experiment can be moved by hand
        v = g.context.browser.new_context(viewport={'width': 390, 'height': 900}, has_touch=True).new_page(); v.on('pageerror', lambda e: errors.append(str(e)))
        v.goto(URL + '?preview', wait_until='domcontentloaded'); cdp = v.context.new_cdp_session(v)
        val = lambda i: float(v.evaluate('i=>document.getElementById(i).value', i))
        # a busy computer draws late, so wait for frames as well as for time
        drawn = lambda: v.evaluate("()=>new Promise(r=>{let n=4;const f=()=>n--?requestAnimationFrame(f):r();f()})")
        def go(name): v.evaluate("n=>document.querySelector(`[data-id=${n}]`).click()", name); v.wait_for_timeout(300); drawn()
        def finger(a, b):
            send = lambda kind, *at: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y} for x, y in at]})
            send('touchStart', a)
            for n in range(1, 11): send('touchMove', (a[0] + (b[0] - a[0]) * n / 10, a[1] + (b[1] - a[1]) * n / 10)); v.wait_for_timeout(16)
            send('touchEnd'); v.wait_for_timeout(100); drawn()
        def stage(x, y):
            v.evaluate("document.getElementById('stage').scrollIntoView({block:'center'})"); b = v.locator('#stage').bounding_box(); return b['x'] + x * b['width'] / 800, b['y'] + y * b['height'] / 500
        def dial(i, u, y=30):
            v.evaluate("i=>document.getElementById(i).scrollIntoView({block:'center'})", i); b = v.locator(f'#{i}').bounding_box(); return b['x'] + b['width'] * u, b['y'] + y
        for name in PUBLIC + SOON:
            go(name)
            bare = v.evaluate("()=>[...document.querySelectorAll('#ctl input:not(.dial input),#ctl button')].filter(e=>e.tagName==='INPUT'||!e.querySelector('canvas')).map(e=>e.id||e.textContent)")
            assert not bare, f'{name} has controls without a picture: {bare}'
        # a counting slider shows only as many things as it counts
        go('float'); tone = lambda n: v.evaluate("n=>{const e=document.querySelector('.dial:has(#ma) canvas');return [...e.getContext('2d').getImageData(e.width*(n+.5)/11,e.height/2,1,1).data].join()}", n)
        empty = tone(8); finger(dial('ma', .05), dial('ma', 8.5 / 11)); v.wait_for_timeout(100)
        seen = (val('ma'), empty, tone(8), tone(9), v.inner_text('#read'))
        assert val('ma') == 8 and tone(8) != empty and tone(9) == empty and '8 marbles' in v.inner_text('#read'), f'the marbles do not follow the slider: {seen}'
        if 'meet' in PUBLIC + SOON: go('meet'); v.evaluate("()=>{const e=document.getElementById('gx');e.value=600;e.dispatchEvent(new Event('input',{bubbles:true}))}"); v.wait_for_timeout(300); drawn(); assert v.inner_text('#say').startswith('I grew up'), 'moving the goggles does not skip the hello'; finger(stage(600, 405), stage(416, 120)); assert '1 of 3' in v.inner_text('#read'), 'the goggles do not follow the finger'
        go('friction'); finger(stage(180, 345), stage(80, 345)); assert val('pu') == 30, 'pulling the sled back does not press the spring'
        v.wait_for_timeout(2500); assert 'slid 0.00' not in v.inner_text('#read'), 'letting go does not launch the sled'
        go('circuit'); v.touchscreen.tap(*stage(140, 295)); assert 'off' in v.inner_text('#sw'), 'the switch in the picture does not work'
        go('breath'); y = v.evaluate('scrollY'); a = stage(400, 352); y = v.evaluate('scrollY'); finger(a, stage(400, 460)); assert val('di') == 100 and v.evaluate('scrollY') == y, 'pulling the diaphragm down does not work'
        finger(dial('di', .5), dial('di', .1)); assert val('di') < 5, 'a picture slider does not follow the finger'
        a = dial('di', .8); finger(a, (a[0], a[1] - 200)); assert val('di') < 5, 'scrolling the page moved a slider'
        v.focus('#di'); v.keyboard.press('ArrowRight'); assert 0 < val('di') < 10, 'the arrow keys do not move a picture slider'
        if 'clock' in PUBLIC + SOON:
            go('clock'); v.evaluate("()=>{for(const[i,n]of[['hh',3],['mm',55]]){const e=document.getElementById(i);e.value=n;e.dispatchEvent(new Event('input',{bubbles:true}))}}"); v.wait_for_timeout(900); drawn()
            finger(stage(172, 88), stage(348, 88)); assert (val('hh'), val('mm')) == (4, 5), f"the hour does not follow the long hand past the 12: {val('hh')}:{val('mm')}"
            go('dates'); v.wait_for_timeout(500); drawn(); finger(stage(72, 134), stage(300, 258)); assert val('da') == 18, 'the star does not follow the finger'
            go('north'); v.wait_for_timeout(300); drawn(); finger(stage(242, 410), stage(110, 410)); assert val('tu') == 180, f"swiping the view does not turn Pop: {val('tu')}"
        # on an iPhone's Home Screen app, the goal, the experiment and every control fit without scrolling
        v.set_viewport_size({'width': 414, 'height': 848}); v.add_style_tag(content='#look{display:none!important}')
        for name in PUBLIC + SOON:
            go(name)
            for n in (1, 2):
                v.evaluate('scrollTo(0,0)'); v.wait_for_timeout(60)
                assert v.inner_text('#steps .now') == f'Challenge {n}' and v.evaluate("document.querySelector('.ctl').getBoundingClientRect().bottom<=innerHeight"), f'{name}, challenge {n}, does not fit a phone screen'
                if n == 1: v.evaluate("for(const _ of[1,2])document.getElementById('pass').click()")
        v.close(); assert not errors, errors
        print('Pictures and moving things by hand pass.'); sys.exit()
    if part.startswith('subject'):
        # a child plays one subject in order, with every earlier subject finished
        n = int(part[7:]); title, ids = SUBJECTS[n]; two = re.findall(r'\w+', ''.join(re.findall(r"two:\[([^\]]*)\]", SRC)))
        before = [c for _, i in SUBJECTS[:n] for c in i]
        g.evaluate("s=>localStorage.setItem('pip-lab',s)", done(before)); g.reload(wait_until='domcontentloaded')
        if len(ids) > 1: choose(ids[1]); g.wait_for_timeout(200)
        assert len(ids) < 2 or g.locator('#menu.on').count() and ids[1] not in str(g.locator('.path [aria-current=step]').get_attribute('data-id')), 'a locked chapter opened'
        choose(ids[0]); assert not g.locator('#menu.on').count(), 'the menu stayed open'
        if g.locator('[data-a=start]').count(): click('[data-a=start]')
        for i, name in enumerate(ids):
            assert g.locator('.path [aria-current=step]').get_attribute('data-id') == name, f'{name} did not open next'
            lesson(name)
            if i < len(ids) - 1: click('[data-a=up]' if ids[i + 1] in two and name not in two else '[data-a=next]')
        if n < len(SUBJECTS) - 1:
            assert title == 'Intro' or any(f'You finished every {title} chapter! Pick another subject next.' in c for c in clips.values()), f'{title} has no closing line'
            click('[data-a=next]'); assert g.locator('.path [aria-current=step]').get_attribute('data-id') == SUBJECTS[n + 1][1][0], 'the next subject did not open'
        else: assert 'whole course' in g.inner_text('#task')
        g.reload(wait_until='domcontentloaded')
        assert g.locator('.path .fin').count() == len(before + ids), 'progress was not saved'
        sys.exit()
    if part == 'level2':
        # Level 2 as children will see it: waiting Physics chapters are released for this check only
        at = next(i for i, s in enumerate(COURSE) if s[0] == 'Physics'); name, ids, soon = COURSE[at]; at = [n for n, _ in SUBJECTS].index(name); two = re.findall(r'\w+', re.search(r"two:\[([^\]]*)\]", SRC).group(1)); one = [i for i in ids + soon if i not in two]
        quote = lambda a: ','.join(f"'{i}'" for i in a)
        html = SRC.replace(f"ids:[{quote(ids)}],soon:[{quote(soon)}]", f"ids:[{quote(ids + soon)}],soon:[]"); assert html != SRC or not soon
        g.route(URL, lambda r: r.fulfill(body=html, content_type='text/html'))
        def visit(*finished): g.evaluate("s=>localStorage.setItem('pip-lab',s)", json.dumps({**{c: [1, 1, 1] for c in finished}, 'last': one[-1]})); g.reload(wait_until='domcontentloaded')
        visit(*one[:-1]); assert g.locator(f'.lock[data-id={two[0]}]').count(), 'Level 2 opened too early'
        click('#open'); g.wait_for_timeout(400); g.click(f'[data-id={two[0]}]', force=True); assert 'Level 2 opens when' in g.inner_text('#say') and 'Opens after Level 1' in g.inner_text(f'#sub{at}')
        g.keyboard.press('Escape')
        visit(*one); assert g.locator('.path .fin').count() == len(one) and not g.locator(f'.lock[data-id={two[0]}]').count(), 'Level 2 did not open'
        assert g.locator('[data-a=next]').inner_text().startswith('Go to ' + SUBJECTS[at + 1][0]), 'Level 2 should be optional'
        click('[data-a=up]')
        for n, c in enumerate(two):
            assert 'Level 2' in g.inner_text('#where'); lesson(c)
            if n < len(two) - 1: click('[data-a=next]')
        click('[data-a=next]'); assert g.locator('.path [aria-current=step]').get_attribute('data-id') == SUBJECTS[at + 1][1][0]
        # a Level 1 chapter added later does not lock a child out of Level 2
        visit(*one[:-1], two[0]); assert not g.locator(f'.lock[data-id={two[0]}]').count(), 'Level 2 was locked again'
        assert not errors, errors
        print('Level 2 passes.'); sys.exit()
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
    g.set_viewport_size({'width': 360, 'height': 700}); g.evaluate('scrollTo(0,400)'); g.wait_for_timeout(200)
    assert g.evaluate("document.getElementById('open').getBoundingClientRect().top>=0"), 'the Chapters button scrolls away on a phone'
    click('#open'); click('#shut')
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
    assert g.is_visible('#gate') and not g.is_visible('#pay'), 'Support Pop skipped the adult question'
    g.fill('#sum', '1'); g.click('#gate button'); assert not g.is_visible('#pay'), 'a wrong sum opened the donation link'
    a, b = re.findall(r'\d+', g.inner_text('#ask')); g.fill('#sum', str(int(a) * int(b))); g.click('#gate button')
    assert g.is_visible('#pay'), 'the right sum did not open the donation link'
    missing = [f for f in clips if not (ROOT / 'voice' / f'{f}.mp3').exists()]
    assert not missing, missing
    assert not outside, outside
    assert not errors, errors
    print('Menu, saved progress, preview and Support Pop pass.')
