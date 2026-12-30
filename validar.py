"""Prueba histórica de la Quiniela.

Cada temporada desde 2012-13 se pronostica con un modelo ajustado solo con partidos anteriores a ella, y las variables
de cada partido solo miran lo ocurrido antes. Usa las mismas funciones que la app (modelo.py), así que mide lo que se publica.

    python validar.py                  repite la prueba con los datos de data/, muestra la tabla y guarda metricas.json
    python validar.py partidos.csv     guarda además el pronóstico de cada partido

Medidas: acierto = veces que sale el signo más probable. Brier, log-loss y RPS miden el error de las probabilidades
(cuanto más bajo, mejor). Calibración: cuando se dice un 60 %, ¿ocurre el 60 %?
"""
import json,sys
import numpy as np,pandas as pd
import modelo
DESDE='1213';TRAMOS=[0,.1,.2,.3,.4,.5,.6,.7,.8,1]
nombre=lambda s:f'20{s[:2]}-{s[2:]}'
def cuotas(D):
    """Cuotas medias previas al partido (o las de Bet365 si faltan), ya sin margen, como en la app."""
    out=np.full((len(D),3),np.nan)
    for i,r in enumerate(D[[c for p in ('Avg','BbAv','B365') for c in (p+'H',p+'D',p+'A')]].values.astype(float)):
        for k in (0,3,6):
            if (r[k:k+3]>1).all():out[i]=modelo.sin_margen(r[k:k+3]);break
    return out
def pronosticar(D,X):
    """Pronóstico hacia delante: para cada temporada, el modelo solo ve partidos anteriores a su primer día."""
    P=np.full((len(D),3),np.nan)
    for s in sorted(t for t in D.season.unique() if t>=DESDE):
        te=np.where(D.season==s)[0];tr=np.where((D.date<D.date.iloc[te].min())&(D.season!='0506'))[0]
        L=[m.predict(X[te]) for m in modelo.ajustar(X,D,tr)]
        P[te]=[modelo.signos(modelo.marcadores(l,m)) for l,m in zip(*L)]
    return P
def medias(D):
    """Referencia a ciegas: a cada signo, su frecuencia en las temporadas anteriores de esa división."""
    P=np.full((len(D),3),np.nan)
    for s in D.season.unique():
        for d in (1,2):
            te=(D.season==s)&(D['div']==d);tr=D[(D.season<s)&(D['div']==d)].FTR
            if len(tr):P[te.values]=[(tr==c).mean() for c in 'HDA']
    return P
def medir(P,y):
    o=np.eye(3)[y];p=np.clip(P,1e-9,1);c=np.cumsum(P-o,1)[:,:2]
    r={'acierto':(P.argmax(1)==y).mean(),'brier':((P-o)**2).sum(1).mean(),'logloss':-np.log(p[np.arange(len(y)),y]).mean(),'rps':(c**2).sum(1).mean()/2}
    return {k:round(float(v),5) for k,v in r.items()}
def calibrar(P,y):
    """Por tramos de probabilidad: [desde, hasta, media prevista, frecuencia real, casos]."""
    p=P.ravel();o=np.eye(3)[y].ravel();out=[]
    for a,b in zip(TRAMOS,TRAMOS[1:]):
        k=(p>=a)&(p<b)
        if k.sum()>=100:out.append([a,b,round(float(p[k].mean()),3),round(float(o[k].mean()),3),int(k.sum())])
    return out
def probar(D,X):
    y=D.FTR.map({'H':0,'D':1,'A':2}).values;Q=cuotas(D);P=pronosticar(D,X);B=medias(D)
    k=~np.isnan(P[:,0])&~np.isnan(Q[:,0]) # los mismos partidos para todos
    grupo=lambda m:{'partidos':int(m.sum()),'cuotas':medir(Q[m],y[m]),'modelo':medir(P[m],y[m]),'medias':medir(B[m],y[m]),'siempre1':round(float((y[m]==0).mean()),5)}
    ss=sorted(D.season[k].unique());cur=D.season==D.season.max()
    return {'ultimo':str(D.date.max().date()),'desde':nombre(ss[0]),'hasta':nombre(ss[-1]),'total':grupo(k),
        'divisiones':{str(d):grupo(k&(D['div'].values==d)) for d in (1,2)},
        'calibracion':{'cuotas':calibrar(Q[k],y[k]),'modelo':calibrar(P[k],y[k])},
        'temporadas':{nombre(s):grupo(k&(D.season.values==s)) for s in ss},
        'en_curso':{'temporada':nombre(D.season.max()),'jugados':{str(d):int((cur&(D['div']==d)).sum()) for d in (1,2)}}}
def por_partido(D,X,f):
    """CSV con lo que decía el modelo y lo que decían las cuotas antes de cada partido, y lo que salió."""
    P=pronosticar(D,X);Q=cuotas(D);k=~np.isnan(P[:,0])
    T=pd.DataFrame({'temporada':D.season.map(nombre),'division':D['div'],'fecha':D.date.dt.date,'local':D.HomeTeam,'visitante':D.AwayTeam,'salio':D.FTR.map({'H':'1','D':'X','A':'2'})})
    for n,A in (('modelo',P),('cuotas',Q)):
        for c,s in enumerate('1X2'):T[f'{n}_{s}']=A[:,c].round(4)
    T[k].to_csv(f,index=False);print(int(k.sum()),'partidos en',f)
def guardar(m):json.dump(m,open('metricas.json','w'),indent=1)
if __name__=='__main__':
    D=modelo.leer();X=modelo.variables(D)[0];m=probar(D,X);guardar(m)
    if len(sys.argv)>1:por_partido(D,X,sys.argv[1])
    print(f"{m['total']['partidos']} partidos, de {m['desde']} a {m['hasta']}\n")
    print(f"{'':14s}{'partidos':>9s} |{'acierto: cuotas':>16s}{'modelo':>8s}{'siempre 1':>10s} |{'Brier: cuotas':>14s}{'modelo':>8s} |{'log-loss: cuotas':>17s}{'modelo':>8s} |{'RPS: cuotas':>12s}{'modelo':>8s}")
    for n,g in [('Total',m['total']),('Primera',m['divisiones']['1']),('Segunda',m['divisiones']['2']),*m['temporadas'].items()]:
        c,p=g['cuotas'],g['modelo'];print(f"{n:14s}{g['partidos']:9d} |{100*c['acierto']:15.1f}%{100*p['acierto']:7.1f}%{100*g['siempre1']:9.1f}% |{c['brier']:14.4f}{p['brier']:8.4f} |{c['logloss']:17.4f}{p['logloss']:8.4f} |{c['rps']:12.4f}{p['rps']:8.4f}")
    for n in ('cuotas','modelo'):
        print(f'\nCalibración, {n}: previsto -> ocurrido (casos)');print('  '.join(f'{100*p:.0f}->{100*o:.0f} ({c})' for _,_,p,o,c in m['calibracion'][n]))
