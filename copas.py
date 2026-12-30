"""¿Qué partidos de la jornada pueden tener prórroga? En La Quiniela cuenta, pero no los penaltis (norma 39.ª, BOE del 27-7-2005).

En 611 eliminatorias de Copa a partido único (2020-2025) hubo un 23 % de empates a los 90 minutos y solo un 10 % al final.
Con la clave de The Odds API la competición viene con las cuotas. Sin ella se deduce de los equipos y de las fechas.
"""
import datetime,json
import cuotas,historial,modelo
UNICO=('soccer_spain_copa_del_rey','soccer_germany_dfb_pokal','soccer_fa_cup') # copas a partido único y con prórroga
FINALES=('soccer_uefa_champs_league','soccer_uefa_europa_league','soccer_uefa_europa_conference_league','soccer_uefa_nations_league')
# Semanas de Copa, para reconocerla sin la clave cuando juegan dos equipos de la misma categoría o el local es de más abajo.
# Se apuntan cada temporada. La Supercopa no está: la de 2027 va directa a penaltis
COPA={26:[('2027-01-05','2027-01-07'),('2027-01-12','2027-01-14'),('2027-02-09','2027-02-11'),('2027-03-02','2027-03-04')]}
def anteriores(jor):
    """Partidos ya jugados de las jornadas anteriores: ahí está la ida de casi todas las eliminatorias a doble partido."""
    out=[];t=jor['id'].rsplit('-',1)[0]
    for n in range(jor['n']-1,max(0,jor['n']-9),-1):
        try:j=json.loads(modelo.get(historial.URL.format(f'{t}-{n}'),1))['jornada']
        except Exception:continue # aún sin resultados
        out+=[(p['local'],p['visitante'],cuotas.hora(p.get('fecha') or j['fecha']),p['golesLocal'],p['golesVisitante']) for p in j['partidos'] if p.get('golesLocal') is not None and p.get('golesVisitante') is not None]
    return out
def ida(l,v,f,previos):
    """Goles de ventaja que trae el local si este partido es la vuelta de una eliminatoria; None si no lo es o no se sabe."""
    pais=lambda s:' '.join(cuotas.limpio(s)) in cuotas.PAIS;selecciones=pais(l) and pais(v)
    for a,b,d,ga,gb in previos:
        n=(f.date()-d.date()).days
        # en clubes, la ida es entre semana: una semana antes, o tres en las semifinales de Copa. En junio, promoción de ascenso; en marzo, selecciones
        if selecciones:cuadra=f.month==3 and 2<=n<=5
        else:cuadra=f.month==6 and 2<=n<=9 or d.weekday() in (1,2,3) and (5<=n<=9 or 19<=n<=23)
        if cuadra and ('(f)' in a.lower())==('(f)' in l.lower()) and cuotas.parecido(a,v)>=.75 and cuotas.parecido(b,l)>=.75:return gb-ga
def ventaja(l,v,f,dl,dv,fuera,liga,en_liga,previos):
    """None: no puede haber prórroga. 0: eliminatoria a partido único. Otro número: vuelta, con esa ventaja del local en la ida.
    dl y dv: división de cada equipo español (None si no está en Primera ni Segunda); fuera: alguno es de una liga extranjera;
    liga: competición según The Odds API, si se sabe; en_liga: el partido está en el calendario de Primera o Segunda."""
    dia=f.date().isoformat();semana=any(a<=dia<=b for a,b in COPA.get(modelo.temporada(),[]))
    if liga:copa=liga in UNICO;espana=liga==UNICO[0]
    else:copa=espana=bool(dl!=dv if dl and dv else dv and not fuera and semana) or bool(dl and dv and semana and not en_liga)
    if liga and not copa and not liga.startswith(('soccer_uefa','soccer_fifa')):return None # una liga, o una copa que va directa a penaltis
    if not liga and dl and dv and not copa and (en_liga or f.month!=6 and f.weekday() not in (1,2,3)):return None # partido de Liga
    d=ida(l,v,f,previos) if liga or 2<=f.month<=6 else None # en verano, algunas ligas repiten rival a mitad de temporada
    if d is not None:return d
    if copa:return None if espana and '02-08'<=dia[5:]<='04-10' else 0 # las semifinales de la Copa del Rey son a doble partido
    return 0 if liga and liga.startswith(FINALES) and 'qualif' not in liga and '05-15'<=dia[5:]<='06-30' else None # finales europeas
def marcar(jor,div,fuera,ligas,en_liga):
    """Para cada partido de la jornada, su ventaja() o None. div: división de cada equipo español; fuera: equipos de ligas
    extranjeras; ligas: {partido: competición}; en_liga(local, visitante, fecha)."""
    h=[cuotas.hora(f or jor['inicio']) for f in jor['horas']]
    previos=anteriores(jor) if any(2<=f.month<=6 or f.month in (7,8) and i in ligas for i,f in enumerate(h)) else []
    return [ventaja(*o,f,div.get(x['h']),div.get(x['a']),x['h'] in fuera or x['a'] in fuera,ligas.get(i),en_liga(x['h'],x['a'],f),previos) for i,(o,x,f) in enumerate(zip(jor['oficial'],jor['m'],h))]
