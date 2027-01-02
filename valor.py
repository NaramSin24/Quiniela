"""Apuestas de valor (pestaña «Apuestas»): LaLiga, Premier, Bundesliga y Ligue 1.

Hay dos referencias, las dos sin margen: Pinnacle y la media de las demás casas. De cada resultado sale una cuota mínima que tiene
que ser buena para las dos; es señal cuando alguna casa la paga. La app nunca apuesta: enseña la mínima para compararla a mano con
la casa de cada uno. Las reglas salen de estudio.py.

    python valor.py          lee cuotas y resultados y escribe valor.json y valor_historial.json
    python valor.py cierre   segunda lectura de los partidos con señal que están a punto de empezar, para medir si era buena
    python valor.py toca     dice si hace falta esa segunda lectura (sin instalar nada ni gastar créditos)
    python valor.py avisar   avisa al móvil de las señales nuevas y de la combinada del día (usa los mismos avisos que la quiniela)
"""
import csv,datetime,io,json,math,os,sys,time
import cuotas

LIGAS={'soccer_spain_la_liga':('LaLiga','SP1'),'soccer_epl':('Premier','E0'),'soccer_germany_bundesliga':('Bundesliga','D1'),'soccer_france_ligue_one':('Ligue 1','F1')}
VENTAJA=.02   # lo que la cuota tiene que pagar de más sobre la justa según Pinnacle
CONFIRMA=.01  # y según la media de las demás casas: las señales que la media no confirma perdían dinero en la prueba histórica
MINCASAS=4    # casas que hacen falta para que esa media valga
FRESCA=30     # minutos: una cuota vista hace más tiempo no cuenta
CIERRE=100    # minutos antes del partido en que se hace la segunda lectura
CERCA=125     # hasta cuántos minutos antes vale una lectura como segunda
REGLA=2       # versión de las reglas; las señales de otra versión no entran en el resumen
PMIN=.25      # por debajo, resultados demasiado improbables: mucha racha mala y referencia poco fiable
DIAS=4        # partidos que se miran
RESERVA=120   # créditos del mes que se dejan para la quiniela
INTER=('pinnacle','betfair_ex','matchbook','smarkets') # no entran en la media: Pinnacle ya va aparte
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
minima=lambda p,q:math.ceil(100*max((1+VENTAJA)/p,(1+CONFIRMA)/q)-1e-9)/100

def precios(casa,evento,ahora):
    """{'1x2':[1,X,2],'ou':[más,menos]} de una casa, solo lo que venga completo y sea reciente."""
    out={}
    for m in casa['markets']:
        vista=m.get('last_update') or casa.get('last_update')
        if vista and (ahora-cuotas.hora(vista)).total_seconds()>60*FRESCA:precios.viejas+=1;continue
        if m['key']=='h2h':
            p={o['name']:o['price'] for o in m['outcomes']};o=[p.get(evento['home_team']),p.get('Draw'),p.get(evento['away_team'])]
        elif m['key']=='totals':
            p={o['name']:o['price'] for o in m['outcomes'] if o.get('point')==2.5};o=[p.get('Over'),p.get('Under')]
        else:continue
        if all(x and x>1 for x in o):out['1x2' if m['key']=='h2h' else 'ou']=o
    return out

precios.viejas=0

def referencias(casas):
    """{mercado:(probabilidades de Pinnacle, probabilidades de la media de las demás casas)}, solo donde están las dos."""
    import modelo
    out={};vale=lambda o,tope:1<sum(1/x for x in o)<tope
    for m,o in casas.get('pinnacle',('',{}))[1].items():
        otras=[pr[m] for c,(_,pr) in casas.items() if m in pr and not c.startswith(INTER) and vale(pr[m],1.25)]
        if vale(o,1.15) and len(otras)>=MINCASAS:out[m]=tuple([float(v) for v in modelo.sin_margen(x)] for x in (o,[sum(l)/len(l) for l in zip(*otras)]))
    return out
def leer_casas(evento,ahora):return {c['key']:(c.get('title',c['key']),precios(c,evento,ahora)) for c in evento.get('bookmakers',[])}
def analizar(evento,liga,ahora):
    """Un partido con su probabilidad, las cuotas mínimas y quién las paga. None si falta alguna de las dos referencias."""
    casas=leer_casas(evento,ahora);mer={}
    for m,(pin,med) in referencias(casas).items():
        out=[]
        for k,(p,q) in enumerate(zip(pin,med)):
            mn=minima(p,q);pagan=sorted(((pr[m][k],t) for c,(t,pr) in casas.items() if m in pr and not c.startswith(SIN) and pr[m][k]>=mn),reverse=True)
            out.append({'p':round(p,4),'q':round(q,4),'min':mn,'pagan':len(pagan),**({'mejor':pagan[0][0],'casa':pagan[0][1],'casas':[[t,c] for c,t in pagan]} if pagan else {}),'senal':bool(pagan) and p>=PMIN})
        mer[m]=out
    if not mer:return None
    return {'id':evento['id'],'liga':liga,'l':evento['home_team'],'v':evento['away_team'],'inicio':evento['commence_time'],'m':mer}

def anotar(h,partidos,ahora):
    """Guarda cada señal tal como salió (no se cambia). Si el partido está a punto de empezar, esta lectura vale como la segunda."""
    for x in partidos:
        e=h['partidos'].setdefault(x['id'],{k:x[k] for k in ('liga','l','v','inicio')});e['inicio']=x['inicio']
        e.pop('p',None);segunda(e,{m:([s['p'] for s in l],[s['q'] for s in l]) for m,l in x['m'].items()},ahora)
        for m,l in x['m'].items():
            for k,s in enumerate(l):
                if not s['senal']:continue
                i=f"{x['id']}|{m}|{k}";vieja=h['senales'].get(i,{})
                if vieja.get('r')!=REGLA:h['senales'][i]={'id':x['id'],'m':m,'k':k,'p':s['p'],'q':s['q'],'min':s['min'],'mejor':s['mejor'],'casa':s['casa'],'visto':iso(ahora),'r':REGLA,**({'avisado':True} if vieja.get('avisado') else {})}

def segunda(e,ref,ahora):
    """Apunta en el partido la probabilidad poco antes de empezar: la media de las dos referencias. Se queda la última."""
    falta=(cuotas.hora(e['inicio'])-ahora).total_seconds()/60
    if ref and 0<falta<=CERCA:e['cierre']={'t':iso(ahora),'p':{**e.get('cierre',{}).get('p',{}),**{m:[round((a+b)/2,4) for a,b in zip(*x)] for m,x in ref.items()}}}
def medida(s,e):
    """Ventaja de la cuota mínima frente a la segunda lectura. None si no la hubo o si es la misma en la que salió la señal."""
    c=e.get('cierre',{});p=c.get('p',{}).get(s['m'])
    return s['min']*p[s['k']]-1 if p and cuotas.hora(c['t'])>cuotas.hora(s['visto']) else None
def pendientes(h,ahora):
    """{liga:{mercado}} de las señales cuyo partido empieza enseguida y todavía no tienen segunda lectura."""
    out={}
    for s in h['senales'].values():
        e=h['partidos'].get(s['id'])
        if e and s.get('r')==REGLA and 0<(cuotas.hora(e['inicio'])-ahora).total_seconds()<=60*CIERRE and medida(s,e) is None:out.setdefault(e['liga'],{}).setdefault(s['id'],set()).add(s['m'])
    return out
def cierre():
    ahora=datetime.datetime.now(datetime.timezone.utc);h=leer(HIST,{'partidos':{},'senales':{}});n=0;pend=pendientes(h,ahora)
    if not os.environ.get('ODDS_API_KEY','').strip():print('cierre: sin clave');return
    for liga,ids in pend.items():
        k=next(k for k,v in LIGAS.items() if v[0]==liga);mer=set().union(*ids.values())
        for ev in cuotas.pedir(k+'/odds',regions='eu',markets=','.join(sorted({'1x2':'h2h','ou':'totals'}[m] for m in mer)),oddsFormat='decimal',eventIds=','.join(ids)):
            if ev['id'] in ids:e=h['partidos'][ev['id']];e['inicio']=ev['commence_time'];antes=e.get('cierre');segunda(e,referencias(leer_casas(ev,ahora)),ahora);n+=e.get('cierre')!=antes
    if n:escribir(HIST,h)
    print('cierre:',n,'partidos, créditos restantes',cuotas.pedir.quedan)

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
def resolver(h,ahora,bajar=None):
    import modelo
    bajar=bajar or modelo.get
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

def del_dia(partidos,ahora):
    """Combinada del día: 3 partidos del primer día que tenga tres, con el resultado más probable de cada uno. Es por diversión, no es señal."""
    from zoneinfo import ZoneInfo
    dias={}
    for x in partidos:
        t=cuotas.hora(x['inicio'])
        if t>ahora:dias.setdefault(t.astimezone(ZoneInfo('Europe/Madrid')).date(),[]).append(x)
    de=next((l for _,l in sorted(dias.items()) if len(l)>=3),[x for _,l in sorted(dias.items()) for x in l])
    mejor=[max(({'id':x['id'],'m':m,'k':k,'p':s['p'],'l':x['l'],'v':x['v'],'inicio':x['inicio']} for m,l in x['m'].items() for k,s in enumerate(l)),key=lambda s:s['p']) for x in de]
    l=sorted(mejor,key=lambda s:-s['p'])[:3]
    return l if len(l)==3 else []

def texto_dia(l):
    p=math.prod(s['p'] for s in l)
    def cual(s):
        partido=f"{s['l']} - {s['v']}"
        if s['m']=='ou':return f"{partido}: {SIGNOS['ou'][s['k']].lower()} goles"
        return f"empate en {partido}" if s['k']==1 else f"gana {s['l'] if s['k']==0 else s['v']}"
    t=', '.join(cual(s) for s in l)
    return 'Combinada DEL DÍA (por diversión)',f"{t[0].upper()+t[1:]}. Se acierta {round(100*p)} de cada 100."

def de_senales(h,ahora):
    """La mejor señal de cada partido que aún no ha empezado, hasta 3: de ellas salen el doble y el triple."""
    una={}
    for s in sorted(h['senales'].values(),key=lambda s:-s['p']):
        if s.get('r')==REGLA and cuotas.hora(h['partidos'][s['id']]['inicio'])>ahora:una.setdefault(s['id'],s)
    return list(una.values())[:3]

def resumen(h):
    """Balance de las señales con las reglas actuales. 'clv' solo cuenta las que tienen segunda lectura; 'clv_error' es su margen al 95 %."""
    S=[s for s in h['senales'].values() if s.get('r')==REGLA];r={'senales':len(S),'resueltas':0,'aciertos':0,'balance':0.,'clv':None,'clv_error':None,'con_clv':0};clv=[]
    for s in S:
        e=h['partidos'].get(s['id'],{});c=medida(s,e)
        if c is not None:clv.append(c)
        if 'res' not in e:continue
        gana=e['res'][s['m']]==s['k'];r['resueltas']+=1;r['aciertos']+=gana;r['balance']+=s['min']-1 if gana else -1
    r['balance']=round(r['balance'],2)
    n=len(clv);r['con_clv']=n
    if n:m=sum(clv)/n;r['clv']=round(m,4)
    if n>1:r['clv_error']=round(1.96*(sum((c-m)**2 for c in clv)/(n-1)/n)**.5,4)
    return r

def leer_cuotas(ahora):
    """Partidos de los próximos días y créditos que quedan. Mirar qué partidos hay es gratis; las cuotas gastan 2 por liga."""
    ventana={'commenceTimeFrom':iso(ahora),'commenceTimeTo':iso(ahora+datetime.timedelta(days=DIAS))}
    con=[k for k in LIGAS if cuotas.pedir(k+'/events',**ventana)];time.sleep(.4)
    q=cuotas.pedir.quedan
    if q is not None and float(q)<RESERVA+2*len(con):return None,q
    out=[]
    for k in con:
        out+=[x for x in (analizar(e,LIGAS[k][0],ahora) for e in cuotas.pedir(k+'/odds',regions='eu',markets='h2h,totals',oddsFormat='decimal',**ventana)) if x];time.sleep(.4)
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
        else:out['partidos']=partidos;anotar(h,partidos,ahora);out['dia']=del_dia(partidos,ahora)
    try:resolver(h,ahora)
    except Exception as e:print('::warning::No se han podido leer los resultados:',repr(e))
    limpiar(h,ahora)
    out['resultados']={i:e['res'] for i,e in h['partidos'].items() if 'res' in e}
    out['resumen']=resumen(h)
    escribir(HIST,h);escribir(SALIDA,out)
    n=sum(s['senal'] for x in out['partidos'] for l in x['m'].values() for s in l)
    print(f"valor: {out['estado']}, {len(out['partidos'])} partidos, {n} señales, créditos restantes {out.get('creditos')}, {precios.viejas} cuotas atrasadas descartadas")

def texto_aviso(nuevas,h):
    """Título y texto del aviso: cuántas señales nuevas y las tres primeras con su cuota mínima."""
    n=len(nuevas);l=[]
    for k in sorted(nuevas,key=lambda k:h['partidos'][h['senales'][k]['id']]['inicio'])[:3]:
        s=h['senales'][k];e=h['partidos'][s['id']]
        l.append(f"{e['l']} - {e['v']}: {SIGNOS[s['m']][s['k']]} desde {s['min']:.2f}".replace('.',',')+f" ({s['casa']} {s['mejor']:.2f})".replace('.',','))
    return f"{n} apuesta{'s' if n>1 else ''} de valor nueva{'s' if n>1 else ''}",'. '.join(l)+(f' y {n-3} más.' if n>3 else '.')

def avisar():
    """Dos avisos distintos: las señales nuevas (con su combinada) y, una vez al día, la combinada del día."""
    import avisos
    K=avisos.claves();e=avisos.leer();h=leer(HIST,{'partidos':{},'senales':{}});ahora=datetime.datetime.now(datetime.timezone.utc)
    V=leer(SALIDA,{});hoy=ahora.date().isoformat()
    nuevas=[k for k,s in h['senales'].items() if s.get('r')==REGLA and not s.get('avisado') and cuotas.hora(h['partidos'][s['id']]['inicio'])>ahora]
    dia=V.get('dia',[]) if V.get('generado','')[:10]==hoy and h.get('dia_avisado')!=hoy else []
    dia=dia if all(cuotas.hora(s['inicio'])>ahora for s in dia) else []
    if not K or not e['moviles'] or not (nuevas or dia):print('avisos:',len(nuevas),'señales nuevas,',len(e['moviles']),'móviles');return
    def manda(titulo,texto,tema):
        ok=False
        for x in e['moviles'].values():
            try:r=avisos.enviar(K[0],avisos.abrir(x,K[1]),titulo,texto,tema,86400,avisos.WEB+'#apuestas')
            except Exception as ex:r=type(ex).__name__
            ok|=r=='ok'
            if r!='ok':print('::warning::No ha salido un aviso:',r)
        if ok:print('avisado:',titulo,'|',texto)
        return ok
    if nuevas:
        titulo,texto=texto_aviso(nuevas,h);l=de_senales(h,ahora)
        if len(l)>1:texto+=f" Combinada de señales ({len(l)}), mínima total "+f"{math.ceil(100*math.prod(s['min'] for s in l)-1e-9)/100:.2f}".replace('.',',')+'.'
        if manda('SEÑALES: '+titulo,texto,'apuestas'):
            for k in nuevas:h['senales'][k]['avisado']=True
            escribir(HIST,h)
    if dia and manda(*texto_dia(dia),'combinada'):h['dia_avisado']=hoy;escribir(HIST,h)

def toca():print('si' if pendientes(leer(HIST,{'partidos':{},'senales':{}}),datetime.datetime.now(datetime.timezone.utc)) else 'no')
if __name__=='__main__':{'avisar':avisar,'cierre':cierre,'toca':toca}.get(sys.argv[1] if len(sys.argv)>1 else '',actualizar)()
