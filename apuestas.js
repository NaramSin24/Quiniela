// Tipos de apuesta de La Quiniela. Índices de signo: 0=1, 1=X, 2=2
const PRECIO=.75,NSIM=20000;
function simular(P,s=12345){const rnd=()=>(s=(s*48271)%2147483647)/2147483647;
 return P.map(p=>{const a=new Uint8Array(NSIM);for(let n=0;n<NSIM;n++){const u=rnd();a[n]=u<p[0]?0:u<p[0]+p[1]?1:2}return a})}
const orden=p=>[0,1,2].sort((a,b)=>p[b]-p[a]);
const p14=(P,cols)=>cols.reduce((t,c)=>t+c.reduce((q,k,i)=>q*P[i][k],1),0);
function p10sim(sim,cols){let n10=0;for(let n=0;n<NSIM;n++){for(const c of cols){let h=0;for(let i=0;i<14;i++)h+=sim[i][n]==c[i];if(h>=10){n10++;break}}}return n10/NSIM}
function sencillas(P,sim,max,S){const fav=S.map(p=>orden(p)[0]),cand=[[]];
 for(let i=0;i<14;i++)for(const a of orden(S[i]).slice(1)){cand.push([[i,a]]);for(let j=i+1;j<14;j++)for(const b of orden(S[j]).slice(1))cand.push([[i,a],[j,b]])}
 const h0=new Uint8Array(NSIM);for(let i=0;i<14;i++)for(let n=0;n<NSIM;n++)h0[n]+=sim[i][n]==fav[i];
 const ya=new Uint8Array(NSIM),usados=new Set(),cols=[],out=[];let ganadas=0;
 const aciertos=(c,n)=>{let h=h0[n];for(const[i,k]of c)h+=(sim[i][n]==k)-(sim[i][n]==fav[i]);return h};
 while(cols.length<Math.min(8,max)){let best=null;
  cand.forEach((c,x)=>{if(usados.has(x))return;let g=0,cerca=0;
   if(!cols.length&&x){return}
   for(let n=0;n<NSIM;n++){if(ya[n])continue;const h=aciertos(c,n);if(h>=10)g++;else if(h==9)cerca++}
   const v=g+cerca*1e-4;if(!best||v>best.v)best={x,c,g,v}});
  usados.add(best.x);ganadas+=best.g;for(let n=0;n<NSIM;n++)if(aciertos(best.c,n)>=10)ya[n]=1;
  const col=[...fav];for(const[i,k]of best.c)col[i]=k;cols.push(col);
  if(cols.length>=2)out.push({id:'s'+cols.length,tipo:'Sencilla',nombre:cols.length+' columnas',n:cols.length,p10:ganadas/NSIM,p14:p14(P,cols),cols:cols.slice(),marca:fav.map(k=>[k])})}
 return out}
// Columnas a medida: las que, juntas, más a menudo llegan a 11 aciertos y, con la mitad de peso, cobran al menos lo jugado.
// Empiezan todas en el favorito y cada una se sustituye por su mejor vecina (uno o dos signos distintos) mientras aporte algo.
// Se buscan con una muestra propia: así la probabilidad que se enseña, calculada con otra, no sale inflada.
const MAXCOL=32,POR_BOLETO=8,META=11;
function aMedida(P,max,Q){const X=simular(P,54321),T=premios(X,Q),fav=P.map(p=>orden(p)[0]),cols=Array.from({length:Math.min(MAXCOL,max)},()=>[...fav]),coste=cols.length*PRECIO-.001;
 const llegan=new Uint8Array(NSIM),tot=new Float64Array(NSIM),h=new Uint8Array(NSIM),caso=new Int32Array(NSIM),vale=new Uint8Array(NSIM*5);
 const mov=[];for(let i=0;i<14;i++)for(const s of[1,2])mov.push({i,s,d:new Int8Array(NSIM)});
 const contar=(c,suma)=>{h.fill(0);for(let i=0;i<14;i++){const x=X[i],k=c[i];for(let n=0;n<NSIM;n++)h[n]+=x[n]==k}
  if(suma)for(let n=0;n<NSIM;n++){const a=h[n];if(a>=10){tot[n]+=suma*T[a][n];if(a>=META)llegan[n]+=suma}}};
 for(const c of cols)contar(c,1);
 for(let vuelta=0,cambia=true;cambia&&vuelta<12;vuelta++){cambia=false;
  for(const c of cols){contar(c,-1);
   for(;;){let L=0,mejor=0,cual=null;
    // vale: lo que valdría cada resultado si la columna tuviera entre 2 aciertos menos y 2 más; fuera los que no cambian
    for(let n=0;n<NSIM;n++){const a=h[n];if(a<8)continue;let k=L*5,igual=true;
     for(let d=-2;d<3;d++){const b=Math.min(14,a+d);vale[k+d+2]=(llegan[n]||b>=META?2:0)+(tot[n]+T[b][n]>=coste?1:0);if(vale[k+d+2]!=vale[k])igual=false}
     if(!igual){mejor+=vale[k+2];caso[L++]=n}}
    for(const{i,s,d}of mov){const x=X[i],a=c[i],b=(a+s)%3;for(let l=0;l<L;l++){const r=x[caso[l]];d[l]=(r==b)-(r==a)}}
    for(let p=0;p<28;p++){const A=mov[p].d;let g=0;for(let l=0,k=2;l<L;l++,k+=5)g+=vale[k+A[l]];if(g>mejor){mejor=g;cual=[p]}
     for(let q=(p|1)+1;q<28;q++){const B=mov[q].d;g=0;for(let l=0,k=2;l<L;l++,k+=5)g+=vale[k+A[l]+B[l]];if(g>mejor){mejor=g;cual=[p,q]}}}
    if(!cual)break;
    for(const p of cual){const m=mov[p];c[m.i]=(c[m.i]+m.s)%3}cambia=true;contar(c,0)}
   contar(c,1)}}
 const u=[...new Set(cols.map(c=>c.join('')))].sort().map(c=>[...c].map(Number)),b=Math.ceil(u.length/POR_BOLETO);
 return{id:'a',tipo:'A medida',nombre:`${u.length} columnas en ${b} boleto${b>1?'s':''}`,n:u.length,p14:p14(P,u),cols:u,marca:fav.map(k=>[k])}}
// Reparto en boletos de hasta 8 columnas, lo más iguales posible (cada boleto necesita al menos dos)
function boletos(cols){const b=Math.ceil(cols.length/POR_BOLETO),out=[];for(let i=0,a=0;i<b;i++){const z=a+Math.ceil((cols.length-a)/(b-i));out.push(cols.slice(a,z));a=z}return out}
// B = reparto que decide dónde van dobles y triples: P al acertar más; por valor (S) al buscar premio
const cob=(X,s)=>s.map((m,i)=>m.reduce((a,k)=>a+X[i][k],0));
function multiple(P,max,S,B=P){
 let st=new Map([['0,0',{v:0,d:0,t:0,s:[]}]]);
 for(let i=0;i<14;i++){const nx=new Map(),o=orden(S[i]);
  for(const e of st.values())for(let n=1;n<=3;n++){const d=e.d+(n==2),t=e.t+(n==3);if(2**d*3**t>Math.min(max,31104))continue;
   const s=o.slice(0,n),v=e.v+Math.log(s.reduce((q,k)=>q+B[i][k],0)),key=d+','+t;if(!nx.has(key)||v>nx.get(key).v)nx.set(key,{v,d,t,s:[...e.s,s]})}st=nx}
 const p10=(X,s)=>{let dp=[1];cob(X,s).forEach(q=>{const w=Array(dp.length+1).fill(0);dp.forEach((v,h)=>{w[h]+=v*(1-q);w[h+1]+=v*q});dp=w});return dp.slice(10).reduce((a,b)=>a+b,0)};
 const all=[...st.values()].filter(e=>2**e.d*3**e.t>=2).map(e=>({id:'m',tipo:'Múltiple',nombre:[e.d&&e.d+(e.d>1?' dobles':' doble'),e.t&&e.t+(e.t>1?' triples':' triple')].filter(Boolean).join(' y '),n:2**e.d*3**e.t,orden:p10(B,e.s),p10:p10(P,e.s),p14:cob(P,e.s).reduce((a,b)=>a*b,1),marca:e.s.map(s=>[...s].sort())}));
 all.sort((a,b)=>b.orden-a.orden||a.n-b.n);return all.slice(0,1)}
function reducidas(P,sim,max,RED,S,B=P){const top=B.map(p=>Math.max(...p));
 const dudosos=[...Array(14).keys()].sort((a,b)=>top[a]-top[b]),out=[];
 RED.forEach((r,x)=>{const n=r.c.length;if(n>max)return;
  const T=dudosos.slice(0,r.t).sort((a,b)=>a-b),D=dudosos.slice(r.t,r.t+r.d).sort((a,b)=>a-b);
  const par=D.map(i=>orden(S[i]).slice(0,2).sort());
  const cols=r.c.map(c=>{const col=S.map(p=>orden(p)[0]);T.forEach((i,j)=>col[i]=+c[j]);D.forEach((i,j)=>col[i]=par[j][+c[r.t+j]]);return col});
  const marca=P.map((p,i)=>T.includes(i)?[0,1,2]:D.includes(i)?par[D.indexOf(i)]:[orden(S[i])[0]]);
  out.push({id:'r'+x,tipo:'Reducida '+(x+1),nombre:[r.d&&r.d+' dobles',r.t&&r.t+' triples'].filter(Boolean).join(' y '),n,p10:p10sim(sim,cols),p14:p14(P,cols),marca,T,D,cols})});
 return out}
// Premios: cada categoría reparte un % de la recaudación entre los acertantes.
// Q = cómo apuesta la gente; recaudación típica de la temporada 2026-27.
// Si a una categoría le toca menos del mínimo por acertante, no se paga (1,50 € con 10 aciertos, 1 € en las demás).
const RECAUDA=1364000,REPARTO={10:.09,11:.075,12:.075,13:.075,14:.16},MINIMO={10:1.5,11:1,12:1,13:1,14:1};
// No toda la gente juega igual: un 62 % reparte algo más los signos y un 38 % va más a los favoritos ([parte, exponente]).
// Ajustado con los acertantes reales de 18 jornadas de 2026-27: el error baja un 30 % frente a suponer que todos juegan igual.
const GENTE=[[.62,.85],[.38,1.67]];
function premios(sim,Q){const T=Array.from({length:15},()=>new Float32Array(NSIM)),dp=new Float64Array(15),parte=new Float64Array(15),N=RECAUDA/PRECIO;
 const tipos=GENTE.map(([w,e])=>[w,Q.map(p=>{const a=p.map(v=>v**e),t=a[0]+a[1]+a[2];return a.map(v=>v/t)})]);
 for(let n=0;n<NSIM;n++){parte.fill(0);
  for(const[w,G]of tipos){dp.fill(0);dp[0]=1;
   for(let i=0;i<14;i++){const q=G[i][sim[i][n]];for(let h=i+1;h>0;h--)dp[h]=dp[h]*(1-q)+dp[h-1]*q;dp[0]*=1-q}
   for(let k=10;k<15;k++)parte[k]+=w*dp[k]}
  for(let k=10;k<15;k++){const v=RECAUDA*REPARTO[k]/(N*parte[k]+1);T[k][n]=v>=MINIMO[k]?v:0}}
 return T}
const comb=(()=>{const c=[[1]];for(let n=1;n<15;n++){c[n]=[1];for(let k=1;k<=n;k++)c[n][k]=c[n-1][k-1]+(c[n-1][k]||0)}return c})();
// Para cada resultado simulado: cuánto cobraría la apuesta y su mejor columna
function cobro(o,sim,T){const tot=new Float32Array(NSIM),mx=new Uint8Array(NSIM),cuenta=new Float64Array(15);
 for(let n=0;n<NSIM;n++){
  if(o.cols){for(const c of o.cols){let h=0;for(let i=0;i<14;i++)h+=sim[i][n]==c[i];if(h>mx[n])mx[n]=h;if(h>=10)tot[n]+=T[h][n]}}
  else{let f=0,d=0,y=0,t=0,x=0;o.marca.forEach((m,i)=>{const ok=m.includes(sim[i][n]);if(m.length==1)f+=ok;else if(m.length==2){d++;y+=ok}else{t++;x++}});
   mx[n]=f+y+x;cuenta.fill(0);
   for(let a=0;a<=y;a++)for(let b=0;b<=t;b++)cuenta[f+a+b]+=2**(d-y)*comb[y][a]*comb[t][b]*2**(t-b);
   for(let h=10;h<15;h++)tot[n]+=cuenta[h]*T[h][n]}}
 return{tot,mx}}
const mediana=a=>a.sort((x,y)=>x-y)[a.length>>1];
// modo 'mas' = acertar más; 'premio' = a contracorriente (necesita el % de la gente en Q)
function opciones(P,presupuesto,RED,gente,modo){const max=Math.max(2,Math.floor(presupuesto/PRECIO+1e-9)),sim=simular(P);
 const Q=P.map((p,i)=>{if(gente[i])return gente[i];const w=p.map(v=>v**1.5),t=w[0]+w[1]+w[2];return w.map(v=>v/t)});
 const S=modo=='premio'?P.map((p,i)=>p.map((v,k)=>v*Math.sqrt(v/Math.max(Q[i][k],.01)))):P;
 const B=modo=='premio'?S.map(p=>{const t=p[0]+p[1]+p[2];return p.map(v=>v/t)}):P;
 const sueltas=modo=='premio'?sencillas(P,sim,max,S).sort((a,b)=>b.p10-a.p10||a.n-b.n).slice(0,1):[aMedida(P,max,Q)];
 const l=[...sueltas,...multiple(P,max,S,B),...reducidas(P,sim,max,RED,S,B)],T=premios(sim,Q);
 for(const o of l){const{tot,mx}=cobro(o,sim,T),coste=o.n*PRECIO;let r=0,a10=0,a11=0;const por={10:[],11:[],12:[]};
  for(let n=0;n<NSIM;n++){if(tot[n]>=coste)r++;if(mx[n]>=10)a10++;if(mx[n]>=11)a11++;if(por[mx[n]])por[mx[n]].push(tot[n])}
  o.rec=r/NSIM;o.p10=o.p10??a10/NSIM;o.p11=a11/NSIM;o.premios=[10,11,12].map(k=>por[k].length?mediana(por[k]):0)}
 const tope=Math.max(...l.map(o=>o.p10));
 const rec=l.filter(o=>o.p10>=tope-.005).sort((a,b)=>a.n-b.n)[0];
 return{lista:l.sort((a,b)=>b.p10-a.p10),rec}}
