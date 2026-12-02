import { AlertTriangle, CheckCircle2, FileSearch, Search, ShieldCheck } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { Layout } from '../components/Layout'
import { ErrorState, Loading } from '../components/Ui'
import type { Credential } from '../types'

type Verification = {
  credential: Credential
  registry_evidence: { tar_id: string; version: number; checksum: string; checked_at: string } | null
  registry_authenticity: { status: string; source: string }
  document_integrity: { status: string; source: string }
  credential_validity: { status: string; source: string }
  issuer_trust: { status: string; source: string }
  issuer_key_proof: { status: string; source: string; tar_id?: string; fingerprint?: string }
}

export function VerifyPage() {
  const params = useParams(); const navigate = useNavigate()
  const [identifier, setIdentifier] = useState(params.identifier ?? '')
  const [result, setResult] = useState<Verification | null>(null)
  const [history, setHistory] = useState<{ version: number; status: string; checksum: string; integrity: boolean }[] | null>(null)
  const [loading, setLoading] = useState(Boolean(params.identifier)); const [error, setError] = useState('')
  useEffect(() => {
    if (!params.identifier) return
    setLoading(true); setResult(null); setHistory(null); setError(''); api<Verification>(`/verify/${params.identifier}/`).then(setResult).catch((err: Error) => setError(err.message)).finally(() => setLoading(false))
  }, [params.identifier])
  function submit(event: FormEvent) { event.preventDefault(); if (identifier.trim()) navigate(`/verify/${identifier.trim()}`) }
  async function loadHistory() {
    if (!params.identifier) return
    try { const response = await api<{ versions: typeof history }>(`/verify/${params.identifier}/history/`); setHistory(response.versions ?? []) }
    catch (err) { setError(err instanceof Error ? err.message : 'Could not read Registry versions.') }
  }
  const checks = result ? [
    ['Registry authenticity', result.registry_authenticity, 'Anchored record and registry availability.'],
    ['Document integrity', result.document_integrity, 'Canonical credential payload checksum.'],
    ['Demo issuer signature', result.issuer_key_proof, 'Ed25519 signature checked against a public key anchored in a separate Compellio Registry record.'],
    ['Credential validity', result.credential_validity, 'Expiration, revocation and replacement state.'],
    ['Issuer authority', result.issuer_trust, 'Independent evidence that the named institution may issue this qualification.'],
  ] as const : []
  return <Layout dark><section className="verify-page"><div className="verify-intro"><p className="eyebrow">Employer verification desk</p><h1>Check the diploma<br /><em>at its source.</em></h1><p>Check the latest Compellio Registry record, its demo issuer signature, and its current status. Issuer authority is shown separately.</p><form onSubmit={submit} className="verify-search"><Search size={18} /><input value={identifier} onChange={(event) => setIdentifier(event.target.value)} placeholder="Enter credential identifier" aria-label="Credential identifier" /><button>Verify</button></form><p className="upload-note"><FileSearch size={15} /> Scan the QR code on a Wisdom certificate or enter its identifier.</p></div>
      <div className="verification-result">
        {!params.identifier && <div className="verification-empty"><ShieldCheck size={48} /><h2>Verify a Wisdom credential</h2><p>Enter an identifier or follow the QR link printed on a certificate.</p></div>}
        {loading && <Loading label="Checking credential evidence" />}
        {error && <ErrorState message={error} />}
        {result && !loading && <><div className="verification-title"><div><span>Verification result</span><h2>{result.credential.qualification_title}</h2><p>{result.credential.recipient_name} · {result.credential.identifier}</p></div><div className={`verification-seal ${result.credential_validity.status}`}><ShieldCheck /><span>Record {result.credential_validity.status.replaceAll('_', ' ')}</span></div></div><div className="verification-checks">
          {checks.map(([title, check, description]) => <div className="verification-check" key={title}><div className={`check-icon check-${check.status}`}>{['verified', 'active', 'verified_institution'].includes(check.status) ? <CheckCircle2 /> : <AlertTriangle />}</div><div><span>{title}</span><strong>{check.status === 'self_asserted' ? 'Not independently confirmed' : check.status.replaceAll('_', ' ')}</strong><p>{description}</p><small>Source: {check.source}</small></div></div>)}
        </div>{result.registry_evidence && <div className="verification-evidence"><strong>Registry evidence</strong><dl><div><dt>Credential TAR</dt><dd>{result.registry_evidence.tar_id}</dd></div><div><dt>Issuer key TAR</dt><dd>{result.issuer_key_proof.tar_id ?? 'No signed issuer key'}</dd></div><div><dt>Key fingerprint</dt><dd>{result.issuer_key_proof.fingerprint ?? '—'}</dd></div><div><dt>Version</dt><dd>{result.registry_evidence.version}</dd></div><div><dt>Checksum</dt><dd>{result.registry_evidence.checksum}</dd></div><div><dt>Checked</dt><dd>{new Date(result.registry_evidence.checked_at).toLocaleString()}</dd></div></dl><div className="passport-actions"><button className="button button-small" onClick={() => window.print()}>Print verification receipt</button><button className="button button-outline button-small" onClick={loadHistory}>View Registry versions</button></div>{history && <div className="registry-versions">{history.map((item) => <p key={item.version}>Version {item.version} · {item.status} · {item.integrity ? 'checksum matches' : 'checksum mismatch'}</p>)}</div>}</div>}<div className="verification-disclaimer">A verified demo signature proves continuity with the local demo key. It does not prove the fictional issuer has legal authority or that the recipient's identity was checked.</div></>}
      </div>
    </section></Layout>
}

