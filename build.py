import os
import pandas as pd,numpy as np,glob,json
from sklearn.linear_model import LogisticRegression,PoissonRegressor
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import jornada,io,urllib.request,warnings,datetime,hashlib
warnings.filterwarnings('ignore')
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
def download():
    os.makedirs('data',exist_ok=True)
    t=datetime.date.today();last=t.year%100 if t.month>=7 else t.year%100-1
    for a in range(5,last+1):
        for d in ['SP1','SP2']:
            f=f'data/{d}_{a:02d}{a+1:02d}.csv'
            if a==last or not os.path.exists(f):
                try:open(f,'wb').write(get(f'https://football-data.co.uk/mmz4281/{a:02d}{a+1:02d}/{d}.csv'))
                except Exception as e:
                    if a!=last or t.month not in (7,8):raise
                    print('temporada aún sin publicar:',f,e)
    return sorted(glob.glob('data/SP*.csv'))
rows=[]
for f in download():
    d=pd.read_csv(f,encoding='utf-8-sig',encoding_errors='replace',on_bad_lines='skip').dropna(subset=['HomeTeam','FTR'])
    d['season']=f[-8:-4];d['div']=1 if 'SP1' in f else 2;rows.append(d)
D=pd.concat(rows)
D['date']=pd.to_datetime(D.Date,dayfirst=True,format='mixed')
D=D.sort_values(['date','HomeTeam']).reset_index(drop=True)
def odds(r):
    for p in ['Avg','BbAv','B365']:
        v=[r.get(p+k) for k in 'HDA']
        if all(pd.notna(x) and x>1 for x in v):
            q=1/np.array(v,float);return q/q.sum()
    return np.array([np.nan]*3)
M=np.vstack([odds(r) for r in D.to_dict('records')])
class State:
    def __init__(s):s.elo={};s.h={};s.last={}
    def feats(s,h,a,date,div):
        base=1500 if div==1 else 1350
        eh,ea=s.elo.get(h,base),s.elo.get(a,base)
        def avg(t,n,venue=None):
            g=[x for x in s.h.get(t,[]) if venue is None or x[0]==venue][-n:]
            if not g:return [1.2,1.2,4,4,4.7,4.7,1.3]
            w=0.93**np.arange(len(g))[::-1]
            return list(np.average(np.array([x[1:] for x in g],float),axis=0,weights=w))
        rest=lambda t:min((date-s.last[t]).days,21) if t in s.last else 14
        return [eh+70-ea,div,*avg(h,30),*avg(a,30),*avg(h,15,1),*avg(a,15,0),*avg(h,5),*avg(a,5),rest(h),rest(a)]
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
S=State();X=[]
for r in D.itertuples():
    X.append(S.feats(r.HomeTeam,r.AwayTeam,r.date,r.div));S.update(r)
X=np.array(X,float)
y=D.FTR.map({'H':0,'D':1,'A':2}).values
ok=~np.isnan(M[:,0]);LM=np.log(np.where(ok[:,None],M,1/3))
def poisson_probs(tr,te):
    out=[]
    lam=[]
    for col in ['FTHG','FTAG']:
        m=make_pipeline(StandardScaler(),PoissonRegressor(alpha=.01,max_iter=500)).fit(X[tr],D[col].values[tr]);lam.append(m.predict(X[te]))
    from scipy.stats import poisson
    g=np.arange(11)
    for l,m in zip(*lam):
        T=np.outer(poisson.pmf(g,l),poisson.pmf(g,m))
        rho=-.08
        T[0,0]*=1-l*m*rho;T[0,1]*=1+l*rho;T[1,0]*=1+m*rho;T[1,1]*=1-rho
        p=np.array([np.tril(T,-1).sum(),np.trace(T),np.triu(T,1).sum()]);out.append(p/p.sum())
    return np.array(out)
from scipy.stats import poisson
tr=np.where(D.season!='0506')[0]
ms=[make_pipeline(StandardScaler(),PoissonRegressor(alpha=.01,max_iter=500)).fit(X[tr],D[c].values[tr]) for c in ['FTHG','FTAG']]
cur=D.season.max();now=D.date.max()+pd.Timedelta(days=7)
teams={d:sorted(set(D[(D.season==cur)&(D['div']==d)].HomeTeam)|set(D[(D.season==cur)&(D['div']==d)].AwayTeam)) for d in (1,2)}
allt=[(t,d) for d in (1,2) for t in teams[d]]
pairs=[(h,a,max(dh,da)) for h,dh in allt for a,da in allt if h!=a]
Z=np.array([S.feats(h,a,now,d) for h,a,d in pairs],float)
L,M2=[m.predict(Z) for m in ms];g=np.arange(11);P={}
for (h,a,d),l,m in zip(pairs,L,M2):
    T=np.outer(poisson.pmf(g,l),poisson.pmf(g,m));rho=-.08
    T[0,0]*=1-l*m*rho;T[0,1]*=1+l*rho;T[1,0]*=1+m*rho;T[1,1]*=1-rho;T/=T.sum()
    bucket=lambda x:[float(poisson.pmf(0,x)),float(poisson.pmf(1,x)),float(poisson.pmf(2,x)),float(1-poisson.cdf(2,x))]
    P[h+'|'+a]=[round(float(v),3) for v in [np.tril(T,-1).sum(),np.trace(T),np.triu(T,1).sum(),*bucket(l),*bucket(m)]]
fx={};todas={};goles={}
try:
    f=pd.read_csv(io.BytesIO(get('https://football-data.co.uk/fixtures.csv')),encoding='utf-8-sig')
    for r in f.to_dict('records'):
        o=[r.get('Avg'+k) for k in 'HDA']
        if all(pd.notna(v) for v in o):
            todas[r['HomeTeam']+'|'+r['AwayTeam']]=o
            goles[r['HomeTeam']+'|'+r['AwayTeam']]=[r.get('Avg>2.5'),r.get('Avg<2.5')]
            if r['Div'] in ('SP1','SP2'):fx[r['HomeTeam']+'|'+r['AwayTeam']]=o
except Exception as e:print('sin cuotas:',e)
jor=None
try:
    jor,extra=jornada.cargar(get,State,ms,[t for t,d in allt],P,todas);fx.update(extra)
except Exception as e:print('sin jornada:',repr(e))
# con cuotas, los goles de cada equipo (pleno al 15) salen del mercado y no del modelo
for k in fx:
    if k in P:P[k][3:]=jornada.cubos(*jornada.mercado(fx[k],goles.get(k),P[k]))
data={'ultimo':str(D.date.max().date()),'equipos':allt,'p':P,'cuotas':fx,'jornada':jor}
tpl=open('plantilla.html',encoding='utf-8').read().replace('/*APUESTAS*/',open('apuestas.js',encoding='utf-8').read()).replace('__RED__',open('reducidas.json').read());js=json.dumps(data,separators=(',',':'),sort_keys=True)
ver=hashlib.sha256((tpl+js).encode()).hexdigest()[:12]
html=tpl.replace('__DATA__',js).replace('__VER__',ver)
json.dump({'v':ver},open('version.json','w'))
open('index.html','w',encoding='utf-8').write(html)
print('equipos',len(allt),'cuotas',len(fx),'ultimo',data['ultimo'])
