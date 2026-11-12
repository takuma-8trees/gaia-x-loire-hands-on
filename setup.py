"""Fetch pinned official sources, apply lab adjustments, generate local identity."""
import io, subprocess, sys, tarfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
COMMIT = '3553545a2140658f9dc5129ce0025fff7b9dd119'
def run(*args):
    return subprocess.run(args, cwd=ROOT, check=True, capture_output=False)
def fetch(name, url, commit):
    target = ROOT/'.upstream'/name
    if not target.exists():
        run('git', 'clone', '--no-checkout', '--filter=blob:none', url, str(target))
    run('git', '-C', str(target), 'fetch', 'origin', commit)
    return target
marker = ROOT/'.prepared-commit'
if not marker.exists():
    if (ROOT/'wizard').exists():
        raise SystemExit('Unmanaged wizard/ exists; use a fresh clone of this lab.')
    src = fetch('wizard', 'https://gitlab.com/gaia-x/lab/wizards/compliance-wizard.git', COMMIT)
    archive = subprocess.check_output(['git','-C',str(src),'archive',COMMIT])
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(ROOT/'wizard', filter='data')
    marker.write_text(COMMIT)
elif marker.read_text().strip() != COMMIT:
    raise SystemExit('Source version mismatch; use a fresh clone.')
run(sys.executable, 'prepare-wizard.py')
src = fetch('compliance', 'https://gitlab.com/gaia-x/lab/compliance/gx-compliance.git',
            '1574cd8d503f0b7046690850fe36d1c672a94e04')
fixture = subprocess.check_output(['git','-C',str(src),'show',
    '1574cd8d503f0b7046690850fe36d1c672a94e04:src/vp-validation/service/fixtures/verifiable-presentation-validation-service/valid-verifiable-presentation-legal-person.json'])
(ROOT/'.upstream/participant-fixture.json').write_bytes(fixture)
run(sys.executable, 'init.py')
