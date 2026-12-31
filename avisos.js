// Avisos en el móvil. El iPhone da una dirección a la que mandarlos. La app la cifra, porque el repositorio es público, y se la pasa al flujo
// «Avisos» de GitHub, que la guarda y los envía (avisos.py). El código para GitHub son dos claves privadas: la que firma y la que descifra
const AV='quiniela_avisos',enApp=navigator.standalone||matchMedia('(display-mode: standalone)').matches;
let av={};try{av=JSON.parse(localStorage.getItem(AV))||{}}catch(e){}
const avGuarda=x=>{av=x;try{localStorage.setItem(AV,JSON.stringify(x))}catch(e){}},avHay=()=>'serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window;
const a64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=/g,''),de64=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const EC={name:'ECDH',namedCurve:'P-256'},cr=crypto.subtle,par=()=>cr.generateKey(EC,true,['deriveBits']),pub=async k=>new Uint8Array(await cr.exportKey('raw',k.publicKey));
async function avCifrar(x,para){const k=await par(),yo=await pub(k),t=s=>new TextEncoder().encode(s);
 const z=await cr.deriveBits({name:'ECDH',public:await cr.importKey('raw',de64(para),EC,false,[])},k.privateKey,256);
 const c=await cr.deriveKey({name:'HKDF',hash:'SHA-256',salt:yo,info:t('quiniela avisos')},await cr.importKey('raw',z,'HKDF',false,['deriveKey']),{name:'AES-GCM',length:256},false,['encrypt']);
 return a64([...yo,...new Uint8Array(await cr.encrypt({name:'AES-GCM',iv:new Uint8Array(12)},c,t(JSON.stringify(x))))])}
const avTiene=async()=>{const r=await navigator.serviceWorker.getRegistration();return r?r.pushManager.getSubscription():null};
async function avPedir(){const r=await navigator.serviceWorker.register('sw.js');await navigator.serviceWorker.ready;
 const s=await r.pushManager.getSubscription();if(s)await s.unsubscribe();return r.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:de64(av.pub[0])})}
// Apunta este móvil en GitHub y, si se pide, manda un aviso de prueba. Devuelve qué ha fallado, o nada si ha ido bien
async function avMandar(s,prueba){const {p256dh,auth}=s.toJSON().keys,r=await lanzar('avisos.yml',{suscripcion:await avCifrar({id:av.id,endpoint:s.endpoint,p256dh,auth},av.pub[1]),...(prueba?{prueba:'1'}:{})});
 if(!r)return 'Está tardando. Si en unos minutos no te llega, vuelve a probar.';
 if(r.conclusion=='success'){avGuarda({id:av.id,pub:av.pub,fin:s.endpoint});return ''}
 const j=await (await fetch(REPO+`runs/${r.id}/jobs`,{headers:cab()})).json(),malo=j.jobs.flatMap(x=>x.steps).find(x=>x.conclusion=='failure');
 if(!malo||!malo.name.startsWith('Comprobar el código'))return `GitHub no ha podido enviarlo. <a href="${r.html_url}">Ver qué ha pasado</a>`;
 return av.priv?'GitHub no tiene este código. Repite los pasos 1 y 2 y vuelve a probar.':'El código guardado en GitHub ya no vale. <button data-av="otro">Crear otro</button>'}
const AVS={
 // el permiso se pide lo primero: si no es justo al tocar el botón, el iPhone no lo pregunta
 async activar(b,otro){if(!tok()){avPintar('Primero pega tu clave de GitHub aquí abajo y pulsa «Guardar». Luego vuelve a tocar «Activar avisos».');return}
  const p=await Notification.requestPermission();if(p!='granted'){avPintar('Sin tu permiso no se pueden enviar.');return}
  avPintar('Activando…');try{let c=otro?null:(await (await fetch('avisos.json?t='+Date.now(),{cache:'no-store'})).json()).clave,priv; // si GitHub ya tiene código, vale el mismo
   if(!c){const k=[await par(),await par()];c=[];priv=[];for(const x of k){c.push(a64(await pub(x)));priv.push((await cr.exportKey('jwk',x.privateKey)).d)}priv=priv.join('.')}
   avGuarda({id:av.id||[...crypto.getRandomValues(new Uint8Array(4))].map(x=>x.toString(16).padStart(2,'0')).join(''),pub:c,priv,otro});await avPedir();priv?avPintar():AVS.probar()}
  catch(e){avPintar('No se han podido activar. Inténtalo otra vez. <small>('+e.message+')</small>')}},
 otro:b=>AVS.activar(b,1),
 async probar(){if(!tok()){avPintar('Falta tu clave de GitHub. Pégala aquí abajo y vuelve a pulsar.');return}
  avPintar('Enviando. Tarda alrededor de un minuto; puedes salir de la app.');
  try{avPintar(await avMandar(await avTiene()||await avPedir(),1)||'El aviso de prueba ya ha salido.')}
  catch(e){avPintar(e.estado?`GitHub no ha aceptado tu clave (${e.estado}). Revísala aquí abajo.`:'Sin conexión. Inténtalo de nuevo.')}},
 async quitar(){const s=await avTiene();if(s)await s.unsubscribe();avGuarda({id:av.id});avPintar('Desactivados en este móvil.')},
 copiar:b=>avCopiar(b,av.priv),clave:b=>avCopiar(b,tok())};
const avCopiar=(b,t)=>navigator.clipboard.writeText(t).then(()=>{b.textContent='Copiado ✓'},()=>{b.outerHTML=`<input readonly value="${t}">`});
function avPintar(txt){const b=(a,t)=>`<button data-av="${a}">${t}</button>`,G='https://github.com/NaramSin24/Quiniela/settings/secrets/actions';let h;
 if(!avHay())h=!enApp?'<p>Solo funcionan si abres la app desde su icono de la pantalla de inicio.</p>'
  :`<p>Para tenerlos hay que volver a añadir la app a la pantalla de inicio:</p><ol>${tok()?`<li>Al borrarla se pierde tu clave de GitHub. ${b('clave','Copiar mi clave')}</li>`:''}<li>Borra el icono de la pantalla de inicio.</li><li>Abre <b>naramsin24.github.io/Quiniela</b> en Safari, pulsa Compartir y «Añadir a pantalla de inicio».</li><li>Ábrela, entra en ⚙︎, pega la clave y pulsa «Activar avisos».</li></ol>`;
 else if(Notification.permission=='denied')h='<p>Están bloqueados. Permítelos en Ajustes › Notificaciones › Quiniela y vuelve a entrar aquí.</p>';
 else if(av.fin)h=`<p>Activados en este móvil.</p><div class="r">${b('probar','Enviar uno de prueba')}${b('quitar','Desactivar')}</div>`;
 else if(av.priv)h=`<p>Falta guardar un código en GitHub. Solo se hace una vez.</p><ol><li>${b('copiar','Copiar el código')}</li><li>${av.otro?`Abre <a href="${G}">los secretos en GitHub</a>, pulsa el lápiz de <b>AVISOS</b>, pega el código y pulsa «Update secret».`:`Abre <a href="${G}/new">esta página de GitHub</a>. En «Name» escribe <b>AVISOS</b>, en «Secret» pega el código y pulsa «Add secret».`}</li><li>${b('probar','Enviarme un aviso de prueba')}</li></ol>`;
 else h=`<p class="mu">Te avisa cuando sale una jornada, la tarde antes de que cierre cuando hay resultados y cuando hay apuestas de valor.</p><div class="r">${b('activar','Activar avisos')}</div>`;
 $('avs').innerHTML='<b>Avisos en el móvil</b>'+h+(txt?`<p role="status">${txt}</p>`:'')}
$('avs').addEventListener('click',ev=>{const b=ev.target;if(b.dataset.av)AVS[b.dataset.av](b)});avPintar();
// El iPhone puede darlos de baja por su cuenta. Al abrir la app se mira y, si hace falta, se apunta otra vez
(async()=>{if(!av.fin||!avHay())return;let mal='';
 if(Notification.permission!='granted')mal='x';else try{const s=await avTiene();if(s&&s.endpoint==av.fin||!tok())return;mal=await avMandar(s||await avPedir())}catch(e){return}
 if(mal){avGuarda({id:av.id});avPintar();msg('Los avisos se han desactivado. Actívalos otra vez en ⚙︎.')}})();
