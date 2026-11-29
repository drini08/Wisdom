import { CheckCircle2, Clipboard, Download, ExternalLink, GitBranch, ShieldAlert } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, downloadUrl } from '../api'
import { Layout } from '../components/Layout'
import { ErrorState, Loading, Status } from '../components/Ui'
import type { Credential } from '../types'

export function CredentialDetailPage() {
  const { identifier } = useParams()
  const [credential, setCredential] = useState<Credential | null>(null)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  useEffect(() => { api<Credential>(`/credentials/${identifier}/`).then(setCredential).catch((err: Error) => setError(err.message)) }, [identifier])
  if (error) return <Layout><div className="page-container"><ErrorState message={error} /></div></Layout>
  if (!credential) return <Layout><div className="page-container"><Loading label="Opening credential" /></div></Layout>
  const verifyLink = `${window.location.origin}/verify/${credential.identifier}`
  return <Layout><div className="page-container detail-page">
    <div className="detail-hero"><div><p className="eyebrow dark">Credential record</p><Status value={credential.lifecycle_status} /><h1>{credential.qualification_title}</h1><p>Issued to <strong>{credential.recipient_name}</strong> by {credential.institution.name}</p></div><div className="detail-actions"><a className="button" href={downloadUrl(`/credentials/${credential.identifier}/certificate/`)}><Download size={16} /> Download certificate</a><button className="button button-outline" onClick={() => { navigator.clipboard.writeText(verifyLink); setCopied(true) }}><Clipboard size={16} /> {copied ? 'Copied' : 'Copy verification link'}</button></div></div>
    <div className="detail-grid">
      <section className="detail-panel certificate-mini"><div className="certificate-top"><span>WISDOM</span><small>VERIFIABLE QUALIFICATION</small></div><small>This credential certifies that</small><h2>{credential.recipient_name}</h2><p>has earned</p><h3>{credential.qualification_title}</h3><p>{credential.institution.name}</p></section>
      <section className="detail-panel"><p className="panel-kicker">Registry evidence</p><div className="registry-state"><Status value={credential.registry_status} /><strong>{credential.registry_reference}</strong><small>{credential.registry_status === 'verified' ? 'Confirmed Compellio Registry reference' : 'Explicitly labelled local demonstration evidence'}</small></div><dl><div><dt>Credential ID</dt><dd>{credential.identifier}</dd></div><div><dt>Checksum</dt><dd className="mono">{credential.checksum}</dd></div><div><dt>Issue date</dt><dd>{credential.issue_date}</dd></div><div><dt>Expiration</dt><dd>{credential.expiration_date ?? 'No expiration'}</dd></div></dl></section>
    </div>
    <section className="detail-panel intelligence-strip"><div><p className="panel-kicker">Qualification intelligence</p><h2>What this qualification represents</h2></div><div className="competency-list">{credential.competencies.map((item) => <span key={item}>{item}</span>)}</div><Link to="/intelligence">Explore relationships <ExternalLink size={15} /></Link></section>
    <div className="detail-grid lower"><section className="detail-panel"><p className="panel-kicker">Lifecycle history</p><div className="timeline">{credential.lifecycle_history?.map((event) => <div key={event.created_at}><CheckCircle2 size={17} /><div><strong>{event.type}</strong><p>{event.description}</p><small>{event.source} · {new Date(event.created_at).toLocaleString()}</small></div></div>)}</div></section><section className="detail-panel"><p className="panel-kicker">Continue the journey</p><div className="next-actions"><Link to={`/verify/${credential.identifier}`}><ShieldAlert /> Public verification <ExternalLink size={15} /></Link><Link to="/intelligence"><GitBranch /> View qualification intelligence <ExternalLink size={15} /></Link><Link to="/opportunities"><CheckCircle2 /> Evaluate eligibility <ExternalLink size={15} /></Link></div></section></div>
  </div></Layout>
}

