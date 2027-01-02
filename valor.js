// Pestaña «Apuestas»: señales de valor (valor.py las deja en valor.json), comprobador de cuotas y registro propio. Nunca apuesta.
{const G='quiniela_valor';let V=null,leido='',elegido='',R={imp:1,log:[]};
 try{Object.assign(R,JSON.parse(localStorage.getItem(G))||{})}catch(e){}
 const guarda=()=>{try{localStorage.setItem(G,JSON.stringify(R))}catch(e){msg('No se ha podido guardar el registro en este móvil.')}};
 const esc=s=>String(s).replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`),dec=v=>v.toFixed(2).replace('.',','),sg=v=>(v>0?'+':'')+dec(v).replace(/,00$/,'');
 const cuando=s=>new Date(s).toLocaleString('es-ES',{weekday:'short',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Madrid'});
 const MER={'1x2':['1','X','2'],ou:['Más de 2,5','Menos de 2,5']},queda=x=>Date.parse(x.inicio)>Date.now();
 const signo=(x,m,k)=>m=='ou'?MER.ou[k]+' goles':['Gana '+x.l,'Empate','Gana '+x.v][k];
 const partido=id=>V.partidos.find(x=>x.id==id);
 const senales=()=>V.partidos.filter(queda).flatMap(x=>Object.entries(x.m).flatMap(([m,l])=>l.map((s,k)=>({x,m,k,s})).filter(y=>y.s.senal)));
 // una casilla para la cuota que ve en su casa: dice si llega a la mínima y deja apuntarla
 const casilla=(ref,min,tipo='',libre)=>`<div class="r"><input inputmode="decimal" data-v="${ref}" data-min="${min}" ${libre?'data-libre="1"':''} placeholder="Tu cuota" aria-label="Cuota que te paga tu casa"><button data-va="${ref}" data-tipo="${tipo}" disabled>Apuntar</button></div><div class="mu" data-vd="${ref}">${libre?'Escribe lo que te pagan para apuntarla.':`Apuesta solo si te pagan <b>${dec(min)}</b> o más.`}</div>`;
 function tarjetas(){const l=senales();if(!l.length)return '<div class="c"><b>Hoy no hay ninguna señal</b><p class="mu">No es un fallo: si nada paga más de lo que vale, lo mejor es no apostar.</p></div>';
  return l.map(({x,m,k,s})=>`<div class="c"><small>${esc(x.liga)} · ${cuando(x.inicio)}</small><div><b>${esc(x.l)} - ${esc(x.v)}</b></div><div class="vs">${esc(signo(x,m,k))}</div>
   <div class="mu">Probabilidad ${pc(s.p)} · mínima <b>${dec(s.min)}</b></div><div>La pagan:</div><ul>${(s.casas||[[s.casa,s.mejor]]).map(([c,v])=>`<li>${esc(c)}: <b>${dec(v)}</b></li>`).join('')}</ul>${!s.casas&&s.pagan>1?`<div class="mu">Y ${s.pagan-1} más; la lista completa sale en la próxima lectura.</div>`:''}${casilla(`${x.id}|${m}|${k}`,s.min)}</div>`).join('')}
 // combinadas: las de señales (doble y triple, partidos distintos) y la del día, marcadas aparte
 const ref=l=>l.map(y=>`${y.x.id}|${y.m}|${y.k}`).join('+'),eti=(t,dia)=>`<div class="eti"><span${dia?' class="dia"':''}>${t}</span></div>`,filas=(l,f)=>`<ul>${l.map(y=>`<li>${esc(y.x.l)} - ${esc(y.x.v)}: <b>${esc(signo(y.x,y.m,y.k))}</b> <span class="mu">${f(y)}</span></li>`).join('')}</ul>`;
 function deSenales(){const usados=new Set(),l=senales().sort((a,b)=>b.s.p-a.s.p).filter(y=>!usados.has(y.x.id)&&usados.add(y.x.id)).slice(0,3);
  if(l.length<2)return `<div class="c">${eti('DE SEÑALES')}<p class="mu">Ahora no hay: hacen falta señales en dos partidos distintos.</p></div>`;
  return l.slice(1).map((_,n)=>{const c=l.slice(0,n+2),p=c.reduce((t,y)=>t*y.s.p,1),min=Math.ceil(100*c.reduce((t,y)=>t*y.s.min,1)-1e-7)/100;
   return `<div class="c">${eti('DE SEÑALES')}<b>${n?'Triple':'Doble'}</b>${filas(c,y=>`(mín. ${dec(y.s.min)})`)}<p class="mu">Se acierta unas ${Math.round(100*p)} de cada 100 veces. Juégala solo si <b>cada</b> selección llega a su mínima en la misma casa.</p>${casilla(ref(c),min,'Señales')}</div>`}).join('')}
 function delDia(){const l=(V.dia||[]).map(d=>({x:partido(d.id),m:d.m,k:d.k,p:d.p})).filter(y=>y.x);
  const vale=l.length==3&&l.every(y=>queda(y.x));if(!vale)return `<div class="c">${eti('DEL DÍA · POR DIVERSIÓN',1)}<p class="mu">La siguiente sale con la próxima lectura de cuotas, hacia las 15:00.</p></div>`;
  const p=l.reduce((t,y)=>t*y.p,1);
  return `<div class="c">${eti('DEL DÍA · POR DIVERSIÓN',1)}<b>Triple con lo más probable</b>${filas(l,y=>`${pc(y.p)} · ${cuando(y.x.inicio)}`)}<p class="mu">Se acierta unas ${Math.round(100*p)} de cada 100 veces. <b>No es una señal:</b> lo normal a la larga es perder. Para pagar justo tendría que dar ${dec(1/p)}; tu casa suele dar menos.</p>${casilla(ref(l),1.01,'Del día',true)}</div>`}
 const combi=()=>'<h2>Combinadas</h2>'+deSenales()+delDia();
 function comprobador(){const l=V.partidos.filter(queda);if(!l.length)return '';
  return `<div class="c"><b>Comprueba la cuota de tu casa</b><p class="mu">Elige el partido y escribe lo que te pagan. Hay ${l.length} de los próximos días.</p><select id="vsel" aria-label="Partido"><option value="">Elige un partido…</option>${[...new Set(l.map(x=>x.liga))].map(g=>`<optgroup label="${esc(g)}">${l.filter(x=>x.liga==g).map(x=>`<option value="${esc(x.id)}" ${x.id==elegido?'selected':''}>${esc(x.l)} - ${esc(x.v)}</option>`).join('')}</optgroup>`).join('')}</select><div id="vpar"></div></div>`}
 function ver(id){elegido=id;const x=partido(id);$('vpar').innerHTML=x?`<p class="mu">${cuando(x.inicio)}</p>`+Object.entries(x.m).flatMap(([m,l])=>l.map((s,k)=>`<div class="vf"><b>${esc(signo(x,m,k))}</b> <span class="mu">${pc(s.p)}${s.p<.25?' · poco probable':''}</span>${casilla(`${x.id}|${m}|${k}`,s.min)}</div>`)).join(''):''}
 // resultado de una apuesta apuntada: true, false o null si falta algún partido
 function acierto(a){let todo=true;for(const t of a.legs){const r=V.resultados[t.id];if(!r)todo=false;else if(r[t.m]!=t.k)return false}return todo?true:null}
 function registro(){const L=R.log.map((a,i)=>({a,i,g:acierto(a)})),fin=L.filter(y=>y.g!==null),saldo=l=>l.reduce((t,y)=>t+(y.g?y.a.imp*(y.a.o-1):-y.a.imp),0),real=fin.filter(y=>y.a.real),sin=fin.filter(y=>!y.a.real);
  const linea=l=>l.length?`${l.filter(y=>y.g).length} acertadas de ${l.length} · <b>${sg(saldo(l))} €</b>`:'todavía sin resultados';
  return `<details class="c inf" ${R.log.length?'open':''}><summary>Mi registro <span>${R.log.length} apuntada${R.log.length==1?'':'s'}</span></summary><div><p>Sin dinero: ${linea(sin)}<br>Con dinero: ${linea(real)}</p>
   <div class="r"><span class="l">Importe</span><input id="vimp" inputmode="decimal" value="${String(R.imp).replace('.',',')}"><button id="vreal" aria-pressed="${!!R.real}">${R.real?'Con dinero':'Sin dinero'}</button></div>
   ${L.slice().reverse().map(({a,i,g})=>`<div class="vf"><b>${g===null?'⏳':g?'✅':'❌'}</b> ${a.tipo?`<b>${a.tipo=='Del día'?'Del día':'Combinada de señales'}:</b> `:''}${a.legs.map(t=>esc(t.txt)).join(' + ')}<br><span class="mu">cuota ${dec(a.o)} · ${dec(a.imp)} €${a.real?'':' (sin dinero)'}</span> <button data-vb="${i}">Borrar</button></div>`).join('')}
   <p class="mu">Se guarda solo en este móvil. Los resultados llegan uno o dos días después del partido.</p></div></details>`}
 function marcha(){const r=V.resumen,n=r.con_clv||0,c=100*(r.clv||0),e=r.clv_error==null?null:100*r.clv_error;
  const veredicto=n<30?`Es pronto: van ${n} señales medidas y hacen falta al menos 30 para empezar a decir algo, mejor 100.`:c-e>0?'Buena señal: el mercado suele acabar dando la razón a la app. No garantiza ganar.':c+e<0?'Mala señal: el mercado suele moverse en contra. Mejor no jugarlas con dinero.':'Todavía no se distingue de la suerte.';
  return `<details class="c inf"><summary>¿Van bien las señales? <span>${n<30?`Aún no se sabe · ${n} de 30 medidas`:`${sg(c)} % ± ${dec(e)} en ${n} señales`}</span></summary><div>
   <p>Poco antes de cada partido con señal se vuelven a leer las cuotas. Si la mínima sigue siendo buena, la señal valía.</p>${n>1?`<p>Ventaja media: <b>${sg(c)} %</b> ± ${dec(e)}.</p>`:''}<p>${veredicto}</p>
   <p class="mu">${r.resueltas?`Aciertos: ${r.aciertos} de ${r.resueltas}. Con 1 unidad en cada una, a la mínima: ${sg(r.balance)} unidades. `:''}El dinero ganado o perdido engaña mucho tiempo: con 300 apuestas, la suerte aún mueve el resultado unos 15 puntos arriba o abajo.</p></div></details>`}
 const historico=`<details class="c inf"><summary>¿Funciona? <span>La prueba con temporadas pasadas</span></summary><div><p>Quién gana (1X2) en LaLiga, Premier, Bundesliga y Ligue 1, con estas mismas reglas:</p>
  <table><tr><th>Cuota usada</th><th>Apuestas</th><th>Rinde</th></tr><tr><td>La mejor de varias, 2012-19</td><td>2.656</td><td>+8 % ± 5</td></tr><tr><td>La mejor de varias, 2019-26</td><td>1.407</td><td>+4 % ± 7</td></tr><tr><td>Bet365 sola, 2019-26</td><td>16</td><td>muy pocas</td></tr><tr><td>Bwin sola, 2019-26</td><td>24</td><td>muy pocas</td></tr></table>
  <p>El «±» es el margen de error. Antes de 2019 había ganancia; desde entonces ya no se distingue de la suerte: <b>no está demostrado que hoy se gane dinero</b>.</p>
  <p><b>Con una sola casa casi nunca hay apuesta:</b> 2 o 3 por temporada en esas dos. Con la mejor de varias eran unas 150 en las últimas temporadas completas.</p>
  <p>Son cuotas que quizá no habrías podido coger, así que lo real suele ser peor. Los goles no están en la tabla.</p>
  <a href="https://github.com/NaramSin24/Quiniela/blob/main/estudio.py">Cómo se calcula</a></div></details>`;
 function pinta(){const c=$('valor');if(!V){c.innerHTML='<div class="c mu">Cargando…</div>';return}
  const aviso={sin_clave:'Falta la clave gratuita de The Odds API en GitHub (secreto <b>ODDS_API_KEY</b>).',sin_creditos:'Se han agotado los créditos gratuitos de este mes. Las cuotas que ves son las últimas leídas.',pendiente:'Todavía no se ha hecho la primera lectura de cuotas.'}[V.estado];
  c.innerHTML=`<p class="mu">${V.estado=='ok'&&V.generado?`${Date.now()-Date.parse(V.generado)>30*36e5?'<b class="ba">Las cuotas llevan más de un día sin leerse.</b> ':''}Cuotas leídas el ${cuando(V.generado)}. Las casas que se nombran son pistas, a veces de su web de otro país: comprueba siempre la cuota en la tuya.`:''}</p>${aviso?`<div class="c">${aviso}</div>`:''}${V.estado=='sin_clave'||V.estado=='pendiente'?'':comprobador()+'<h2>Señales de hoy</h2>'+tarjetas()+combi()}${registro()}${marcha()}${historico}<p class="mu">Una señal sale cuando una cuota es buena según Pinnacle y también según la media de las demás casas. +18. Lo normal al apostar es perder dinero. Juega solo lo que no te importe perder y no subas la apuesta para recuperar. Ayuda gratuita: FEJAR, 900 200 225.</p>`;if($('vsel')&&partido(elegido))ver(elegido)}
 async function cargar(){try{const r=await fetch('valor.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)throw 0;const t=await r.text();if(t==leido)return;V=JSON.parse(t);leido=t}catch(e){V=V||{estado:'pendiente',partidos:[]}}V.resultados=V.resultados||{};V.resumen=V.resumen||{senales:0,resueltas:0};pinta()}
 function pestana(ap){document.body.classList.toggle('ap',ap);document.querySelector('h1').textContent=ap?'Apuestas':'Quiniela';$('t-q').setAttribute('aria-pressed',!ap);$('t-a').setAttribute('aria-pressed',ap);$('valor').hidden=!ap;if(ap){pinta();cargar()}}
 $('t-q').onclick=()=>{history.replaceState(null,'',location.pathname+location.search);pestana(false)};$('t-a').onclick=()=>{history.replaceState(null,'','#apuestas');pestana(true)};
 const numero=v=>/^\d+([.,]\d+)?$/.test(v.trim())?num(v):NaN;
 $('valor').addEventListener('input',ev=>{const t=ev.target,d=t.dataset;if(t.id=='vimp'){const v=numero(t.value);if(v>0){R.imp=v;guarda()}return}if(!d.v)return;
  const o=numero(t.value),min=+d.min,ok=o>=min&&o<1000,caja=t.closest('.r').parentNode,di=caja.querySelector(`[data-vd="${d.v}"]`);caja.querySelector(`[data-va="${d.v}"]`).disabled=!ok;
  if(d.libre)return;di.innerHTML=!(o>1)?`Apuesta solo si te pagan <b>${dec(min)}</b> o más.`:ok?`<b class="al">Llega.</b> Pagan ${dec(o)} y la mínima es ${dec(min)}.`:`<b class="ba">No llega.</b> La mínima es ${dec(min)}: mejor no.`});
 $('valor').addEventListener('change',ev=>{if(ev.target.id=='vsel')ver(ev.target.value)});
 $('valor').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;const d=b.dataset;
  if(d.va){const tipo=d.tipo,i=b.parentNode.querySelector('input'),o=numero(i.value);if(!(o>=+i.dataset.min))return;
   const legs=d.va.split('+').map(r=>{const[id,m,k]=r.split('|'),x=partido(id);return{id,m,k:+k,txt:`${x.l} - ${x.v}: ${signo(x,m,+k)}`,inicio:x.inicio}});
   if(!legs.every(queda)){msg('Ese partido ya ha empezado.');return}R.log.push({legs,tipo,o,imp:R.imp,real:!!R.real,t:Date.now()});guarda();pinta();msg('Apuntada en tu registro.')}
  else if(b.id=='vreal'){R.real=!R.real;guarda();pinta()}
  else if(d.vb){if(b.textContent!='¿Seguro?'){b.textContent='¿Seguro?';return}R.log.splice(+d.vb,1);guarda();pinta()}});
 addEventListener('hashchange',()=>pestana(location.hash=='#apuestas'));
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!$('valor').hidden&&!$('valor').contains(document.activeElement))cargar()});
 pestana(location.hash=='#apuestas')}
