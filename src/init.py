"""Local laboratory PKI and Compose configuration. Never use for production."""
import base64, datetime as dt, json, os
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ObjectIdentifier

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT/'run'
HOST = 'gx.localhost'
HTTP_PORT = int(os.environ.get('GAIA_HTTP_PORT', '18444'))
HTTPS_PORT = int(os.environ.get('GAIA_HTTPS_PORT', '18443'))
BASE = 'https://' + HOST
for folder in ['private', 'public/participant', 'registry/development/trust-anchors', 'evidence']:
    (RUN / folder).mkdir(parents=True, exist_ok=True)

def pair(name, parent=None, ca=False, tls=False):
    kp, cp = RUN/'private'/f'{name}.key', RUN/'private'/f'{name}.crt'
    if kp.exists():
        return serialization.load_pem_private_key(kp.read_bytes(), None), x509.load_pem_x509_certificate(cp.read_bytes())
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Gaia-X LOCAL LAB '+name)])
    now = dt.datetime.now(dt.timezone.utc)
    builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(parent[1].subject if parent else subject)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now-dt.timedelta(days=1)).not_valid_after(now+dt.timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=1 if ca else None), True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False))
    if tls:
        builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName('gx.localhost'), x509.DNSName('localhost')]), False)
    elif not ca:
        # Test marker exercising the Registry policy check; NOT an actual EV certificate.
        builder = builder.add_extension(x509.CertificatePolicies([x509.PolicyInformation(ObjectIdentifier('2.23.140.1.1'), None)]), False)
    cert = builder.sign(parent[0] if parent else key, hashes.SHA256())
    kp.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    kp.chmod(0o600)
    cp.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key, cert

ca = pair('root', ca=True)
pair('tls', ca, tls=True)
actors = {name: pair(name, ca) for name in ['participant', 'notary', 'compliance', 'registry']}
other = pair('untrusted-root', ca=True)
actors['untrusted'] = pair('untrusted', other)

def b64(b): return base64.urlsafe_b64encode(b).decode().rstrip('=')
for name, (key, cert) in actors.items():
    folder = RUN/'public'/name
    folder.mkdir(exist_ok=True)
    did = 'did:web:'+HOST.replace(':', '%3A')+':'+name
    pub = key.public_key().public_numbers()
    jwk = {'kty':'RSA', 'alg':'PS256', 'n':b64(pub.n.to_bytes(256,'big')), 'e':b64(pub.e.to_bytes(3,'big')),
           'x5c':[base64.b64encode(c.public_bytes(serialization.Encoding.DER)).decode() for c in [cert, other[1] if name=='untrusted' else ca[1]]]}
    (folder/'did.json').write_text(json.dumps({'@context':['https://www.w3.org/ns/did/v1'], 'id':did,
        'verificationMethod':[{'id':did+'#key-1','type':'JsonWebKey2020','controller':did,'publicKeyJwk':jwk}],
        'assertionMethod':[did+'#key-1']}))

root64=base64.b64encode(ca[1].public_bytes(serialization.Encoding.DER)).decode()
(RUN/'registry/development/trust-anchors/trust-anchors.xml').write_text(f'''<TrustServiceStatusList><SchemeInformation><ListIssueDateTime>{dt.datetime.now(dt.timezone.utc).isoformat()}</ListIssueDateTime></SchemeInformation><TrustServiceProviderList><TrustServiceProvider><TSPServices><TSPService><ServiceInformation><ServiceDigitalIdentity><DigitalId><X509Certificate>{root64}</X509Certificate></DigitalId></ServiceDigitalIdentity></ServiceInformation></TSPService></TSPServices></TrustServiceProvider></TrustServiceProviderList></TrustServiceStatusList>''')
(RUN/'registry/development/x509CertificateChain.pem').write_bytes(actors['registry'][1].public_bytes(serialization.Encoding.PEM))
(RUN/'registry/revoked-issuers.txt').write_text('')
did_notary = 'did:web:'+HOST.replace(':','%3A')+':notary'
(RUN/'registry/development/trusted-gxdch.yaml').write_text(json.dumps({'registration-notary':[HOST+'/notary'], 'compliance':[HOST+'/compliance']}))

def env(name):
    return {'BASE_URL':BASE+'/'+name, 'APP_PATH':'', 'PRIVATE_KEY_ALGORITHM':'PS256',
      'PRIVATE_KEY':(RUN/'private'/f'{name}.key').read_text(),
      'X509_CERTIFICATE':(RUN/'private'/f'{name}.crt').read_text()+(RUN/'private/root.crt').read_text(),
      'NODE_EXTRA_CA_CERTS':'/lab/root.crt'}
services={
 'gateway':{'image':'caddy:2.8','ports':[f'127.0.0.1:{HTTPS_PORT}:443',f'127.0.0.1:{HTTP_PORT}:8080'],
   'volumes':['./Caddyfile:/etc/caddy/Caddyfile:ro','./private:/lab:ro','./public:/srv:ro'],
   'networks':{'default':{'aliases':['gx.localhost']}}},
 'memgraph':{'image':'memgraph/memgraph:3.9.0','command':['--log-level=WARNING']},
 'registry':{'image':'registry.gitlab.com/gaia-x/lab/compliance/gx-registry:v2.14.0',
   'environment':{**env('registry'),'ONTOLOGY_VERSION':'development','KUBO_HOST':'127.0.0.1','evsslonly':'true'},
   'volumes':['./private/root.crt:/lab/root.crt:ro','./registry:/data/ipfs/registry:ro']},
 'compliance':{'image':'registry.gitlab.com/gaia-x/lab/compliance/gx-compliance:v2.16.0',
   'environment':{**env('compliance'),'REGISTRY_URL':'http://registry:3000','production':'true',
      'USE_OFFLINE_DOCUMENT_LOADER':'true','dburl':'bolt://memgraph:7687'},
   'volumes':['./private/root.crt:/lab/root.crt:ro'],'depends_on':['registry','memgraph','gateway']},
 'notary':{'image':'registry.gitlab.com/gaia-x/lab/compliance/gaia-x-notary-registrationnumber:v2.11.0',
   'environment':{**env('notary'), 'LEI_CODE_VALIDATION_API':'http://lei-mock:8080/api/v1/lei-records/',
     'VAT_ID_VALIDATION_API':'http://ec.europa.eu/taxation_customs/vies/services/checkVatService',
     'EORI_VALIDATION_API':'https://ec.europa.eu/taxation_customs/dds2/eos/validation/services/validation',
     'OPEN_CORPORATES_VALIDATION_API':'https://api.opencorporates.com/v0.4/companies/search',
     'KR_COMPANY_NUMBER_VALIDATION_API':'https://api.odcloud.kr/api/nts-businessman/v1/status',
     'OFFLINE_CONTEXTS':'true'},'volumes':['./private/root.crt:/lab/root.crt:ro']},
 'wizard':{'image':'node:22-alpine','working_dir':'/app',
    'volumes':['../src/wizard:/app','wizard-node-modules:/app/node_modules','./private/root.crt:/lab/root.crt:ro','./private/participant.key:/lab/participant.key:ro'],
    'environment':{'NEXT_PUBLIC_LAB_MODE':'true','NEXT_PUBLIC_COMPLIANCE_URL':'/compliance/api/credential-offers/standard-compliance',
       'REGISTRATION_NUMBER_NOTARY_BASE_URL':'http://notary:3000', 'BASE_URL':f'http://localhost:{HTTP_PORT}',
       'NODE_EXTRA_CA_CERTS':'/lab/root.crt','STORAGE_PROVIDER':'disk','DISK_STORAGE_PATH':'/tmp/wizard-storage',
       'NEXT_TELEMETRY_DISABLED':'1','PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD':'1','HUSKY':'0'},
    'command':['sh','-c','npm ci --no-audit --no-fund > /tmp/npm-install.log 2>&1 && npm run dev -- --hostname 0.0.0.0']}}
digests = [json.loads(line)[0] for line in (ROOT/'docs/image-digests.jsonl').read_text().splitlines() if line]
for service, digest in zip(services.values(), digests):
    # Both lists are gateway, memgraph, registry, compliance, notary, wizard.
    assert service['image'].rsplit(':',1)[0] == digest.split('@')[0]
    service['image'] = digest
services['lei-mock'] = {'image':services['wizard']['image'],
    'command':['node','/app/server.cjs'],
<<<<<<< HEAD:src/init.py
    'volumes':['../src/lei-mock/server.cjs:/app/server.cjs:ro'],
=======
    'volumes':['./lei-mock/server.cjs:/app/server.cjs:ro'],
>>>>>>> origin/main:init.py
    'networks':['lei-fixture'], 'read_only':True, 'cap_drop':['ALL'],
    'security_opt':['no-new-privileges:true']}
services['notary']['networks'] = ['default', 'lei-fixture']
services['notary']['depends_on'] = ['lei-mock']
<<<<<<< HEAD:src/init.py
(RUN/'compose.json').write_text(json.dumps({'name':os.environ.get('GAIA_LAB_PROJECT','gaiax-loire-hands-on'),'services':services,'volumes':{'wizard-node-modules':{}},'networks':{'default':{},'lei-fixture':{'internal':True}}},indent=2))
(RUN/'compose.json').chmod(0o600)
(RUN/'Caddyfile').write_text('''{
=======
(ROOT/'compose.json').write_text(json.dumps({'name':os.environ.get('GAIA_LAB_PROJECT','gaiax-loire-hands-on'),'services':services,'volumes':{'wizard-node-modules':{}},'networks':{'default':{},'lei-fixture':{'internal':True}}},indent=2))
(ROOT/'compose.json').chmod(0o600)
(ROOT/'Caddyfile').write_text('''{
>>>>>>> origin/main:init.py
 auto_https off
}
https://gx.localhost {
 tls /lab/tls.crt /lab/tls.key
 @did path /participant/* /untrusted/*
 handle @did {
  root * /srv
  file_server
 }
 handle_path /compliance/* {
  reverse_proxy compliance:3000
 }
 handle_path /notary/* {
  reverse_proxy notary:3000
 }
 handle_path /registry/* {
  reverse_proxy registry:3000
 }
 handle {
  reverse_proxy wizard:3000
 }
}
http://:8080 {
 handle_path /compliance/* {
  reverse_proxy compliance:3000
 }
 handle {
  reverse_proxy wizard:3000
 }
}
''')
print('Generated isolated lab configuration (private keys are not printed).')
