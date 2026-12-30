"""Cuotas recientes de los partidos de la jornada, de The Odds API: Champions, Copa, selecciones, ligas...

La clave gratuita se guarda solo en GitHub (Settings > Secrets and variables > Actions, con el nombre ODDS_API_KEY). No
llega a la web ni se escribe en ningún sitio. Sin clave, o si algo falla, la app sigue con las cuotas de football-data.
Buscar los partidos es gratis; pedir cuotas gasta 1 crédito por competición (2 en la del pleno al 15) de los 500 al mes.
"""
import datetime,difflib,json,os,re,time,unicodedata,urllib.error,urllib.parse,urllib.request
API='https://api.the-odds-api.com/v4/sports/'
SIN=('betfair_ex','matchbook','smarkets') # mercados de intercambio: antes del cierre predicen peor que la media de las casas
PRIMERO=('soccer_spain','soccer_uefa','soccer_fifa','soccer_epl','soccer_italy','soccer_germany','soccer_france','soccer_sweden','soccer_norway')
hora=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00'))

# ---------- nombres: en español en la quiniela, en inglés en la API
SOBRAN=set('fc cf cd ud sd rc ac as sk fk if bk sc ss ssc us ca rcd ce ad afc club de del la el the of futbol football calcio women femenino bc kv krc rsc sv vfb vfl tsg aif ff kaa cfc nk tc osc and y e d 1907 04 05'.split())
IGUALES='''praga praha prague;viena wien vienna;munich munchen;oporto porto;napoles napoli;brujas brugge bruges;lisboa lisbon cp portugal;marsella marseille;
niza nice;colonia koln cologne;copenhague copenhagen kobenhavn;goteborg gotemburgo gothenburg;estocolmo stockholm;basilea basel;atenas athens;
salonica thessaloniki saloniki;belgrado belgrade beograd;varsovia warsaw warszawa;bucarest bucharest bucuresti;gante gent ghent;
amberes antwerp antwerpen;lieja liege;salzburgo salzburg;friburgo freiburg;estrasburgo strasbourg;bolonia bologna;hamburgo hamburg;
augsburgo augsburg;wolfsburgo wolfsburg;estambul istanbul;cracovia krakow;estrella star zvezda;roja red crvena;olympiacos olympiakos;
dinamo dynamo;saint st sankt;real r;atletico at atl;deportivo dep;universitatea u'''
FICHA={v:g.split()[0] for g in IGUALES.replace('\n','').split(';') for v in g.split()}
NOMBRES={ # los que no se parecen, ya sin las palabras que sobran
'psg':'paris saint germain','paris sg':'paris saint germain','athletic':'athletic bilbao','sporting':'sporting gijon','racing':'racing santander','rayo':'rayo vallecano',
'milan':'rossoneri','inter milan':'nerazzurri','inter':'nerazzurri','internazionale':'nerazzurri','celta fortuna':'celta b','celta vigo b':'celta b',
'union sg':'union gilloise','royale union sg':'union gilloise','union saint gilloise':'union gilloise','royale union saint gilloise':'union gilloise',
'olympique lyonnais':'lyon','ol lyonnes':'lyon','lyonnes':'lyon','olympique lyon':'lyon','olympique marsella':'marsella','psv eindhoven':'psv',
'nottingham':'nottingham forest','nottm forest':'nottingham forest','wolves':'wolverhampton wanderers','spurs':'tottenham hotspur','leverkusen':'bayer leverkusen',
'bayern leverk':'bayer leverkusen','b munich':'bayern munich','borussia':'borussia dortmund','estrella roja':'estrella roja belgrado'}
PAISES='''alemania|germany;inglaterra|england;francia|france;italia|italy;espana|spain;portugal;paises bajos|holanda|netherlands|holland;belgica|belgium;
suiza|switzerland;austria;suecia|sweden;noruega|norway;dinamarca|denmark;finlandia|finland;islandia|iceland;escocia|scotland;gales|wales;
irlanda|republica irlanda|rep irlanda|ireland|republic ireland;irlanda norte|northern ireland;polonia|poland;
republica checa|rep checa|chequia|czech republic|czechia;eslovaquia|slovakia;eslovenia|slovenia;croacia|croatia;serbia;
bosnia|bosnia herzegovina|bosnia hercegovina;montenegro;macedonia norte|north macedonia;albania;kosovo;grecia|greece;turquia|turkey|turkiye;
chipre|cyprus;hungria|hungary;rumania|romania;bulgaria;ucrania|ukraine;rusia|russia;bielorrusia|belarus;moldavia|moldova;georgia;armenia;
azerbaiyan|azerbaijan;kazajistan|kazajstan|kazakhstan;israel;estonia;letonia|latvia;lituania|lithuania;luxemburgo|luxembourg;liechtenstein;
san marino;malta;gibraltar;islas feroe|feroe|faroe islands;brasil|brazil;argentina;uruguay;colombia;chile;peru;ecuador;paraguay;bolivia;
venezuela;mexico;estados unidos|ee uu|eeuu|usa|united states;canada;costa rica;panama;honduras;jamaica;haiti;curazao|curacao;
marruecos|morocco;argelia|algeria;tunez|tunisia;egipto|egypt;senegal;ghana;nigeria;camerun|cameroon;costa marfil|ivory coast|cote ivoire;
sudafrica|south africa;cabo verde|cape verde;rd congo|congo|dr congo;mali;japon|japan;corea sur|corea|south korea|korea republic;iran;
irak|iraq;arabia saudi|arabia saudita|saudi arabia;catar|qatar;jordania|jordan;uzbekistan;
emiratos arabes|emiratos arabes unidos|united arab emirates;australia;nueva zelanda|new zealand;china;indonesia'''
PAIS={v:g.split('|')[0] for g in PAISES.replace('\n','').split(';') for v in g.split('|')}
def limpio(s):
    s=re.sub(r'\([^)]*\)','',s.lower()).replace('ø','o').replace('ł','l').replace('đ','d').replace('ß','ss').replace('æ','ae')
    s=unicodedata.normalize('NFKD',s.replace("'",' ')).encode('ascii','ignore').decode();return [t for t in re.sub(r'[^a-z0-9]+',' ',s).split() if t not in SOBRAN]
def canon(s):
    t=' '.join(FICHA.get(x,x) for x in limpio(s));return NOMBRES.get(t,t)
def parecido(a,b):
    """De 0 a 1, cuánto se parecen un nombre de la quiniela y uno de la API."""
    pa,pb=PAIS.get(' '.join(limpio(a))),PAIS.get(' '.join(limpio(b)))
    if pa and pb:return float(pa==pb)
    x,y=canon(a),canon(b);tx,ty=set(x.split()),set(y.split())
    if not tx or not ty:return 0.
    if tx==ty:return 1.
    if ('b' in tx)!=('b' in ty):return .3 # filial y primer equipo no son lo mismo
    corto=min(tx,ty,key=len)
    if (tx<=ty or ty<=tx) and max(map(len,corto))>3:return .95
    # lo que comparten no cuenta (Manchester City y Manchester United): se compara el resto
    igual=lambda u,w:difflib.SequenceMatcher(None,' '.join(sorted(u)),' '.join(sorted(w))).ratio()
    return .3+.6*igual(tx-ty,ty-tx) if tx&ty else igual(tx,ty)
def emparejar(partidos,eventos,estricto=True):
    """partidos: {i:(local,visitante,fecha)}; eventos de la API. Devuelve {i:(evento, True si va con los equipos al revés)}.
    Cada partido se queda con el evento más parecido y cada evento se usa una vez. Sin modo estricto basta con que un equipo
    coincida y la hora sea la misma (nadie juega dos partidos a la vez), y solo en competiciones de España, UEFA o FIFA."""
    op=[]
    for i,(l,v,f) in partidos.items():
        for e in eventos:
            if ('(f)' in (l+v).lower())!=('women' in e['sport_key']):continue
            h=abs((hora(e['commence_time'])-hora(f)).total_seconds())/3600 if f else 0
            if h>36:continue
            for rev in (False,True):
                a,b=(e['away_team'],e['home_team']) if rev else (e['home_team'],e['away_team']);x,y=parecido(l,a),parecido(v,b)
                if min(x,y)>=.75 or not estricto and e['sport_key'].startswith(PRIMERO[:3]) and h<=.1 and max(x,y)>=.95 and min(x,y)>=.3:op.append((x+y-.1*rev-.002*h,i,e,rev))
    out={};usados=set()
    for s,i,e,rev in sorted(op,key=lambda o:-o[0]):
        if i not in out and e['id'] not in usados:out[i]=(e,rev);usados.add(e['id'])
    return out

# ---------- la API
def pedir(ruta,**q):
    q['apiKey']=os.environ['ODDS_API_KEY'].strip()
    for n in range(2):
        try:
            with urllib.request.urlopen(API+ruta+'?'+urllib.parse.urlencode(q),timeout=40) as r:pedir.quedan=r.headers.get('x-requests-remaining') or pedir.quedan;return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if n or e.code not in (429,500,502,503,504):raise
        time.sleep(6)
pedir.quedan=None
def media(evento,rev):
    """Cuota media de las casas para 1, X y 2, y para más y menos de 2,5 goles si la hay."""
    r=[];g=[]
    for c in evento.get('bookmakers',[]):
        if c['key'].startswith(SIN):continue
        for m in c['markets']:
            if m['key']=='h2h':
                p={o['name']:o['price'] for o in m['outcomes']};o=[p.get(evento['home_team']),p.get('Draw'),p.get(evento['away_team'])]
                if all(o) and 1<sum(1/x for x in o)<1.3:r.append(o[::-1] if rev else o)
            elif m['key']=='totals':
                p={o['name']:o['price'] for o in m['outcomes'] if o.get('point')==2.5}
                if len(p)==2:g.append([p['Over'],p['Under']])
    prom=lambda l:[round(sum(x)/len(l),2) for x in zip(*l)] if l else None
    return prom(r),prom(g),len(r)
def buscar(jor):
    """{partido: {'o':cuotas 1X2,'g':más/menos 2,5 o None,'casas':cuántas,'liga':competición}} de los partidos de la jornada que encuentra."""
    if not os.environ.get('ODDS_API_KEY','').strip():print('cuotas: sin clave de The Odds API, se usan solo las de football-data');return {}
    faltan={i:(*o,f) for i,(o,f) in enumerate(zip(jor['oficial'],jor['horas']))};fechas=[hora(f) for f in jor['horas'] if f] or [hora(jor['inicio'])];dia=datetime.timedelta(days=1)
    z=lambda t:t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ');ventana={'commenceTimeFrom':z(min(fechas)-dia),'commenceTimeTo':z(max(fechas)+2*dia)}
    ligas=sorted((s['key'] for s in pedir('') if s.get('group')=='Soccer' and s.get('active') and not s.get('has_outrights')),key=lambda k:next((n for n,p in enumerate(PRIMERO) if k.startswith(p)),99))
    vistos=[];hallados={}
    for k in ligas:
        if not faltan:break
        ev=pedir(k+'/events',**ventana);vistos+=ev;time.sleep(.4)
        for i,x in emparejar(faltan,ev).items():hallados[i]=x;faltan.pop(i)
    usados={e['id'] for e,_ in hallados.values()}
    for i,x in emparejar(faltan,[e for e in vistos if e['id'] not in usados],False).items():hallados[i]=x;faltan.pop(i)
    por={}
    for i,(e,rev) in hallados.items():por.setdefault(e['sport_key'],{})[e['id']]=(i,rev)
    coste=len(por)+(14 in hallados)
    if pedir.quedan is not None and float(pedir.quedan)<coste:print('::warning::The Odds API: quedan',pedir.quedan,'créditos este mes y hacen falta',coste);return {}
    out={}
    for k,ids in por.items():
        for e in pedir(k+'/odds',regions='eu',markets='h2h,totals' if any(i==14 for i,_ in ids.values()) else 'h2h',oddsFormat='decimal',eventIds=','.join(ids)):
            i,rev=ids[e['id']];o,g,n=media(e,rev)
            if o:out[i]={'o':o,'g':g,'casas':n,'liga':k};print(f"cuotas: {i+1:2d} {' - '.join(jor['oficial'][i])} = {e['home_team']} - {e['away_team']}{' (al revés)' if rev else ''}: {o} de {n} casas")
        time.sleep(.4)
    for i in range(15):
        if i not in out:print(f"cuotas: {i+1:2d} {' - '.join(jor['oficial'][i])}: sin cuotas en The Odds API")
    print('cuotas:',len(out),'de 15 partidos; créditos restantes este mes:',pedir.quedan);return out
