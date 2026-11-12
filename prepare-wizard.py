"""Small lab-only integration patches over the pinned official v2.3.0 source."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
W=ROOT/'wizard'
def replace(file,old,new):
    p=W/file; text=p.read_text()
    if new in text: return
    if old not in text: raise ValueError('Patch context missing: '+file)
    p.write_text(text.replace(old,new))

# Notary proxy does not need the server-side DID/key generation provider.
replace('pages/api/legalRegistrationNumber.ts', "import { notaryService } from '@/pages/api/service/providers.service'", "import { NotaryService } from '@/pages/api/service/notary.service'\nconst notaryService = new NotaryService()")

# Keep the native forms and browser signing; only pin the local service routes.
replace('hooks/useCompliance.ts','if (issuerUse.isCustomIssuer) {',"if (issuerUse.isCustomIssuer && process.env.NEXT_PUBLIC_LAB_MODE !== 'true') {")
replace('hooks/useCompliance.ts',"let clearingHouseLabel = 'compliance.lab.gaia-x.eu/development'", "let clearingHouseLabel = process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'LOCAL LAB: Loire' : 'compliance.lab.gaia-x.eu/development'")
replace('pages/api/service/notary.service.ts','if (!!clearingHouse) {',"if (!!clearingHouse && process.env.NEXT_PUBLIC_LAB_MODE !== 'true') {")
replace('pages/api/clearing-houses.ts',"    const clearingHouses =", "    if (process.env.NEXT_PUBLIC_LAB_MODE === 'true') return res.json({ registry: ['gx.localhost/registry/v2'], compliance: ['gx.localhost/compliance/v2'], 'registration-notary': ['gx.localhost/notary/v2'] })\n    const clearingHouses =")
replace('pages/api/did-verification.ts',"    const baseUrl =", "    if (process.env.NEXT_PUBLIC_LAB_MODE === 'true') {\n      if (did !== 'did:web:gx.localhost:participant') return res.status(400).json({message: 'Only the lab participant is supported'})\n      const { data } = await axios.get('https://gx.localhost/participant/did.json')\n      return res.json({result: data}) // resolution only; trust is checked by Loire\n    }\n    const baseUrl =")
print('Applied local routing and DID-resolution patches; browser signing is unchanged.')

# The generated test key is deliberately usable only inside this loopback-bound lab.
(W/'pages/api/lab-key.ts').write_text('''import type { NextApiRequest, NextApiResponse } from 'next'
import fs from 'fs'
export default function handler(req: NextApiRequest, res: NextApiResponse) {
 if (process.env.NEXT_PUBLIC_LAB_MODE !== 'true') return res.status(404).end()
 res.setHeader('Cache-Control', 'no-store')
 return res.json({privateKey: fs.readFileSync('/lab/participant.key','utf8')})
}
''')
replace('components/Stepper/KeyStep/KeyStep.tsx', '<div className="w-1/2">', '''<div className="w-1/2">
        {process.env.NEXT_PUBLIC_LAB_MODE === 'true' && <button type="button" className="p-3 bg-blue-600 text-white rounded" onClick={async () => {
          const data = await fetch('/api/lab-key').then(r => r.json()); privateKeyUse.setPrivateKey(data.privateKey); setPrivateKeyChanged(true)
        }}>Load generated LAB key (test only)</button>}''')
replace('hooks/useIssuer.ts', "const [issuer, setIssuer] = useState('')", "const [issuer, setIssuer] = useState(process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'did:web:gx.localhost:participant' : '')")
replace('hooks/useIssuer.ts', "const [verificationMethod, setVerificationMethod] = useState('')", "const [verificationMethod, setVerificationMethod] = useState(process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'did:web:gx.localhost:participant#key-1' : '')")
replace('components/Stepper/IdentifierStep/IdentifierStep.tsx', "id: multiVcCreator.identifiers?.participantVcId ?? ''", "id: multiVcCreator.identifiers?.participantVcId ?? (process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'https://gx.localhost/participant/participant.json' : '')")
replace('components/Stepper/IdentifierStep/IdentifierStep.tsx', 'tncId: multiVcCreator.identifiers?.tncVcId,', "tncId: multiVcCreator.identifiers?.tncVcId ?? (process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'https://gx.localhost/participant/terms.json' : ''),")
replace('components/Stepper/IdentifierStep/IdentifierStep.tsx', "complianceVcId: complianceVcId ?? ''", "complianceVcId: complianceVcId || (process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'https://gx.localhost/participant/compliance.json' : '')")
replace('components/Stepper/OnboardingStepperContainer.tsx', '<div className="flex flex-col h-[calc(100vh-5rem)] overflow-hidden">', '''<div className="flex flex-col h-[calc(100vh-5rem)] overflow-hidden">
      {process.env.NEXT_PUBLIC_LAB_MODE === 'true' && <div className="text-center bg-amber-100 p-2 text-sm">LOCAL LAB — generated test identity. All signing and compliance submissions stay in this lab. No official certification or real agreement.</div>}''')
