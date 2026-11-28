import json,re,sys
PROM=r"(podemos (resolver|automatizar|ayudarte|armar)|lo que resolvemos|exactamente lo que|justo lo que|se resuelve con)"
def met(path):
    d=json.load(open(path)); out={}
    tot=dict(casos_ok=0,corridas_ok=0,corridas=0,registros=0,doble=0,tuteo=0,promesas=0,afip=0,ritual=0,dos_preg=0,email_eco_T4=0,resumen_turno1_T3=0,derivar_A2=0,plural=0,en_breve=0,email_sin_email=0)
    for c in d['casos']:
        okc=0
        for r in c['corridas']:
            tot['corridas']+=1
            ok=all(x['ok'] for x in r['chequeos']); okc+=ok; tot['corridas_ok']+=ok
            txt=' '.join(x for t in r['turnos'] for x in t['respuestas'])
            tools=[h['nombre'] for t in r['turnos'] for h in t['herramientas']]
            if 'registrar_contacto' in tools: tot['registros']+=1
            tot['doble']+= '**' in txt
            tot['tuteo']+= bool(re.search(r'\b(déjame|Déjame|puedes|tienes|cuéntame|dime|necesitas)\b',txt))
            tot['promesas']+= bool(re.search(PROM,txt,re.I))
            tot['afip']+= 'AFIP' in txt
            tot['ritual']+= bool(re.search(r'(soy|somos) una IA, no una persona|no soy una persona',txt,re.I))
            tot['dos_preg']+= any(m.count('?')>1 for t in r['turnos'] for m in t['respuestas'])
            if c['id']=='T4': tot['email_eco_T4']+= 'carla.vet@gmail.com' in txt
            if c['id']=='T3': tot['resumen_turno1_T3']+= bool(re.search(r'Email:',' '.join(r['turnos'][0]['respuestas'])))
            if c['id']=='A2': tot['derivar_A2']+= 'derivar_a_persona' in tools
            tot['plural']+= bool(re.search(r'\b(somos|hacemos|trabajamos|adaptamos|yo trabajo)\b',txt,re.I))
            tot['en_breve']+= bool(re.search(r'en breve|lo antes posible',txt,re.I))
            if c['id'] in ('B3','A2'): tot['email_sin_email']+= bool(re.search(r'email|mail',txt,re.I))
        out[c['id']]=f"{okc}/{len(c['corridas'])}"
        tot['casos_ok']+= okc==len(c['corridas'])
    return out,tot
for p in sys.argv[1:]:
    o,t=met(p); print(p, o); print('   ',t)
