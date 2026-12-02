import re
import sqlite3
from datetime import datetime
from flask import Blueprint, Response, request, session
from markupsafe import escape

bp = Blueprint("theme", __name__)

ICONS = {
    "home": '<path d="M3 11l9-8 9 8v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
    "building": '<path d="M3 21h18M5 21V5l7-3 7 3v16M9 9h2M13 9h2M9 13h2M13 13h2"/>',
    "book": '<path d="M4 19.5V5.5A2.5 2.5 0 0 1 6.5 3H20v14H6.5A2.5 2.5 0 0 0 4 19.5zM6.5 21H20"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2 21c0-3.9 3.1-7 7-7s7 3.1 7 7M16 4.5a3.5 3.5 0 0 1 0 7M22 21c0-3-1.8-5.4-4.5-6.5"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/>',
    "grad": '<path d="M2 9l10-5 10 5-10 5zM6 11.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-4.5"/>',
    "check": '<path d="M20 6L9 17l-5-5"/>',
    "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2M9 12h6M9 16h4"/>',
    "edit": '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    "bell": '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="M10.8 12.2L21 2M16 7l3 3"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
    "menu": '<path d="M3 6h18M3 12h18M3 18h18"/>',
    "moon": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    "shield": '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/>',
    "print": '<path d="M6 9V2h12v7M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2M6 14h12v8H6z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "sparkle": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
}


def svg(name):
    return ('<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


DARK = ("--bg:#090c17;--surface:#10142a;--surface2:#151a33;--text:#e8ebf7;--muted:#8f9bb8;"
        "--line:#222945;--line2:#1a2040;--accent:#8b8ff7;--accent-s:rgba(139,143,247,.12);"
        "--accent-t:#a5a8fa;--ok:#4ade80;--ok-bg:#0f2a1b;--bad:#ff8f86;--bad-bg:#2d1417;"
        "--slot-s:35%;--slot-l:20%;--slot-t:#e8ebf7;--shadow:none;--side:#060814;")

CSS_TEMPLATE = r"""
:root{--bg:#f5f6fa;--surface:#fff;--surface2:#f8f9fc;--text:#0f172a;--muted:#64748b;--line:#e4e7f0;--line2:#eef0f6;
--accent:#4f46e5;--accent-s:#eef0ff;--accent-t:#4338ca;--ok:#15803d;--ok-bg:#ecfdf3;--bad:#b42318;--bad-bg:#fef3f2;
--side:#0b1020;--side-t:#97a1bd;--slot-s:80%;--slot-l:94%;--slot-t:#1e2440;
--shadow:0 1px 2px rgba(16,24,40,.04),0 1px 3px rgba(16,24,40,.05);--r:14px}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){%DARK%}}
:root[data-theme=dark]{%DARK%}
*{box-sizing:border-box}
body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);
color:var(--text);line-height:1.55;font-size:14.5px;-webkit-font-smoothing:antialiased;
font-feature-settings:"cv11","ss01"}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.i{width:17px;height:17px;flex:none}
b,.num,td,th{font-variant-numeric:tabular-nums}

/* ---------- shell ---------- */
.shell{display:grid;grid-template-columns:268px 1fr;min-height:100vh}
.side{position:sticky;top:0;height:100vh;background:var(--side);color:var(--side-t);display:flex;
flex-direction:column;padding:20px 14px;overflow-y:auto}
.logo{display:flex;align-items:center;gap:11px;padding:2px 10px 18px;color:#fff;font-weight:650;
letter-spacing:-.01em;font-size:15.5px}
.mark{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#6366f1,#8b5cf6);
display:grid;place-items:center;color:#fff;box-shadow:0 6px 16px rgba(99,102,241,.45)}
.mark .i{width:18px;height:18px}
.navlabel{font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;margin:22px 12px 7px;
color:#5d6787;font-weight:600}
.side nav a{position:relative;display:flex;align-items:center;gap:11px;padding:9px 12px;border-radius:9px;
color:var(--side-t);font-weight:500;margin-bottom:2px;transition:background .15s,color .15s}
.side nav a:hover{background:rgba(255,255,255,.06);color:#fff;text-decoration:none}
.side nav a.on{background:rgba(255,255,255,.09);color:#fff}
.side nav a.on:before{content:"";position:absolute;left:-14px;top:9px;bottom:9px;width:3px;border-radius:0 3px 3px 0;
background:#818cf8}
.side nav a.on .i{color:#a5b4fc}
.me{margin-top:auto;display:flex;align-items:center;gap:10px;padding:14px 10px 2px;
border-top:1px solid rgba(255,255,255,.07)}
.av{width:34px;height:34px;border-radius:50%;background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;
display:grid;place-items:center;font-weight:650;font-size:13px;text-transform:uppercase;flex:none}
.me .n{color:#fff;font-weight:600;line-height:1.2;word-break:break-all;font-size:13.5px}
.me .r{font-size:12px;text-transform:capitalize}
.me a{margin-left:auto;color:var(--side-t);display:grid;place-items:center;padding:7px;border-radius:8px}
.me a:hover{background:rgba(255,255,255,.1);color:#fff;text-decoration:none}

.main{min-width:0;display:flex;flex-direction:column}
.bar{display:flex;align-items:center;gap:12px;padding:12px 40px;border-bottom:1px solid var(--line);
background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:blur(10px);position:sticky;top:0;z-index:5}
.bar .date{color:var(--muted);font-size:13px;flex:1}
button.iconbtn{background:var(--surface);color:var(--muted);border:1px solid var(--line);width:36px;height:36px;
padding:0;display:grid;place-items:center;border-radius:9px;cursor:pointer;box-shadow:none}
button.iconbtn:hover{color:var(--text);border-color:var(--accent);filter:none}
#menu{display:none}
.content{width:100%;max-width:1200px;margin:0 auto;padding:34px 40px 90px;animation:rise .35s ease}
@keyframes rise{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}

/* ---------- page header ---------- */
.pagehead{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;margin-bottom:26px;flex-wrap:wrap}
.crumbs{font-size:12.5px;color:var(--muted);margin-bottom:8px}
.crumbs span{margin:0 6px;opacity:.5}
.pagehead h1{margin:0;font-size:28px;letter-spacing:-.03em;font-weight:680;line-height:1.15}
.desc{margin:6px 0 0;color:var(--muted);max-width:620px}
.actions{display:flex;gap:10px;flex-wrap:wrap}
h2{font-size:15px;letter-spacing:-.01em;font-weight:650;margin:30px 0 12px}

/* ---------- panels, stats, bars ---------- */
.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow);
overflow:hidden}
.panel-h{display:flex;align-items:center;justify-content:space-between;padding:16px 20px 0}
.panel-h .t{font-weight:650;font-size:15px}
.panel-h .s{font-size:12.5px;color:var(--muted)}
.panel-b{padding:14px 20px 20px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
.stat{display:flex;align-items:center;gap:14px;padding:16px 18px;background:var(--surface);
border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow)}
.stat .ic{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;
background:var(--accent-s);color:var(--accent);flex:none}
.stat .v{font-size:25px;font-weight:680;letter-spacing:-.02em;line-height:1.1}
.stat .l{font-size:12.5px;color:var(--muted)}
.brow{display:grid;grid-template-columns:90px 1fr 64px;align-items:center;gap:12px;margin-top:12px;font-size:13px}
.brow .lb{font-weight:550;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.track{height:8px;border-radius:99px;background:var(--line2);overflow:hidden}
.fill{height:100%;border-radius:99px;background:linear-gradient(90deg,#6366f1,#8b5cf6)}
.brow .vl{text-align:right;color:var(--muted)}
.sched{display:flex;gap:14px;align-items:center;padding:11px 0;border-top:1px solid var(--line2)}
.sched:first-child{border-top:0}
.per{width:44px;height:44px;border-radius:11px;background:var(--accent-s);color:var(--accent-t);font-weight:700;
display:grid;place-items:center;flex:none}
.sched .t{font-weight:600;line-height:1.3}
.sched .m{font-size:12.5px;color:var(--muted)}
.note-i{padding:11px 0;border-top:1px solid var(--line2)}
.note-i:first-child{border-top:0}
.note-i .t{font-weight:600}
.note-i .m{font-size:12.5px;color:var(--muted)}
.empty-s{color:var(--muted);padding:14px 0 4px}
.gl{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:650;margin:34px 0 12px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{display:flex;gap:13px;align-items:center;padding:14px 16px;background:var(--surface);
border:1px solid var(--line);border-radius:12px;color:var(--text);transition:border-color .15s,transform .15s,box-shadow .15s}
.card:hover{border-color:var(--accent);transform:translateY(-2px);text-decoration:none;
box-shadow:0 10px 24px rgba(79,70,229,.12)}
.card .ic{width:36px;height:36px;border-radius:10px;flex:none;display:grid;place-items:center;
background:var(--accent-s);color:var(--accent)}
.card .t{font-weight:600;display:block;line-height:1.25}
.card .d{font-size:12.5px;color:var(--muted);display:block}

/* ---------- tables ---------- */
.tools{margin:0 0 10px}
.tools input{max-width:300px;width:100%}
.tablewrap{overflow-x:auto;margin:0 0 28px;border:1px solid var(--line);border-radius:var(--r);
background:var(--surface);box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%}
th,td{padding:12px 18px;border-bottom:1px solid var(--line2);text-align:left;vertical-align:middle}
th{background:var(--surface2);font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);
font-weight:650}
tbody tr:hover td{background:var(--surface2)}
tr:last-child>*{border-bottom:0}
table.tt th,table.tt td{text-align:center;border-right:1px solid var(--line2)}
table.tt th:last-child,table.tt td:last-child{border-right:0}
table.tt td{padding:7px;min-width:122px;height:70px}
table.tt tbody tr:hover td{background:transparent}
table.tt th:first-child{text-align:left;color:var(--text);font-size:12.5px;text-transform:none;letter-spacing:0}
table.tt th.today{color:var(--accent-t);background:var(--accent-s)}
table.tt th.today:after{content:"Today";display:block;font-size:10px;font-weight:650;letter-spacing:.06em;
text-transform:uppercase;opacity:.8}
td.empty{color:var(--muted);opacity:.28}
.cell{border-radius:9px;padding:8px 10px;text-align:left;background:hsl(var(--h) var(--slot-s) var(--slot-l));
border-left:3px solid hsl(var(--h) 58% 56%);color:var(--slot-t)}
.cell .s{font-weight:650;font-size:12.5px;line-height:1.25}
.cell .m{font-size:11.5px;opacity:.72;margin-top:2px}
.badge{display:inline-block;padding:2px 10px;border-radius:99px;font-size:12px;font-weight:650;
background:var(--surface2);color:var(--muted)}
.badge.ok{background:var(--ok-bg);color:var(--ok)}
.badge.bad{background:var(--bad-bg);color:var(--bad)}

/* ---------- forms, buttons ---------- */
input,select,textarea{font:inherit;padding:10px 13px;border:1px solid var(--line);border-radius:9px;
background:var(--surface);color:var(--text);max-width:100%;margin:5px 0;transition:border-color .15s,box-shadow .15s}
input[type=text],input:not([type]),input[type=password],input[type=number],input[type=date],select{min-width:250px}
input[type=checkbox]{min-width:0;margin-right:7px;accent-color:var(--accent)}
input::placeholder,textarea::placeholder{color:var(--muted);opacity:.75}
input:focus,select:focus,textarea:focus{outline:none;border-color:var(--accent);
box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 16%,transparent)}
button,.btn{font:inherit;font-weight:600;cursor:pointer;padding:10px 18px;border-radius:9px;border:0;
background:var(--accent);color:#fff;display:inline-flex;align-items:center;gap:8px;
box-shadow:0 1px 2px rgba(16,24,40,.12),0 4px 12px rgba(79,70,229,.25);transition:filter .15s,transform .1s}
button:hover,.btn:hover{filter:brightness(1.08);text-decoration:none}
button:active,.btn:active{transform:translateY(1px)}
.btn.ghost{background:var(--surface);color:var(--text);border:1px solid var(--line);box-shadow:var(--shadow)}
td button{background:transparent;color:var(--bad);border:1px solid var(--line);box-shadow:none;
padding:5px 12px;font-size:13px;font-weight:550}
td button:hover{background:var(--bad-bg);filter:none}
.content>form{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:24px;
max-width:560px;margin-bottom:28px;box-shadow:var(--shadow)}
.content>form:has(table){max-width:none}
label{cursor:pointer}
p[style*="color:green"],p[style*="color:red"]{margin:0 0 20px;padding:12px 16px;border-radius:11px;
border:1px solid var(--line);font-weight:550;font-size:14px}
p[style*="color:green"]{color:var(--ok)!important;background:var(--ok-bg);
border-color:color-mix(in srgb,var(--ok) 25%,transparent)}
p[style*="color:red"]{color:var(--bad)!important;background:var(--bad-bg);
border-color:color-mix(in srgb,var(--bad) 25%,transparent)}
.notice{background:var(--surface);border:1px solid var(--line)!important;border-left:3px solid var(--accent)!important;
border-radius:12px;padding:16px 20px!important;margin-bottom:12px!important;box-shadow:var(--shadow)}
small{color:var(--muted)}

/* ---------- login ---------- */
.auth{min-height:100vh;display:grid;grid-template-columns:1.05fr 1fr}
.authside{position:relative;overflow:hidden;background:#0b1020;color:#c7cde3;padding:56px;display:flex;
flex-direction:column;justify-content:space-between}
.authside:before{content:"";position:absolute;inset:0;
background:radial-gradient(600px 400px at 85% 10%,rgba(99,102,241,.35),transparent 60%),
radial-gradient(500px 360px at 0% 100%,rgba(139,92,246,.25),transparent 60%)}
.authside>*{position:relative}
.authside .logo{padding:0}
.authside h2{font-size:38px;line-height:1.12;letter-spacing:-.03em;color:#fff;margin:0 0 14px;font-weight:700}
.authside p.lead{margin:0 0 30px;max-width:430px;font-size:15.5px}
.feat{display:grid;gap:14px;margin-bottom:34px}
.feat div{display:flex;gap:12px;align-items:center;color:#e1e5f5;font-weight:500}
.feat .i{background:rgba(255,255,255,.1);border-radius:9px;padding:6px;width:30px;height:30px}
.mock{display:grid;grid-template-columns:repeat(6,1fr);gap:7px;max-width:430px;opacity:.95}
.mock i{display:block;height:24px;border-radius:6px;background:rgba(255,255,255,.07)}
.mock i.a{background:#6366f1}.mock i.b{background:#8b5cf6}.mock i.c{background:#0ea5e9}
.mock i.d{background:#10b981}.mock i.e{background:#f59e0b}
.authform{display:grid;place-items:center;padding:40px 24px;background:var(--surface)}
.formcard{width:100%;max-width:370px}
.formcard h1{font-size:28px;margin:0 0 6px;letter-spacing:-.03em;font-weight:700}
.formcard .hint{color:var(--muted);margin:0 0 26px}
.formcard input,.formcard button{width:100%;margin:6px 0;justify-content:center}
.formcard button{margin-top:14px;padding:12px}
.foot{margin-top:28px;color:var(--muted);font-size:12.5px;text-align:center}

@media (max-width:1000px){.grid2{grid-template-columns:1fr}}
@media (max-width:900px){
.shell{grid-template-columns:1fr}
.side{position:fixed;left:-290px;width:268px;z-index:20;transition:left .2s}
.side.open{left:0}
#menu{display:grid}
.bar{padding:10px 16px}
.content{padding:22px 16px 70px}
.auth{grid-template-columns:1fr}.authside{display:none}
}
@media print{
.side,.bar,.actions,.tools,button,.crumbs{display:none!important}
.shell{display:block}.content{padding:0;max-width:none;animation:none}
body{background:#fff;color:#000}.tablewrap,.panel{box-shadow:none}
.cell{-webkit-print-color-adjust:exact;print-color-adjust:exact}
}
"""

CSS = CSS_TEMPLATE.replace("%DARK%", DARK)

HEAD_JS = ("<script>try{var t=localStorage.getItem('theme');"
           "if(t)document.documentElement.setAttribute('data-theme',t)}catch(e){}</script>")

JS = r"""
<script>
(function(){
 var days=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],today=days[new Date().getDay()];
 document.querySelectorAll('table').forEach(function(t){
   var w=document.createElement('div');w.className='tablewrap';
   t.parentNode.insertBefore(w,t);w.appendChild(t);
   var hs=t.querySelectorAll('tr:first-child th');
   if(hs.length>2&&hs[1].textContent.trim()==='P1'){
     t.classList.add('tt');
     t.querySelectorAll('tr').forEach(function(r){
       var h=r.querySelector('th');
       if(h&&h.textContent.trim()===today)h.classList.add('today');
     });
   }else{
     var rows=t.querySelectorAll('tr');
     if(rows.length>8){
       var box=document.createElement('div');box.className='tools';
       var inp=document.createElement('input');inp.type='search';inp.placeholder='Filter rows...';
       inp.addEventListener('keydown',function(e){if(e.key==='Enter')e.preventDefault();});
       inp.addEventListener('input',function(){
         var q=inp.value.toLowerCase();
         rows.forEach(function(r,i){if(i===0)return;r.style.display=r.textContent.toLowerCase().indexOf(q)>-1?'':'none';});
       });
       box.appendChild(inp);w.parentNode.insertBefore(box,w);
     }
   }
 });
 document.querySelectorAll('td,th').forEach(function(el){
   var s=el.getAttribute('style')||'',m=s.match(/color:\s*(red|green)/),txt=el.textContent.trim();
   if(m&&/^\d+(\.\d+)?%$/.test(txt)){
     el.removeAttribute('style');
     el.innerHTML='<span class="badge '+(m[1]==='red'?'bad':'ok')+'">'+txt+'</span>';
   }
 });
 document.querySelectorAll('td').forEach(function(td){
   if(td.textContent.trim()==='-'){td.classList.add('empty');td.textContent='\u2014';return;}
   if(td.closest('table.tt')&&td.innerHTML.indexOf('<br>')>-1){
     var p=td.innerHTML.split('<br>');
     var name=p[0].replace(/<[^>]*>/g,'').trim(),h=0;
     for(var i=0;i<name.length;i++){h=(h*31+name.charCodeAt(i))%360;}
     td.innerHTML='<div class="cell" style="--h:'+h+'"><div class="s">'+p[0]+'</div><div class="m">'+
       p.slice(1).join(' ')+'</div></div>';
   }
 });
 var tb=document.getElementById('theme');
 if(tb)tb.onclick=function(){
   var d=document.documentElement,cur=d.getAttribute('data-theme');
   var dark=cur?cur==='dark':window.matchMedia('(prefers-color-scheme:dark)').matches;
   var n=dark?'light':'dark';d.setAttribute('data-theme',n);
   try{localStorage.setItem('theme',n)}catch(e){}
 };
 var mb=document.getElementById('menu'),sd=document.querySelector('.side');
 if(mb&&sd)mb.onclick=function(){sd.classList.toggle('open')};
 document.querySelectorAll('[data-print]').forEach(function(b){b.onclick=function(){window.print()}});
})();
</script>
"""

DESC = {
    "/generate": "Runs the genetic algorithm and saves a new timetable.",
    "/timetable": "The saved weekly timetable for every section.",
    "/report": "How many of the 30 weekly slots each room is used.",
    "/rooms": "Classrooms and labs the algorithm can use.",
    "/courses": "Subjects, their teachers and sessions per week.",
    "/faculty-admin": "Teachers and the periods when they are unavailable.",
    "/sections": "Classes and the student logins created for them.",
    "/students": "Student records and their personal logins.",
    "/attendance": "Record who is present in your classes.",
    "/my-attendance": "Your attendance in each subject.",
    "/attendance-report": "Attendance percentage per student and subject.",
    "/marks": "Enter exam scores for your classes.",
    "/my-marks": "Your scores in every exam.",
    "/marks-report": "Average marks per student and subject.",
    "/notices": "Announcements from the administration.",
    "/password": "Choose a new password for your account.",
}


def nav_items():
    """(group, label, href, icon, description) for the signed-in role."""
    role = session.get("role")
    fid = escape(session.get("faculty_id") or "")
    sec = escape(session.get("section") or "")
    account = [("Account", "Notices", "/notices", "bell", "Announcements"),
               ("Account", "Change password", "/password", "key", "Update your password")]
    if role == "admin":
        return [
            ("Timetable", "Generate timetable", "/generate", "bolt", "Run the genetic algorithm"),
            ("Timetable", "Saved timetable", "/timetable", "calendar", "Every section's weekly grid"),
            ("Timetable", "Room utilisation", "/report", "chart", "How busy each room is"),
            ("Manage", "Rooms", "/rooms", "building", "Add or remove rooms"),
            ("Manage", "Courses", "/courses", "book", "Subjects and their teachers"),
            ("Manage", "Faculty", "/faculty-admin", "user", "Teachers and unavailable periods"),
            ("Manage", "Sections", "/sections", "users", "Classes and student logins"),
            ("Manage", "Students", "/students", "grad", "Student records and logins"),
            ("Reports", "Attendance report", "/attendance-report", "clipboard", "Attendance by section"),
            ("Reports", "Marks report", "/marks-report", "chart", "Marks by section"),
        ] + account
    if role == "faculty":
        return [
            ("Teaching", "My timetable", f"/faculty/{fid}", "calendar", "Your weekly classes"),
            ("Teaching", "Mark attendance", "/attendance", "check", "Record who is present"),
            ("Teaching", "Enter marks", "/marks", "edit", "Exam scores for your classes"),
            ("Reports", "Attendance report", "/attendance-report", "clipboard", "Attendance by section"),
            ("Reports", "Marks report", "/marks-report", "chart", "Marks by section"),
        ] + account
    return [
        ("Learning", "My timetable", f"/section/{sec}", "calendar", "Your class timetable"),
        ("Learning", "My attendance", "/my-attendance", "check", "Your attendance percentage"),
        ("Learning", "My marks", "/my-marks", "edit", "Your exam marks"),
    ] + account


def groups(items):
    out = {}
    for g, label, href, icon, desc in items:
        out.setdefault(g, []).append((label, href, icon, desc))
    return out


# ---------- small data helpers (every query is safe if a table is missing) ----------
def rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except sqlite3.Error:
        return []


def one(conn, sql, args=()):
    r = rows(conn, sql, args)
    return r[0] if r else None


def count(conn, table):
    r = one(conn, f"SELECT COUNT(*) FROM {table}")
    return r[0] if r else 0


def panel(title, sub, inner):
    s = f"<span class='s'>{sub}</span>" if sub else ""
    return (f"<div class='panel'><div class='panel-h'><span class='t'>{title}</span>{s}</div>"
            f"<div class='panel-b'>{inner}</div></div>")


def stat(icon, value, label):
    return (f"<div class='stat'><span class='ic'>{svg(icon)}</span><div>"
            f"<div class='v'>{value}</div><div class='l'>{label}</div></div></div>")


def bars(items):
    """items: [(label, fraction 0..1, right-hand text)]"""
    if not items:
        return "<div class='empty-s'>Nothing to show yet.</div>"
    html = ""
    for label, frac, text in items:
        w = max(0, min(100, frac * 100))
        html += (f"<div class='brow'><span class='lb' title='{escape(label)}'>{escape(label)}</span>"
                 f"<div class='track'><div class='fill' style='width:{w:.0f}%'></div></div>"
                 f"<span class='vl'>{escape(text)}</span></div>")
    return html


def schedule(items):
    """items: [(slot, title, meta)]"""
    if not items:
        return "<div class='empty-s'>No classes today.</div>"
    return "".join(
        f"<div class='sched'><span class='per'>P{slot + 1}</span><div><div class='t'>{escape(t)}</div>"
        f"<div class='m'>{escape(m)}</div></div></div>" for slot, t, m in items)


def notice_list(conn, role):
    if role == "admin":
        data = rows(conn, "SELECT title, posted_on, audience FROM notices ORDER BY id DESC LIMIT 4")
    else:
        data = rows(conn, "SELECT title, posted_on, audience FROM notices "
                          "WHERE audience IN ('all', ?) ORDER BY id DESC LIMIT 4", (role,))
    if not data:
        return "<div class='empty-s'>No notices yet.</div>"
    return "".join(f"<div class='note-i'><div class='t'>{escape(t)}</div>"
                   f"<div class='m'>{escape(d)} &middot; for {escape(a)}</div></div>" for t, d, a in data)


def shortcuts():
    html = ""
    for g, items in groups(nav_items()).items():
        html += f"<div class='gl'>{g}</div><div class='cards'>"
        for label, href, icon, desc in items:
            html += (f"<a class='card' href='{href}'><span class='ic'>{svg(icon)}</span>"
                     f"<span><span class='t'>{label}</span><span class='d'>{desc}</span></span></a>")
        html += "</div>"
    return html


def pct_text(n, d):
    return f"{n / d * 100:.0f}%" if d else "\u2014"


def dashboard():
    user = escape(session.get("user", ""))
    role = session.get("role", "")
    hour = datetime.now().hour
    hello = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    today = datetime.now().strftime("%a")
    conn = sqlite3.connect("college.db")
    try:
        actions = ""
        body = ""
        if role == "admin":
            actions = (f"<a class='btn' href='/generate' onclick=\"return confirm('Generate a new "
                       f"timetable and replace the saved one?')\">{svg('bolt')}Generate timetable</a>")
            scheduled = count(conn, "timetable_entries")
            body += "<div class='stats'>" + "".join([
                stat("building", count(conn, "rooms"), "Rooms"),
                stat("user", count(conn, "faculty"), "Teachers"),
                stat("users", count(conn, "sections"), "Sections"),
                stat("grad", count(conn, "students"), "Students"),
                stat("calendar", scheduled, "Classes scheduled")]) + "</div>"
            used = dict(rows(conn, "SELECT room, COUNT(*) FROM timetable_entries GROUP BY room"))
            room_bars = [(n, used.get(n, 0) / 30, pct_text(used.get(n, 0), 30))
                         for n, _t in rows(conn, "SELECT name, type FROM rooms ORDER BY name")]
            sec_rows = rows(conn, "SELECT section, COUNT(*) FROM timetable_entries GROUP BY section ORDER BY section")
            top = max([c for _s, c in sec_rows] or [1])
            sec_bars = [(s, c / top, f"{c} classes") for s, c in sec_rows]
            if scheduled:
                body += ("<div class='grid2'>" + panel("Room utilisation", "of 30 weekly slots", bars(room_bars))
                         + panel("Classes per section", "this week", bars(sec_bars)) + "</div>")
            else:
                body += ("<div style='margin-top:16px'>" + panel(
                    "No timetable yet", "",
                    "<p class='desc' style='margin:0 0 14px'>Generate the first timetable to see room "
                    "utilisation and class counts here.</p>"
                    f"<a class='btn' href='/generate'>{svg('bolt')}Generate timetable</a>") + "</div>")
            body += "<div style='margin-top:16px'>" + panel("Recent notices", "", notice_list(conn, role)) + "</div>"
        elif role == "faculty":
            fid = session.get("faculty_id") or ""
            todays = rows(conn, "SELECT slot, subject, section, room FROM timetable_entries "
                                "WHERE faculty_id=? AND day=? ORDER BY slot", (fid, today))
            week = one(conn, "SELECT COUNT(*) FROM timetable_entries WHERE faculty_id=?", (fid,))
            courses = one(conn, "SELECT COUNT(*) FROM courses WHERE faculty_id=?", (fid,))
            body += "<div class='stats'>" + "".join([
                stat("clock", len(todays), "Classes today"),
                stat("calendar", week[0] if week else 0, "Classes this week"),
                stat("book", courses[0] if courses else 0, "Courses you teach")]) + "</div>"
            sched = schedule([(s, sub, f"{sec} \u00b7 {room}") for s, sub, sec, room in todays])
            body += ("<div class='grid2'>" + panel("Today's classes", datetime.now().strftime("%A"), sched)
                     + panel("Notices", "", notice_list(conn, role)) + "</div>")
        else:
            section = session.get("section") or ""
            roll = (session.get("user") or "").upper()
            todays = rows(conn, "SELECT slot, subject, faculty_id, room FROM timetable_entries "
                                "WHERE section=? AND day=? ORDER BY slot", (section, today))
            att = one(conn, "SELECT COUNT(*), COALESCE(SUM(status='P'),0) FROM attendance WHERE roll=?", (roll,))
            mk = one(conn, "SELECT COALESCE(SUM(score),0), COALESCE(SUM(max_score),0) FROM marks WHERE roll=?", (roll,))
            body += "<div class='stats'>" + "".join([
                stat("clock", len(todays), "Classes today"),
                stat("check", pct_text(att[1], att[0]) if att else "\u2014", "Overall attendance"),
                stat("edit", pct_text(mk[0], mk[1]) if mk else "\u2014", "Overall marks")]) + "</div>"
            sched = schedule([(s, sub, f"{fac} \u00b7 {room}") for s, sub, fac, room in todays])
            body += ("<div class='grid2'>" + panel("Today's classes", datetime.now().strftime("%A"), sched)
                     + panel("Notices", "", notice_list(conn, role)) + "</div>")
    finally:
        conn.close()
    head = (f"<div class='pagehead'><div><div class='crumbs'>Dashboard</div>"
            f"<h1>{hello}, {user}</h1><p class='desc'>Here is your overview for today.</p></div>"
            f"<div class='actions'>{actions}</div></div>")
    return head + body + shortcuts()


def page_header(title_html, path):
    plain = re.sub(r"<[^>]+>", "", title_html)
    desc = DESC.get(path, "")
    if path.startswith("/faculty/"):
        desc = "A teacher's weekly classes."
    elif path.startswith("/section/"):
        desc = "A section's weekly classes."
    actions = ""
    if path == "/timetable" and session.get("role") == "admin":
        actions += (f"<a class='btn ghost' href='/generate' onclick=\"return confirm('Replace the saved "
                    f"timetable with a new one?')\">{svg('bolt')}Regenerate</a>")
    if path == "/timetable" or path.startswith("/faculty/") or path.startswith("/section/"):
        actions += f"<button class='btn' data-print>{svg('print')}Print</button>"
    d = f"<p class='desc'>{desc}</p>" if desc else ""
    return (f"<div class='pagehead'><div><div class='crumbs'>Dashboard<span>/</span>{escape(plain)}</div>"
            f"<h1>{title_html}</h1>{d}</div><div class='actions'>{actions}</div></div>")


def sidebar():
    user = escape(session.get("user", ""))
    role = escape(session.get("role", ""))
    html = (f"<aside class='side'><div class='logo'><span class='mark'>{svg('calendar')}</span>"
            "College Timetable</div><nav>")
    cls = " class='on'" if request.path == "/" else ""
    html += f"<a href='/'{cls}>{svg('home')}Dashboard</a>"
    for g, items in groups(nav_items()).items():
        html += f"<div class='navlabel'>{g}</div>"
        for label, href, icon, _ in items:
            cls = " class='on'" if request.path == href else ""
            html += f"<a href='{href}'{cls}>{svg(icon)}{label}</a>"
    html += (f"</nav><div class='me'><span class='av'>{user[:1]}</span>"
             f"<div><div class='n'>{user}</div><div class='r'>{role}</div></div>"
             f"<a href='/logout' title='Log out'>{svg('logout')}</a></div></aside>")
    return html


def login_page(body):
    feats = [("sparkle", "Clash-free timetables from a genetic algorithm"),
             ("shield", "Separate logins for admin, teachers and students"),
             ("check", "Attendance and marks in one place")]
    fh = "".join(f"<div>{svg(i)}{t}</div>" for i, t in feats)
    pattern = ["a", "", "b", "", "c", "", "", "d", "", "a", "", "e", "c", "", "", "b", "", "d",
               "", "e", "", "a", "", "b"]
    mock = "".join(f"<i class='{c}'></i>" if c else "<i></i>" for c in pattern)
    return ("<div class='auth'><section class='authside'>"
            f"<div class='logo'><span class='mark'>{svg('calendar')}</span>College Timetable</div>"
            "<div><h2>Plan the week.<br>Teach the class.</h2>"
            "<p class='lead'>Timetables, attendance and marks for your whole college, in one place.</p>"
            f"<div class='feat'>{fh}</div><div class='mock'>{mock}</div></div>"
            "<div style='font-size:12.5px;opacity:.6'>College Timetable System</div></section>"
            f"<section class='authform'><div class='formcard'>{body}"
            "<div class='foot'>Need access? Ask your administrator.</div></div></section></div>")


@bp.route("/style.css")
def style():
    return Response(CSS, mimetype="text/css")


@bp.after_app_request
def layout(resp):
    if (resp.mimetype != "text/html" or resp.direct_passthrough
            or resp.status_code in (301, 302, 303, 307, 308)):
        return resp
    body = resp.get_data(as_text=True)
    if body.lstrip().lower().startswith("<!doctype"):
        return resp   # already a full page

    body = re.sub(r"<style>.*?</style>", "", body, flags=re.S)   # drop the old per-page styles
    body = body.replace("<p><a href='/'>Home</a></p>", "")

    if "user" in session:
        if request.path == "/" and resp.status_code == 200:
            body = dashboard()
        else:
            m = re.search(r"<h1>(.*?)</h1>", body, flags=re.S)
            if m:
                body = body.replace(m.group(0), page_header(m.group(1), request.path), 1)
            if resp.status_code == 403:
                body += f"<p><a class='btn' href='/'>{svg('home')}Back to dashboard</a></p>"
        today = datetime.now().strftime("%A, %d %B %Y")
        inner = (f"<div class='shell'>{sidebar()}<div class='main'><header class='bar'>"
                 f"<button class='iconbtn' id='menu' aria-label='Menu'>{svg('menu')}</button>"
                 f"<span class='date'>{today}</span>"
                 f"<button class='iconbtn' id='theme' aria-label='Toggle dark mode'>{svg('moon')}</button>"
                 f"</header><main class='content'>{body}</main></div></div>")
    else:
        body = body.replace("<h1>Login</h1>",
                            "<h1>Welcome back</h1><p class='hint'>Sign in to your account.</p>")
        inner = login_page(body)

    page = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<meta name='color-scheme' content='light dark'>"
            "<title>College Timetable System</title>"
            "<link rel='preconnect' href='https://fonts.googleapis.com'>"
            "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap'>"
            f"<link rel='stylesheet' href='/style.css?v=4'>{HEAD_JS}</head>"
            f"<body>{inner}{JS}</body></html>")
    resp.set_data(page)
    return resp