// Cache des aperçus et de l'index. Les photos marquées np=1 (à vérifier ou privées) ne sont jamais gardées.
const TH='vignettes-2',BIG='grandes-2',IDX='index-2',MAX={[TH]:15000,[BIG]:500};let puts=0;
addEventListener('install',e=>skipWaiting());addEventListener('activate',e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(![TH,BIG,IDX].includes(k))await caches.delete(k);await clients.claim()})()));
async function trim(){for(const n of[TH,BIG]){const c=await caches.open(n),k=await c.keys();await Promise.all(k.slice(0,Math.max(0,k.length-MAX[n])).map(x=>c.delete(x)))}}
addEventListener('fetch',e=>{const u=new URL(e.request.url),p=u.searchParams;if(e.request.method!=='GET'||u.pathname!=='/webapi/entry.cgi'||p.has('np'))return;
 let name,key;if(p.get('api')==='SYNO.FileStation.Thumb'){name=p.get('size')==='large'?BIG:TH;key='/_c/'+p.get('size')+'?p='+encodeURIComponent(p.get('path'))}
 else if(p.has('ver')){name=IDX;key='/_c/data?p='+encodeURIComponent(p.get('path'))+'&v='+p.get('ver')}else return;
 e.respondWith((async()=>{const c=await caches.open(name),h=await c.match(key);if(h)return h;const r=await fetch(e.request),t=r.headers.get('content-type')||'';
  const ok=r.ok&&(name===IDX&&!/\.bin$/.test(p.get('path'))?await r.clone().json().then(d=>d.success!==false,()=>false):name===IDX?!/json|html/.test(t):t.startsWith('image/'));
  if(ok){const copy=r.clone();e.waitUntil((async()=>{if(name===IDX)for(const k of await c.keys())if(new URL(k.url).searchParams.get('p')===p.get('path'))await c.delete(k);await c.put(key,copy);if(++puts%300===0)await trim()})().catch(()=>{}))}return r})())});
