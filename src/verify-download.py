"""Verify the four credentials actually downloaded from Wizard, offline."""
import base64, json
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

root = Path(__file__).resolve().parent.parent
run_dir = root/'run'
rows = []
for name, actor in [('LegalPerson.jwt','participant'), ('Issuer.jwt','participant'),
                    ('LegalRegistrationNumber.jwt','notary'), ('Compliance Verifiable Credential.jwt','compliance')]:
    token = (run_dir/'evidence/wizard-download'/name).read_text().strip()
    parts = token.split('.')
    decode = lambda part: json.loads(base64.urlsafe_b64decode(part+'==='))
    header, payload = decode(parts[0]), decode(parts[1])
    assert header['alg'] == 'PS256', header
    cert = x509.load_pem_x509_certificate((run_dir/'private'/f'{actor}.crt').read_bytes())
    cert.public_key().verify(base64.urlsafe_b64decode(parts[2]+'==='),
        (parts[0]+'.'+parts[1]).encode(),padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())
    assert payload['issuer'] == 'did:web:gx.localhost:'+actor
    if actor == 'compliance':
        assert payload['id'] == 'https://gx.localhost/participant/compliance.json'
        assert 'gx:ParticipantComplianceCredential' in payload['type']
    (run_dir/'evidence/wizard-download'/(name+'.decoded.json')).write_text(json.dumps(payload,indent=2))
    rows.append({'file':name,'issuer':payload['issuer'],'type':payload['type'],'signature':'PS256 verified'})
(run_dir/'evidence/wizard-signatures.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
