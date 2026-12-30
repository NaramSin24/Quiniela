# Datos y modelo de la Quiniela. Lo comparten la app (build.py), la jornada (jornada.py) y la prueba histórica (validar.py)
import datetime,glob,os,time,urllib.error,urllib.request,warnings
from collections import deque
import numpy as np,pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings('ignore')

# ---------- datos
def get(u,intentos=3):
    """Descarga con reintentos: un corte pasajero no debe estropear la actualización."""
    for n in range(intentos):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404 or n==intentos-1:raise
        except OSError:
            if n==intentos-1:raise
        time.sleep(10*(n+1))
def temporada():
    """Año en que empieza la temporada en curso: 26 en 2026-27."""
    t=datetime.date.today();return t.year%100-(t.month<7)
def descargar():
    """Primera y Segunda desde 2005-06. Las temporadas cerradas solo se bajan una vez."""
    os.makedirs('data',exist_ok=True)
    t=datetime.date.today();last=temporada()
    for a in range(5,last+1):
        for d in ['SP1','SP2']:
            f=f'data/{d}_{a:02d}{a+1:02d}.csv'
            if a==last or not os.path.exists(f):
                try:c=get(f'https://football-data.co.uk/mmz4281/{a:02d}{a+1:02d}/{d}.csv')
                except Exception as e:
                    if a!=last or t.month not in (7,8):raise
                    print('temporada aún sin publicar:',f,e);continue
                open(f,'wb').write(c)
def leer():
    """Todos los partidos descargados, en orden."""
    rows=[]
    for f in sorted(glob.glob('data/SP*.csv')):
        d=pd.read_csv(f,encoding='utf-8-sig',encoding_errors='replace',on_bad_lines='skip').dropna(subset=['HomeTeam','FTR'])
        d['season']=f[-8:-4];d['div']=1 if 'SP1' in f else 2;rows.append(d)
    D=pd.concat(rows);D['date']=pd.to_datetime(D.Date,dayfirst=True,format='mixed')
    return D.sort_values(['date','HomeTeam']).reset_index(drop=True)

# ---------- lo que se sabe de cada equipo antes de cada partido
class State:
    """Elo, medias recientes y clasificación. feats() describe un partido solo con lo ocurrido antes; update() lo incorpora."""
    def __init__(s,espana=True):s.elo={};s.h={};s.last={};s.espana=espana;s.tabla={};s.pend=deque()
    def feats(s,h,a,date,div):
        base=1500 if div==1 else 1350
        eh,ea=s.elo.get(h,base),s.elo.get(a,base)
        def avg(t,n,venue=None):
            g=[x for x in s.h.get(t,[]) if venue is None or x[0]==venue][-n:]
            if not g:return [1.2,1.2,4,4,4.7,4.7,1.3]
            w=0.93**np.arange(len(g))[::-1]
            return list(np.average(np.array([x[1:] for x in g],float),axis=0,weights=w))
        rest=lambda t:min((date-s.last[t]).days,21) if t in s.last else 14
        return [eh+70-ea,div,*avg(h,30),*avg(a,30),*avg(h,15,1),*avg(a,15,0),*avg(h,5),*avg(a,5),rest(h),rest(a),*s.motivo(h,a,date,div)]
    def update(s,r):
        h,a=r.HomeTeam,r.AwayTeam;base=1500 if r.div==1 else 1350
        eh,ea=s.elo.get(h,base),s.elo.get(a,base)
        exp=1/(1+10**(-(eh+70-ea)/400));res={'H':1,'D':.5,'A':0}[r.FTR]
        k=20*max(1,abs(r.FTHG-r.FTAG))**.5
        s.elo[h]=eh+k*(res-exp);s.elo[a]=ea-k*(res-exp);s.last[h]=s.last[a]=r.date
        def st(c,dflt):
            v=getattr(r,c,np.nan);return dflt if pd.isna(v) else v
        hs,as_,hc,ac=st('HST',4),st('AST',4),st('HC',4.7),st('AC',4.7)
        ph=3 if res==1 else 1 if res==.5 else 0;pa=3 if res==0 else 1 if res==.5 else 0
        # goles esperados (xG) a medias con los reales; solo en primeras divisiones, donde la prueba histórica dice que mejora
        gh,ga=r.FTHG,r.FTAG;xh,xa=getattr(r,'HxG',np.nan),getattr(r,'AxG',np.nan)
        if r.div==1 and pd.notna(xh) and pd.notna(xa):gh,ga=(gh+xh)/2,(ga+xa)/2
        s.h.setdefault(h,[]).append((1,gh,ga,hs,as_,hc,ac,ph))
        s.h.setdefault(a,[]).append((0,ga,gh,as_,hs,ac,hc,pa))
        if s.espana:s.pend.append((r.date,r.div,r.season,h,a,ph,pa))
    def situacion(s,t,div,date):
        """Lo que se juega un equipo en las últimas 6 jornadas: 'algo' si está a 3 puntos o menos del descenso, de Europa o del
        ascenso; 'nada' si ya no puede bajar ni llegar arriba; '' en los demás casos."""
        n,bajan,arriba=(20,3,(7,)) if div==1 else (22,4,(2,6));T=s.tabla.get(div)
        if not T or t not in T['p'] or len(T['p'])<n or (date-T['dia']).days>30:return '' # la de otra temporada no vale
        quedan=2*(n-1)-T['j'][t]
        if not 1<=quedan<=6:return ''
        if t.endswith(' B'):arriba=() # un filial no puede subir
        p=T['p'][t];c=sorted(T['p'].values(),reverse=True);salvado,descendido=c[n-bajan-1],c[n-bajan]
        if abs(p-(salvado if p<=descendido else descendido))<=3:return 'algo'
        if any(abs(p-(c[k-1] if p<c[k-1] else c[k]))<=3 for k in arriba):return 'algo'
        return 'nada' if p-descendido>3*quedan and all(c[k-1]-p>3*quedan for k in arriba) else ''
    def motivo(s,h,a,date,div):
        """[el local se juega algo y el visitante nada, al revés]. La clasificación solo llega hasta el día anterior."""
        while s.pend and s.pend[0][0]<date:
            dia,d,temporada,l,v,pl,pv=s.pend.popleft()
            if s.tabla.get(d,{}).get('temporada')!=temporada:s.tabla[d]={'temporada':temporada,'p':{},'j':{}}
            s.tabla[d]['dia']=dia
            for t,x in ((l,pl),(v,pv)):s.tabla[d]['p'][t]=s.tabla[d]['p'].get(t,0)+x;s.tabla[d]['j'][t]=s.tabla[d]['j'].get(t,0)+1
        x,z=s.situacion(h,div,date),s.situacion(a,div,date);return [int(x=='algo' and z=='nada'),int(z=='algo' and x=='nada')]
def variables(D):
    """Variables de cada partido (sin mirar su resultado) y estado final de los equipos."""
    S=State();X=[]
    for r in D.itertuples():X.append(S.feats(r.HomeTeam,r.AwayTeam,r.date,r.div));S.update(r)
    return np.array(X,float),S

# ---------- goles esperados y probabilidades
def ajustar(X,D,filas):
    """Dos regresiones de Poisson: goles del local y goles del visitante."""
    return [make_pipeline(StandardScaler(),PoissonRegressor(alpha=.01,max_iter=500)).fit(X[filas],D[c].values[filas]) for c in ['FTHG','FTAG']]
def marcadores(l,m):
    """Probabilidad de cada marcador hasta 10-10, con la corrección de Dixon-Coles para los empates y resultados cortos."""
    g=np.arange(11);T=np.outer(poisson.pmf(g,l),poisson.pmf(g,m));rho=-.08
    T[0,0]*=1-l*m*rho;T[0,1]*=1+l*rho;T[1,0]*=1+m*rho;T[1,1]*=1-rho;return T/T.sum()
signos=lambda T:[np.tril(T,-1).sum(),np.trace(T),np.triu(T,1).sum()]
def cubos(l,m):
    """Probabilidad de que cada equipo marque 0, 1, 2 o más (pleno al 15)."""
    cubo=lambda x:[poisson.pmf(0,x),poisson.pmf(1,x),poisson.pmf(2,x),1-poisson.cdf(2,x)]
    return [round(float(v),3) for v in [*cubo(l),*cubo(m)]]
# En La Quiniela cuenta el resultado con la prórroga y sin los penaltis (norma 39.ª, BOE del 27-7-2005)
RITMO=1.15 # goles por minuto en la prórroga frente al resto del partido: así siguen empatadas el 48 %; en 430 prórrogas reales, el 47 %
def final(T,l,m,dif=0):
    """Marcadores de una eliminatoria al acabar, con la prórroga si la hay. dif: goles de ventaja que trae el local de la ida
    (0 a partido único). Hay prórroga cuando el global queda igualado a los 90 minutos."""
    n=len(T);R=np.zeros((n+7,n+7));R[:n,:n]=T;g=np.arange(7);e=np.outer(poisson.pmf(g,l*RITMO/3),poisson.pmf(g,m*RITMO/3));e/=e.sum()
    for i in range(max(0,-dif),min(n,n-dif)):j=i+dif;R[i,j]-=T[i,j];R[i:i+7,j:j+7]+=T[i,j]*e
    return R
def matriz(l,m,dif=None):
    """1, X, 2 y goles de cada equipo tal como cuentan en La Quiniela. dif=None: partido sin prórroga posible."""
    if dif is None:return [round(float(v),3) for v in signos(marcadores(l,m))]+cubos(l,m)
    R=final(marcadores(l,m),l,m,dif);return [round(float(v),3) for v in signos(R)]+[round(float(v),3) for p in (R.sum(1),R.sum(0)) for v in (*p[:3],p[3:].sum())]
def paso(l,m,dif=0):
    """De los 90 minutos al final: para cada signo a los 90 minutos (filas), cómo acaba. Las cuotas son a 90 minutos y se convierten con esto."""
    T=marcadores(l,m);d=np.subtract.outer(np.arange(len(T)),np.arange(len(T)));out=[]
    for c in (d>0,d==0,d<0):s=np.array(signos(final(T*c,l,m,dif)));out.append([round(float(v),4) for v in s/s.sum()])
    return out
# Primera contra Segunda: solo se cruzan en la Copa y el modelo, que aprende de las ligas, los iguala demasiado. El de Primera marca un 22 % más
# y el de Segunda un 18 % menos. En 45 eliminatorias de Copa (2020-2025) sale 0,29; se modera con 217 de Alemania, Inglaterra e Italia (0,07)
CATEGORIA=.2
def categoria(l,m,dl,dv):k=np.exp(CATEGORIA*(dv-dl));return l*k,m/k

# ---------- cuotas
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
