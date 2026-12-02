import { Clipboard, Download, ExternalLink } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, downloadUrl } from '../api'
import { Layout } from '../components/Layout'
import { ProfilePicker } from '../components/ProfilePicker'
import { Empty, ErrorState, Loading, PageHeader, Status } from '../components/Ui'
import { useProfile } from '../state/ProfileContext'
import type { Credential } from '../types'

export function PassportPage() {
  const { selectedProfile } = useProfile()
  const [credentials, setCredentials] = useState<Credential[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState('')
  useEffect(() => {
    api<Credential[]>('/credentials/').then(setCredentials).catch((err: Error) => setError(err.message)).finally(() => setLoading(false))
  }, [])
  const mine = credentials.filter((item) => item.recipient_profile === selectedProfile?.id)
  const share = async (identifier: string) => {
    await navigator.clipboard.writeText(`${window.location.origin}/verify/${identifier}`)
    setCopied(identifier)
  }
  return <Layout><div className="page-container">
    <PageHeader eyebrow="Graduate passport" title={selectedProfile ? `${selectedProfile.name}'s diploma passport` : 'Diploma passport'} description="Select a demonstration profile above. Share a verification link so a recipient can check the latest Registry record." />
    <ProfilePicker labelled />
    {loading && <Loading label="Opening passport" />}
    {error && <ErrorState message={error} />}
    {!loading && !error && !mine.length && <Empty title="No diplomas in this passport">Select another profile or issue a diploma for this profile.</Empty>}
    <div className="passport-grid">{mine.map((item) => <article className="detail-panel" key={item.identifier}>
      <p className="panel-kicker">{item.institution.name}</p><h2>{item.qualification_title}</h2>
      <p>{item.recipient_name} · Issued {item.issue_date}</p><Status value={item.registry_status} />
      <p className="passport-reference">{item.registry_reference}</p>
      <div className="passport-actions"><button className="button button-small" onClick={() => share(item.identifier)}><Clipboard size={15} /> {copied === item.identifier ? 'Copied' : 'Copy verification link'}</button><a className="button button-outline button-small" href={downloadUrl(`/credentials/${item.identifier}/certificate/`)}><Download size={15} /> Certificate</a></div>
      <Link to={`/verify/${item.identifier}`}>Open public verification <ExternalLink size={14} /></Link>
    </article>)}</div>
    <p className="passport-note">This profile picker is a prototype. A production passport needs holder sign-in and consent before private records can be shown or shared.</p>
  </div></Layout>
}
