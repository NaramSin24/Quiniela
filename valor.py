"""Apuestas de valor (pestaña «Apuestas»): LaLiga, Premier, Bundesliga y Ligue 1.

La referencia es Pinnacle sin su margen. De cada resultado sale una cuota mínima; es señal cuando alguna casa la paga. La app
nunca apuesta: enseña la mínima para compararla a mano con la casa de cada uno. Las reglas salen de estudio.py.

    python valor.py          lee cuotas y resultados y escribe valor.json y valor_historial.json
    python valor.py avisar   avisa al móvil de las señales nuevas (usa los mismos avisos que la quiniela)
"""
import csv,datetime,io,json,math,os,sys,time
import cuotas,modelo

LIGAS={'soccer_spain_la_liga':('LaLiga','SP1'),'soccer_epl':('Premier','E0'),'soccer_germany_bundesliga':('Bundesliga','D1'),'soccer_france_ligue_one':('Ligue 1','F1')}
VENTAJA=.02   # lo que la cuota tiene que pagar de más sobre la justa
PMIN=.25      # por debajo, resultados demasiado improbables: mucha racha mala y referencia poco fiable
DIAS=4        # partidos que se miran
RESERVA=120   # créditos del mes que se dejan para la quiniela
SIN=('pinnacle','betfair_ex','matchbook','smarkets', # la referencia y los intercambios, que cobran comisión aparte
     'onexbet','betanysports','betonlineag','mybookieag','gtbets','everygame') # sin licencia en España: su cuota no sirve de pista
SIGNOS={'1x2':('1','X','2'),'ou':('Más de 2,5','Menos de 2,5')}
SALIDA='valor.json';HIST='valor_historial.json'
# nombres de football-data que no se parecen a los de The Odds API
FD={'ath madrid':'atletico madrid','ath bilbao':'athletic bilbao','espanol':'espanyol','sociedad':'real sociedad','betis':'real betis','celta':'celta vigo',
    'vallecano':'rayo vallecano','man city':'manchester city','man united':'manchester united','nott m forest':'nottingham forest','wolves':'wolverhampton wanderers',
    'ein frankfurt':'eintracht frankfurt','m gladbach':'borussia monchengladbach','dortmund':'borussia dortmund','leverkusen':'bayer leverkusen','st etienne':'saint etienne',
    'paris sg':'paris saint germain','st pauli':'st pauli','mainz':'mainz 05','hoffenheim':'tsg hoffenheim','newcastle':'newcastle united','leeds':'leeds united'}

iso=lambda t:t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
minima=lambda p:math.ceil(100*(1+VENTAJA)/p-1e-9)/100

def precios(casa,evento):
    """{'1x2':[1,X,2],'ou':[más,menos]} de una casa, solo lo que venga completo."""
    out={}
    for m in casa['markets']:
        if m['key']=='h2h':
            p={o['name']:o['price'] for o in m['outcomes']};o=[p.get(evento['home_team']),p.get('Draw'),p.get(evento['away_team'])]
        elif m['key']=='totals':
            p={o['name']:o['price'] for o in m['outcomes'] if o.get('point')==2.5};o=[p.get('Over'),p.get('Under')]
        else:continue
        if all(x and x>1 for x in o):out['1x2' if m['key']=='h2h' else 'ou']=o
    return out

def analizar(evento,liga):
    """Un partido con su probabilidad de referencia, las cuotas mínimas y quién las paga. None si Pinnacle no lo tiene."""
    casas={c['key']:(c.get('title',c['key']),precios(c,evento)) for c in evento.get('bookmakers',[])}
    ref=casas.get('pinnacle',('',{}))[1];mer={}
    for m,o in ref.items():
        if not 1<sum(1/x for x in o)<1.15:continue # referencia rara o con demasiado margen
        out=[]
        for k,p in enumerate(float(v) for v in modelo.sin_margen(o)):
            mn=minima(p);pagan=sorted(((pr[m][k],t) for c,(t,pr) in casas.items() if m in pr and not c.startswith(SIN) and pr[m][k]>=mn),reverse=True)
            out.append({'p':round(p,4),'min':mn,'pagan':len(pagan),**({'mejor':pagan[0][0],'casa':pagan[0][1]} if pagan else {}),'senal':bool(pagan) and p>=PMIN})
        mer[m]=out
    if not mer:return None
    return {'id':evento['id'],'liga':liga,'l':evento['home_team'],'v':evento['away_team'],'inicio':evento['commence_time'],'m':mer}

def anotar(h,partidos,ahora):
    """Guarda cada señal tal como salió (no se cambia) y la última referencia antes del partido, para medir si la señal era buena."""
    for x in partidos:
        e=h['partidos'].setdefault(x['id'],{k:x[k] for k in ('liga','l','v','inicio')});e['inicio']=x['inicio']
        e['p']={m:[s['p'] for s in l] for m,l in x['m'].items()}
        for m,l in x['m'].items():
            for k,s in enumerate(l):
                if s['senal']:h['senales'].setdefault(f"{x['id']}|{m}|{k}",{'id':x['id'],'m':m,'k':k,'p':s['p'],'min':s['min'],'mejor':s['mejor'],'casa':s['casa'],'visto':iso(ahora)})

def nombre(s):
    c=cuotas.canon(s);return FD.get(c,c)
def buscar_resultado(e,filas):
    """Marcador de un partido en las filas de football-data, o None."""
    dia=cuotas.hora(e['inicio']).date();mejor=(0,None)
    for r in filas:
        try:f=datetime.datetime.strptime(r['Date'],'%d/%m/%Y').date();g=(int(r['FTHG']),int(r['FTAG']))
        except (KeyError,ValueError,TypeError):continue
        if abs((f-dia).days)>1:continue
        a,b=cuotas.parecido(nombre(r['HomeTeam']),e['l']),cuotas.parecido(nombre(r['AwayTeam']),e['v'])
        if min(a,b)>=.6 and a+b>mejor[0]:mejor=(a+b,g)
    return mejor[1]
def resolver(h,ahora,bajar=modelo.get):
    pend={i:e for i,e in h['partidos'].items() if 'res' not in e and ahora-cuotas.hora(e['inicio'])>datetime.timedelta(hours=3)}
    t=modelo.temporada();filas={}
    for _,(liga,cod) in LIGAS.items():
        de=[(i,e) for i,e in pend.items() if e['liga']==liga]
        if not de:continue
        if liga not in filas:filas[liga]=list(csv.DictReader(io.StringIO(bajar(f'https://football-data.co.uk/mmz4281/{t:02d}{t+1:02d}/{cod}.csv').decode('utf-8-sig','replace'))))
        for i,e in de:
            g=buscar_resultado(e,filas[liga])
            if g:e['res']={'1x2':0 if g[0]>g[1] else 1 if g[0]==g[1] else 2,'ou':0 if sum(g)>2 else 1,'g':f'{g[0]}-{g[1]}'}

def limpiar(h,ahora):
    """Los partidos sin señales se olvidan a los 90 días. Las señales se quedan."""
    con={s['id'] for s in h['senales'].values()}
    for i,e in list(h['partidos'].items()):
        if i not in con and (ahora-cuotas.hora(e['inicio'])).days>90:del h['partidos'][i]

def resumen(h):
    r={'senales':len(h['senales']),'resueltas':0,'aciertos':0,'balance':0.,'clv':None,'con_clv':0};clv=[]
    for s in h['senales'].values():
        e=h['partidos'].get(s['id'],{})
        if 'res' not in e:continue
        gana=e['res'][s['m']]==s['k'];r['resueltas']+=1;r['aciertos']+=gana;r['balance']+=s['min']-1 if gana else -1
        p=e.get('p',{}).get(s['m'])
        if p:clv.append(s['min']*p[s['k']]-1)
    r['balance']=round(r['balance'],2)
    if clv:r['clv']=round(sum(clv)/len(clv),4);r['con_clv']=len(clv)
    return r

def leer_cuotas(ahora):
    """Partidos de los próximos días y créditos que quedan. Mirar qué partidos hay es gratis; las cuotas gastan 2 por liga."""
    ventana={'commenceTimeFrom':iso(ahora),'commenceTimeTo':iso(ahora+datetime.timedelta(days=DIAS))}
    con=[k for k in LIGAS if cuotas.pedir(k+'/events',**ventana)];time.sleep(.4)
    q=cuotas.pedir.quedan
    if q is not None and float(q)<RESERVA+2*len(con):return None,q
    out=[]
    for k in con:
        out+=[x for x in (analizar(e,LIGAS[k][0]) for e in cuotas.pedir(k+'/odds',regions='eu',markets='h2h,totals',oddsFormat='decimal',**ventana)) if x];time.sleep(.4)
    return sorted(out,key=lambda x:x['inicio']),cuotas.pedir.quedan

def leer(f,d):return json.load(open(f,encoding='utf-8')) if os.path.exists(f) else d
def escribir(f,x):json.dump(x,open(f,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'),sort_keys=True)

def actualizar():
    ahora=datetime.datetime.now(datetime.timezone.utc);h=leer(HIST,{'partidos':{},'senales':{}});antes=leer(SALIDA,{})
    out={'estado':'ok','generado':iso(ahora),'partidos':[]}
    if not os.environ.get('ODDS_API_KEY','').strip():out['estado']='sin_clave'
    else:
        partidos,quedan=leer_cuotas(ahora);out['creditos']=quedan
        if partidos is None:out.update(estado='sin_creditos',partidos=antes.get('partidos',[]),generado=antes.get('generado',out['generado']))
        else:out['partidos']=partidos;anotar(h,partidos,ahora)
    try:resolver(h,ahora)
    except Exception as e:print('::warning::No se han podido leer los resultados:',repr(e))
    limpiar(h,ahora)
    out['resultados']={i:e['res'] for i,e in h['partidos'].items() if 'res' in e}
    out['resumen']=resumen(h)
    escribir(HIST,h);escribir(SALIDA,out)
    n=sum(s['senal'] for x in out['partidos'] for l in x['m'].values() for s in l)
    print(f"valor: {out['estado']}, {len(out['partidos'])} partidos, {n} señales, créditos restantes {out.get('creditos')}")

def texto_aviso(nuevas,h):
    """Título y texto del aviso: cuántas señales nuevas y las tres primeras con su cuota mínima."""
    n=len(nuevas);l=[]
    for k in sorted(nuevas,key=lambda k:h['partidos'][h['senales'][k]['id']]['inicio'])[:3]:
        s=h['senales'][k];e=h['partidos'][s['id']]
        l.append(f"{e['l']} - {e['v']}: {SIGNOS[s['m']][s['k']]} desde {s['min']:.2f}".replace('.',','))
    return f"{n} apuesta{'s' if n>1 else ''} de valor nueva{'s' if n>1 else ''}",'. '.join(l)+(f' y {n-3} más.' if n>3 else '.')

def avisar():
    import avisos
    K=avisos.claves();e=avisos.leer();h=leer(HIST,{'partidos':{},'senales':{}});ahora=datetime.datetime.now(datetime.timezone.utc)
    nuevas=[k for k,s in h['senales'].items() if not s.get('avisado') and cuotas.hora(h['partidos'][s['id']]['inicio'])>ahora]
    if not K or not e['moviles'] or not nuevas:print('avisos:',len(nuevas),'señales nuevas,',len(e['moviles']),'móviles');return
    titulo,texto=texto_aviso(nuevas,h);ok=False
    for x in e['moviles'].values():
        try:r=avisos.enviar(K[0],avisos.abrir(x,K[1]),titulo,texto,'apuestas',86400,avisos.WEB+'#apuestas')
        except Exception as ex:r=type(ex).__name__
        ok|=r=='ok'
        if r!='ok':print('::warning::No ha salido un aviso:',r)
    if ok:
        for k in nuevas:h['senales'][k]['avisado']=True
        escribir(HIST,h);print('avisado:',titulo,'|',texto)

if __name__=='__main__':avisar() if sys.argv[1:]==['avisar'] else actualizar()
