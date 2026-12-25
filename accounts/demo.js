/* The prototype's stand-in for the server, used when no server is set. It follows the same rules as schema.sql and keeps its
   made-up families in this browser. It sends nothing anywhere. */
const DEMO=(()=>{
 let D;try{D=JSON.parse(localStorage.getItem('pip-demo'))}catch(e){}
 const now=()=>Math.floor(Date.now()/1000),f=[1,1,1],date=n=>{const d=new Date();d.setDate(d.getDate()-n);return d.toLocaleDateString('en-CA')};
 D=D||{users:{
  'rivera@example.com':{agreed:true,at:new Date().toISOString(),children:[
   {id:'11111111-1111-4111-8111-111111111111',name:'Mina',hue:3,progress:{gravity:f,circuit:f,sound:f,magnet:f,friction:f,float:f,lever:[1,0,0],matter:f,shadow:f,plant:f,spin:f,year:f,breath:f},tries:{magnet:2,spin:3},last:'lever',day:date(0)},
   {id:'22222222-2222-4222-8222-222222222222',name:'Leo',hue:2,progress:{gravity:f,circuit:f,hide:f,sound:[1,1,0]},tries:{},last:'sound',day:date(1)}]},
  'owner@example.com':{owner:true,children:[]}},codes:{}};
 const keep=()=>{try{localStorage.setItem('pip-demo',JSON.stringify(D))}catch(e){}};
 const no=(s,t)=>{const e=new Error(t);e.status=s;throw e};
 const state=c=>({...c.progress,tries:c.tries,...(c.last?{last:c.last}:{}),...(c.day?{day:c.day}:{})});
 const login=(m,at)=>({access_token:m+'|'+at,refresh_token:m+'|'+at,expires_in:3600,user:{id:m}});
 /* invented totals: 212 families */
 const totals=()=>{let r=7;const rnd=()=>(r=r*16807%2147483647)/2147483647,ch={};let done=0;
  COURSE.forEach((s,k)=>s.ids.forEach((id,n)=>{const a=Math.round((k?90:250)*Math.pow(.82,n)*(.8+rnd()*.5)),one=Math.round(a*(.78+rnd()*.2)),two=Math.round(one*(.72+rnd()*.26)),fi=Math.round(two*(.85+rnd()*.14));done+=fi;ch[id]={started:a,one,two,finished:fi,tries:+(1+rnd()*.9).toFixed(1)}}));
  return{families:212,new_families:58,children:331,active:127,finished:done,chapters:ch}};
 const api=async(path,b,token)=>{await new Promise(r=>setTimeout(r,250));
  if(path==='/auth/v1/otp'){const m=b.email.toLowerCase();if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(m))no(400,'That does not look like an email address.');D.codes[m]={c:String(Math.floor(1e5+Math.random()*9e5)),left:5};return{}}
  if(path==='/auth/v1/verify'){const m=b.email.toLowerCase(),c=D.codes[m];if(!c||c.left<1||c.c!==b.token){if(c)c.left--;no(403,'Token has expired or is invalid')}delete D.codes[m];D.users[m]=D.users[m]||{children:[]};keep();return login(m,now())}
  if(path.startsWith('/auth/v1/token')){const[m,t]=b.refresh_token.split('|');return D.users[m]?login(m,t):no(400,'Invalid Refresh Token')}
  if(path.startsWith('/auth/v1/logout'))return null;
  const[m,at]=(token||'').split('|'),u=D.users[m],fn=path.split('/').pop();if(!u)no(401,'Please sign in again.');
  const fresh=n=>{if(now()-at>n*60)no(400,'Please type a new email code first.')},child=()=>u.children.find(c=>c.id===b.p_child)||no(400,'That child is not in this account.');
  if(!u.agreed&&!['my_account','agree','delete_account','owner_totals'].includes(fn))no(400,'A parent has to agree first.');
  const r={my_account:()=>({email:m,agreed:!!u.agreed,owner:!!u.owner,children:u.children.map(c=>({id:c.id,name:c.name,hue:c.hue,state:state(c)}))}),
   agree(){u.agreed=true;u.at=new Date().toISOString()},
   add_child(){if(u.children.some(c=>c.id===b.p_child))return;if(u.children.length>5)no(400,'An account can hold six children.');u.children.push({id:b.p_child,name:b.p_name,hue:b.p_hue,progress:{},tries:{},last:null,day:null})},
   edit_child(){Object.assign(child(),{name:b.p_name,hue:b.p_hue})},clear_child(){Object.assign(child(),{progress:{},tries:{},last:null,day:null})},remove_child(){u.children=u.children.filter(c=>c.id!==b.p_child)},
   save_progress(){const c=child();for(const i in b.p_steps)c.progress[i]=b.p_steps[i].map((x,j)=>Math.max(x,(c.progress[i]||[0,0,0])[j]));Object.assign(c.tries,b.p_tries);c.last=b.p_last||c.last;c.day=b.p_day||c.day},
   my_data(){fresh(10);return{email:m,agreed_to:'draft-1',agreed_at:u.at,children:u.children.map(c=>({nickname:c.name,pip_color:c.hue,last_played:c.day,last_chapter:c.last,steps:c.progress,quiz_tries:c.tries}))}},
   delete_account(){fresh(10);delete D.users[m]},owner_totals(){if(!u.owner)no(400,'This page is for the owner.');fresh(720);return totals()}}[fn]();
  keep();return r===undefined?null:JSON.parse(JSON.stringify(r))};
 api.code=m=>(D.codes[m.toLowerCase()]||{c:''}).c;return api})();
