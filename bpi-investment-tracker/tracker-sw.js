const cacheName='bpi-pocket-install-v1';
const home=new URL('./BPI-Investment-Tracker.html',self.location).href;
self.addEventListener('install',e=>e.waitUntil(caches.open(cacheName).then(c=>c.addAll([home,'./tracker.webmanifest','./tracker-192.png','./tracker-512.png'])).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const u=new URL(e.request.url);
  if(u.origin!==self.location.origin||!u.href.startsWith(self.registration.scope))return;
  if(e.request.mode==='navigate'&&u.pathname===new URL(home).pathname){
    e.respondWith((async()=>{const c=await caches.open(cacheName);try{const r=await fetch(e.request);if(!r.ok)throw Error();await c.put(home,r.clone());return r}catch{return (await c.match(home))||Response.error()}})());return;
  }
  e.respondWith(caches.open(cacheName).then(async c=>(await c.match(e.request))||fetch(e.request)));
});