import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api'
import { Layout } from '../components/Layout'

type SharedResult = {
  registry_evidence: { tar_id: string; checked_at: string; current_status: string | null } | null
  registry_authenticity: { status: string }
  document_integrity: { status: string }
  issuer_trust: { status: string }
  issuer_key_proof: { status: string }
  external_record?: { title: string | null; issuer_name: string | null; recipient_name: string | null; is_demo: boolean }
  share_expires_at: string
}

export function SharedVerificationPage() {
  const { token } = useParams()
  const [result, setResult] = useState<SharedResult | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!token) return
    api<SharedResult>(`/shares/${encodeURIComponent(token)}/`).then(setResult).catch(error => setError(error.message))
  }, [token])
  return <Layout dark><section className="shared-verification"><p className="eyebrow">Time-limited Registry check</p>
    <h1>Shared verification</h1>
    {error && <p role="alert">{error}</p>}
    {!result && !error && <p>Checking Compellio…</p>}
    {result && <div className="shared-verification-card">
      <h2>{result.external_record?.title ?? 'Compellio Registry record'}</h2>
      <p>Claimed issuer: {result.external_record?.issuer_name ?? 'Not named'} · Claimed recipient: {result.external_record?.recipient_name ?? 'Not named'}</p>
      {result.external_record?.is_demo && <strong>Fictional demonstration issuer</strong>}
      <dl><div><dt>TAR</dt><dd>{result.registry_evidence?.tar_id}</dd></div>
        <div><dt>Record</dt><dd>{result.registry_authenticity.status}</dd></div>
        <div><dt>Registry payload checksum</dt><dd>{result.document_integrity.status}</dd></div>
        <div><dt>Current Registry status</dt><dd>{result.registry_evidence?.current_status ?? 'Unconfirmed'}</dd></div>
        <div><dt>Issuer signature</dt><dd>{result.issuer_key_proof.status}</dd></div>
        <div><dt>Issuer identity</dt><dd>{result.issuer_trust.status}</dd></div></dl>
      <p>Checked {result.registry_evidence?.checked_at && new Date(result.registry_evidence.checked_at).toLocaleString()} · Link expires {new Date(result.share_expires_at).toLocaleString()}</p>
      <p>This link confirms Registry evidence only. The named institution and original diploma need separate proof.</p>
    </div>}
  </section></Layout>
}
