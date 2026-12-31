"""Prueba histórica de las reglas de la pestaña «Apuestas» (valor.py).

Referencia: Pinnacle sin margen. Se apuesta 1 unidad cuando otra cuota paga al menos la mínima. Datos de football-data.co.uk,
LaLiga, Premier, Bundesliga y Ligue 1 desde 2012-13 (su columna de Pinnacle se acaba a mitad de 2025-26).

    python estudio.py
"""
import csv,io
import modelo,valor

CASAS={'Bet365 sola':('B365H','B365D','B365A'),'Bwin sola':('BWH','BWD','BWA'),'La mejor de varias':('MaxH','MaxD','MaxA')}

def medir(filas):
    """{casa: [apuestas, rendimiento %, margen de error %, ventaja frente al cierre %]} con las reglas de valor.py."""
    R={c:[] for c in CASAS}
    num=lambda r,cols:[float(r[c]) for c in cols] if all(r.get(c) not in (None,'') for c in cols) else None
    for r in filas:
        ref=num(r,('PSH','PSD','PSA'));fin=num(r,('PSCH','PSCD','PSCA'))
        if not ref or r.get('FTR') not in ('H','D','A'):continue
        p=modelo.sin_margen(ref);q=modelo.sin_margen(fin) if fin else None
        for casa,cols in CASAS.items():
            o=num(r,cols)
            if not o:continue
            for k in range(3):
                if p[k]>=valor.PMIN and o[k]>=valor.minima(p[k]):
                    R[casa].append((o[k]-1 if 'HDA'.index(r['FTR'])==k else -1,o[k]*q[k]-1 if q is not None else None))
    out={}
    for casa,l in R.items():
        n=len(l)
        if n<2:out[casa]=[n,None,None,None];continue
        m=sum(b for b,_ in l)/n;s=(sum((b-m)**2 for b,_ in l)/(n-1))**.5;c=[v for _,v in l if v is not None]
        out[casa]=[n,round(100*m,1),round(196*s/n**.5,1),round(100*sum(c)/len(c),1) if c else None]
    return out

def descargar():
    filas=[]
    for a in range(12,modelo.temporada()+1):
        for _,cod in valor.LIGAS.values():
            t=modelo.get(f'https://football-data.co.uk/mmz4281/{a:02d}{a+1:02d}/{cod}.csv').decode('utf-8-sig','replace')
            filas+=list(csv.DictReader(io.StringIO(t)))
    return filas

if __name__=='__main__':
    for casa,(n,roi,err,clv) in medir(descargar()).items():
        print(f'{casa:20s} {n:5d} apuestas   rendimiento {roi} % ± {err}   frente al cierre {clv} %')
