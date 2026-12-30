# Carga la próxima jornada (partidos y % jugado) y calcula las ligas extranjeras
import datetime,json,os,re,unicodedata
import numpy as np,pandas as pd
import modelo
URL='https://www.quinielafutbol.info/api/proximas-jornadas.json'
LIGAS={'E':['E0','E1','E2'],'SC':['SC0','SC1'],'I':['I1','I2'],'D':['D1','D2'],'F':['F1','F2'],'N':['N1'],'P':['P1'],'B':['B1']}
def clave(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]','',s)
ALIAS={ # nombre en la quiniela -> nombre en football-data
'At. Madrid':'Ath Madrid','Atlético de Madrid':'Ath Madrid','Athletic Club':'Ath Bilbao','Celta Fortuna':'Celta B','Deportivo':'La Coruna','Espanyol':'Espanol',
'R. Oviedo':'Oviedo','Real Oviedo':'Oviedo','R. Valladolid':'Valladolid','R. Zaragoza':'Zaragoza','Racing Santander':'Santander','Racing de Santander':'Santander',
'Rayo Vallecano':'Vallecano','Real Sociedad':'Sociedad','Real Sociedad B':'Sociedad B','Sporting de Gijón':'Sp Gijon','FC Andorra':'Andorra',
'Bayern Múnich':'Bayern Munich','Bayern de Múnich':'Bayern Munich','Borussia Dortmund':'Dortmund','Leipzig':'RB Leipzig','Brujas':'Club Brugge','Union SG':'St. Gilloise','Unión Sg':'St. Gilloise',
'Hull City':'Hull','Ipswich Town':'Ipswich','Manchester City':'Man City','Manchester United':'Man United','Nottingham Forest':"Nott'm Forest",
'Inter de Milán':'Inter','Nápoles':'Napoli','Como 1907':'Como','Olympique De Marsella':'Marseille','PSG':'Paris SG','PSV':'PSV Eindhoven','Psv':'PSV Eindhoven',
'Oporto':'Porto','Sporting De Portugal':'Sp Lisbon','Sporting de Lisboa':'Sp Lisbon','St. Johnstone':'St Johnstone','St. Mirren':'St Mirren',
'Sporting':'Sp Gijon','Sporting Port.':'Sp Lisbon', # en el boleto, «Sporting» a secas es el de Gijón
'R. Madrid':'Real Madrid','R. Sociedad':'Sociedad','R. Sociedad B':'Sociedad B','Racing S.':'Santander','R. Vallecano':'Vallecano','Rayo':'Vallecano','Ath. Club':'Ath Bilbao','Andorra FC':'Andorra','Cultural L.':'Cultural Leonesa','C. Leonesa':'Cultural Leonesa',
'Bayer Leverkusen':'Leverkusen','Bayern Leverk.':'Leverkusen','Eintracht Frankfurt':'Ein Frankfurt','Eintracht':'Ein Frankfurt','B. Munich':'Bayern Munich','Borussia D.':'Dortmund','Borussia Mönchengladbach':"M'gladbach",'Friburgo':'Freiburg','SC. Friburgo':'Freiburg','Mainz 05':'Mainz','Hamburgo':'Hamburg','Wolfsburgo':'Wolfsburg','FC. Colonia':'FC Koln','Colonia':'FC Koln','FC. Augsburgo':'Augsburg','Augsburgo':'Augsburg','FC. Unión Berlín':'Union Berlin','Unión Berlín':'Union Berlin','TSG. Hoffenheim':'Hoffenheim',
'Bolonia':'Bologna','Hellas Verona':'Verona','Inter Milan':'Inter','Marsella':'Marseille','Niza':'Nice','Estrasburgo':'Strasbourg','Nottingham':"Nott'm Forest",'Wolverhampton':'Wolves','Manch. United':'Man United','Manch. City':'Man City',
'Braga':'Sp Braga','Club Brujas':'Club Brugge','Royale Union SG':'St. Gilloise','Royale U. SG':'St. Gilloise','Heart of Midlothian':'Hearts','Airdrieonians':'Airdrie Utd','Raith Rovers':'Raith Rvs'}
ALIAS={clave(k):v for k,v in ALIAS.items()}
def historico():
    """Partidos de las últimas temporadas de cada país."""
    os.makedirs('data/ext',exist_ok=True);ult=modelo.temporada();paises={}
    for pais,codigos in LIGAS.items():
        filas=[]
        for c in codigos:
            for a in range(ult-3,ult+1):
                f=f'data/ext/{c}_{a:02d}{a+1:02d}.csv'
                try:
                    if a==ult or not os.path.exists(f):
                        b=modelo.get(f'https://football-data.co.uk/mmz4281/{a:02d}{a+1:02d}/{c}.csv');open(f,'wb').write(b)
                    d=pd.read_csv(f,encoding='utf-8-sig',encoding_errors='replace',on_bad_lines='skip').dropna(subset=['HomeTeam','FTR'])
                except Exception as e:
                    print('sin datos de',c,a,e);continue
                d['div']=1 if c[-1] in '01' and c not in('E1','SC1') else 2;d['season']=a;filas.append(d)
        if not filas:continue
        D=pd.concat(filas);D['date']=pd.to_datetime(D.Date,dayfirst=True,format='mixed')
        paises[pais]=D.sort_values('date')
    return paises
def estado(D):
    """Elo y forma de los equipos de un país y la división de cada uno."""
    S=modelo.State(espana=False);div={}
    for r in D.itertuples():S.update(r);div[r.HomeTeam]=r.div
    return S,div
def cargar(modelos,equipos_es,goles,cuotas_todas):
    """Próxima jornada: partidos con nombres de football-data, % jugado y cuotas. Añade a goles (los esperados de cada equipo) los cruces extranjeros
    y devuelve también los equipos de esas ligas."""
    hoy=str(datetime.date.today())
    js=json.loads(modelo.get(URL))['jornadas']
    j=next((x for x in sorted(js,key=lambda x:x['fecha']) if x['fecha'][:10]>=hoy and len(x['partidos'])>=15),None)
    if not j:return None,{},set()
    ext={p:estado(D) for p,D in historico().items()}
    nombres={clave(t):t for t in equipos_es}
    for S,div in ext.values():
        for t in div:nombres.setdefault(clave(t),t)
    def nombre(n):
        a=ALIAS.get(clave(n))
        return a if a else nombres.get(clave(n),n)
    lae=(j.get('porcentajesJuego') or {}).get('partidos',{})
    res=[];cuotas={}
    for x in sorted(j['partidos'],key=lambda x:x['numero'])[:15]:
        h,a=nombre(x['local']),nombre(x['visitante']);k=h+'|'+a
        if k not in goles:
            for S,div in ext.values():
                if h in div and a in div:
                    d=pd.Timestamp(x.get('fecha',j['fecha'])[:10])
                    Z=np.nan_to_num(np.array([S.feats(h,a,d,max(div[h],div[a]))],float),nan=1.0)
                    goles[k]=[m.predict(Z)[0] for m in modelos];break
        if k in cuotas_todas:cuotas[k]=cuotas_todas[k]
        p=lae.get(str(x['numero']))
        res.append({'h':h,'a':a,'l':[p['1'],p['X'],p['2']] if p else None})
        if k not in goles:print('sin modelo:',x['local'],'-',x['visitante'])
    ps=sorted(j['partidos'],key=lambda x:x['numero'])[:15]
    return {'id':f"{j['temporada']}-{j['jornada']}",'n':j['jornada'],'fecha':j['fecha'][:10],'m':res,
            'inicio':min((p.get('fecha') or j['fecha'][:10]+'T00:00:00+01:00' for p in ps),key=datetime.datetime.fromisoformat),'oficial':[[p['local'],p['visitante']] for p in ps],'horas':[p.get('fecha') for p in ps]},cuotas,{t for _,div in ext.values() for t in div}
