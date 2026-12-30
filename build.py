# Descarga los datos, ajusta el modelo, repite la prueba histórica y genera la web (index.html)
import datetime,hashlib,io,json
import numpy as np,pandas as pd
import cuotas,historial,jornada,modelo,validar
modelo.descargar();D=modelo.leer();X,S=modelo.variables(D)
ms=modelo.ajustar(X,D,np.where(D.season!='0506')[0])

# todos los cruces posibles entre los equipos de esta temporada
cur=D.season.max();now=D.date.max()+pd.Timedelta(days=7)
teams={d:sorted(set(D[(D.season==cur)&(D['div']==d)].HomeTeam)|set(D[(D.season==cur)&(D['div']==d)].AwayTeam)) for d in (1,2)}
allt=[(t,d) for d in (1,2) for t in teams[d]]
pairs=[(h,a,max(dh,da)) for h,dh in allt for a,da in allt if h!=a]
Z=np.array([S.feats(h,a,now,d) for h,a,d in pairs],float)
P={h+'|'+a:modelo.matriz(l,m) for (h,a,_),l,m in zip(pairs,*[m.predict(Z) for m in ms])}

# cuotas publicadas de los próximos partidos
fx={};todas={};goles={}
f=pd.read_csv(io.BytesIO(modelo.get('https://football-data.co.uk/fixtures.csv')),encoding='utf-8-sig')
for r in f.to_dict('records'):
    o=[r.get('Avg'+k) for k in 'HDA']
    if all(pd.notna(v) for v in o):
        k=r['HomeTeam']+'|'+r['AwayTeam'];todas[k]=o;goles[k]=[r.get('Avg>2.5'),r.get('Avg<2.5')]
        if r['Div'] in ('SP1','SP2'):fx[k]=o
jor,extra=jornada.cargar(ms,[t for t,d in allt],P,todas);fx.update(extra)
# cuotas de última hora, también de Champions, Copa y selecciones (hace falta la clave de The Odds API)
ahora=datetime.datetime.now(datetime.timezone.utc);frescas={}
try:frescas=cuotas.buscar(jor) if jor else {}
except Exception as e:print('::warning::The Odds API no ha respondido; se usan las cuotas de football-data:',type(e).__name__,getattr(e,'code',''))
for i,c in frescas.items():
    x=jor['m'][i];k=x['h']+'|'+x['a'];q=modelo.sin_margen(c['o']);otra=P[k][:3] if k in P else [v/sum(x['l']) for v in x['l']] if x['l'] and sum(x['l'])>0 else None
    if otra and max(abs(a-b) for a,b in zip(q,otra))>.5:print('::warning::Cuotas descartadas por raras:',k,c['o']);continue
    fx[k]=c['o'];goles[k]=c['g']
    if k not in P:P[k]=[round(float(v),3) for v in q]+modelo.cubos(1.5,1.2) # sin modelo propio: el 1X2 sale de las cuotas
# con cuotas, los goles de cada equipo (pleno al 15) salen del mercado y no del modelo
for k in fx:
    if k in P:P[k][3:]=modelo.cubos(*modelo.mercado(fx[k],goles.get(k),P[k]))

metricas=validar.probar(D,X);validar.guardar(metricas)
data={'ultimo':str(D.date.max().date()),'equipos':allt,'p':P,'cuotas':fx,'jornada':jor,'fiable':{k:metricas[k] for k in ('desde','total','divisiones','calibracion')}}
# historial real: primero el resultado de lo ya jugado, luego el pronóstico de lo que viene
h=historial.leer()
try:historial.resolver(h,ahora);historial.guardar(h,data,ahora);historial.escribir(h)
except Exception as e:print('::warning::El historial no se ha podido actualizar:',repr(e)) # el pronóstico se publica igual
data['historial']=historial.resumen(h)
if jor:
    for k in('oficial','inicio','horas'):del jor[k] # solo hacían falta para las cuotas y el historial
    jor['recupera']=h.get(jor['id'],{}).get('recupera')
    if frescas:data['hora_cuotas']=ahora.isoformat(timespec='minutes')
lee=lambda f:open(f,encoding='utf-8').read()
tpl=lee('plantilla.html').replace('/*APUESTAS*/',lee('apuestas.js')).replace('__RED__',lee('reducidas.json'));js=json.dumps(data,separators=(',',':'),sort_keys=True)
ver=hashlib.sha256((tpl+js).encode()).hexdigest()[:12]
json.dump({'v':ver},open('version.json','w'))
open('index.html','w',encoding='utf-8').write(tpl.replace('__DATA__',js).replace('__VER__',ver))
print('equipos',len(allt),'cuotas',len(fx),'ultimo',data['ultimo'],'jornada',jor and jor['id'])
