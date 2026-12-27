/* Family accounts. build.py places this inside the page's own script, just before the page starts, so it can use the page's
   functions. While a family is signed in, "store" answers from the account in place of this browser, and every change goes to
   the server through a queue. The lessons themselves know nothing about it. */
{
const VERSION='draft-1',MAX=6;
const dev={get:store.get,set:store.set,del:store.del};           /* the plain browser store, used when nobody is signed in */
const copy=o=>JSON.parse(JSON.stringify(o)),box=$('reps');
let fam=null,want='',mail='',remember=true,asking=null,sentAt=0,oweNew=0;

/* login. The session is kept in this browser, or only until the tab closes when the parent unticks the box */
const KEY='pip-session',QUEUE='pip-queue';
const jar={get(k){for(const s of['localStorage','sessionStorage'])try{const v=JSON.parse(window[s].getItem(k));if(v)return v}catch(e){}return jar.mem[k]||null},
 set(k,v){jar.mem[k]=v;try{(remember?localStorage:sessionStorage).setItem(k,JSON.stringify(v))}catch(e){}},
 del(k){delete jar.mem[k];for(const s of['localStorage','sessionStorage'])try{window[s].removeItem(k)}catch(e){}},mem:{}};
try{if(sessionStorage.getItem(KEY))remember=false}catch(e){}
class Fail extends Error{constructor(status,text){super(text);this.status=status}}
async function post(path,body,token){
 if(!BACKEND.url)return DEMO(path,body,token);
 let r;try{r=await fetch(BACKEND.url+path,{method:'POST',headers:{'Content-Type':'application/json',apikey:BACKEND.key,...(token?{Authorization:'Bearer '+token}:{})},body:JSON.stringify(body||{}),signal:AbortSignal.timeout(15000),credentials:'omit',referrerPolicy:'no-referrer'})}catch(e){throw new Fail(0,'No connection. Check the internet and try again.')}
 const t=await r.text();let d=null;try{d=t?JSON.parse(t):null}catch(e){}
 if(!r.ok)throw new Fail(r.status,r.status===429?'Too many tries. Please wait a few minutes.':d&&(d.message||d.msg)||'Something went wrong. Please try again.');
 return d}
const keepLogin=d=>jar.set(KEY,{access:d.access_token,refresh:d.refresh_token,until:Date.now()+(d.expires_in-60)*1000,uid:d.user.id});
/* two tabs must not renew the login at the same moment, so they take turns */
const turn=f=>navigator.locks?navigator.locks.request('pip-login',f):f();
const renew=old=>turn(async()=>{const s=jar.get(KEY);if(!s)throw new Fail(401,'Please sign in again.');if(s.access!==old)return s.access;
 try{const d=await post('/auth/v1/token?grant_type=refresh_token',{refresh_token:s.refresh});keepLogin(d);return d.access_token}catch(e){if(e.status>=400&&e.status<500&&e.status!==429)throw new Fail(401,'Please sign in again.');throw e}});
async function call(name,args){let s=jar.get(KEY);if(!s)throw new Fail(401,'Please sign in again.');
 let a=s.access;if(Date.now()>s.until)a=await renew(a);
 try{return await post('/rest/v1/rpc/'+name,args,a)}catch(e){if(e.status!==401)throw e;return post('/rest/v1/rpc/'+name,args,await renew(a))}}

/* the queue: changes are sent in order, and kept in this browser until the server has them */
let queue=[],sending=false,wait=0;
const note=t=>{$('net').textContent=t;$('net').hidden=!t};
const push=(name,args)=>{queue.push([name,args]);jar.set(QUEUE,{uid:fam.uid,queue});flush()};
async function flush(){if(sending||!queue.length||!fam)return;sending=true;clearTimeout(wait);let redo=false;
 while(queue.length&&fam){const[n,a]=queue[0];
  try{await call(n,a);queue.shift();note('')}
  catch(e){if(e.status===401){sending=false;return lost()}
   if(!e.status||e.status>=500||e.status===429){note('No connection. Pip will save your progress when it is back.');wait=setTimeout(flush,6000);break}
   queue.shift();redo=true;note(e.message);setTimeout(()=>note(''),6000)}
  if(fam)jar.set(QUEUE,{uid:fam.uid,queue})}
 sending=false;if(redo)await reload().catch(()=>{})}
addEventListener('online',()=>flush());
const settled=async()=>{for(let i=0;i<100&&queue.length;i++){flush();await new Promise(r=>setTimeout(r,100))}return!queue.length};

/* the signed-in family. Children get short numbers, because the page uses numbers for players */
const num=k=>+String(k).slice(8),kid=n=>fam.kids.find(k=>k.n===n);
function adopt(d){const old=fam?fam.kids:[];let top=Math.max(0,...old.map(k=>k.n));
 fam={uid:jar.get(KEY).uid,email:d.email,agreed:d.agreed,owner:d.owner,kids:d.children.map(c=>({n:(old.find(k=>k.id===c.id)||{n:++top}).n,id:c.id,name:c.name,hue:c.hue})),s:{}};
 fam.kids.forEach(k=>fam.s[k.n]=d.children.find(c=>c.id===k.id).state);
 P.list=fam.kids.map(k=>({id:k.n,name:k.name,hue:k.hue}));P.asked=true;if(!kid(P.on))P.on=0}
/* fetches the family again, for example when a parent looks while a child plays on another device */
async function reload(){if(queue.length&&!await settled())return;const d=await call('my_account');if(queue.length)return;adopt(d);S=store.get(slot(P.on))||(P.on?{}:S);if($('hello').open&&!waking&&!$('hibox').querySelector('form'))hello();chip()}
store.get=k=>!fam?dev.get(k):k==='pip-players'?copy(P):fam.s[num(k)]?copy(fam.s[num(k)]):null;
store.del=k=>{if(!fam)return dev.del(k);const c=kid(num(k));if(c){fam.s[c.n]={};push('clear_child',{p_child:c.id})}};
store.set=(k,v)=>{if(!fam)return dev.set(k,v);if(k==='pip-players')return people();
 const c=kid(num(k));if(!c)return;const old=fam.s[c.n]||{},steps={},tries={};
 const ids=o=>Object.keys(o).filter(i=>Array.isArray(o[i]));
 if(ids(old).some(i=>old[i].some((x,j)=>x&&!(v[i]||[])[j]))){store.del(k);return store.set(k,v)}
 for(const i of ids(v))if(JSON.stringify(v[i])!==JSON.stringify(old[i]))steps[i]=v[i];
 for(const i in v.tries||{})if((old.tries||{})[i]!==v.tries[i])tries[i]=Math.min(99,v.tries[i]);
 const more=Object.keys(steps).length||Object.keys(tries).length||v.last!==old.last||v.day!==old.day;fam.s[c.n]=copy(v);
 if(more)push('save_progress',{p_child:c.id,p_steps:steps,p_tries:tries,p_last:v.last||null,p_day:v.day||null})};
/* compares the page's list of players with the account, and sends what changed */
function people(){for(const p of P.list){const c=kid(p.id);
  if(!c){const n={n:p.id,id:uuid(),name:p.name,hue:p.hue};fam.kids.push(n);fam.s[p.id]={};push('add_child',{p_child:n.id,p_name:n.name,p_hue:n.hue})}
  else if(c.name!==p.name||c.hue!==p.hue){c.name=p.name;c.hue=p.hue;push('edit_child',{p_child:c.id,p_name:c.name,p_hue:c.hue})}}
 for(const c of[...fam.kids])if(!P.list.some(p=>p.id===c.n)){fam.kids=fam.kids.filter(k=>k!==c);delete fam.s[c.n];push('remove_child',{p_child:c.id})}}
const uuid=()=>{const b=crypto.getRandomValues(new Uint8Array(16));b[6]=b[6]&15|64;b[8]=b[8]&63|128;const h=[...b].map(x=>x.toString(16).padStart(2,'0')).join('');return[h.slice(0,8),h.slice(8,12),h.slice(12,16),h.slice(16,20),h.slice(20)].join('-')};
/* a started chapter is stored as three empty steps, so the owner can see where children stop */
const count0=count;count=(p,t,v)=>{count0(p,t,v);const m=/^(\w+)\/1-started$/.exec(p);if(m&&fam&&kid(P.on)&&!S[m[1]]){S[m[1]]=[0,0,0];S.day=today();save()}};

/* back to playing on this device only */
function leave(){fam=null;queue=[];clearTimeout(wait);jar.del(KEY);jar.del(QUEUE);note('');const p=dev.get('pip-players')||{};P.list=p.list||[];P.on=p.on||0;P.asked=true;S=dev.get(slot(P.on))||{};resume()}
function lost(){const q=queue,u=fam&&fam.uid;leave();if(q.length)jar.set(QUEUE,{uid:u,queue:q});open('sign');say2('For safety, please sign in again.')}
const say2=t=>{const e=box.querySelector('.bad');if(e)e.textContent=t};

/* screens. They live in the page for parents, behind its multiplication question */
/* on the sign-up page the title gets the focus, so a phone keyboard does not cover what the page says */
const sheet=(title,html,calmly)=>{$('ptitle').textContent=title;box.innerHTML=html;faces(box);$('parent').scrollTop=0;const i=!calmly&&box.querySelector('input:not([type=checkbox])');setTimeout(()=>(i&&i.isConnected?i:$('ptitle')).focus())};
const STORED='<ul class="facts"><li>your email address, so you can sign in</li><li>each child\'s nickname and Pip color</li><li>chapters started and finished, quiz tries, and the last day played</li></ul>';
const GAINS=[['<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M2 25h15"/><rect x="21" y="12" width="9" height="16" rx="2" fill="var(--panel)"/>','Start on a tablet and carry on from a phone or computer.'],
 ['<circle cx="10" cy="11" r="4.5"/><circle cx="22" cy="11" r="4.5"/><path d="M2 27c0-6 3-9 8-9s6 2 6 4c0-2 1-4 6-4s8 3 8 9"/>','One account for up to six children, each with their own Pip.'],
 ['<rect x="6" y="14" width="20" height="14" rx="3"/><path d="M10 14v-4a6 6 0 0 1 12 0v4M16 20v3"/>','Nicknames only. No ads. See or erase everything at any time.']];
const view={
 sign(){sheet('Family account',`<div class="join"><div class="pitch"><div class="crew">${[0,1,2,3].map(face).join('')}</div><h3>Pip remembers your child on every device</h3><ul class="gains">${GAINS.map(([d,t])=>`<li><svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg><span>${t}</span></li>`).join('')}</ul></div>
  <section class="rep"><h3>Sign up free</h3><form class="wide" data-f="email"><label for="amail">Parent's email</label><input id="amail" type="email" autocomplete="email" maxlength="200" required value="${esc(mail)}" placeholder="parent@example.com"><label class="tick"><input type="checkbox" id="akeep" ${remember?'checked':''}><span>Keep me signed in on this device. Untick this on a shared or school computer.</span></label><p class="bad" role="alert"></p><button class="go2">Email me a code</button></form><p class="why">No password needed. Already have an account? Use the same email to sign in.</p>${BACKEND.url?'':'<p class="why">This is a prototype, so no real email is sent. Make up any address, or try rivera@example.com to see a family with two children.</p>'}</section></div>`,true)},
 code(){sheet('Check your email',`<section class="rep"><p>We sent a 6-digit code to ${esc(mail)}. It works for a few minutes, once.</p>${BACKEND.url?'':`<div class="mail"><span>Pretend email from Pip's science lab</span><span>Your code is</span><b id="fake">${DEMO.code(mail)}</b></div>`}<form class="wide" data-f="code"><label for="acode">Code</label><input id="acode" inputmode="numeric" autocomplete="one-time-code" maxlength="7" required><p class="bad" role="alert"></p><button class="go2">Continue</button></form><p class="why">Never share this code. We will never ask you for it by phone or message.</p><div class="acts"><button data-f="again">Send a new code</button>${asking?'<button data-f="family">Go back</button>':'<button data-f="sign">Use another email</button>'}</div></section>`)},
 agree(){sheet('Your permission',`<section class="rep"><h3>Before your children use the account</h3><p>We store only:</p>${STORED}<p>We never ask for a child's full name, birthday, photo, school or location. There are no ads, and we never sell or share this.</p><p>You can see, download or erase all of it at any time. Accounts that nobody uses for a year are erased.</p><form class="wide" data-f="agree"><label class="tick"><input type="checkbox" id="aok" required><span>I am 18 or older, and the parent or guardian of the children I add. I agree that Pip's science lab stores this for them.</span></label><p class="bad" role="alert"></p><button class="go2">I agree</button></form><button class="quiet" data-f="refuse">I don't agree. Erase my email</button><p class="why">Draft wording. A lawyer has not checked it yet.</p></section>`)},
 bring(){const l=local();sheet('Bring progress along',`<section class="rep"><h3>We found progress on this device</h3><ul class="facts">${l.map(p=>`<li>${esc(p.name||'Player without a name')}: ${many(doneIn(p.s),'chapter')} done</li>`).join('')}</ul><p>Move it into your family account, so it follows your children to other devices?</p>${l.some(p=>!p.name)?'<form class="wide" data-f="bring"><label for="aname">Nickname for the player without a name</label><input id="aname" maxlength="12" required autocomplete="off"><p class="bad" role="alert"></p><button class="go2">Move it</button></form>':'<form class="wide" data-f="bring"><p class="bad" role="alert"></p><button class="go2">Move it</button></form>'}<button class="quiet" data-f="family">Not now</button></section>`)},
 add(){const used=P.list.map(p=>p.hue);oweNew=Math.max(0,HUES.findIndex((h,i)=>!used.includes(i)));sheet('Add a child',`<section class="rep"><form class="wide" data-f="add"><label for="akid">What should Pip call your child?</label><input id="akid" maxlength="12" required autocomplete="off" placeholder="Nickname"><p>Use a nickname, not a full name.</p><fieldset><legend>Pick a Pip</legend><div class="hues">${HUES.map((h,i)=>`<button type="button" data-hue="${i}" aria-pressed="${i===oweNew}" aria-label="${h[0]}">${face(i)}</button>`).join('')}</div></fieldset><p class="bad" role="alert"></p><button class="go2">Add child</button></form>${P.list.length?'<button class="quiet" data-f="family">Go back</button>':''}</section>`)},
 family(){if(!P.list.length)return view.add();report0();$('ptitle').textContent='Your family';
  box.insertAdjacentHTML('afterbegin','<div class="acts"><button class="go2" data-f="play" style="background:var(--hot)">Start playing</button>'+(P.list.length<MAX?'<button data-f="add" style="background:var(--panel)">Add a child</button>':'')+(local().length?'<button data-f="bring" style="background:var(--panel)">Move progress from this device</button>':'')+'</div>');
  box.insertAdjacentHTML('beforeend',`<section class="rep"><h3>Your account</h3><p style="overflow-wrap:anywhere">Signed in as ${esc(fam.email)}</p><div class="acts">${fam.owner?'<button data-f="owner">Owner numbers</button>':''}<button data-f="data">See everything we store</button><button data-f="out">Sign out</button><button data-f="everywhere">Sign out on every device</button><button data-f="bye">Erase the account</button></div><p class="bad" role="alert"></p></section>`);$('parent').scrollTop=0},
 bye(){sheet('Erase the account',`<section class="rep"><h3>This cannot be undone</h3><p>It erases your email, every child and all of their progress from our database, right away.</p><p>To make sure it is you, we send a code to ${esc(fam.email)} first.</p><p class="bad" role="alert"></p><div class="acts"><button class="sure" data-f="byecode">Email me the code</button><button data-f="family">Keep the account</button></div></section>`)},
 data(d){sheet('Everything we store',`<section class="rep"><p>This is all of it. In each chapter, the three numbers are challenge 1, challenge 2 and the quiz.</p><textarea readonly id="adata" aria-label="Everything we store about your family">${esc(JSON.stringify(d,null,1))}</textarea><p class="bad" role="status"></p><div class="acts"><button data-f="copy">Copy</button>${BACKEND.url?'<button data-f="save">Download</button>':''}<button data-f="family">Go back</button></div></section>`)},
 gone(){sheet('Erased',`<section class="rep"><p>Your account and everything in it are erased. You can keep playing on this device without an account.</p><button class="go2" data-f="close">Keep playing</button></section>`)},
 owner(d){const big=n=>n.toLocaleString('en-US'),all=COURSE.flatMap(s=>s.ids),g=i=>d.chapters[i]||{started:0,one:0,two:0,finished:0,tries:null},pc=(a,b)=>b?Math.round(a/b*100):0;
  const top=[...all].sort((a,b)=>g(b).started-g(a).started).slice(0,8),most=Math.max(1,...top.map(i=>g(i).started));
  const stop=all.filter(i=>g(i).started>=5&&g(i).finished<g(i).started).sort((a,b)=>pc(g(a).finished,g(a).started)-pc(g(b).finished,g(b).started)).slice(0,6);
  const where=i=>{const x=g(i),l=[['challenge 1',x.started-x.one],['challenge 2',x.one-x.two],['the quiz',x.two-x.finished]].sort((a,b)=>b[1]-a[1])[0];return`Most stop at ${l[0]}`};
  sheet('Owner numbers',`<div class="nums"><div><b>${big(d.families)}</b>families<br>${big(d.new_families)} new in 30 days</div><div><b>${big(d.children)}</b>children</div><div><b>${big(d.active)}</b>children played in the last 7 days</div><div><b>${big(d.finished)}</b>chapters finished</div></div>
  <section class="rep"><h3>Most played chapters</h3><p>How many children started each one</p><ul class="bars">${top.map(i=>`<li><div><span>${by(i).title}</span><span>${g(i).started}</span></div><i><b style="width:${g(i).started/most*100}%"></b></i></li>`).join('')}</ul></section>
  <section class="rep"><h3>Where children stop</h3><p>Chapters with the lowest share of children who finish</p>${stop.length?`<ul class="bars">${stop.map(i=>`<li><div><span>${by(i).title}</span><span>${pc(g(i).finished,g(i).started)}% finish</span></div><i><b style="width:${pc(g(i).finished,g(i).started)}%"></b></i><small>${where(i)}</small></li>`).join('')}</ul>`:'<p>Not enough children have played yet.</p>'}</section>
  <section class="rep"><details><summary>All chapters as a table</summary><div class="scroll"><table><thead><tr><th>Chapter</th><th>Started</th><th>Finished</th><th>Quiz tries</th></tr></thead><tbody>${all.map(i=>`<tr><td>${by(i).title}</td><td>${g(i).started}</td><td>${g(i).finished}</td><td>${g(i).tries??'none yet'}</td></tr>`).join('')}</tbody></table></div></details><p class="why">Totals only. This page cannot show a nickname, an email or a single family.${BACKEND.url?'':' These numbers are made up.'}</p></section>
  <div class="acts">${fam&&fam.agreed?'<button data-f="family" style="background:var(--panel)">Your family</button>':''}<button data-f="out" style="background:var(--panel)">Sign out</button></div>`)}
};
/* players with progress that were saved in this browser before there was an account */
const local=()=>{const p=dev.get('pip-players')||{},l=p.list&&p.list.length?p.list:[{id:0,name:'',hue:0}];return l.map(x=>({...x,s:dev.get(slot(x.id))||{}})).filter(x=>Object.values(x.s).some(v=>Array.isArray(v)&&v.some(Boolean)))};
const open=w=>{want=w;if(!$('parent').open){stop();$('parent').showModal()}$('pgate').hidden=true;show()};
const show=()=>{const w=want;want='';if(w==='owner')return numbers();if(w==='sign'&&!fam)return view.sign();if(fam)return fam.agreed?view.family():view.agree();
 report0();$('ptitle').textContent='Progress';box.insertAdjacentHTML('afterbegin','<section class="rep"><h3>Play on more than one device?</h3><p>This progress is saved on this device only. With a free family account it follows your children, and you can look from your own phone.</p><button class="go2" data-f="sign">Sign up or sign in</button></section>')};
const numbers=async()=>{if(!fam)return want='',asking='owner',view.sign();try{const d=await call('owner_totals');asking=null;view.owner(d)}catch(e){if(/new email code/.test(e.message)){mail=fam.email;asking='owner';return code()}asking=null;show();say2(e.message)}};
const report0=report;report=()=>{if(fam&&fam.agreed){sheet('Your family','<p>Getting the latest progress.</p>');return reload().then(()=>1,e=>{if(e.status===401)return lost();return 2}).then(r=>{if(!r||!$('parent').open)return;show();if(r===2)note('No connection. This may not be the latest progress.');if(r===2)setTimeout(()=>note(''),6000)})}show()};
async function code(){await post('/auth/v1/otp',{email:mail,create_user:!asking||!fam});sentAt=Date.now();view.code()}
/* after a correct code */
async function signed(){const w=asking;asking=null;
 if(w==='owner')return adopt(await call('my_account')),numbers();
 if(w==='data')return view.data(await call('my_data'));
 if(w==='bye'){await call('delete_account');leave();return view.gone()}
 const d=await call('my_account'),q=jar.get(QUEUE);P.on=0;adopt(d);
 if(q&&q.uid===fam.uid&&q.queue.length){queue=q.queue;await settled();await reload()}
 chosen=false;S={};if(!d.agreed)return d.owner?numbers():view.agree();
 local().length?view.bring():view.family()}
const act={
 sign(){asking=null;view.sign()},family(){asking=null;show()},add(){view.add()},bring(){view.bring()},owner(){return numbers()},bye(){view.bye()},close(){$('parent').close()},
 play(){$('parent').close();P.list.length>1?hello():enter(P.list[0].id)},
 async again(){if(Date.now()-sentAt<30000)return say2('Please wait half a minute before asking for another code.');await code();say2('A new code is on its way. The old one no longer works.')},
 async refuse(){await call('delete_account');leave();view.gone()},
 async byecode(){mail=fam.email;asking='bye';await code()},
 async data(){try{view.data(await call('my_data'))}catch(e){if(!/new email code/.test(e.message))throw e;mail=fam.email;asking='data';await code()}},
 async copy(){const t=$('adata');try{await navigator.clipboard.writeText(t.value);say2('Copied.')}catch(e){t.focus();t.select();say2('Press copy on your keyboard or phone.')}},
 save(){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([$('adata').value],{type:'application/json'}));a.download='pips-science-lab-family.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)},
 async out(){if(!await settled())return say2('Some progress is not saved yet. Connect to the internet, then sign out.');const s=jar.get(KEY);try{await post('/auth/v1/logout?scope=local',{},s.access)}catch(e){}leave();view.sign()},
 async everywhere(){if(!await settled())return say2('Some progress is not saved yet. Connect to the internet, then sign out.');await post('/auth/v1/logout?scope=global',{},jar.get(KEY).access);leave();view.sign();say2('Signed out on every device. It can take up to an hour to reach them all.')}};
const send={
 async email(){mail=$('amail').value.trim();remember=$('akeep').checked;await code()},
 async code(){const t=$('acode').value.replace(/\D/g,'');if(t.length<6)return say2('The code has 6 digits.');let d;
  try{d=await post('/auth/v1/verify',{type:'email',email:mail,token:t})}catch(e){if(e.status&&e.status!==429){$('acode').value='';$('acode').focus();return say2('That code is wrong or too old. Check the newest email.')}throw e}
  jar.del(KEY);keepLogin(d);await signed()},
 async agree(){await call('agree',{p_version:VERSION});fam.agreed=true;local().length?view.bring():view.add()},
 async bring(){const l=local(),nn=$('aname')&&$('aname').value.trim();if($('aname')&&!nn)return say2('Type a nickname first.');
  for(const p of l){const name=(p.name||nn).slice(0,12);let me=P.list.find(x=>x.name.toLowerCase()===name.toLowerCase());
   if(!me){if(P.list.length>=MAX){say2('An account can hold six children. Remove one first.');return}me={id:Math.max(0,...P.list.map(x=>x.id))+1,name,hue:p.hue||0};P.list.push(me);keep()}
   const now=store.get(slot(me.id))||{},s={...now,...p.s,tries:{...p.s.tries,...now.tries}};for(const i in now)if(Array.isArray(now[i]))s[i]=now[i].map((x,j)=>x||(p.s[i]||[])[j]||0);if(!s.last)delete s.last;store.set(slot(me.id),s)}
  /* this browser's copy goes only once the account has it */
  if(await settled()&&l.every(p=>P.list.some(x=>x.name.toLowerCase()===(p.name||nn).toLowerCase()))){for(const p of l)dev.del(slot(p.id));dev.del('pip-players')}
  view.family()},
 async add(){const name=$('akid').value.trim();if(!name||/@/.test(name))return say2('Type a nickname first.');if(P.list.some(p=>p.name.toLowerCase()===name.toLowerCase()))return say2('Someone already has that name. Try another one.');
  P.list.push({id:Math.max(0,...P.list.map(p=>p.id))+1,name,hue:oweNew});keep();view.family()}};
/* one action at a time, and every problem is shown on the screen it happened on */
let running=false,waking=false;
const run=async(f,b)=>{if(running||!f)return;running=true;const bs=[...box.querySelectorAll('button')];bs.forEach(x=>x.disabled=true);say2('');
 try{await f()}catch(e){if(e.status===401&&fam)lost();else say2(e.message)}finally{running=false;bs.forEach(x=>x.disabled=false)}};
$('parent').addEventListener('click',e=>{const h=e.target.closest('[data-hue]');if(h&&h.tagName==='BUTTON'){oweNew=+h.dataset.hue;for(const x of h.parentNode.children)x.setAttribute('aria-pressed',x===h);return}
 const b=e.target.closest('button[data-f]');if(b)run(act[b.dataset.f])},true);
$('parent').addEventListener('submit',e=>{const f=e.target.dataset.f;if(!f)return;e.preventDefault();e.stopPropagation();run(send[f])},true);
$('parent').addEventListener('close',()=>{want='';asking=null;$('ptitle').textContent='Progress';if(fam&&!$('hello').open&&!kid(P.on))hello()});

/* the page for children: signed in, only a parent adds players */
const hello0=hello;hello=add=>{hello0(add);const b=$('hibox'),q=b.querySelector('[data-w=parent]');
 if(!fam){if(q)q.insertAdjacentHTML('beforebegin','<button class="parents" data-w="account">Parents: sign up or sign in</button>');return}
 b.querySelector('.add')?.remove();b.querySelector('[data-w=play]')?.remove();if(q)q.textContent='For grown-ups: family account';
 if(!P.list.length){const p=b.querySelector('p');if(p)p.textContent='Ask a grown-up to add you to the family account.'}b.querySelector('button').focus()};
$('hibox').addEventListener('click',e=>{if(e.target.closest('[data-w=account]'))askParent()});
/* the adult question, on the way to the sign-up page */
function askParent(){want='sign';parent();$('ptitle').textContent='Family account'}
$('hello').addEventListener('cancel',e=>{if(fam&&!kid(P.on))e.preventDefault()});
const parentBtn=$('seep');parentBtn.textContent='Family account and progress';

/* start: carry on as the signed-in family, or as before when there is none */
resume();
const guest=()=>{if(P.list.length>1||(!P.list.length&&!P.asked))hello()};
const ownerPage=new URLSearchParams(location.search).has('owner');   /* the owner's own bookmark: the address with ?owner */
const signupPage=new URLSearchParams(location.search).has('signup');   /* a link for parents: the address with ?signup */
const wake=async()=>{waking=true;const b=$('hibox');b.innerHTML='<h2 id="hi">Opening your family account</h2>';if(!$('hello').open)$('hello').showModal();
 try{const d=await call('my_account'),q=jar.get(QUEUE);P.on=0;adopt(d);if(q&&q.uid===fam.uid&&q.queue.length){queue=q.queue;if(await settled())await reload()}S={};chosen=false;
  if(ownerPage||!d.agreed){$('hello').close();return open(ownerPage||d.owner?'owner':'')}
  P.list.length===1?enter(P.list[0].id):hello()}
 catch(e){if(e.status===401){leave();$('hello').close();return hello()}
  b.innerHTML=`<h2 id="hi">We can't reach your account</h2><p>${esc(e.message)}</p><button class="go2" data-w="retry">Try again</button><button class="quiet" data-w="guest">Play without saving to the account</button>`;b.querySelector('button').focus()}finally{waking=false}};
$('hibox').addEventListener('click',e=>{const w=e.target.closest('[data-w]')?.dataset.w;if(w==='retry')wake();if(w==='guest')$('hello').close()});
if(!preview){if(jar.get(KEY))wake();else if(signupPage)askParent();else{guest();if(ownerPage)open('owner')}}
/* the prototype's bar, also on the two full-screen pages, which would cover it */
if(!BACKEND.url)for(const at of[document.body,$('hello'),$('parent')]){const b=document.createElement('div');b.className='proto';b.innerHTML='<span>Prototype<i>. All families are made up, and no email is sent.</i></span><button data-x="owner">Owner page</button><button data-x="reset">Start over</button>';at.prepend(b);
 b.onclick=async e=>{const x=e.target.dataset.x;if(x==='reset'){for(const k of['pip-demo',KEY,QUEUE,'pip-players',...Array.from({length:MAX},(_,i)=>slot(i))]){jar.del(k);dev.del(k)}location.reload()}
  if(x==='owner'){if(fam)leave();$('hello').close();mail='owner@example.com';asking='owner';stop();if(!$('parent').open)$('parent').showModal();$('pgate').hidden=true;await post('/auth/v1/otp',{email:mail});view.code()}}}
}
