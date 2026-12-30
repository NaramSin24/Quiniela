// Código QR para sellar la apuesta en la administración sin marcar el boleto. Todo se calcula en el móvil, sin conexión.
// Formato de los boletos digitales de La Quiniela, hasta 8 columnas por boleto: el pleno al 15 va en la primera.
const textoQR=(cols,pleno)=>'P=3;W=0;'+cols.map((c,i)=>`.${i+1}=${c.map(k=>'1X2'[k]).join('')}${i?'':':'+pleno.map(g=>'012M'[g]).join('-')}`).join('')+';';
// Por versión (tamaño), con corrección de errores media: [bytes de corrección por bloque, [bloques, bytes de datos], …]
const VQR={1:[10,[1,16]],2:[16,[1,28]],3:[26,[1,44]],4:[18,[2,32]],5:[24,[2,43]],6:[16,[4,27]],7:[18,[4,31]],8:[22,[2,38],[2,39]],9:[22,[3,36],[2,37]],10:[26,[4,43],[1,44]]};
function qr(texto){const b=[...new TextEncoder().encode(texto)],E=[],L=[];for(let i=0,x=1;i<255;i++){E[i]=x;L[x]=i;x=x<<1^(x>127?285:0)}
 const por=(a,c)=>a&&c?E[(L[a]+L[c])%255]:0;let v=0,cabe=0;
 while(b.length+(v>9?3:2)>cabe){if(++v>10)throw Error('No cabe en un código QR');cabe=VQR[v].slice(1).reduce((t,[n,d])=>t+n*d,0)}
 // datos: modo byte, longitud, texto y relleno
 const bits=[],pon=(x,n)=>{for(let i=n-1;i>=0;i--)bits.push(x>>i&1)};pon(4,4);pon(b.length,v>9?16:8);b.forEach(x=>pon(x,8));pon(0,Math.min(4,cabe*8-bits.length));while(bits.length%8)bits.push(0);
 const datos=[];for(let i=0;i<bits.length;i+=8)datos.push(parseInt(bits.slice(i,i+8).join(''),2));for(let i=0;datos.length<cabe;i++)datos.push(i%2?17:236);
 // corrección de errores (Reed-Solomon) y bloques intercalados
 const [n,...grupos]=VQR[v];let g=[1];for(let i=0;i<n;i++){const h=Array(g.length+1).fill(0);g.forEach((c,j)=>{h[j]^=c;h[j+1]^=por(c,E[i])});g=h}
 const B=[];let p=0;for(const[k,d]of grupos)for(let a=0;a<k;a++){const x=datos.slice(p,p+=d),r=[...x,...Array(n).fill(0)];for(let i=0;i<d;i++){const c=r[i];if(c)g.forEach((q,j)=>r[i+j]^=por(q,c))}B.push([x,r.slice(d)])}
 const fin=[];for(let i=0;i<Math.max(...B.map(x=>x[0].length));i++)B.forEach(x=>i<x[0].length&&fin.push(x[0][i]));for(let i=0;i<n;i++)B.forEach(x=>fin.push(x[1][i]));
 // dibujo: marcas de las esquinas, guías y datos en zigzag
 const N=17+4*v,M=Array.from({length:N},()=>Array(N).fill(0)),F=Array.from({length:N},()=>Array(N).fill(false)),s=(y,x,c)=>{if(y>=0&&x>=0&&y<N&&x<N){M[y][x]=c?1:0;F[y][x]=true}};
 const cuadro=(y,x,r,f)=>{for(let i=-r;i<=r;i++)for(let j=-r;j<=r;j++)s(y+i,x+j,f(Math.max(Math.abs(i),Math.abs(j))))};
 for(const[y,x]of[[3,3],[3,N-4],[N-4,3]])cuadro(y,x,4,d=>d!=2&&d!=4);
 const al=v<2?[]:v<7?[6,N-7]:[6,Math.round((N-13)/4)*2+6,N-7];for(const y of al)for(const x of al)if(!(y==6&&(x==6||x==N-7)||y==N-7&&x==6))cuadro(y,x,2,d=>d!=1);
 for(let i=8;i<N-8;i++){s(6,i,i%2==0);s(i,6,i%2==0)}
 if(v>6){let r=v;for(let i=0;i<12;i++)r=r<<1^(r>>11)*7973;const z=v<<12|r;for(let i=0;i<18;i++){const y=Math.floor(i/3),x=N-11+i%3;s(y,x,z>>i&1);s(x,y,z>>i&1)}}
 const formato=m=>{let r=m;for(let i=0;i<10;i++)r=r<<1^(r>>9)*1335;const z=(m<<10|r)^21522,t=i=>z>>i&1;
  for(let i=0;i<6;i++)s(i,8,t(i));s(7,8,t(6));s(8,8,t(7));s(8,7,t(8));for(let i=9;i<15;i++)s(8,14-i,t(i));for(let i=0;i<8;i++)s(8,N-1-i,t(i));for(let i=8;i<15;i++)s(N-15+i,8,t(i));s(N-8,8,1)};
 formato(0);let k=0;for(let x=N-1;x>0;x-=2){if(x==6)x=5;for(let i=0;i<N;i++)for(let j=0;j<2;j++){const c=x-j,y=x+1&2?i:N-1-i;if(!F[y][c]){M[y][c]=k<fin.length*8?fin[k>>3]>>7-(k&7)&1:0;k++}}}
 // de las ocho máscaras, la que mejor se lee
 const mascaras=[(y,x)=>(y+x)%2,(y,x)=>y%2,(y,x)=>x%3,(y,x)=>(y+x)%3,(y,x)=>((y>>1)+Math.floor(x/3))%2,(y,x)=>y*x%2+y*x%3,(y,x)=>(y*x%2+y*x%3)%2,(y,x)=>((y+x)%2+y*x%3)%2];
 const pena=A=>{let t=0;for(const T of[A,A[0].map((_,i)=>A.map(f=>f[i]))])for(const f of T){let r=1;for(let i=1;i<=N;i++)if(i<N&&f[i]==f[i-1])r++;else{if(r>4)t+=r-2;r=1}
   const q=f.join('');for(const z of['10111010000','00001011101'])for(let i=q.indexOf(z);i>=0;i=q.indexOf(z,i+1))t+=40}
  for(let y=1;y<N;y++)for(let x=1;x<N;x++)if(A[y][x]==A[y-1][x]&&A[y][x]==A[y][x-1]&&A[y][x]==A[y-1][x-1])t+=3;return t+Math.floor(Math.abs(A.flat().reduce((a,c)=>a+c,0)/N/N-.5)*20)*10};
 let mejor,minimo=1/0;mascaras.forEach((f,m)=>{formato(m);const A=M.map((r,y)=>r.map((c,x)=>F[y][x]?c:c^!f(y,x))),q=pena(A);if(q<minimo){minimo=q;mejor=A}});return mejor}
function svgQR(texto,nombre){const m=qr(texto),n=m.length+8;let d='';m.forEach((f,y)=>{for(let x=0;x<n;x++)if(f[x]){let w=1;while(f[x+w])w++;d+=`M${x+4} ${y+4}h${w}v1h-${w}z`;x+=w}});
 return `<svg viewBox="0 0 ${n} ${n}" shape-rendering="crispEdges" role="img" aria-label="${nombre}"><path fill="#fff" d="M0 0h${n}v${n}H0z"/><path fill="#000" d="${d}"/></svg>`}
