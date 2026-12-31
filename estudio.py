"""Prueba histórica de las reglas de la pestaña «Apuestas» (valor.py), con resultados 1X2.

Referencias: Pinnacle y la media del mercado, las dos sin margen. Se apuesta 1 unidad cuando otra cuota paga al menos la mínima. Datos
de football-data.co.uk: LaLiga, Premier, Bundesliga y Ligue 1 desde 2012-13 (su columna de Pinnacle se acaba a mitad de 2025-26).
Hasta 2018-19 la media y la mejor cuota son de otra fuente, con más casas; por eso se miran por separado.

    python estudio.py
"""
import csv,io
import modelo,valor

EPOCAS={'2012-19':range(12,19),'2019-26':range(19,26)}
CASAS={'Bet365 sola':[('B365H','B365D','B365A')],'Bwin sola':[('BWH','BWD','BWA')],'La mejor de varias':[('MaxH','MaxD','MaxA'),('BbMxH','BbMxD','BbMxA')]}
MEDIA=[('AvgH','AvgD','AvgA'),('BbAvH','BbAvD','BbAvA')]

def num(r,opciones):
    for cols in opciones:
        if all(r.get(c) not in (None,'') for c in cols):return [float(r[c]) for c in cols]
def medir(filas):
    """{(época,casa): [apuestas, rendimiento %, margen de error %, ventaja frente al cierre de Pinnacle %, apuestas por temporada]}"""
    R={(e,c):[] for e in EPOCAS for c in CASAS};T={}
    for a,r in filas:
        ref,med,fin=num(r,[('PSH','PSD','PSA')]),num(r,MEDIA),num(r,[('PSCH','PSCD','PSCA')])
        if not ref or not med or r.get('FTR') not in ('H','D','A') or min(ref+med)<=1:continue
        ep=next((e for e,x in EPOCAS.items() if a in x),None)
        if not ep:continue
        p,q=modelo.sin_margen(ref),modelo.sin_margen(med);f=modelo.sin_margen(fin) if fin else None
        for casa,cols in CASAS.items():
            o=num(r,cols)
            if not o:continue
            l=[(o[k]-1 if 'HDA'.index(r['FTR'])==k else -1,o[k]*f[k]-1 if f is not None else None) for k in range(3) if p[k]>=valor.PMIN and o[k]>=valor.minima(p[k],q[k])]
            R[ep,casa]+=l;T.setdefault(casa,{}).setdefault(a,0);T[casa][a]+=len(l)
    out={}
    for (ep,casa),l in R.items():
        n=len(l);c=[v for _,v in l if v is not None];porano=[T.get(casa,{}).get(a,0) for a in EPOCAS[ep]]
        if n<2:out[ep,casa]=[n,None,None,None,porano];continue
        m=sum(b for b,_ in l)/n;s=(sum((b-m)**2 for b,_ in l)/(n-1))**.5
        out[ep,casa]=[n,round(100*m,1),round(196*s/n**.5,1),round(100*float(sum(c))/len(c),1) if c else None,porano]
    return out

def descargar():
    filas=[]
    for a in range(12,min(modelo.temporada(),25)+1):
        for _,cod in valor.LIGAS.values():
            t=modelo.get(f'https://football-data.co.uk/mmz4281/{a:02d}{a+1:02d}/{cod}.csv').decode('utf-8-sig','replace')
            filas+=[(a,r) for r in csv.DictReader(io.StringIO(t))]
    return filas

if __name__=='__main__':
    for (ep,casa),(n,roi,err,clv,porano) in medir(descargar()).items():
        print(f'{ep}  {casa:18s} {n:5d} apuestas   rendimiento {roi} % ± {err}   frente al cierre {clv} %   por temporada {porano}')
