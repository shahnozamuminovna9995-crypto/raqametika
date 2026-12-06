const C='re-1796552844';const F=["./", "app.css", "app.js", "bridge.js", "charts.js", "diagrams.js", "dict.js", "i18n.js", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "manifest.webmanifest", "pages_admin.js", "pages_fantest.js", "pages_oqituvchi.js", "pages_rahbariyat.js", "pages_sorovnoma.js", "pages_talaba.js", "pages_umumiy.js", "pybundle.json", "pyodide-lock.json", "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide.mjs", "python_stdlib.zip", "worker.js"];
const IMM=/pyodide|python_stdlib|icon-/;
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||u.pathname.includes('/video/'))return;
if(IMM.test(u.pathname)){e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request)));return;}
/* dastur fayllari: avval internetdan (yangi versiya darhol ko'rinadi), internet bo'lmasa – saqlangan nusxadan */
e.respondWith(fetch(e.request,{cache:'no-cache'}).then(r=>{if(r.ok){const c2=r.clone();caches.open(C).then(c=>c.put(e.request,c2));}return r;})
.catch(()=>caches.match(e.request,{ignoreSearch:true})))});
