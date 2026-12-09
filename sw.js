// Eski oflayn nusxani o'chiradi va foydalanuvchini yangi onlayn manzilga yo'naltiradi
self.addEventListener('install',function(){self.skipWaiting()});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.map(function(n){return caches.delete(n)}))}).then(function(){return self.registration.unregister()}).then(function(){return self.clients.matchAll()}).then(function(cs){cs.forEach(function(c){c.navigate('https://raqametikanavoiy.pythonanywhere.com/')})}))});
