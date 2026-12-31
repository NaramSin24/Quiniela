"""Controles antes de publicar la Quiniela.

Compara lo recién generado con lo que ya está publicado (el último commit). Si algo no cuadra, dice qué y termina con
error: el flujo de GitHub se para antes de guardar y la web se queda con los últimos datos buenos.

    python comprobar.py
"""
import datetime,json,math,re,subprocess,sys
import historial,modelo
NOMBRE={1:'Primera',2:'Segunda'}
def datos(html):return json.loads(re.search(r'const D=(\{.*?\}),K=',html,re.S).group(1))
def publicado(f):
    r=subprocess.run(['git','show','HEAD:'+f],capture_output=True,text=True,encoding='utf-8');return r.stdout if r.returncode==0 else None
def revisar(D,web,met,web0=None,met0=None):
    """Lista de problemas; vacía si se puede publicar. web0 y met0 son la versión publicada."""
    mal=[];cur=D[D.season==D.season.max()];mismo=met0 and met0.get('en_curso',{}).get('temporada')==met['en_curso']['temporada']
    # 1. los partidos descargados
    for d in (1,2):
        C=cur[cur['div']==d];n=len(C);antes=met0['en_curso']['jugados'][str(d)] if mismo else 0
        if n<antes-3:mal.append(f'{NOMBRE[d]}: hay {n} partidos y antes había {antes}. La descarga parece incompleta.')
        if n<30:continue # principio de temporada: aún no hay con qué comparar
        eq=len(set(C.HomeTeam)|set(C.AwayTeam))
        if not 18<=eq<=24:mal.append(f'{NOMBRE[d]}: salen {eq} equipos.')
        for c,t in (('HST','los tiros a puerta'),('HC','los córners')):
            con=int(C[c].notna().sum()) if c in C else 0
            if con<.8*n:mal.append(f'{NOMBRE[d]}: faltan {t} en {n-con} de {n} partidos.')
    r=(cur.FTHG>cur.FTAG).map({True:'H',False:'A'}).where(cur.FTHG!=cur.FTAG,'D')
    if (r!=cur.FTR).sum()>2:mal.append('Hay resultados que no coinciden con sus goles.')
    if cur.date.max().date()>datetime.date.today()+datetime.timedelta(days=1):mal.append(f'Hay partidos con fecha futura: {cur.date.max().date()}.')
    if web0 and web['ultimo']<web0['ultimo']:mal.append(f"Los datos llegan hasta el {web['ultimo']} y los publicados hasta el {web0['ultimo']}.")
    # 2. las probabilidades
    P=web['p'];ok=lambda v:len(v)==11 and all(isinstance(x,(int,float)) and math.isfinite(x) and 0<=x<=1 for x in v) and all(abs(sum(v[a:b])-1)<.01 for a,b in ((0,3),(3,7),(7,11)))
    rotas=[k for k,v in P.items() if not ok(v)]
    if rotas:mal.append(f'{len(rotas)} cruces con probabilidades imposibles, por ejemplo {rotas[0]}.')
    n=len(web['equipos'])
    if len(P)<n*(n-1):mal.append(f'Faltan cruces: {len(P)} de {n*(n-1)}.')
    if web0 and not rotas:
        d=dict(web['equipos']);c=[k for k in P if k in web0['p'] and len({d.get(t) for t in k.split('|')})==1] # los de distinta categoría solo se dan en la Copa
        if c:
            dif=sum(max(abs(a-b) for a,b in zip(P[k][:3],web0['p'][k][:3])) for k in c)/len(c)
            if dif>.08:mal.append(f'Los pronósticos cambian {100*dif:.0f} puntos de media de golpe; lo normal en una semana son 1 a 4.')
    # 3. las cuotas y la jornada
    if any(not(len(o)==3 and all(math.isfinite(x) and x>1 for x in o)) for o in web['cuotas'].values()):mal.append('Hay cuotas que no son válidas.')
    j=web['jornada']
    if j:
        if len(j['m'])!=15 or any(not x['h'] or not x['a'] for x in j['m']):mal.append('La jornada no trae sus 15 partidos.')
        if any(x['l'] and not 90<=sum(x['l'])<=110 for x in j['m']):mal.append('Los % de la gente no suman 100.')
        if any(len(f)!=3 or min(f)<0 or abs(sum(f)-1)>.001 for x in j['m'] for f in x.get('k',[])):mal.append('La prórroga de alguna eliminatoria está mal calculada.')
    # 4. la prueba histórica
    t=met['total'];m,q=t['modelo'],t['cuotas']
    if m['acierto']<=t['siempre1']:mal.append(f"El modelo acierta un {100*m['acierto']:.1f} %, no más que poner siempre 1.")
    if met0:
        t0=met0['total']
        if t['partidos']<t0['partidos']-3:mal.append(f"La prueba histórica tiene {t['partidos']} partidos y antes {t0['partidos']}.")
        for k,n_ in (('modelo','del modelo'),('cuotas','de las cuotas')):
            if t[k]['brier']>t0[k]['brier']+.005:mal.append(f"El error {n_} empeora de golpe: de {t0[k]['brier']:.3f} a {t[k]['brier']:.3f}.")
    return mal
def revisar_historial(h,h0,ahora):
    """Lo publicado en el historial no puede desaparecer, ni cambiar una vez empezada la jornada."""
    mal=[];hora=lambda x:datetime.datetime.fromisoformat(x);sin=lambda e:{k:v for k,v in e.items() if k!='resultado'}
    for i,v in (h0 or {}).items():
        e=h.get(i)
        if not e:mal.append(f'Historial: ha desaparecido la jornada {i}.');continue
        if hora(v['inicio'])<=ahora and sin(e)!=sin(v):mal.append(f'Historial: cambia el pronóstico de la jornada {i}, que ya había empezado.')
        if 'resultado' in v and e.get('resultado')!=v['resultado']:mal.append(f'Historial: cambia el resultado de la jornada {i}.')
    for i,e in h.items():
        if hora(e['guardado'])>=hora(e['inicio']):mal.append(f'Historial: la jornada {i} se guardó cuando ya había empezado.')
        if len(e['partidos'])!=14 or any(abs(sum(p[3:6])-1)>.005 for p in e['partidos']):mal.append(f'Historial: la jornada {i} no tiene bien sus 14 partidos.')
        for m,a in [*e['apuestas'].items(),*e.get('tipos',{}).items()]:
            c=a['cols']
            if not c or len(set(c))<len(c) or len(c)*historial.PRECIO>historial.EUROS or any(len(x)!=14 or set(x)-set('1X2') for x in c):mal.append(f'Historial: la apuesta «{m}» de la jornada {i} no es válida.')
    return mal
if __name__=='__main__':
    web0,met0=publicado('index.html'),publicado('metricas.json');met=json.load(open('metricas.json'))
    mal=revisar(modelo.leer(),datos(open('index.html',encoding='utf-8').read()),met,web0 and datos(web0),met0 and json.loads(met0))
    h0=publicado(historial.ARCHIVO);media_hora=datetime.timedelta(minutes=30) # margen por si la jornada empieza durante la actualización
    mal+=revisar_historial(historial.leer(),h0 and json.loads(h0),datetime.datetime.now(datetime.timezone.utc)-media_hora)
    for x in mal:print('::error::'+x)
    if mal:sys.exit('No se publica: la web se queda como estaba.')
    print(f"Controles en orden. Prueba histórica con {met['total']['partidos']} partidos: cuotas {100*met['total']['cuotas']['acierto']:.1f} %, modelo {100*met['total']['modelo']['acierto']:.1f} %.")
