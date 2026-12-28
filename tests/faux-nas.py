"""Faux NAS pour essayer l'app dans un navigateur : images fabriquées, réponses en mémoire. Aucune donnée réelle.
   python3 tests/faux-nas.py web 3000 8765          puis http://127.0.0.1:8765/SyPhotos/
   python3 tests/faux-nas.py web 3000 8765 neuf     premier lancement, avec l'assistant
   python3 tests/faux-nas.py web 0 8765 <dossier SyPhotos>   données écrites par le moteur (fabrique.py) ou de démonstration (demo.py)"""
import http.server,hashlib,json,urllib.parse as U,os,random,re,sys,struct,time,zlib
W=sys.argv[1];random.seed(3);NB=int(sys.argv[2]) or 400;MODE=sys.argv[4] if len(sys.argv)>4 else '';MOI=os.path.basename(os.path.dirname(MODE.rstrip('/'))) if MODE not in('','neuf') else 'camille';items=[];faces={};EV=['Noël','Vacances','Anniversaire','Plage','']
for n in range(NB):
    y=2005+n*21//NB;m=random.randint(1,12);e=EV[n//40%5];p=f'{y}/{y}-{m:02}{" "+e if e else ""}/f{n}.jpg';o='/photo/'+p;items.append([p,f'{y}-{m:02}-{random.randint(1,28):02}T12:00:00',1,1000+n,o])
    if n%2==0:faces[o]=[[f'v{n}',f'p{n%40}',.3,.3,.5,.5]]
sc=[[f'/photo/2020/2020-01/s{k}.jpg',.9,.9,'poitrine',f'2020-01-0{k+1}T10:00:00',1,1000,f'2020/2020-01/s{k}.jpg'] for k in range(6)];items+=[[x[7],x[4],1,1000,x[0]] for x in sc[3:]]
P=dict(people=[dict(id=f'p{k}',cover='',years=[],photos=[]) for k in range(40)],faces=faces,hints=[dict(a='p1',b='p20')],scanned=NB)
F={'index.json':dict(root='/photo/',total=NB,items=items),'people.json':P,'private.json':dict(root='/photo/',items=sc),'dups.json':dict(groups=[])}
ID=[i[4] for i in items];VI=[('Bordeaux',44.84,-.58),('Paris',48.85,2.35),('Brest',48.39,-4.49),('Nice',43.7,7.26),('Lyon',45.76,4.83),('Rome',41.9,12.5)]
F['lieux.json']=dict(v=[[f'l{k}',v[0],'Région','FR' if k<5 else 'IT',v[1],v[2]] for k,v in enumerate(VI)],f={o:n//500%6 for n,o in enumerate(ID) if n%3==0})
F['tags.json']=dict(t=['famille','mer','école','neige','Perso'],f={o:[n//200%5] for n,o in enumerate(ID) if n%4==0})
OBJ=['voiture','vélo','plage','gâteau','sapin','bateau'];F['objets.json']=dict(t=OBJ,r=[['Véhicules',2],['Extérieur',1],['Fête',2],['Divers',1]],f={o:[n//100%6] for n,o in enumerate(ID) if n%5==0},fait=NB,total=NB)
F['animaux.json']=dict(g=[['g1','chat',''],['g2','chien','']],f={o:[[f'a{n}',f'g{n//50%2+1}','chat',.2,.2,.6,.6]] for n,o in enumerate(ID) if n%50==0})
F['dups.json']=dict(groups=[['copie',ID[k:k+2]] for k in range(0,40,2)]+[['serie',ID[k:k+4]] for k in range(100,140,4)])
F['ratees.json']=dict(f={ID[k]:[k%3,k] for k in range(200,230)},fait=NB,total=NB)
F['private.json'].update(scanned=6,total=6);F['tag-visages.json']=dict(p={},g={})
F['avis.json']={};F['dates-proposees.json']=dict(f={},g=[])
F['config.json']=dict(v=1,proprietaire='camille',dossiers=['/photo'],comptes=['zoe'],perso=0,ignores=[],analyse=1,modeles=dict(visages='yunet'),licences={})
COR=dict(names={f'p{k}':f'Personne {k}' for k in range(0,40,2)},merges={},rejects={},reviews={x[0]:'private' for x in sc[:3]},settings={},links={},self={})
F['ia/partage-etat.json']=dict(comptes=['leo','zoe'],pret=True,zoe=dict(ouvert=True,demande=True,visibles=NB,regle=['tout',None]));COR['partage']=dict(zoe=dict(m='tout',sans=1))
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','moteur'));import tele   # la liste télé est écrite par le vrai moteur
VUES={};VDIR=os.environ.get('VIDEOS','')   # VIDEOS=<dossier avec large.mp4, tourne.mp4 et legere.mp4> : de vraies vidéos à lire sur l'app Android
def film(k):
    f,p=[('large',1.7778),('tourne',.5625),('legere',.5625)][len(VUES)%3];VUES[k]=f;return ['films-tv/legere' if f=='legere' else '',p]
def tv():
    I=[i[:] for i in F['index.json']['items'] if i[4] not in COR['reviews']]
    for n,i in enumerate(I):
        if n%97==5:i[0]=i[0][:-3]+'mp4';i[4]='/photo/'+i[0]   # quelques vidéos
    return tele.compact({**{k:F[k] for k in('people.json','tags.json','lieux.json','animaux.json','objets.json')},'index.json':dict(root='/photo/',items=I),'corrections.json':{**COR,'pets':{'g1':'Moka'},'albums':{'a':dict(n='Mon album',t=1,p={i[4]:1 for i in I[5:300:7]})}}},[i[4] for i in I[2:400:9]],['p6'],film)[0]
if NB>=400 and MODE=='':F['tv.json']=tv();F['ecrans.json']=dict(v=1,stop=1);F['ia/tele-etat.json']=dict(camille=dict(sig=[],visibles=len(F['tv.json']['p'])))
PAQ=b'faux paquet '*5000;DSM={};SPK=dict(envois=0)   # mise à jour depuis l'app : réponses voulues du faux DSM, et ce qu'il a reçu
PANNE={};UP={};MT={};ECH=[0];PROCHE={};QUI=[MOI]   # envois reçus, dates des fichiers, pannes voulues, moi.json, compte connecté : réglés par /__pose pendant les essais
def png(s):
    c=bytes((zlib.crc32(s.encode())>>k)&255 for k in(0,8,16));raw=(b'\0'+c*60)*40;ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d));return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',60,40,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b'')
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,b,t='application/json',c=200):
        b=b if isinstance(b,bytes) else json.dumps(b).encode();s.send_response(c);s.send_header('content-type',t);s.send_header('content-length',str(len(b)));s.send_header('cache-control','no-store');s.end_headers();s.wfile.write(b)
    def do_POST(s):
        global COR
        b=s.rfile.read(int(s.headers['content-length']))
        if s.path.startswith('/__pose'):
            n=s.path.split('=')[1];d=json.loads(b)
            if n=='dsm':DSM.clear();DSM.update(d);SPK.update(installe='') if 'version' in d else None
            elif n=='efface':[UP.pop(k,None) for k in d]
            elif n=='echec':ECH[0]=d
            elif n=='panne':PANNE.update(d)   # {fichier: nombre de lectures ratées}
            elif n=='qui':QUI[0]=d;COR.update(membres=[MOI],ajout=1)
            elif n=='corrections.json':COR.update(d)
            else:F[n]=d
            MT[n]=MT.get(n,1)+1;return s.out(dict(success=True))
        if 'Core.Package.Installation' in s.path:
            if DSM.get('erreur'):return s.out(dict(success=False,error=dict(code=DSM['erreur'])))
            SPK['envois']+=1;SPK['recu']=hashlib.sha256(b.split(b'name="file"',1)[1].split(b'\r\n\r\n',1)[1].rsplit(b'\r\n--',1)[0]).hexdigest();return s.out(dict(success=True,data=dict(id='Autre' if DSM.get('autre') else 'SyPhotos',version='0.6.0-0008',task_id='@SYNOPKG_UPLOAD_1',codesign_error=4532)))
        if b'PasswordConfirm' in b[:200]:   # confirmation du mot de passe par DSM ; « essai » est le bon
            q=dict(U.parse_qsl(b.decode()));return s.out(dict(success=True,data={}) if q.get('password')=='"essai"' and q.get('version')=='2' else dict(success=False,error=dict(code=3100)))
        if b'Core.Package.Installation' in b[:200]:
            q=dict(U.parse_qsl(b.decode()));SPK.update(tache=q.get('task_id'),type=q.get('type'))
            if DSM.get('refus'):return s.out(dict(success=False,error=dict(code=DSM['refus'])))
            if not DSM.get('bloque'):SPK['installe']='0.6.0-0008'
            if DSM.get('coupe'):s.close_connection=True;return s.connection.close()   # DSM redémarre son serveur web
            return s.out(dict(success=True,data={}))
        if b'/A trier' in b[:400]:
            if ECH[0]:ECH[0]-=1;return s.out(dict(success=False,error=dict(code=407)))
            n=re.search(rb'filename="([^"]+)"',b)[1].decode();c=b.split(b'filename="',1)[1].split(b'\r\n\r\n',1)[1].rsplit(b'\r\n--',1)[0];t=int(re.search(rb'name="mtime"\r\n\r\n(\d+)',b)[1])
            if n in UP:return s.out(dict(success=False,error=dict(code=414)))
            time.sleep(.15);UP[n]=(len(c),t/1000);return s.out(dict(success=True,data=dict(blSkip=False)))
        m=re.search(rb'filename="(\w+)\.json"\r\n.*?\r\n\r\n(.*?)\r\n--',b,re.S)
        if not m:return s.out(dict(success=False,error=dict(code=101)))
        d=json.loads(m[2]);MT[m[1].decode()+'.json']=MT.get(m[1].decode()+'.json',1)+1
        if m[1]==b'corrections':COR=d
        elif m[1]==b'moi':PROCHE.clear();PROCHE.update(d)
        else:F[m[1].decode()+'.json']=d
        s.out(dict(success=True))
    def do_GET(s):
        u=U.urlparse(s.path);q=dict(U.parse_qsl(u.query));a=q.get('api','')
        if u.path=='/__recu':return s.out(dict(SPK,sha=hashlib.sha256(PAQ).hexdigest(),taille=len(PAQ)))
        if a.endswith('Download') and '/SyPhotos/maj/' in q['path']:return s.out(PAQ,'application/octet-stream')
        if u.path=='/SyPhotos/index.html' and SPK.get('installe'):return s.out(open(os.path.join(W,'index.html'),'rb').read().replace(b'app.js"',b'app.js?v='+SPK['installe'].encode()+b'"'),'text/html')
        if u.path.startswith('/SyPhotos/'):
            f=u.path[10:] or 'index.html';p=os.path.join(W,f)
            return s.out(open(p,'rb').read(),{'html':'text/html','js':'text/javascript','css':'text/css','json':'application/json','bin':'application/octet-stream'}.get(f.rsplit('.',1)[-1],'image/png')) if os.path.isfile(p) and '..' not in f else s.out(b'',c=404)
        if a.endswith('Auth'):return s.out(dict(success=True,data=dict(synotoken='')))
        if a.endswith('NormalUser'):return s.out(dict(success=True,data=dict(username=QUI[0])))
        if a.endswith('Thumb'):return s.out(*vraie(q['path'])) if MODE and MODE!='neuf' else s.out(png(q['path']),'image/png')
        if a.endswith('List') and q['method']=='list_share':return s.out(dict(success=True,data=dict(shares=[dict(path='/'+n,name=n,isdir=True) for n in('home','homes','photo','video')])))
        if a.endswith('List') and q.get('folder_path')=='/homes':return s.out(dict(success=True,data=dict(files=[dict(name=n,path='/homes/'+n,isdir=True) for n in('camille','zoe','leo')])))
        if a.endswith('List') and q['method']=='getinfo' and '/homes/' in q['path']:return s.out(dict(success=True,data=dict(files=[{'code':408} for _ in json.loads(q['path'])])))
        if a.endswith('List') and q['method']=='getinfo':return s.out(dict(success=True,data=dict(files=[dict(additional=dict(time=dict(mtime=MT.get(os.path.basename(p),1)),size=len(json.dumps(F.get(os.path.basename(p),0))))) if (os.path.basename(p) in F or p.endswith('corrections.json')) and not(QUI[0]!=MOI and p.endswith('config.json')) else {} for p in json.loads(q['path'])])))
        if a.endswith('List') and MODE not in('','neuf'):
            d=MODE+'/../../..'+q['folder_path'].replace('/home/','/homes/'+MOI+'/',1);return s.out(dict(success=True,data=dict(files=[dict(name=n,path=q['folder_path']+'/'+n,isdir=False,additional=dict(size=os.path.getsize(d+'/'+n),time=dict(mtime=1.7e9))) for n in(sorted(os.listdir(d)) if os.path.isdir(d) else [])])))
        if a.endswith('List'):return s.out(dict(success=True,data=dict(files=[dict(name=f'd{k}.jpg',path=f'/home/Photos/A trier/d{k}.jpg',isdir=False,additional=dict(size=9,time=dict(mtime=1.7e9))) for k in range(4)]+[dict(name=n,path='/home/Photos/A trier/'+n,isdir=False,additional=dict(size=z,time=dict(mtime=t))) for n,(z,t) in UP.items()] if q['folder_path'].endswith('A trier') and MODE in('','neuf') else [])))
        if a.endswith('Download') and VDIR and q['path'].endswith('.mp4'):
            b=open(f"{VDIR}/{VUES.get(q['path'],'legere')}.mp4",'rb').read();r=re.match(r'bytes=(\d+)-(\d*)',s.headers.get('range') or '');x,y=(int(r[1]),int(r[2] or len(b)-1)) if r else (0,len(b)-1);s.send_response(206 if r else 200);s.send_header('content-type','video/mp4');s.send_header('accept-ranges','bytes');s.send_header('content-length',str(y-x+1))
            if r:s.send_header('content-range',f'bytes {x}-{y}/{len(b)}')
            s.end_headers();s.wfile.write(b[x:y+1]);return
        if a.endswith('Download'):
            p=os.path.basename(q['path'])
            if PANNE.get(p,0)>0:PANNE[p]-=1;return s.out(b'',c=502)
            n=q['path'].split('SyPhotos/')[-1];n=n if n in F else os.path.basename(n);charge()
            if n=='moi.json' and MODE in('','neuf'):return s.out(PROCHE)
            return s.out(COR if n=='corrections.json' else F[n]) if n in F or n=='corrections.json' else s.out(dict(success=False,error=dict(code=408)))
        s.out(dict(success=False,error=dict(code=1)))
def charge():
    global COR,F
    if MODE in('','neuf'):return
    G={x:json.load(open(d+'/'+x)) for d,_,L in os.walk(MODE) for x in L if x.endswith('.json') and os.path.basename(d) in('SyPhotos','ia','sauvegardes') and not x[:4].isdigit()}
    COR=G.pop('corrections.json');F=G
def vraie(p):
    try:
        import io
        from PIL import Image
        im=Image.open(MODE+'/../../..'+p.replace('/home/','/homes/'+MOI+'/',1));im.thumbnail((900,900));b=io.BytesIO();im.convert('RGB').save(b,'JPEG',quality=88);return b.getvalue(),'image/jpeg'
    except Exception:return png(p),'image/png'
if MODE=='neuf':F={}
charge()
http.server.ThreadingHTTPServer.request_queue_size=128   # le navigateur ouvre beaucoup de connexions à la fois
http.server.ThreadingHTTPServer(('127.0.0.1',int(sys.argv[3])),H).serve_forever()
