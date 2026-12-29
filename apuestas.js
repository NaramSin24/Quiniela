// Tipos de apuesta de La Quiniela. Índices de signo: 0=1, 1=X, 2=2
const PRECIO=.75,NSIM=20000;
function simular(P){let s=12345;const rnd=()=>(s=(s*48271)%2147483647)/2147483647;
 return P.map(p=>{const a=new Uint8Array(NSIM);for(let n=0;n<NSIM;n++){const u=rnd();a[n]=u<p[0]?0:u<p[0]+p[1]?1:2}return a})}
const orden=p=>[0,1,2].sort((a,b)=>p[b]-p[a]);
const p14=(P,cols)=>cols.reduce((t,c)=>t+c.reduce((q,k,i)=>q*P[i][k],1),0);
function p10sim(sim,cols){let n10=0;for(let n=0;n<NSIM;n++){for(const c of cols){let h=0;for(let i=0;i<14;i++)h+=sim[i][n]==c[i];if(h>=10){n10++;break}}}return n10/NSIM}
function sencillas(P,sim,max){const fav=P.map(p=>orden(p)[0]),cand=[[]];
 for(let i=0;i<14;i++)for(const a of orden(P[i]).slice(1)){cand.push([[i,a]]);for(let j=i+1;j<14;j++)for(const b of orden(P[j]).slice(1))cand.push([[i,a],[j,b]])}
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
function multiple(P,max){
 let st=new Map([['0,0',{v:0,d:0,t:0,s:[]}]]);
 for(const p of P){const nx=new Map(),o=orden(p);
  for(const e of st.values())for(let n=1;n<=3;n++){const d=e.d+(n==2),t=e.t+(n==3);if(2**d*3**t>Math.min(max,31104))continue;
   const s=o.slice(0,n),v=e.v+Math.log(s.reduce((q,k)=>q+p[k],0)),key=d+','+t;if(!nx.has(key)||v>nx.get(key).v)nx.set(key,{v,d,t,s:[...e.s,s]})}st=nx}
 const p10=s=>{let dp=[1];s.forEach((m,i)=>{const q=m.reduce((a,k)=>a+P[i][k],0),w=Array(dp.length+1).fill(0);dp.forEach((v,h)=>{w[h]+=v*(1-q);w[h+1]+=v*q});dp=w});return dp.slice(10).reduce((a,b)=>a+b,0)};
 const all=[...st.values()].filter(e=>2**e.d*3**e.t>=2).map(e=>({id:'m',tipo:'Múltiple',nombre:[e.d&&e.d+(e.d>1?' dobles':' doble'),e.t&&e.t+(e.t>1?' triples':' triple')].filter(Boolean).join(' y '),n:2**e.d*3**e.t,p10:p10(e.s),p14:Math.exp(e.v),marca:e.s.map(s=>[...s].sort())}));
 all.sort((a,b)=>b.p10-a.p10||a.n-b.n);return all.slice(0,1)}
function reducidas(P,sim,max,RED){const top=P.map(p=>Math.max(...p));
 const dudosos=[...Array(14).keys()].sort((a,b)=>top[a]-top[b]),out=[];
 RED.forEach((r,x)=>{const n=r.c.length;if(n>max)return;
  const T=dudosos.slice(0,r.t).sort((a,b)=>a-b),D=dudosos.slice(r.t,r.t+r.d).sort((a,b)=>a-b);
  const par=D.map(i=>orden(P[i]).slice(0,2).sort());
  const cols=r.c.map(c=>{const col=P.map(p=>orden(p)[0]);T.forEach((i,j)=>col[i]=+c[j]);D.forEach((i,j)=>col[i]=par[j][+c[r.t+j]]);return col});
  const marca=P.map((p,i)=>T.includes(i)?[0,1,2]:D.includes(i)?par[D.indexOf(i)]:[orden(p)[0]]);
  out.push({id:'r'+x,tipo:'Reducida '+(x+1),nombre:[r.d&&r.d+' dobles',r.t&&r.t+' triples'].filter(Boolean).join(' y '),n,p10:p10sim(sim,cols),p14:p14(P,cols),marca,T,D})});
 return out}
function opciones(P,presupuesto,RED){const max=Math.max(2,Math.floor(presupuesto/PRECIO+1e-9)),sim=simular(P);
 const s=sencillas(P,sim,max),mejorS=s.slice().sort((a,b)=>b.p10-a.p10||a.n-b.n).slice(0,1);
 const l=[...mejorS,...multiple(P,max),...reducidas(P,sim,max,RED)];
 const tope=Math.max(...l.map(o=>o.p10));
 const rec=l.filter(o=>o.p10>=tope-.005).sort((a,b)=>a.n-b.n)[0];
 return{lista:l.sort((a,b)=>b.p10-a.p10),rec}}
