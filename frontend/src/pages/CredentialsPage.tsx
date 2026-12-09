import { ArrowUpRight, Search } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Layout } from '../components/Layout'
import { Empty, ErrorState, Loading, PageHeader, Status } from '../components/Ui'
import type { Credential } from '../types'

type Stats = { total: number; registry_verified: number; expiring: number; revoked: number }

export function CredentialsPage() {
  const [credentials, setCredentials] = useState<Credential[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    Promise.all([api<Credential[]>('/credentials/'), api<Stats>('/credentials/stats/')])
      .then(([items, totals]) => { setCredentials(items); setStats(totals) })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])
  const filtered = useMemo(() => credentials.filter((credential) => {
    const haystack = `${credential.identifier} ${credential.recipient_name} ${credential.qualification_title} ${credential.institution.name}`.toLowerCase()
    return haystack.includes(search.toLowerCase()) && (!statusFilter || credential.registry_status === statusFilter)
  }), [credentials, search, statusFilter])

  return <Layout><div className="page-container">
    <PageHeader eyebrow="Institution issuance desk" title="Issued diplomas" description="Review issued records and their Compellio Registry references. Local demonstration records are labelled separately." action={<Link className="button" to="/credentials/new">Issue diploma</Link>} />
    {loading ? <Loading /> : error ? <ErrorState message={error} /> : <>
      <div className="metric-row">
        {[
          ['Total issued', stats?.total ?? 0], ['Registry verified', stats?.registry_verified ?? 0], ['Expiring', stats?.expiring ?? 0], ['Revoked', stats?.revoked ?? 0],
        ].map(([label, value]) => <div className="metric" key={label}><strong>{value}</strong><span>{label}</span></div>)}
      </div>
      <div className="table-toolbar">
        <label className="search-field"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search credentials" /></label>
        <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} aria-label="Filter registry status"><option value="">All registry states</option><option value="verified">Verified</option><option value="demo">Demo evidence</option><option value="unavailable">Unavailable</option></select>
      </div>
      {filtered.length ? <div className="table-shell"><table><thead><tr><th>Credential</th><th>Recipient</th><th>Issuing institution</th><th>Issue date</th><th>Expiration</th><th>Registry</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>
        {filtered.map((credential) => <tr key={credential.id}><td><strong>{credential.qualification_title}</strong><small>{credential.identifier}</small></td><td>{credential.recipient_name}</td><td>{credential.institution.name}{credential.institution.is_demo && <small className="issuer-demo-note">Fictional demonstration issuer</small>}</td><td>{credential.issue_date}</td><td>{credential.expiration_date ?? 'No expiry'}</td><td><Status value={credential.registry_status} label={credential.registry_status === 'verified' ? 'Registered at issuance' : undefined} /></td><td><Link className="icon-link" to={`/credentials/${credential.identifier}`} aria-label={`Open ${credential.identifier}`}><ArrowUpRight size={18} /></Link></td></tr>)}
      </tbody></table></div> : <Empty title="No matching credentials">Try a different search or issue a new credential.</Empty>}
    </>}
  </div></Layout>
}

