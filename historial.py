"""Historial real de la Quiniela.

Antes de que empiece cada jornada se guarda en historial.json el pronóstico y la apuesta que recomienda la app para un
gasto de referencia. Cuando se ha jugado, se compara con el resultado y los premios oficiales. Una vez empezado el primer
partido, lo guardado ya no se toca: comprobar.py lo vigila y el historial de git deja fecha de cada cambio.
"""
import datetime,json,os,subprocess
import jornada,modelo
ARCHIVO='historial.json';EUROS=12;PRECIO=.75
URL='https://www.quinielafutbol.info/api/jornadas/{}.json'
def leer():return json.load(open(ARCHIVO,encoding='utf-8')) if os.path.exists(ARCHIVO) else {}
def escribir(h):json.dump(h,open(ARCHIVO,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
def inicio(e):return datetime.datetime.fromisoformat(e['inicio'])
def probabilidades(web):
    """Las mismas que enseña la app en los 14 partidos: de las cuotas si las hay, si no del modelo, si no de lo que juega la gente.
    En las eliminatorias, x['k'] lleva las cuotas (a 90 minutos) al resultado con prórroga, que es el que cuenta."""
    out=[]
    for x in web['jornada']['m'][:14]:
        k=x['h']+'|'+x['a']
        if k in web['cuotas']:q=modelo.sin_margen(web['cuotas'][k]);out.append(('cuotas',[float(sum(q[r]*x['k'][r][s] for r in range(3))) if 'k' in x else float(q[s]) for s in range(3)]))
        elif k in web['p']:out.append(('modelo',web['p'][k][:3]))
        elif x['l'] and sum(x['l'])>0:out.append(('gente',[v/sum(x['l']) for v in x['l']]))
        else:return None
    return out
def apostar(P,gente,modos):
    r=subprocess.run(['node','apostar.js'],input=json.dumps({'P':P,'gente':gente,'euros':EUROS,'modos':modos}),capture_output=True,text=True,encoding='utf-8',check=True)
    return json.loads(r.stdout)
def guardar(h,web,ahora):
    """Guarda la próxima jornada, o la actualiza si aún no ha empezado."""
    j=web['jornada'];v=j and h.get(j['id'])
    if not j or ahora>=inicio(j) or v and ahora>=inicio(v):return
    P=probabilidades(web)
    if not P:print('historial: falta algún partido, no se guarda la jornada',j['n']);return
    gente=[[v/sum(x['l']) for v in x['l']] if x['l'] and sum(x['l'])>0 else None for x in j['m'][:14]]
    x=j['m'][14];g=web['p'].get(x['h']+'|'+x['a']);cual=lambda v:'012M'[max(range(4),key=lambda i:v[i])]
    e={'n':j['n'],'fecha':j['fecha'],'inicio':j['inicio'],
       'partidos':[[*o,f,*[round(v,4) for v in p]] for o,(f,p) in zip(j['oficial'],P)],
       'pleno':[*j['oficial'][14],*([cual(g[3:7]),cual(g[7:11])] if g else [None,None])],
       'apuestas':apostar([p for _,p in P],gente,['mas','premio'] if all(gente) else ['mas'])}
    e['tipos']=e['apuestas'].pop('tipos')
    r=[a.pop('recupera') for a in e['apuestas'].values()]
    if all(gente):e['recupera']=r[0] # probabilidad de recuperar lo jugado: dice si es buena jornada. Sin los % de la gente no es fiable
    if not v or {k:x for k,x in v.items() if k!='guardado'}!=e:h[j['id']]={**e,'guardado':ahora.isoformat(timespec='minutes')}
def comparar(e,signos,pleno,premios):
    """Aciertos y dinero de lo guardado. premios: {aciertos: euros por columna}."""
    fav=['1X2'[max(range(3),key=lambda k:p[3+k])] for p in e['partidos']];ok=pleno is not None and pleno==f"{e['pleno'][2]}-{e['pleno'][3]}";r={}
    def cobra(a):
        n=[sum(x==y for x,y in zip(c,signos)) for c in a['cols']]
        cobrado=sum(premios.get(k,0) for k in n if k>=10)+(premios.get(15,0) if max(n)==14 and ok else 0)
        return {'aciertos':max(n),'cobrado':round(cobrado,2)}
    for modo,a in e['apuestas'].items():r[modo]=cobra(a)
    t={'tipos':{k:cobra(a) for k,a in e['tipos'].items()}} if 'tipos' in e else {}
    return {**t,'signos':''.join(signos),'pleno':pleno,'pleno_acertado':ok,'favoritos':sum(x==y for x,y in zip(fav,signos)),
            'esperados':round(sum(max(p[3:6]) for p in e['partidos']),2),'apuestas':r}
def resolver(h,ahora):
    """Busca el resultado oficial de las jornadas guardadas que ya se han jugado."""
    nombre=lambda t:jornada.clave(jornada.ALIAS.get(jornada.clave(t),t))
    for i,e in h.items():
        if 'resultado' in e or ahora<inicio(e):continue
        try:j=json.loads(modelo.get(URL.format(i)))['jornada']
        except Exception as x:print('historial: aún no hay resultado de',i,repr(x));continue
        signos=(j.get('combinacion') or {}).get('signos') or [];premios={p['aciertos']:p['premioEuros'] for p in j.get('premios') or [] if p['categoria']!='Elige 8'}
        if j.get('estado')!='finalizado' or len(signos)<14 or not all(s in '1X2' for s in signos[:14]) or not set(range(10,15))<=set(premios):continue
        for a,b in zip(e['partidos'],sorted(j['partidos'],key=lambda p:p['numero'])):
            if (nombre(a[0]),nombre(a[1]))!=(nombre(b['local']),nombre(b['visitante'])):print('::warning::Historial: en la jornada',i,'no coincide un partido:',*a[:2],'|',b['local'],b['visitante'])
        e['resultado']=comparar(e,signos[:14],j['combinacion'].get('pleno15'),premios)
def resumen(h):
    """Lo que enseña la app, de la jornada más reciente a la más antigua."""
    out=[]
    for i,e in sorted(h.items(),key=lambda x:x[1]['inicio'],reverse=True):
        r=e.get('resultado');a={}
        for m,x in e['apuestas'].items():a[m]={'t':x['tipo'],'g':round(len(x['cols'])*PRECIO,2),**({'n':r['apuestas'][m]['aciertos'],'c':r['apuestas'][m]['cobrado']} if r else {})}
        t={k:{'t':x['tipo'],'g':round(len(x['cols'])*PRECIO,2),'n':r['tipos'][k]['aciertos'],'c':r['tipos'][k]['cobrado']} for k,x in e.get('tipos',{}).items()} if r else {}
        out.append({**({'t':t} if t else {}),'n':e['n'],'f':e['fecha'],'a':a,**({'q':e['recupera']} if 'recupera' in e else {}),**({'v':r['favoritos'],'e':r['esperados']} if r else {})})
    return out
