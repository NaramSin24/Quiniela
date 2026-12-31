// Apuesta que recomienda la app, calculada con su mismo código (apuestas.js). Lo llama historial.py:
// recibe {P, gente, euros, modos} y devuelve, por modo, el tipo de apuesta, sus columnas y la probabilidad de recuperar lo jugado, y en «tipos» las columnas de cada tipo.
const fs=require('fs'),lee=f=>fs.readFileSync(__dirname+'/'+f,'utf8');
const opciones=new Function(lee('apuestas.js')+';return opciones')(),RED=JSON.parse(lee('reducidas.json')),S='1X2';
const {P,gente,euros,modos}=JSON.parse(fs.readFileSync(0,'utf8')),out={};
const columnas=a=>{let cols=a.cols;if(!cols){cols=[[]];for(const m of a.marca)cols=cols.flatMap(c=>m.map(k=>[...c,k]))}return cols.map(c=>c.map(k=>S[k]).join(''))};
for(const modo of modos){const{rec:a,lista}=opciones(P,euros,RED,gente,modo);
 out[modo]={tipo:a.tipo,nombre:a.nombre,recupera:+a.rec.toFixed(3),cols:columnas(a)};
 // al acertar más se guardan además todas las apuestas que enseña la app, para comparar los tipos
 if(modo=='mas')out.tipos=Object.fromEntries(lista.map(o=>[o.id,{tipo:o.tipo,cols:columnas(o)}]))}
console.log(JSON.stringify(out));
