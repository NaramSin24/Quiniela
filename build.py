# Descarga los datos, ajusta el modelo, repite la prueba histórica y genera la web (index.html)
import datetime,hashlib,io,json
import numpy as np,pandas as pd
import copas,cuotas,historial,jornada,modelo,validar
modelo.descargar();D=modelo.leer();X,S=modelo.variables(D)
ms=modelo.ajustar(X,D,np.where(D.season!='0506')[0])

# todos los cruces posibles entre los equipos de esta temporada
cur=D.season.max();now=D.date.max()+pd.Timedelta(days=7)
teams={d:sorted(set(D[(D.season==cur)&(D['div']==d)].HomeTeam)|set(D[(D.season==cur)&(D['div']==d)].AwayTeam)) for d in (1,2)}
allt=[(t,d) for d in (1,2) for t in teams[d]]
pairs=[(h,a,max(dh,da)) for h,dh in allt for a,da in allt if h!=a]
Z=np.array([S.feats(h,a,now,d) for h,a,d in pairs],float)
div=dict(allt);G={h+'|'+a:modelo.categoria(l,m,div[h],div[a]) for (h,a,_),l,m in zip(pairs,*[m.predict(Z) for m in ms])} # goles esperados

# cuotas publicadas de los próximos partidos
fx={};todas={};goles={};liga={}
f=pd.read_csv(io.BytesIO(modelo.get('https://football-data.co.uk/fixtures.csv')),encoding='utf-8-sig')
for r in f.to_dict('records'):
    o=[r.get('Avg'+k) for k in 'HDA']
    if r['Div'] in ('SP1','SP2'):liga[r['HomeTeam']+'|'+r['AwayTeam']]=pd.to_datetime(r['Date'],dayfirst=True).date()
    if all(pd.notna(v) for v in o):
        k=r['HomeTeam']+'|'+r['AwayTeam'];todas[k]=o;goles[k]=[r.get('Avg>2.5'),r.get('Avg<2.5')]
        if r['Div'] in ('SP1','SP2'):fx[k]=o
jor,extra,fuera=jornada.cargar(ms,[t for t,d in allt],G,todas);fx.update(extra)
# cuotas de última hora, también de Champions, Copa y selecciones (hace falta la clave de The Odds API)
ahora=datetime.datetime.now(datetime.timezone.utc);frescas={};cruce=lambda x:x['h']+'|'+x['a']
gente=lambda x:[v/sum(x['l']) for v in x['l']] if x['l'] and sum(x['l'])>0 else None
try:frescas=cuotas.buscar(jor) if jor else {}
except Exception as e:print('::warning::The Odds API no ha respondido; se usan las cuotas de football-data:',type(e).__name__,getattr(e,'code',''))
for i,c in list(frescas.items()):
    x=jor['m'][i];k=cruce(x);otra=modelo.matriz(*G[k])[:3] if k in G else gente(x)
    if otra and max(abs(a-b) for a,b in zip(modelo.sin_margen(c['o']),otra))>.5:print('::warning::Cuotas descartadas por raras:',k,c['o']);del frescas[i]
    else:fx[k]=c['o'];goles[k]=c['g']
# prórroga que puede haber en cada cruce. Los de Primera contra Segunda solo se dan en la Copa: a partido único, salvo que la jornada diga otra cosa
V={k:0 for k in G if len({div.get(t) for t in k.split('|')}-{None})>1}
if jor:
    es_liga=lambda h,a,f:h+'|'+a in liga and abs((liga[h+'|'+a]-f.date()).days)<2
    for i,v in enumerate(copas.marcar(jor,div,fuera,{i:c['liga'] for i,c in frescas.items()},es_liga)):
        k=cruce(jor['m'][i]);V[k]=v
        if v is not None and i not in frescas:fx.pop(k,None) # las cuotas de football-data son siempre de partidos de liga
# goles que esperan las cuotas. De ellas salen los de cada equipo (pleno al 15) y, si no hay modelo propio, también el 1X2
normal=modelo.cubos(1.5,1.2);M={k:modelo.mercado(o,goles.get(k),modelo.matriz(*G[k]) if k in G else [0,0,0]+normal) for k,o in fx.items()}
def fila(k):
    p=modelo.matriz(*(G[k] if k in G else M[k]),V.get(k));return p[:3]+modelo.matriz(*M[k],V.get(k))[3:] if k in M else p
P={k:fila(k) for k in {**G,**M}}
# las cuotas son a 90 minutos: en las eliminatorias, x['k'] las pasa al resultado que cuenta en La Quiniela
for i,x in enumerate(jor['m'] if jor else []):
    k=cruce(x);v=V.get(k)
    if v is None:continue
    if k in M or k in G:g=M[k] if k in M else G[k]
    else:q=gente(x);g=modelo.mercado([1/max(p,.01) for p in q],None,[0,0,0]+normal) if q else (1.4,1.2) # por si se escriben las cuotas a mano
    x['k']=modelo.paso(*g,v);print(f"prórroga posible: {i+1:2d} {' - '.join(jor['oficial'][i])}"+(f' (ida: {v:+d} para el local)' if v else ''))

metricas=validar.probar(D,X);validar.guardar(metricas)
data={'ultimo':str(D.date.max().date()),'equipos':allt,'p':P,'cuotas':fx,'jornada':jor,'fiable':{k:metricas[k] for k in ('desde','total','divisiones','calibracion')}}
# historial real: primero el resultado de lo ya jugado, luego el pronóstico de lo que viene
h=historial.leer()
try:historial.resolver(h,ahora);historial.guardar(h,data,ahora);historial.escribir(h)
except Exception as e:print('::warning::El historial no se ha podido actualizar:',repr(e)) # el pronóstico se publica igual
data['historial']=historial.resumen(h)
if jor:
    for k in('oficial','horas'):del jor[k] # solo hacían falta para las cuotas y el historial
    jor['recupera']=h.get(jor['id'],{}).get('recupera')
    if frescas:data['hora_cuotas']=ahora.isoformat(timespec='minutes')
lee=lambda f:open(f,encoding='utf-8').read()
tpl=lee('plantilla.html').replace('/*APUESTAS*/',lee('apuestas.js')).replace('/*QR*/',lee('qr.js')).replace('/*AVISOS*/',lee('avisos.js')).replace('/*VALOR*/',lee('valor.js')).replace('__RED__',lee('reducidas.json'));js=json.dumps(data,separators=(',',':'),sort_keys=True)
ver=hashlib.sha256((tpl+js).encode()).hexdigest()[:12]
json.dump({'v':ver},open('version.json','w'))
open('index.html','w',encoding='utf-8').write(tpl.replace('__DATA__',js).replace('__VER__',ver))
print('equipos',len(allt),'cuotas',len(fx),'ultimo',data['ultimo'],'jornada',jor and jor['id'])
