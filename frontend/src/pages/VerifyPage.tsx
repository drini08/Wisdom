import { AlertTriangle, CheckCircle2, FileSearch, Search, ShieldCheck } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { Layout } from '../components/Layout'
import { ErrorState, Loading } from '../components/Ui'
import type { Credential } from '../types'

type Verification = {
  credential: Credential
  registry_authenticity: { status: string; source: string }
  document_integrity: { status: string; source: string }
  credential_validity: { status: string; source: string }
  issuer_trust: { status: string; source: string }
}

export function VerifyPage() {
  const params = useParams(); const navigate = useNavigate()
  const [identifier, setIdentifier] = useState(params.identifier ?? '')
  const [result, setResult] = useState<Verification | null>(null)
  const [loading, setLoading] = useState(Boolean(params.identifier)); const [error, setError] = useState('')
  useEffect(() => {
    if (!params.identifier) return
    setLoading(true); api<Verification>(`/verify/${params.identifier}/`).then(setResult).catch((err: Error) => setError(err.message)).finally(() => setLoading(false))
  }, [params.identifier])
  function submit(event: FormEvent) { event.preventDefault(); if (identifier.trim()) navigate(`/verify/${identifier.trim()}`) }
  const checks = result ? [
    ['Registry authenticity', result.registry_authenticity, 'Anchored record and registry availability.'],
    ['Document integrity', result.document_integrity, 'Canonical credential payload checksum.'],
    ['Credential validity', result.credential_validity, 'Expiration, revocation and replacement state.'],
    ['Issuer trust', result.issuer_trust, 'Institution evidence, separate from registry anchoring.'],
  ] as const : []
  return <Layout dark><section className="verify-page"><div className="verify-intro"><p className="eyebrow">Public verification</p><h1>Trust, with its<br /><em>source visible.</em></h1><p>Wisdom separates blockchain-backed authenticity from document integrity, credential validity, and issuer trust.</p><form onSubmit={submit} className="verify-search"><Search size={18} /><input value={identifier} onChange={(event) => setIdentifier(event.target.value)} placeholder="Enter credential identifier" aria-label="Credential identifier" /><button>Verify</button></form><p className="upload-note"><FileSearch size={15} /> PDF verification uses the credential identifier encoded in the issued document.</p></div>
      <div className="verification-result">
        {!params.identifier && <div className="verification-empty"><ShieldCheck size={48} /><h2>Verify a Wisdom credential</h2><p>Enter an identifier or follow the QR link printed on a certificate.</p></div>}
        {loading && <Loading label="Checking credential evidence" />}
        {error && <ErrorState message={error} />}
        {result && <><div className="verification-title"><div><span>Verification result</span><h2>{result.credential.qualification_title}</h2><p>{result.credential.recipient_name} · {result.credential.identifier}</p></div><div className={`verification-seal ${result.credential.lifecycle_status}`}><ShieldCheck /><span>{result.credential.lifecycle_status}</span></div></div><div className="verification-checks">
          {checks.map(([title, check, description]) => <div className="verification-check" key={title}><div className={`check-icon check-${check.status}`}>{['verified', 'active', 'verified_institution'].includes(check.status) ? <CheckCircle2 /> : <AlertTriangle />}</div><div><span>{title}</span><strong>{check.status.replaceAll('_', ' ')}</strong><p>{description}</p><small>Source: {check.source}</small></div></div>)}
        </div><div className="verification-disclaimer">Registry anchoring proves the integrity of a registered record. It does not independently prove issuer accreditation.</div></>}
      </div>
    </section></Layout>
}

