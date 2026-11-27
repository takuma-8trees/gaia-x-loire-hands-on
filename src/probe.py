"""Direct integration probe. This is a test driver, not a deployed Issuer."""
import base64, copy, datetime as dt, json, subprocess, sys, os
from pathlib import Path
from urllib.parse import urlencode
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography import x509

ROOT=Path(__file__).resolve().parent.parent
RUN=ROOT/'run'
PORT=int(os.environ.get('GAIA_HTTPS_PORT','18443'))
URL=f'https://gx.localhost:{PORT}'
def b64(b): return base64.urlsafe_b64encode(b).decode().rstrip('=')
def decode(s): return json.loads(base64.urlsafe_b64decode(s.split('.')[1]+'==='))
def request(path, body=None, content='application/json', name='request', accept='application/vc+jwt'):
    output=RUN/'evidence'/f'{name}.response'
    cmd=['curl','--silent','--show-error','--max-time','90','--cacert',str(RUN/'private/root.crt'),
         '--resolve',f'gx.localhost:{PORT}:127.0.0.1','-H','Accept: '+accept,'-o',str(output),'-w','%{http_code}',URL+path]
    if body is not None:
        inp=RUN/'evidence'/f'{name}.input'
        inp.write_text(body)
        cmd += ['-H','Content-Type: '+content,'--data-binary','@'+str(inp)]
    p=subprocess.run(cmd,capture_output=True,text=True)
    text=output.read_text() if output.exists() else ''
    print(name,p.stdout,p.stderr[:200], text[:400] if not text.startswith('eyJ') else '(signed JWT)')
    return int(p.stdout or 0),text

def sign(payload,actor):
    key=serialization.load_pem_private_key((RUN/'private'/f'{actor}.key').read_bytes(),None)
    did='did:web:gx.localhost:'+actor
    kid=did+('#X509-JWK' if actor=='notary' else '#key-1')
    header={'alg':'PS256','iss':did,'kid':kid,'typ':'vc+jwt','cty':'vc'}
    data=(b64(json.dumps(header).encode())+'.'+b64(json.dumps(payload).encode())).encode()
    return data.decode()+'.'+b64(key.sign(data,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256()))

def vp(vcs, actor='participant', notary_jwt=None):
    envelopes=[]
    for vc in vcs:
        who='notary' if 'gx:VatID' in vc['type'] or 'gx:LeiCode' in vc['type'] else actor
        jwt=notary_jwt if who=='notary' and notary_jwt else sign(vc,who)
        envelopes.append({'@context':'https://www.w3.org/ns/credentials/v2','type':'EnvelopedVerifiableCredential','id':'data:application/vc+jwt,'+jwt})
    return sign({'@context':['https://www.w3.org/ns/credentials/v2'],'type':['VerifiablePresentation'],'verifiableCredential':envelopes},actor)

def main():
    source=ROOT/'src/upstream/participant-fixture.json'
    vcs=json.loads(source.read_text())['verifiableCredential']
    text=json.dumps(vcs).replace('https://gaia-x.eu/','https://gx.localhost/participant/').replace('did:web:gaia-x.eu','did:web:gx.localhost:participant').replace('did:web:registration.lab.gaia-x.eu:v1','did:web:gx.localhost:notary')
    vcs=json.loads(text)
    vcs[0]['credentialSubject']['schema:name']='Example Lab Organization (fictional)'
    for field in ['gx:headquartersAddress','gx:legalAddress']:
        vcs[0]['credentialSubject'][field]['gx:countryCode']='FR'
    now=dt.datetime.now(dt.timezone.utc)
    for vc in vcs:
        vc['validFrom']=(now-dt.timedelta(minutes=1)).isoformat()
        vc['validUntil']=(now+dt.timedelta(days=1)).isoformat()
    token=None
    unknown_status,_=request('/notary/registration-numbers/lei-code/11111111111111111111?'+urlencode({'vcId':'https://gx.localhost/participant/rejected.json','subjectId':'https://gx.localhost/participant/rejected.json#cs'}),name='notary-unknown')
    assert unknown_status==400, 'Unknown mock identifier must not produce a VC'
    status,token=request('/notary/registration-numbers/lei-code/00000000000000000000?'+urlencode({'vcId':'https://gx.localhost/participant/lrn.json','subjectId':'https://gx.localhost/participant/lrn.json#cs'}),name='notary-mock')
    if status!=200: return 1
    vcs[1]=decode(token)
    assert vcs[1]['credentialSubject']['schema:leiCode']=='00000000000000000000'
    assert vcs[1]['evidence']['gx:evidenceURL'].startswith('http://lei-mock:8080/')
    a,b,c=token.split('.')
<<<<<<< HEAD:src/probe.py
    x509.load_pem_x509_certificate((RUN/'private/notary.crt').read_bytes()).public_key().verify(
        base64.urlsafe_b64decode(c+'==='),(a+'.'+b).encode(),
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())
    (RUN/'evidence/notary-decoded.json').write_text(json.dumps(vcs[1],indent=2))
=======
    x509.load_pem_x509_certificate((ROOT/'private/notary.crt').read_bytes()).public_key().verify(
        base64.urlsafe_b64decode(c+'==='),(a+'.'+b).encode(),
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())
    (ROOT/'evidence/notary-decoded.json').write_text(json.dumps(vcs[1],indent=2))
>>>>>>> origin/main:probe.py
    endpoint='/compliance/api/credential-offers/standard-compliance?'+urlencode({'vcid':'https://gx.localhost/participant/compliance.json'})
    signed=vp(vcs,notary_jwt=token)
    status,result=request(endpoint,signed,'application/vp+jwt','valid')
    if status not in (200,201): return 1
    segments=result.split('.')
    certificate=x509.load_pem_x509_certificate((RUN/'private/compliance.crt').read_bytes())
    certificate.public_key().verify(base64.urlsafe_b64decode(segments[2]+'==='),
        (segments[0]+'.'+segments[1]).encode(),padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())
    assert decode(result)['issuer']=='did:web:gx.localhost:compliance'
    assert decode(result)['id']=='https://gx.localhost/participant/compliance.json'
    print('Returned compliance credential: issuer, id, and PS256 signature verified.')
    (RUN/'evidence/valid-decoded.json').write_text(json.dumps(decode(result),indent=2))
    variants={}
    parts=signed.split('.')
    changed=decode(signed); changed['id']='https://gx.localhost/tampered'
    variants['tampered']='.'.join([parts[0],b64(json.dumps(changed).encode()),parts[2]])
    missing=copy.deepcopy(vcs)
    del missing[0]['credentialSubject']['gx:legalAddress']
    variants['missing-legal-address']=vp(missing,notary_jwt=token)
    untrusted=copy.deepcopy(vcs)
    for vc in untrusted:
        if vc['issuer']=='did:web:gx.localhost:participant': vc['issuer']='did:web:gx.localhost:untrusted'
    variants['untrusted-ca']=vp(untrusted,'untrusted',token)
    result_rows=[{'case':'valid','status':status}]
    for name,token2 in variants.items():
        code,body=request(endpoint,token2,'application/vp+jwt',name)
        result_rows.append({'case':name,'status':code,'body':body})
        if code!=400: return 1
<<<<<<< HEAD:src/probe.py
    (RUN/'evidence/results.json').write_text(json.dumps(result_rows,indent=2))
=======
    (ROOT/'evidence/results.json').write_text(json.dumps(result_rows,indent=2))
>>>>>>> origin/main:probe.py
    return 0

if __name__=='__main__': sys.exit(main())
