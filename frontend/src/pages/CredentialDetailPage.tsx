import { CheckCircle2, Clipboard, Download, ExternalLink, ShieldAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, downloadUrl } from '../api'
import { Layout } from '../components/Layout'
import { ErrorState, Loading, Status } from '../components/Ui'
import type { Credential } from '../types'
import { BrandLogo } from '../components/BrandLogo'
import { useProfile } from '../state/ProfileContext'

export function CredentialDetailPage() {
  const { identifier } = useParams()
  const { profiles, selectProfile } = useProfile()
  const [credential, setCredential] = useState<Credential | null>(null)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [updating, setUpdating] = useState(false)
  useEffect(() => { api<Credential>(`/credentials/${identifier}/`).then(setCredential).catch((err: Error) => setError(err.message)) }, [identifier])
  if (error) return <Layout><div className="page-container"><ErrorState message={error} /></div></Layout>
  if (!credential) return <Layout><div className="page-container"><Loading label="Opening credential" /></div></Layout>
  const verifyLink = `${window.location.origin}/verify/${credential.identifier}`
  const fictionalIssuer = credential.institution.is_demo
  const holderProfile = profiles.find((profile) => profile.id === credential.recipient_profile)
  async function revoke() {
    if (!credential || !window.confirm('Revoke this diploma? The change will create a new Compellio Registry version.')) return
    const issuerKey = window.prompt('Enter the issuer access key to update the Registry:', sessionStorage.getItem('wisdom-issuer-key') ?? '')
    if (issuerKey === null) return
    sessionStorage.setItem('wisdom-issuer-key', issuerKey)
    setUpdating(true); setError('')
    try {
      await api(`/credentials/${credential.identifier}/revoke/`, { method: 'POST', body: JSON.stringify({ reason: 'Diploma revoked by issuer.' }) })
      setCredential(await api<Credential>(`/credentials/${credential.identifier}/`))
    } catch (err) { setError(err instanceof Error ? err.message : 'Registry update failed.') }
    finally { setUpdating(false) }
  }
  return <Layout><div className="page-container detail-page">
    <div className="detail-hero"><div><p className="eyebrow dark">Diploma issued</p><div className="record-status-row"><Status value={credential.lifecycle_status} />{fictionalIssuer && <span className="demo-label">Fictional demo issuer</span>}</div><h1>{credential.qualification_title}</h1><p>Issued to <strong>{credential.recipient_name}</strong> by {credential.institution.name}</p></div><div className="detail-actions"><a className="button" href={downloadUrl(`/credentials/${credential.identifier}/certificate/`)} target="_blank" rel="noopener noreferrer"><Download size={16} /> Open certificate</a><a className="button button-outline" href={downloadUrl(`/credentials/${credential.identifier}/certificate/?download=1`)}>Download PDF</a><button className="button button-outline" onClick={() => { navigator.clipboard.writeText(verifyLink); setCopied(true) }}><Clipboard size={16} /> {copied ? 'Copied' : 'Copy verification link'}</button>{credential.registry_status === 'verified' && credential.lifecycle_status === 'active' && <button className="button button-outline" disabled={updating} onClick={revoke}>{updating ? 'Updating Registry…' : 'Revoke in Registry'}</button>}</div></div>
    {fictionalIssuer && <div className="demo-trust-notice detail-demo-notice"><strong>Demonstration record—not a real institutional award</strong><span>Compellio can prove this record and its history. The named institution's legal identity and authority are intentionally not claimed.</span></div>}
    <div className="detail-grid">
      <section className="detail-panel certificate-mini"><div className="certificate-top"><BrandLogo className="certificate-brand" /><small>VERIFIABLE QUALIFICATION</small></div>{fictionalIssuer && <span className="demo-label">Fictional demonstration</span>}<small>This credential certifies that</small><h2>{credential.recipient_name}</h2><p>has earned</p><h3>{credential.qualification_title}</h3><p>{credential.institution.name}</p></section>
      <section className="detail-panel"><p className="panel-kicker">Registry evidence returned at issuance</p><div className="registry-state"><Status value={credential.registry_status} /><span className="evidence-label">Compellio TAR reference</span><strong>{credential.registry_reference}</strong><small>{credential.registry_status === 'verified' ? 'Save this reference: the passport and employer verifier must show the exact same value.' : 'Explicitly labelled local demonstration evidence—not a live Compellio confirmation.'}</small></div><dl><div><dt>Credential ID</dt><dd>{credential.identifier}</dd></div><div><dt>Checksum</dt><dd className="mono">{credential.checksum}</dd></div><div><dt>Issue date</dt><dd>{credential.issue_date}</dd></div><div><dt>Expiration</dt><dd>{credential.expiration_date ?? 'No expiration'}</dd></div></dl></section>
    </div>
    <section className="detail-panel intelligence-strip"><div><p className="panel-kicker">Recorded qualification</p><h2>What this diploma represents</h2></div><div className="competency-list">{credential.competencies.map((item) => <span key={item}>{item}</span>)}</div></section>
    <div className="detail-grid lower"><section className="detail-panel"><p className="panel-kicker">Lifecycle history</p><div className="timeline">{credential.lifecycle_history?.map((event) => <div key={event.created_at}><CheckCircle2 size={17} /><div><strong>{event.type}</strong><p>{event.description}</p><small>{event.source} · {new Date(event.created_at).toLocaleString()}</small></div></div>)}</div></section><section className="detail-panel"><p className="panel-kicker">Continue the journey</p><div className="next-actions">{holderProfile && <Link to={`/passport?credential=${credential.identifier}`} onClick={() => selectProfile(holderProfile)}><Clipboard /> View in {credential.recipient_name.split(' ')[0]}'s passport <ExternalLink size={15} /></Link>}<Link to={`/verify/${credential.identifier}`}><ShieldAlert /> Check this TAR as an employer <ExternalLink size={15} /></Link></div></section></div>
  </div></Layout>
}

