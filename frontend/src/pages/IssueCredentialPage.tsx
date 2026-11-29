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
  const update = (key: keyof typeof form, value: string) => setForm((current) => ({ ...current, [key]: value }))
  async function submit(event: FormEvent) {
    event.preventDefault(); setSubmitting(true); setError('')
    try {
      const credential = await api<Credential>('/credentials/', {
        method: 'POST', body: JSON.stringify({
          ...form,
          recipient_profile: selectedProfile?.id ?? null,
          qualification_level: Number(form.qualification_level),
          expiration_date: form.expiration_date || null,
          competencies: form.competencies.split(',').map((item) => item.trim()).filter(Boolean),
        }),
      })
      navigate(`/credentials/${credential.identifier}`)
    } catch (err) { setError(err instanceof Error ? err.message : 'Issuance failed.') }
    finally { setSubmitting(false) }
  }
  return <Layout><div className="page-container">
    <PageHeader eyebrow="Credential issuance" title="Issue a trusted qualification" description="Create an immutable credential snapshot, cryptographic evidence, registry record, QR link and PDF certificate." />
    <div className="issue-layout">
      <form className="issue-form" onSubmit={submit}>
        {error && <div className="inline-error">{error}</div>}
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
        <button className="button" disabled={submitting}>{submitting ? <><LoaderCircle className="spin" size={17} /> Issuing credential</> : 'Issue Credential'}</button>
      </form>
      <aside className="certificate-preview">
        <div className={`certificate certificate-${form.template_key}`}><div className="certificate-top"><span>WISDOM</span><small>VERIFIABLE QUALIFICATION</small></div><div className="certificate-body"><small>This credential certifies that</small><h3>{form.recipient_name || 'Recipient name'}</h3><p>has earned the qualification</p><h2>{form.qualification_title || 'Qualification title'}</h2><p>Issued by {form.issuing_institution_name || 'Institution'}</p></div><div className="certificate-bottom"><div><strong>{form.authorized_signatory}</strong><small>Authorized signatory</small></div><div className="preview-qr">W</div></div></div>
        <p>Live preview · PDF and QR generated after issuance</p>
      </aside>
    </div>
  </div></Layout>
}

