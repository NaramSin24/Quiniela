"""Avisos en el móvil: cuáles tocan, qué dicen y cómo se envían.

Al pulsar «Activar avisos», el móvil da una dirección a la que mandarlos. La app la cifra (avisos.js) y se la pasa al flujo «Avisos» de
GitHub, que la guarda en avisos.json. Ese archivo es público, pero solo se puede leer con el código del secreto AVISOS.

    python avisos.py            envía lo que toque ahora
    python avisos.py movil      comprueba el código y apunta el móvil que acaba de activar los avisos
    python avisos.py prueba     manda un aviso de prueba a ese móvil
"""
import base64,datetime,json,os,re,sys,time,urllib.error,urllib.parse,urllib.request,zoneinfo
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
ARCHIVO='avisos.json';WEB='https://naramsin24.github.io/Quiniela/';MADRID=zoneinfo.ZoneInfo('Europe/Madrid')
SERVICIOS=('.push.apple.com','fcm.googleapis.com','.push.services.mozilla.com','.notify.windows.com') # Apple, Chrome, Firefox y Edge
DIAS=('lunes','martes','miércoles','jueves','viernes','sábado','domingo')

# --- Qué toca avisar ---
def dia(t,ahora):
    n=(t.date()-ahora.date()).days;return 'hoy' if n==0 else 'mañana' if n==1 else f'el {DIAS[t.weekday()]} {t.day}'
def nivel(q):
    """Buena, normal o floja, con los mismos límites y el mismo redondeo que en plantilla.html, y qué quiere decir."""
    if q is None:return '',''
    n='buena' if q>=.08 else 'floja' if q<.06 else 'normal'
    return n,f'on 12 € recuperas lo jugado unas {int(100*q+1e-9)} de cada 100 veces.'+(' Para perder menos, mejor espera a otra.' if n=='floja' else '')
def toca(web,h,enviados,ahora):
    """Avisos que tocan ahora: [(jornada, qué queda avisado, tema, título, texto, segundos que vale)].
    De cada jornada: cuándo sale, que cierra (la tarde antes) y el resultado. Por la mañana solo se avisa de lo que cierra ese mismo día."""
    out=[];tarde=ahora.hour>=12;j=web['jornada']
    for i,e in h.items():
        r=e.get('resultado');hace=ahora-datetime.datetime.fromisoformat(e['inicio'])
        if not r or 'resultado' in enviados.get(i,[]) or not tarde or hace.days>9:continue
        a=r['apuestas']['mas'];eur=lambda x:f'{x:.2f}'.replace('.',',').replace(',00','')+' €'
        out.append((i,['resultado'],f"r{e['n']}",f"Jornada {e['n']}: {a['aciertos']} aciertos",f"La apuesta recomendada de {eur(len(e['apuestas']['mas']['cols'])*.75)} "
            +(f"habría cobrado {eur(a['cobrado'])}." if a['cobrado'] else 'no habría cobrado nada.')+f" Los favoritos acertaron {r['favoritos']} de 14.",3*86400))
    if not j:return out
    t=datetime.datetime.fromisoformat(j['inicio']).astimezone(MADRID);ya=enviados.get(j['id'],[]);quedan=int((t-ahora).total_seconds())
    if quedan<3600 or not tarde and t.date()!=ahora.date():return out
    num=j['n'];n,frase=nivel(j.get('recupera'));cierre='cierre' not in ya and quedan<=30*3600;cuando=f'{dia(t,ahora)} a las {t:%H:%M}';como=f'Jornada {n}: c{frase}' if n else ''
    if 'nueva' not in ya:
        p=sum('k' in x for x in j['m']);marcas=['nueva']+['cierre']*cierre;titulo=f'Jornada {num} lista'
        texto=[f'Cierra {cuando}.',f"En {p} partido{'s' if p>1 else ''} cuenta la prórroga." if p else '',como]
    elif cierre:marcas=['cierre'];titulo=f'La jornada {num} cierra {dia(t,ahora)}';texto=[f'{DIAS[t.weekday()].capitalize()} {t.day}, a las {t:%H:%M}.',como or 'Tienes el pronóstico y el código QR en la app.']
    elif n and 'cierre' in ya and 'nivel' not in ya:marcas=[];titulo=f"Jornada {num}: {n}{' para jugar' if n=='buena' else ''}";texto=['C'+frase,f'Cierra {cuando}.']
    else:return out
    return out+[(j['id'],marcas+['nivel']*bool(n),f'j{num}',titulo,' '.join(x for x in texto if x),quedan)]

# --- Cifrado y envío ---
b64=lambda b:base64.urlsafe_b64encode(b).rstrip(b'=').decode()
unb64=lambda s:base64.urlsafe_b64decode(s+'='*(-len(s)%4))
publica=lambda b:ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),b)
crudo=lambda k:k.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
derivar=lambda z,sal,info,n:HKDF(hashes.SHA256(),n,sal,info).derive(z)
def claves():
    """El código del secreto AVISOS son dos claves privadas: la que firma los avisos y la que descifra la dirección de los móviles."""
    s=os.environ.get('AVISOS','').strip()
    if not s:return None
    if not re.fullmatch(r'[\w-]{43}\.[\w-]{43}',s):sys.exit('::error::El secreto AVISOS no es el código que da la app.')
    return [ec.derive_private_key(int.from_bytes(unb64(x),'big'),ec.SECP256R1()) for x in s.split('.')]
def abrir(texto,clave):
    """Descifra lo que cifra avisos.js: una clave pública de un solo uso y el resto con AES-GCM."""
    b=unb64(texto);return json.loads(AESGCM(derivar(clave.exchange(ec.ECDH(),publica(b[:65])),b[:65],b'quiniela avisos',32)).decrypt(bytes(12),b[65:],None))
def cifrar(datos,p256dh,auth,mia=None,sal=None):
    """Cifrado de los avisos web (RFC 8291). Solo lo puede leer el móvil."""
    mia=mia or ec.generate_private_key(ec.SECP256R1());sal=sal or os.urandom(16)
    z=derivar(mia.exchange(ec.ECDH(),publica(p256dh)),auth,b'WebPush: info\0'+p256dh+crudo(mia),32)
    k,n=derivar(z,sal,b'Content-Encoding: aes128gcm\0',16),derivar(z,sal,b'Content-Encoding: nonce\0',12)
    return sal+(4096).to_bytes(4,'big')+bytes([65])+crudo(mia)+AESGCM(k).encrypt(n,datos+b'\2',None)
def firmar(clave,destino):
    """Firma que demuestra que el aviso sale de aquí (RFC 8292)."""
    o=urllib.parse.urlsplit(destino);trozo=lambda x:b64(json.dumps(x,separators=(',',':')).encode())
    c=trozo({'typ':'JWT','alg':'ES256'})+'.'+trozo({'aud':f'{o.scheme}://{o.netloc}','exp':int(time.time())+12*3600,'sub':WEB})
    r,s=utils.decode_dss_signature(clave.sign(c.encode(),ec.ECDSA(hashes.SHA256())))
    return f"vapid t={c}.{b64(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}, k={b64(crudo(clave))}"
def enviar(clave,m,titulo,texto,tema,vale,destino=WEB):
    """Manda un aviso a un móvil. Devuelve 'ok', 'baja' si ya no los quiere, o qué ha fallado."""
    # el iPhone enseña este formato por su cuenta (Declarative Web Push); en otros navegadores lo hace sw.js
    datos=json.dumps({'web_push':8030,'notification':{'title':titulo,'body':texto,'navigate':destino,'lang':'es'}},ensure_ascii=False).encode()
    for espera in (0,5,30):
        time.sleep(espera)
        q=urllib.request.Request(m['endpoint'],data=cifrar(datos,unb64(m['p256dh']),unb64(m['auth'])),headers={'TTL':str(vale),'Urgency':'high','Topic':tema,
            'Content-Type':'application/octet-stream','Content-Encoding':'aes128gcm','Authorization':firmar(clave,m['endpoint'])})
        try:urllib.request.urlopen(q,timeout=30).close();return 'ok'
        except urllib.error.HTTPError as e:
            if e.code in (404,410):return 'baja'
            razon=re.search(r'"reason"\s*:\s*"(\w+)"',e.read(2000).decode('utf-8','replace'));mal=f"{e.code} {razon.group(1) if razon else ''}".strip()
            if e.code<500 and e.code!=429:break
        except OSError as e:mal=type(e).__name__
    return mal

# --- Los tres usos ---
def leer():return json.load(open(ARCHIVO,encoding='utf-8')) if os.path.exists(ARCHIVO) else {'clave':None,'moviles':{},'enviados':{}}
def escribir(e):json.dump(e,open(ARCHIVO,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
def recibido(K):
    """El móvil que manda la app al activar los avisos."""
    if not K:sys.exit('::error::Falta el secreto AVISOS.')
    try:m=abrir(os.environ.get('SUSCRIPCION',''),K[1])
    except Exception:sys.exit('::error::El secreto AVISOS no es el último código que ha dado la app.')
    u=urllib.parse.urlsplit(m['endpoint'])
    if u.scheme!='https' or not u.hostname.endswith(SERVICIOS) or not re.fullmatch(r'\w{8}',m['id']):sys.exit('::error::La dirección no es de un servicio de avisos conocido.')
    return m
def movil():
    K=claves();m=recibido(K);e=leer();firma,cifra=(b64(crudo(k)) for k in K)
    if e['clave']!=[firma,cifra]:e['clave']=[firma,cifra];e['moviles']={} # código nuevo: los móviles de antes ya no se pueden leer
    e['moviles'].pop(m['id'],None);e['moviles'][m['id']]=os.environ['SUSCRIPCION'];e['moviles']=dict(list(e['moviles'].items())[-5:]);escribir(e);print('avisos: móvil apuntado')
def prueba():
    K=claves();r=enviar(K[0],recibido(K),'Los avisos funcionan','Te avisaré cuando salga una jornada, la tarde antes de que cierre y cuando haya resultados.','prueba',3600)
    if r!='ok':sys.exit(f'::error::El aviso de prueba no ha salido: {r}')
    print('avisos: prueba enviada')
def publicada():
    """El aviso abre la app: antes espera a que GitHub Pages publique lo último. Devuelve su dirección."""
    v=json.load(open('version.json'))['v']
    for _ in range(30):
        try:
            if json.load(urllib.request.urlopen(f'{WEB}version.json?t={time.time():.0f}',timeout=15))['v']==v:break
        except (OSError,ValueError):pass
        time.sleep(10)
    return f'{WEB}?v={v}'
def avisar():
    K=claves();e=leer()
    if not K or not e['moviles']:print('avisos: ningún móvil los tiene activados');return
    web=json.loads(re.search(r'const D=(\{.*?\}),K=',open('index.html',encoding='utf-8').read(),re.S).group(1));h=json.load(open('historial.json',encoding='utf-8'))
    lista=toca(web,h,e['enviados'],datetime.datetime.now(MADRID))
    if not lista:print('avisos: nada nuevo');return
    destino=publicada();M={}
    for i,x in list(e['moviles'].items()):
        try:M[i]=abrir(x,K[1])
        except Exception:del e['moviles'][i];print('::warning::Un móvil se apuntó con otro código y se ha quitado. Hay que volver a activar los avisos en la app.')
    for jornada,marcas,tema,titulo,texto,vale in lista:
        r={i:enviar(K[0],m,titulo,texto,tema,vale,destino) for i,m in M.items()}
        for i,x in r.items():
            if x=='baja':del e['moviles'][i],M[i];print('avisos: un móvil los ha desactivado')
            elif x!='ok':print('::warning::No ha salido un aviso:',x)
        if 'ok' in r.values():e['enviados'][jornada]=sorted({*e['enviados'].get(jornada,[]),*marcas});print(f'avisado: {titulo} | {texto}')
    e['enviados']=dict(sorted(e['enviados'].items(),key=lambda x:(x[0].rsplit('-',1)[0],int(x[0].rsplit('-',1)[1])))[-8:]);escribir(e)
if __name__=='__main__':{'movil':movil,'prueba':prueba}.get(sys.argv[1] if len(sys.argv)>1 else '',avisar)()
