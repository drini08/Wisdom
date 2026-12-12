import { AlertTriangle, CheckCircle2, FileSearch, Search, ShieldCheck, XCircle } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, downloadUrl } from '../api'
import { Layout } from '../components/Layout'
import { PortableTools } from '../components/PortableTools'
import { ErrorState, Loading } from '../components/Ui'
import type { Credential } from '../types'

type ProofCheck = { status: string; source: string }
type Verification = {
  credential: Credential | null
  record_origin?: 'external_registry'
  external_record?: { title: string | null; recipient_name: string | null; issuer_name: string | null; document_type: string | null; is_demo: boolean }
  registry_evidence: { tar_id: string | null; credential_tar_id: string; reference_match: boolean; current_status: string | null; version: number; checksum: string; checked_at: string } | null
  registry_authenticity: ProofCheck
  document_integrity: ProofCheck
  registry_lifecycle: ProofCheck
  credential_validity: ProofCheck
  issuer_trust: ProofCheck
  issuer_key_proof: ProofCheck & { tar_id?: string; fingerprint?: string }
}

function proofLabel(check: ProofCheck, kind: string) {
  if (check.status === 'verified') return kind === 'record' ? 'Record found' : kind === 'integrity' ? 'Content matches' : kind === 'registry_payload' ? 'Registry checksum matches' : 'Demo signature verified'
  const labels: Record<string, string> = {
    active: 'Active', revoked: 'Revoked', replaced: 'Replaced', expired: 'Expired',
    self_asserted: 'Not independently confirmed', unknown: 'Not confirmed', verified_institution: 'Institution verified',
    demo_evidence: 'Local demo evidence only', unavailable: 'Registry unavailable',
    not_provided: 'Signature not provided', not_found: 'Record not found',
    unable_to_determine: 'Cannot confirm', mismatch: 'Evidence mismatch',
  }
  return labels[check.status] ?? 'Cannot confirm'
}

export function VerifyPage() {
  const params = useParams(); const navigate = useNavigate(); const location = useLocation()
  const [searchParams, setSearchParams] = useSearchParams()
  const directRegistry = searchParams.get('source') === 'registry' && Boolean(params.identifier?.startsWith('urn:tar:'))
  const [identifier, setIdentifier] = useState(params.identifier ?? '')
  const tarInput = identifier.trim().startsWith('urn:tar:')
  const [result, setResult] = useState<Verification | null>(null)
  const [history, setHistory] = useState<{ version: number; status: string; checksum: string; integrity: boolean }[] | null>(null)
  const [loading, setLoading] = useState(Boolean(params.identifier)); const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyError, setHistoryError] = useState('')
  const [importError, setImportError] = useState('')
  const [selectedFileName, setSelectedFileName] = useState('')
  async function importCredential(file?: File) {
    if (!file) return
    setSelectedFileName(file.name)
    setImportError('')
    const body = new FormData()
    body.append('file', file)
    try {
      const response = await fetch(downloadUrl('/verify/compare/upload/'), { method: 'POST', body })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error?.message ?? 'Could not import this credential.')
      navigate(`/verify/${encodeURIComponent(data.tar_id)}?source=registry`, { state: { importComparison: data.comparison, importedTar: data.tar_id } })
    } catch (error) { setImportError(error instanceof Error ? error.message : 'Could not import this credential.') }
  }
  useEffect(() => {
    setResult(null); setHistory(null); setError(''); setHistoryError('')
    if (!params.identifier) { setLoading(false); setIdentifier(''); return }
    let current = true
    setIdentifier(params.identifier); setLoading(true)
    api<Verification>(`/verify/${encodeURIComponent(params.identifier)}/${directRegistry ? '?source=registry' : ''}`)
      .then((data) => { if (current) setResult(data) })
      .catch((err: Error) => { if (current) setError(err.message) })
      .finally(() => { if (current) setLoading(false) })
    return () => { current = false }
  }, [params.identifier, directRegistry, refresh])
  function submit(event: FormEvent) {
    event.preventDefault()
    if (!identifier.trim()) return
    const path = `/verify/${encodeURIComponent(identifier.trim())}${searchParams.get('source') === 'registry' && tarInput ? '?source=registry' : ''}`
    if (`${location.pathname}${location.search}` === path) setRefresh((value) => value + 1)
    else navigate(path)
  }
  async function loadHistory() {
    if (!params.identifier) return
    setHistoryLoading(true); setHistoryError('')
    try { const response = await api<{ versions: typeof history }>(`/verify/${encodeURIComponent(result?.credential?.identifier ?? params.identifier)}/history/`); setHistory(response.versions ?? []) }
    catch (err) { setHistoryError(err instanceof Error ? err.message : 'Could not read Registry versions.') }
    finally { setHistoryLoading(false) }
  }
  const checks = result ? [
    ['record', 'Record found', result.registry_authenticity, result.credential ? 'Does Compellio return the same TAR reference as the issued diploma?' : 'Does Compellio return the exact TAR reference entered?'],
    [result.credential ? 'integrity' : 'registry_payload', result.credential ? 'Content unchanged' : 'Registry payload intact', result.document_integrity, result.credential ? 'Do the diploma details and registered checksum still match? Lifecycle changes are reported separately.' : 'The returned payload matches its Registry checksum. No original diploma or PDF was compared.'],
    ['status', 'Current Registry status', result.registry_lifecycle, 'The latest active, revoked or replaced state is confirmed only when the Registry evidence matches.'],
    ['signature', 'Issuer signature', result.issuer_key_proof, result.credential ? 'Does the signature match the demo public key in its own Compellio Registry record?' : 'An external issuer signature needs a trusted key and supported proof format before it can be confirmed.'],
    ['identity', 'Issuer identity assurance', result.issuer_trust, result.credential?.institution.is_demo || result.external_record?.is_demo ? 'This institution is fictional. Its real-world identity, authority and accreditation are not independently confirmed.' : 'The issuer named in an external record is a claim. Its identity and authority are not independently confirmed.'],
  ] as const : []
  const recordProven = result?.registry_authenticity.status === 'verified' && result.document_integrity.status === 'verified' && result.registry_evidence?.reference_match
  const revoked = result?.registry_lifecycle.status === 'revoked'
  return <Layout dark><section className="verify-page"><div className="verify-intro"><p className="eyebrow">Employer verification desk</p><h1>See the <em>proof.</em></h1><p className="verify-intro-copy">Check a diploma by its reference or upload a credential file. Wisdom shows what the Compellio Registry can confirm.</p><div className="verify-methods"><div className="verify-method-card"><div className="verify-method-heading"><span className="verify-method-icon"><Search size={21} /></span><h2>Use a reference</h2></div><p>Enter a Wisdom credential ID or Compellio TAR.</p><form onSubmit={submit} className="verify-search"><input value={identifier} onChange={(event) => setIdentifier(event.target.value)} placeholder="Credential ID or Compellio TAR" aria-label="Credential identifier or Compellio TAR" /><button disabled={loading}>{loading ? 'Checking…' : 'Verify'}</button></form><label className="verify-source-option"><input type="checkbox" checked={searchParams.get('source') === 'registry' && tarInput} disabled={!tarInput} onChange={(event) => setSearchParams(event.target.checked ? { source: 'registry' } : {})} /> Check TAR directly in Compellio</label><small>For Wisdom IDs, verification checks the saved TAR against the live Registry automatically.</small></div><div className="verify-method-divider"><span>or</span></div><div className="verify-method-card credential-import"><div className="verify-method-heading"><span className="verify-method-icon"><FileSearch size={22} /></span><h2>Upload a credential</h2></div><p>Choose a JSON credential that includes its Compellio TAR.</p><label htmlFor="credential-import-file" className="verify-file-picker"><span>{selectedFileName || 'Choose a JSON credential file'}</span><strong>{selectedFileName ? 'Change file' : 'Browse files'}</strong><input id="credential-import-file" type="file" accept=".json,application/json" onChange={event => importCredential(event.target.files?.[0])} /></label><small>JSON and TAR details are compared with the live Registry. Issuer identity is checked separately.</small>{importError && <p role="alert">{importError}</p>}</div></div></div><ol className="proof-journey"><li>Issued diploma</li><li>Graduate passport</li><li aria-current="step">Employer check</li></ol>
      <div className="verification-result">
        {location.state?.importComparison && location.state.importedTar === params.identifier && <p role="status" className="verification-validity">Imported file: {location.state.importComparison.status} · {location.state.importComparison.method}</p>}
        {!params.identifier && <div className="verification-empty"><FileSearch size={48} /><h2>Start with a diploma reference</h2><p>The result will show five separate checks, including the issuer's identity assurance.</p></div>}
        {loading && <Loading label="Checking credential evidence" />}
        {error && <ErrorState message={error} />}
        {result && !loading && <><div className="verification-title"><div><span>{result.credential ? 'Wisdom verification result' : 'External Compellio record'}</span><h2>{result.credential?.qualification_title ?? result.external_record?.title ?? 'Registry record'}</h2><p>{result.credential ? `${result.credential.recipient_name} · ${result.credential.identifier}` : result.external_record?.recipient_name ? `Claimed recipient: ${result.external_record.recipient_name}` : 'No recipient named in the record'}</p><p className="verification-issuer">{result.credential?.institution.name ?? (result.external_record?.issuer_name ? `Claimed issuer: ${result.external_record.issuer_name}` : 'Issuer not named')}</p>{(result.credential?.institution.is_demo || result.external_record?.is_demo) && <span className="demo-label verification-demo-label">Fictional demo issuer</span>}</div><div className={`verification-seal ${revoked ? 'seal-revoked' : recordProven ? 'seal-checked' : 'seal-unconfirmed'}`}>{revoked ? <XCircle /> : recordProven ? <ShieldCheck /> : <AlertTriangle />}<span>{revoked ? 'Record revoked' : recordProven ? 'Record evidence checked' : 'Evidence unconfirmed'}</span></div></div>
        <section className={`proof-overview${recordProven ? ' proof-overview-verified' : ''}`} aria-label="Verification summary">
          <div className="proof-overview-copy"><span>Live Compellio check</span><h3>{revoked ? 'Registry record revoked.' : recordProven ? 'The record and content match.' : 'The evidence needs review.'}</h3><p>{result.credential ? 'Wisdom compared the issued diploma with the current Registry record. The issuer is a fictional demo institution.' : 'The Registry returned this TAR and its payload. An original diploma and the claimed issuer have not been authenticated.'}</p></div>
          <div className="proof-overview-facts"><div><span>Reference</span><strong>{result.registry_evidence?.reference_match ? 'Exact match' : 'Unconfirmed'}</strong></div><div><span>Payload</span><strong>{result.document_integrity.status === 'verified' ? 'Checksum matches' : 'Unconfirmed'}</strong></div><div><span>Registry status</span><strong>{proofLabel(result.registry_lifecycle, 'status')}</strong></div></div>
        </section>
        <div className={`reference-proof ${result.registry_evidence?.reference_match ? 'reference-proof-match' : result.registry_evidence ? 'reference-proof-mismatch' : 'reference-proof-unconfirmed'}`}><div><span>{result.credential ? 'Passport / issued TAR' : 'Entered TAR'}</span><strong>{result.credential?.registry_reference ?? result.registry_evidence?.credential_tar_id}</strong></div><div className="reference-connector" aria-hidden="true">{result.registry_evidence?.reference_match ? '=' : '?'}</div><div><span>Registry returned TAR</span><strong>{result.registry_evidence?.tar_id ?? 'No confirmed TAR returned'}</strong></div><b>{result.registry_evidence?.reference_match ? 'Exact reference match' : result.registry_evidence ? 'Reference mismatch' : 'Live reference not confirmed'}</b></div>
        <div className="verification-checks">
          {checks.map(([kind, title, check, description]) => <div className={`verification-check ${['verified', 'active', 'verified_institution'].includes(check.status) ? 'verification-check-confirmed' : 'verification-check-limited'}`} key={kind}><div className={`check-icon check-${check.status}`}>{['verified', 'active', 'verified_institution'].includes(check.status) ? <CheckCircle2 /> : ['mismatch', 'revoked', 'replaced'].includes(check.status) ? <XCircle /> : <AlertTriangle />}</div><div><span>{title}</span><strong>{proofLabel(check, kind)}</strong><p>{description}</p><small>Source: {check.source}</small></div></div>)}
        </div>
        <p className="verification-validity"><strong>Diploma validity:</strong> {proofLabel(result.credential_validity, 'validity')}{result.credential?.expiration_date && ` · Expires ${result.credential.expiration_date}`}</p>
        {result.registry_evidence && <div className="verification-evidence"><strong>Registry evidence</strong><dl><div><dt>Credential TAR</dt><dd>{result.registry_evidence.tar_id ?? 'Not returned'}</dd></div><div><dt>Current status</dt><dd>{result.registry_evidence.current_status ?? 'Not confirmed'}</dd></div><div><dt>Issuer key TAR</dt><dd>{result.issuer_key_proof.tar_id ?? 'No confirmed signed issuer key'}</dd></div><div><dt>Key fingerprint</dt><dd>{result.issuer_key_proof.fingerprint ?? '—'}</dd></div><div><dt>Version</dt><dd>{result.registry_evidence.version ?? 'Not returned'}</dd></div><div><dt>Checksum</dt><dd>{result.registry_evidence.checksum ?? 'Not returned'}</dd></div><div><dt>Checked</dt><dd>{new Date(result.registry_evidence.checked_at).toLocaleString()}</dd></div></dl><div className="passport-actions"><button className="button button-small" onClick={() => window.print()}>Print verification receipt</button>{result.credential && <button className="button button-outline button-small" disabled={historyLoading} onClick={loadHistory}>{historyLoading ? 'Reading versions…' : 'View Registry versions'}</button>}</div>{historyError && <p role="alert" className="inline-error">{historyError}</p>}{history && <div className="registry-versions">{history.length ? history.map((item) => <p key={item.version}>Version {item.version} · {item.status} · {item.integrity ? 'checksum matches' : 'checksum mismatch'}</p>) : <p>No Registry versions available.</p>}</div>}</div>}
        {result.registry_evidence?.reference_match && result.registry_evidence.tar_id?.startsWith('urn:tar:') && <PortableTools tarId={result.registry_evidence.tar_id} />}
        <div className="verification-disclaimer"><strong>Record proof and institutional trust are separate.</strong> {result.credential ? 'A valid demo signature links this diploma to the demo issuer key. Real-world issuer authority and holder identity remain unconfirmed.' : 'This external lookup confirms only what the Compellio Registry returned. The named issuer, recipient, award, and any original diploma file remain unverified without their own proof.'}</div><button className="verification-refresh" onClick={() => setRefresh((value) => value + 1)}>Check the Registry again</button></>}
      </div>
    </section></Layout>
}

