import { Check, LoaderCircle } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Layout } from '../components/Layout'
import { PageHeader } from '../components/Ui'
import { useProfile } from '../state/ProfileContext'
import type { Credential } from '../types'

const initial = {
  recipient_name: 'Arben Dervishi', issuing_institution_name: 'Kosovo Engineering Institute',
  qualification_title: 'Industrial Safety Certificate', qualification_category: 'Professional', country: 'XK',
  issue_date: new Date().toISOString().slice(0, 10), expiration_date: '2028-11-29', qualification_level: '5',
  description: 'Validates practical knowledge of industrial risk, hazard control, and machinery safety.',
  competencies: 'Hazard Control, Machinery Safety', authorized_signatory: 'Dr. Mira Gashi', template_key: 'editorial',
}

export function IssueCredentialPage() {
  const navigate = useNavigate()
  const { selectedProfile } = useProfile()
  const [form, setForm] = useState(initial)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [issuerKey, setIssuerKey] = useState(() => sessionStorage.getItem('wisdom-issuer-key') ?? '')
  const [batchNames, setBatchNames] = useState('')
  const [batchResult, setBatchResult] = useState('')
  const update = (key: keyof typeof form, value: string) => setForm((current) => ({ ...current, [key]: value }))
  const payloadFor = (name: string, profile: number | null) => ({
    ...form, recipient_name: name, recipient_profile: profile,
    qualification_level: Number(form.qualification_level), expiration_date: form.expiration_date || null,
    competencies: form.competencies.split(',').map((item) => item.trim()).filter(Boolean),
  })
  async function submit(event: FormEvent) {
    event.preventDefault(); setSubmitting(true); setError('')
    sessionStorage.setItem('wisdom-issuer-key', issuerKey)
    try {
      const credential = await api<Credential>('/credentials/', {
        method: 'POST', body: JSON.stringify(payloadFor(form.recipient_name, selectedProfile?.name.trim().toLocaleLowerCase() === form.recipient_name.trim().toLocaleLowerCase() ? selectedProfile.id : null)),
      })
      navigate(`/credentials/${credential.identifier}`)
    } catch (err) { setError(err instanceof Error ? err.message : 'Issuance failed.') }
    finally { setSubmitting(false) }
  }
  async function issueBatch() {
    const names = batchNames.split(/\r?\n/).map((item) => item.trim()).filter(Boolean)
    if (!names.length) { setError('Enter one recipient name per line.'); return }
    if (!form.issuing_institution_name || !form.qualification_title || !form.authorized_signatory || !form.competencies || !form.description) { setError('Complete the diploma fields above first.'); return }
    sessionStorage.setItem('wisdom-issuer-key', issuerKey)
    setSubmitting(true); setError(''); setBatchResult('')
    let issued = 0
    for (const name of names) {
      try {
        await api<Credential>('/credentials/', { method: 'POST', body: JSON.stringify(payloadFor(name, null)) })
        issued++
      } catch (err) {
        setError(`Stopped at ${name}: ${err instanceof Error ? err.message : 'Registry registration failed.'}`)
        break
      }
    }
    setBatchResult(`${issued} of ${names.length} diplomas registered. Each registration was sent to Compellio in sequence.`)
    setSubmitting(false)
  }
  return <Layout><div className="page-container">
    <PageHeader eyebrow="Institution issuance desk" title="Issue a verifiable diploma" description="Register a diploma through the Compellio Registry, then share its certificate and verification link. Issuance requires a live Registry connection." />
    <div className="issue-layout">
      <form className="issue-form" onSubmit={submit}>
        {error && <div className="inline-error">{error}</div>}
        <div className="form-section"><h2>Issuer access</h2><label>Issuer access key<input type="password" autoComplete="off" value={issuerKey} onChange={(e) => setIssuerKey(e.target.value)} /><small>Required for live Registry issuance. Stored only for this browser session.</small></label></div>
        <div className="form-section"><h2>Recipient and issuer</h2><div className="form-grid">
          <label>Recipient name<input required value={form.recipient_name} onChange={(e) => update('recipient_name', e.target.value)} /></label>
          <label>Issuing institution<input required value={form.issuing_institution_name} onChange={(e) => update('issuing_institution_name', e.target.value)} /></label>
          <label>Country<input required maxLength={2} value={form.country} onChange={(e) => update('country', e.target.value.toUpperCase())} /></label>
          <label>Authorized signatory<input required value={form.authorized_signatory} onChange={(e) => update('authorized_signatory', e.target.value)} /></label>
        </div></div>
        <div className="form-section"><h2>Qualification</h2><div className="form-grid">
          <label className="wide">Qualification title<input required value={form.qualification_title} onChange={(e) => update('qualification_title', e.target.value)} /></label>
          <label>Category<select value={form.qualification_category} onChange={(e) => update('qualification_category', e.target.value)}><option>Professional</option><option>Academic</option><option>Licence</option><option>Training</option></select></label>
          <label>Qualification level<input required type="number" min="1" max="8" value={form.qualification_level} onChange={(e) => update('qualification_level', e.target.value)} /></label>
          <label>Issue date<input required type="date" value={form.issue_date} onChange={(e) => update('issue_date', e.target.value)} /></label>
          <label>Expiration date<input type="date" value={form.expiration_date} onChange={(e) => update('expiration_date', e.target.value)} /></label>
          <label className="wide">Associated competencies<input required value={form.competencies} onChange={(e) => update('competencies', e.target.value)} /><small>Separate competencies with commas.</small></label>
          <label className="wide">Description<textarea required rows={4} value={form.description} onChange={(e) => update('description', e.target.value)} /></label>
        </div></div>
        <div className="template-options"><h2>Certificate template</h2>{['editorial', 'architectural', 'classic'].map((key) => <label className={form.template_key === key ? 'template-option active' : 'template-option'} key={key}><input type="radio" name="template" value={key} checked={form.template_key === key} onChange={() => update('template_key', key)} /><span>{key}</span>{form.template_key === key && <Check size={16} />}</label>)}</div>
        <button className="button" disabled={submitting}>{submitting ? <><LoaderCircle className="spin" size={17} /> Registering diploma</> : 'Register and issue diploma'}</button>
        <div className="form-section"><h2>Issue to several graduates</h2><p>Use the same diploma details above. Enter one recipient name per line; Registry registrations run one at a time.</p><textarea rows={5} value={batchNames} onChange={(e) => setBatchNames(e.target.value)} placeholder={'Elira Kelmendi\nArben Dervishi'} /><button className="button button-outline" type="button" onClick={issueBatch} disabled={submitting}>Issue batch</button>{batchResult && <p>{batchResult}</p>}</div>
      </form>
      <aside className="certificate-preview">
        <div className={`certificate certificate-${form.template_key}`}><div className="certificate-top"><span>WISDOM</span><small>VERIFIABLE QUALIFICATION</small></div><div className="certificate-body"><small>This credential certifies that</small><h3>{form.recipient_name || 'Recipient name'}</h3><p>has earned the qualification</p><h2>{form.qualification_title || 'Qualification title'}</h2><p>Issued by {form.issuing_institution_name || 'Institution'}</p></div><div className="certificate-bottom"><div><strong>{form.authorized_signatory}</strong><small>Authorized signatory</small></div><div className="preview-qr">W</div></div></div>
        <p>Live preview · PDF and QR generated after issuance</p>
      </aside>
    </div>
  </div></Layout>
}

