/* Pop's visit counter. It runs on Cloudflare's free plan, apart from the site. See "Visitor counter" in CLAUDE.md.

   It saves one thing: a table of totals, as day, name, country and number. It never saves or logs an internet address,
   a browser name, a time of day, or anything that could tell two visitors apart.

   Needs, in the Worker's settings:  DB  = a D1 database      KEY = a secret, the owner's password for the results page (12 letters or more)
   Keep the Worker's own logs switched off, because Cloudflare's logs include internet addresses. */

const SITES = ['https://popgoesscience.com', 'https://www.popgoesscience.com'];
const NAME = /^(visit|[a-z0-9]{2,16}\/(started|finished))$/;
const ROBOT = /bot|crawl|spider|slurp|headless|preview|lighthouse|facebookexternal|python|curl|wget|java\/|go-http|scrap|phantom|selenium|playwright|puppeteer/i;
const today = (ago = 0) => new Date(Date.now() - ago * 864e5).toLocaleDateString('en-CA', { timeZone: 'America/Los_Angeles' });
const TABLE = 'CREATE TABLE IF NOT EXISTS totals (day TEXT, name TEXT, country TEXT, n INTEGER, PRIMARY KEY (day, name, country))';
const MORE = 'UPDATE totals SET n = n + 1 WHERE day = ?1 AND name = ?2 AND country = ?3';
/* a day never holds more than 3,000 different totals, enough for over 1,000 chapters, so nobody can fill the database with made-up names */
const FIRST = 'INSERT INTO totals SELECT ?1, ?2, ?3, 1 WHERE (SELECT COUNT(*) FROM totals WHERE day = ?1) < 3000 ON CONFLICT (day, name, country) DO UPDATE SET n = n + 1';

async function add(request, env) {
  const name = (await request.text()).slice(0, 40), browser = request.headers.get('user-agent') || '';
  if (!SITES.includes(request.headers.get('origin')) || !NAME.test(name) || !browser || ROBOT.test(browser)) return;
  const country = name === 'visit' ? request.cf?.country || 'XX' : '';
  const run = sql => env.DB.prepare(sql).bind(today(), name, country).run();
  const save = async () => { if (!(await run(MORE)).meta.changes) await run(FIRST); };
  try { await save(); } catch (e) { await env.DB.prepare(TABLE).run(); await save(); }
}

/* spaces around the password are ignored, because pasting often adds one */
const password = env => (env.KEY || '').trim();

async function allowed(request, env) {
  const hash = async s => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)));
  const [a, b] = await Promise.all([hash(request.headers.get('authorization') || ''), hash('Bearer ' + encodeURIComponent(password(env)))]);
  return a.reduce((d, x, i) => d | (x ^ b[i]), 0) === 0;
}

async function totals(env, days) {
  await env.DB.prepare(TABLE).run();
  const from = days ? today(days - 1) : '0', all = (sql, ...v) => env.DB.prepare(sql).bind(...v).all().then(r => r.results);
  const [perDay, countries, chapters] = await Promise.all([
    all("SELECT day, SUM(n) AS n FROM totals WHERE name = 'visit' GROUP BY day ORDER BY day"),
    all("SELECT country, SUM(n) AS n FROM totals WHERE name = 'visit' AND day >= ? GROUP BY country ORDER BY n DESC", from),
    all("SELECT name, SUM(n) AS n FROM totals WHERE name <> 'visit' AND day >= ? GROUP BY name", from)]);
  return { today: today(), perDay, countries, chapters };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), quiet = { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'x-robots-tag': 'noindex' };
    if (request.method === 'POST' && url.pathname === '/') {
      try { await add(request, env); } catch (e) { /* a missed count must never show up on the site */ }
      return new Response(null, { status: 204, headers: quiet });
    }
    if (request.method !== 'GET') return new Response('Not found', { status: 404, headers: quiet });
    if (url.pathname === '/totals') {
      /* without a long enough password nobody gets in, so the page may say why */
      if (password(env).length < 12) return new Response('Password not set', { status: 503, headers: quiet });
      if (!await allowed(request, env)) return new Response('Wrong password', { status: 401, headers: quiet });
      return Response.json(await totals(env, Math.min(3650, Math.max(0, parseInt(url.searchParams.get('days')) || 0))), { headers: quiet });
    }
    if (url.pathname !== '/') return new Response('Not found', { status: 404, headers: quiet });
    return new Response(PAGE, { headers: { ...quiet, 'content-type': 'text/html; charset=utf-8', 'referrer-policy': 'no-referrer',
      'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src https://popgoesscience.com; connect-src 'self' https://popgoesscience.com; form-action 'none'; base-uri 'none'; frame-ancestors 'none'" } });
  }
};

const PAGE = String.raw`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pop's visit counter</title>
<style>
@font-face{font-family:Fredoka;font-weight:500 600;font-display:swap;src:url(https://popgoesscience.com/fonts/fredoka.woff2) format("woff2")}
@font-face{font-family:Nunito;font-weight:500 800;font-display:swap;src:url(https://popgoesscience.com/fonts/nunito.woff2) format("woff2")}
:root{color-scheme:light dark;--bg:light-dark(#ffcb2e,#26113b);--ink:light-dark(#2b1240,#fff3d1);--panel:light-dark(#fff,#3a1f55);--soft:light-dark(#fff0bd,#4a2b69);--bar:light-dark(#6b3fa0,#b48ae6);--hot:light-dark(#d9301a,#ff7d66)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:500 17px/1.5 Nunito,system-ui,sans-serif;overflow-x:clip}
h1,h2,button,.big{font-family:Fredoka,Nunito,system-ui,sans-serif;font-weight:600;line-height:1.1;margin:0}
h1{font-size:clamp(32px,6vw,46px)}h2{font-size:24px}p{margin:0}
main{max-width:1080px;margin:auto;padding:28px 16px 48px;display:grid;gap:20px}
button,input{font-size:17px;min-height:44px;border-radius:14px;color:inherit}
button{cursor:pointer;border:0;padding:0 18px;background:var(--panel)}
button[aria-pressed=true],#in button{background:var(--ink);color:var(--bg)}
:focus-visible{outline:4px solid var(--hot);outline-offset:3px}
#in{background:var(--panel);border-radius:24px;padding:24px;display:grid;gap:12px;max-width:420px}
#in input{border:2px solid var(--ink);background:transparent;padding:0 56px 0 14px;font-family:inherit;width:100%}
.peek{position:relative}#in #eye{position:absolute;right:2px;top:0;width:48px;height:100%;padding:0;display:grid;place-items:center;background:none;color:inherit;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
#eye svg{width:28px;height:28px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;pointer-events:none}#eye .open{fill:currentColor;stroke:none}#eye[data-on] .lid,#eye:not([data-on]) .open{display:none}
.keys{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.keys div,.box{background:var(--panel);border-radius:24px;padding:18px 20px}
.big{font-size:clamp(34px,6vw,52px);display:block}
.row{display:flex;flex-wrap:wrap;gap:8px}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr);gap:20px;align-items:start}
.box{display:grid;gap:14px}
#bars{display:flex;align-items:flex-end;gap:2px;height:210px;border-bottom:2px solid var(--ink)}
#bars button{flex:1;height:100%;min-height:0;padding:0;background:none;border-radius:0;display:flex;align-items:flex-end;justify-content:center}
#bars i{display:block;width:100%;max-width:38px;background:var(--bar);border-radius:4px 4px 0 0}
#bars button:hover i,#bars button:focus-visible i{background:var(--hot)}
.ends{display:flex;justify-content:space-between;font-size:15px}
table{border-collapse:collapse;width:100%}th{text-align:left;font-size:15px;font-weight:700;padding:0 0 6px}td{padding:7px 0;border-top:2px solid var(--soft);vertical-align:top}
th+th,td+td{text-align:right;width:92px;font-variant-numeric:tabular-nums}
td i{display:block;height:8px;border-radius:0 4px 4px 0;background:var(--bar);margin-top:5px;min-width:3px}
small{font-size:15px}
@media(max-width:760px){.keys{grid-template-columns:repeat(2,minmax(0,1fr))}.two{grid-template-columns:minmax(0,1fr)}th+th,td+td{width:74px}}
</style></head><body><main>
<h1>Visits to Pop Goes Science</h1>
<form id="in"><label for="key">Your password</label><div class="peek"><input id="key" type="password" autocomplete="current-password" autocapitalize="off" autocorrect="off" spellcheck="false" required><button id="eye" type="button" aria-label="Press and hold to see the password" title="Press and hold to see the password"><svg viewBox="0 0 28 28" aria-hidden="true"><path d="M3 14C6 8.5 10 6 14 6s8 2.5 11 8c-3 5.5-7 8-11 8S6 19.5 3 14Z"/><circle cx="14" cy="14" r="3.6"/><circle class="open" cx="14" cy="14" r="3.6"/><path class="lid" d="M5 23 23 5"/></svg></button></div><button id="go">See my numbers</button><p id="msg" role="status"></p></form>
<div id="out" hidden style="display:grid;gap:20px">
<div class="keys" id="keys"></div>
<div class="row" id="range" role="group" aria-label="Days to show"></div>
<section class="box"><h2>Visits each day</h2><p id="tip" role="status"></p><div id="bars"></div><div class="ends" id="ends"></div></section>
<div class="two"><section class="box"><h2>Where visits come from</h2><div id="where"></div></section>
<section class="box"><h2>Chapters</h2><div id="chap"></div></section></div>
<small>A visit counts after someone stays 5 seconds or starts a chapter. Reloading the page in the same tab is not counted again. Known robots are left out, but a few can still slip in. Browsers that ask not to be tracked are not counted. Days follow Pacific time.</small>
</div></main><script>{
const $=i=>document.getElementById(i),el=(t,x)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;return e},num=n=>n.toLocaleString('en-US');
const RANGES=[[7,'7 days'],[30,'30 days'],[90,'90 days'],[0,'All time']];let key='',days=30,names={};
try{key=sessionStorage.getItem('key')||''}catch(e){}
const move=(d,n)=>{const x=new Date(d+'T12:00Z');x.setUTCDate(x.getUTCDate()+n);return x.toISOString().slice(0,10)};
const nice=d=>new Date(d+'T12:00Z').toLocaleDateString('en-US',{month:'long',day:'numeric',timeZone:'UTC'});
const land=c=>{if(c==='XX'||c==='T1'||!c)return'Unknown';try{return new Intl.DisplayNames('en',{type:'region'}).of(c)}catch(e){return c}};
/* chapter names come from the site itself, so a new chapter needs no change here */
const load=async()=>{const r=await fetch('/totals?days='+days,{headers:{authorization:'Bearer '+encodeURIComponent(key)}});if(r.status===401)throw Error('That password is not right.');if(r.status===503)throw Error('The password saved in Cloudflare is missing or shorter than 12 characters. Please save a longer one there.');if(!r.ok)throw Error('The numbers could not load. Please try again.');return r.json()};
const learn=async()=>{const t=await(await fetch('https://popgoesscience.com/')).text();for(const m of t.matchAll(/\{id:'(\w+)',name:'(?:[^'\\]|\\.)+',title:'((?:[^'\\]|\\.)+)'/g))names[m[1]]=m[2].replace(/\\(.)/g,'$1')};
function table(box,heads,rows,empty){box.textContent='';if(!rows.length){box.append(el('p',empty));return}
 const t=el('table'),h=el('tr'),top=Math.max(...rows.map(r=>r[1]),1);heads.forEach(x=>h.append(el('th',x)));t.append(h);
 for(const r of rows){const tr=el('tr'),a=el('td',r[0]),b=el('i');b.style.width=r[1]/top*100+'%';a.append(b);tr.append(a);r.slice(1).forEach(n=>tr.append(el('td',num(n))));t.append(tr)}box.append(t)}
function draw(d){const by=Object.fromEntries(d.perDay.map(r=>[r.day,r.n])),sum=n=>{let s=0;for(let i=0;i<n;i++)s+=by[move(d.today,-i)]||0;return s},all=d.perDay.reduce((s,r)=>s+r.n,0);
 $('keys').textContent='';for(const[n,t]of[[sum(1),'Today'],[sum(7),'Last 7 days'],[sum(30),'Last 30 days'],[all,'All time']]){const b=el('div'),s=el('span',num(n));s.className='big';b.append(s,t);$('keys').append(b)}
 $('range').textContent='';for(const[n,t]of RANGES){const b=el('button',t);b.type='button';b.setAttribute('aria-pressed',n===days);b.onclick=()=>{days=n;show()};$('range').append(b)}
 const first=days?move(d.today,1-days):d.perDay[0]?.day||d.today,list=[];for(let x=first;x<=d.today;x=move(x,1))list.push([x,by[x]||0]);
 const top=Math.max(...list.map(r=>r[1]),1),best=list.reduce((a,b)=>b[1]>a[1]?b:a),say=r=>nice(r[0])+': '+num(r[1])+(r[1]===1?' visit':' visits'),idle=best[1]?'Busiest day, '+say(best)+'. Touch a bar to see its day.':'No visits counted yet.';
 $('tip').textContent=idle;$('bars').textContent='';for(const r of list){const b=el('button'),i=el('i');b.type='button';b.setAttribute('aria-label',say(r));i.style.height=r[1]/top*100+'%';b.append(i);b.onclick=b.onmouseenter=b.onfocus=()=>{$('tip').textContent=say(r)};$('bars').append(b)}
 $('bars').onmouseleave=()=>{$('tip').textContent=idle};$('ends').textContent='';$('ends').append(el('span',nice(first)),el('span','Today'));
 table($('where'),['Country','Visits'],d.countries.map(r=>[land(r.country),r.n]),'No visits counted yet.');
 const c={};for(const r of d.chapters){const[i,w]=r.name.split('/');(c[i]=c[i]||{started:0,finished:0})[w]=r.n}
 table($('chap'),['Chapter','Started','Finished'],Object.entries(c).sort((a,b)=>b[1].started-a[1].started).map(([i,v])=>[names[i]||i,v.started,v.finished]),'No chapters started yet.')}
async function show(){try{const d=await load();try{sessionStorage.setItem('key',key)}catch(e){}$('in').hidden=true;$('out').hidden=false;draw(d)}catch(e){$('out').hidden=true;$('in').hidden=false;$('msg').textContent=e.message}}
$('in').onsubmit=async e=>{e.preventDefault();key=$('key').value.trim();$('msg').textContent='Loading.';show()};
const eye=$('eye'),peek=on=>{$('key').type=on?'text':'password';eye.toggleAttribute('data-on',on)};
eye.onpointerdown=e=>{e.preventDefault();try{eye.setPointerCapture(e.pointerId)}catch(x){}peek(true)};
eye.onpointerup=eye.onpointercancel=eye.onlostpointercapture=eye.onblur=window.onblur=()=>peek(false);
eye.oncontextmenu=e=>e.preventDefault();eye.onkeydown=e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();peek(true)}};eye.onkeyup=()=>peek(false);
learn().catch(()=>{}).then(()=>{if(key)show()});
}</script></body></html>`;
