const C='re-6e050dec6a';const F=["./", "app.css", "app.js", "bridge.js", "charts.js", "diagrams.js", "dict.js", "i18n.js", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "manifest.webmanifest", "pages_admin.js", "pages_fantest.js", "pages_oqituvchi.js", "pages_rahbariyat.js", "pages_talaba.js", "pages_umumiy.js", "pybundle.json", "pyodide-lock.json", "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide.mjs", "python_stdlib.zip", "worker.js"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request)))});
