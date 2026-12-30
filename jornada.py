# Carga la próxima jornada (partidos y % jugado) y calcula las ligas extranjeras
import json,re,unicodedata,datetime,os
import numpy as np,pandas as pd
from scipy.stats import poisson
from scipy.optimize import minimize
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
def marcadores(l,m):
    g=np.arange(11);T=np.outer(poisson.pmf(g,l),poisson.pmf(g,m));rho=-.08
    T[0,0]*=1-l*m*rho;T[0,1]*=1+l*rho;T[1,0]*=1+m*rho;T[1,1]*=1-rho;return T/T.sum()
signos=lambda T:[np.tril(T,-1).sum(),np.trace(T),np.triu(T,1).sum()]
def cubos(l,m):
    cubo=lambda x:[poisson.pmf(0,x),poisson.pmf(1,x),poisson.pmf(2,x),1-poisson.cdf(2,x)]
    return [round(float(v),3) for v in [*cubo(l),*cubo(m)]]
def matriz(l,m):return [round(float(v),3) for v in signos(marcadores(l,m))]+cubos(l,m)
def sin_margen(o):
    """Probabilidades de unas cuotas quitando el margen con un exponente común: no infravalora al favorito."""
    q=1/np.array(o,float);a,b=.5,3.
    for _ in range(50):
        k=(a+b)/2
        if (q**k).sum()>1:a=k
        else:b=k
    q=q**((a+b)/2);return q/q.sum()
def mercado(o,u,p):
    """Goles esperados de cada equipo que reproducen las cuotas 1X2 y las de más/menos 2,5 goles."""
    q=sin_margen(o);over=sin_margen(u)[0] if u and all(pd.notna(v) and v>1 for v in u) else None
    media=lambda c:c[1]+2*c[2]+3.4*c[3];tot=media(p[3:7])+media(p[7:11]);n=np.add.outer(np.arange(11),np.arange(11))>2
    def f(x):
        l,m=np.exp(np.clip(x,-3,2));T=marcadores(l,m);e=((np.array(signos(T))-q)**2).sum()
        return e+((T*n).sum()-over)**2 if over is not None else e+.02*(np.log(l+m)-np.log(tot))**2
    # primero una rejilla y luego se afina: con favoritos muy claros, afinar desde un punto fijo se atasca
    r=np.linspace(-1.8,1.5,23);x0=min(((a,b) for a in r for b in r),key=f)
    return np.exp(minimize(f,x0,method='Nelder-Mead',options={'xatol':1e-4,'fatol':1e-10,'initial_simplex':[x0,(x0[0]+.1,x0[1]),(x0[0],x0[1]+.1)]}).x)
def historico(get,State):
    """Estado (Elo y forma) de cada país y nombres de equipos de sus ligas."""
    os.makedirs('data/ext',exist_ok=True);t=datetime.date.today();ult=t.year%100 if t.month>=7 else t.year%100-1;paises={}
    for pais,codigos in LIGAS.items():
        filas=[]
        for c in codigos:
            for a in range(ult-3,ult+1):
                f=f'data/ext/{c}_{a:02d}{a+1:02d}.csv'
                try:
                    if a==ult or not os.path.exists(f):open(f,'wb').write(get(f'https://football-data.co.uk/mmz4281/{a:02d}{a+1:02d}/{c}.csv'))
                    d=pd.read_csv(f,encoding='utf-8-sig',encoding_errors='replace',on_bad_lines='skip').dropna(subset=['HomeTeam','FTR'])
                except Exception as e:
                    print('sin datos de',c,a,e);continue
                d['div']=1 if c[-1] in '01' and c not in('E1','SC1') else 2;d['season']=a;filas.append(d)
        if not filas:continue
        D=pd.concat(filas);D['date']=pd.to_datetime(D.Date,dayfirst=True,format='mixed')
        paises[pais]=D.sort_values('date')
    return paises
def estado(D,State):
    S=State();div={}
    for r in D.itertuples():S.update(r);div[r.HomeTeam]=r.div
    return S,div
def cargar(get,State,modelos,equipos_es,pares,cuotas_todas):
    hoy=str(datetime.date.today())
    js=json.loads(get(URL))['jornadas']
    j=next((x for x in sorted(js,key=lambda x:x['fecha']) if x['fecha'][:10]>=hoy and len(x['partidos'])>=15),None)
    if not j:return None,{}
    ext={p:estado(D,State) for p,D in historico(get,State).items()}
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
        if k not in pares:
            for S,div in ext.values():
                if h in div and a in div:
                    d=pd.Timestamp(x.get('fecha',j['fecha'])[:10])
                    Z=np.nan_to_num(np.array([S.feats(h,a,d,max(div[h],div[a]))],float),nan=1.0)
                    pares[k]=matriz(*[m.predict(Z)[0] for m in modelos]);break
        if k in cuotas_todas:cuotas[k]=cuotas_todas[k]
        p=lae.get(str(x['numero']))
        res.append({'h':h,'a':a,'l':[p['1'],p['X'],p['2']] if p else None})
        if k not in pares:print('sin modelo:',x['local'],'-',x['visitante'])
    return {'id':f"{j['temporada']}-{j['jornada']}",'n':j['jornada'],'fecha':j['fecha'][:10],'m':res},cuotas
