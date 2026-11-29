import { AlertCircle, ArrowRight, CheckCircle2, Download, Plus, Route, XCircle } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { api, downloadUrl } from '../api'
import { Layout } from '../components/Layout'
import { Empty, ErrorState, Loading, PageHeader, Status } from '../components/Ui'
import { useProfile } from '../state/ProfileContext'
import type { Opportunity } from '../types'
import { buildOpportunityPayload } from '../utils/requirements'

type Assessment = {
  status: string; mandatory_satisfied: string[]; mandatory_missing: string[]; optional_satisfied: string[]; optional_coverage: number;
  mandatory_satisfied_labels: string[]; mandatory_missing_labels: string[]; invalid_credentials: string[]; pathway: string[]; assessment_id: number
}

export function OpportunitiesPage() {
  const { selectedProfile } = useProfile()
  const [opportunities, setOpportunities] = useState<Opportunity[]>([])
  const [selected, setSelected] = useState<Opportunity | null>(null)
  const [assessment, setAssessment] = useState<Assessment | null>(null)
  const [builderOpen, setBuilderOpen] = useState(false)
  const [builder, setBuilder] = useState({
    title: '', industry: '', jurisdiction: 'XK', description: '', minimumLevel: '5', qualification: '', competency: '',
  })
  const [loading, setLoading] = useState(true); const [evaluating, setEvaluating] = useState(false); const [error, setError] = useState('')
  useEffect(() => { api<Opportunity[]>('/opportunities/').then((items) => { setOpportunities(items); setSelected(items.find((item) => item.title === 'Industrial Electrical Engineer') ?? items[0] ?? null) }).catch((err: Error) => setError(err.message)).finally(() => setLoading(false)) }, [])
  async function evaluate() {
    if (!selectedProfile || !selected) return
    setEvaluating(true); setAssessment(null)
    try { setAssessment(await api('/eligibility/evaluate/', { method: 'POST', body: JSON.stringify({ profile_id: selectedProfile.id, opportunity_id: selected.id }) })) }
    catch (err) { setError(err instanceof Error ? err.message : 'Assessment failed.') }
    finally { setEvaluating(false) }
  }
  async function createOpportunity(event: FormEvent) {
    event.preventDefault()
    try {
      const opportunity = await api<Opportunity>('/opportunities/', { method: 'POST', body: JSON.stringify(buildOpportunityPayload(builder)) })
      setOpportunities((items) => [...items, opportunity]); setSelected(opportunity); setAssessment(null); setBuilderOpen(false)
    } catch (err) { setError(err instanceof Error ? err.message : 'Could not create requirement profile.') }
  }
  if (error) return <Layout><div className="page-container"><ErrorState message={error} /></div></Layout>
  return <Layout><div className="page-container opportunity-page">
    <PageHeader eyebrow="03 — Opportunity & Eligibility" title="What do verified qualifications unlock?" description="Evaluate fictional professional profiles against transparent, deterministic requirement sets." action={<button className="button button-outline" onClick={() => setBuilderOpen(true)}><Plus size={16} /> Requirement Builder</button>} />
    {builderOpen && <div className="builder-backdrop" role="presentation" onMouseDown={() => setBuilderOpen(false)}><form className="builder-dialog" onSubmit={createOpportunity} onMouseDown={(event) => event.stopPropagation()} role="dialog" aria-modal="true" aria-labelledby="builder-title"><div className="builder-title"><div><p className="panel-kicker">Custom requirement profile</p><h2 id="builder-title">Requirement Builder</h2></div><button type="button" className="icon-link" onClick={() => setBuilderOpen(false)} aria-label="Close builder"><XCircle /></button></div><p>Create an AND profile with transparent mandatory qualification and competency rules.</p><div className="form-grid"><label>Opportunity title<input required value={builder.title} onChange={(e) => setBuilder({ ...builder, title: e.target.value })} /></label><label>Industry<input required value={builder.industry} onChange={(e) => setBuilder({ ...builder, industry: e.target.value })} /></label><label>Jurisdiction<input required value={builder.jurisdiction} onChange={(e) => setBuilder({ ...builder, jurisdiction: e.target.value })} /></label><label>Minimum level<input required type="number" min="1" max="8" value={builder.minimumLevel} onChange={(e) => setBuilder({ ...builder, minimumLevel: e.target.value })} /></label><label className="wide">Description<textarea required rows={3} value={builder.description} onChange={(e) => setBuilder({ ...builder, description: e.target.value })} /></label><label>Required qualification<input required value={builder.qualification} onChange={(e) => setBuilder({ ...builder, qualification: e.target.value })} /></label><label>Required competency<input required value={builder.competency} onChange={(e) => setBuilder({ ...builder, competency: e.target.value })} /></label></div><div className="builder-actions"><button type="button" className="button button-outline" onClick={() => setBuilderOpen(false)}>Cancel</button><button className="button">Create profile</button></div></form></div>}
    {loading ? <Loading /> : <div className="opportunity-layout"><section className="opportunity-catalogue"><div className="catalogue-heading"><h2>Opportunity catalogue</h2><span>{opportunities.length} profiles</span></div>{opportunities.map((opportunity) => <button key={opportunity.id} className={selected?.id === opportunity.id ? 'opportunity-item active' : 'opportunity-item'} onClick={() => { setSelected(opportunity); setAssessment(null) }}><span>{opportunity.industry}</span><h3>{opportunity.title}</h3><p>{opportunity.description}</p><div>{opportunity.jurisdiction} · Level {opportunity.minimum_qualification_level}+</div></button>)}</section>
      <section className="assessment-workspace">{selected ? <><div className="assessment-header"><div><span>Evaluating</span><h2>{selected.title}</h2><p>{selected.description}</p></div><Status value={selected.is_demo ? 'demo' : 'configured'} /></div><div className="profile-summary"><div className="profile-initials">{selectedProfile?.name.split(' ').map((item) => item[0]).join('')}</div><div><span>Selected profile</span><strong>{selectedProfile?.name}</strong><p>{selectedProfile?.headline}</p></div><button className="button" onClick={evaluate} disabled={evaluating}>{evaluating ? 'Evaluating…' : <>Evaluate eligibility <ArrowRight size={16} /></>}</button></div>
        <div className="requirement-list"><h3>Configured requirements</h3>{selected.requirement_groups.flatMap((group) => group.requirements).map((requirement) => <div key={requirement.id}><div className="requirement-icon">{requirement.mandatory ? 'M' : 'O'}</div><div><strong>{requirement.label}</strong><span>{requirement.kind.replaceAll('_', ' ')} · {requirement.mandatory ? 'Mandatory' : 'Optional'}</span></div></div>)}</div>
        {!assessment && !evaluating && <Empty title="Ready to evaluate">Run the deterministic assessment to identify satisfied evidence and exact qualification gaps.</Empty>}
        {evaluating && <Loading label="Evaluating current credential evidence" />}
        {assessment && <div className="assessment-result"><div className={`outcome outcome-${assessment.status}`}><div>{assessment.status === 'met' ? <CheckCircle2 /> : assessment.status === 'partially_met' ? <AlertCircle /> : <XCircle />}</div><div><span>Assessment outcome</span><h2>{assessment.status.replaceAll('_', ' ')}</h2><p>{assessment.status === 'met' ? 'All mandatory requirements are supported by current verified credentials.' : 'At least one mandatory requirement is still missing or unsupported.'}</p></div><a className="icon-link" href={downloadUrl(`/eligibility/assessments/${assessment.assessment_id}/report/`)} aria-label="Download report"><Download /></a></div>
          <div className="result-columns"><div><h3><CheckCircle2 /> Satisfied</h3>{assessment.mandatory_satisfied_labels.map((item) => <p key={item}>{item}</p>)}</div><div><h3><XCircle /> Missing</h3>{assessment.mandatory_missing_labels.map((item) => <p key={item}>{item}</p>)}</div></div>
          {assessment.pathway.length > 0 && <div className="pathway"><div className="pathway-title"><Route /><div><span>Qualification pathway</span><h3>Close the verified evidence gap</h3></div></div><div className="pathway-flow"><div><CheckCircle2 /><span>Current qualifications</span></div>{assessment.pathway.map((item) => <div key={item}><ArrowRight /><span>{item}</span></div>)}<div><ArrowRight /><span>Requirements met</span></div></div><p>Recommendations are qualification types derived from configured missing requirements, not institutional endorsements.</p></div>}
        </div>}
      </> : <Empty title="No opportunity selected">Select an opportunity to inspect its requirement profile.</Empty>}</section></div>}
  </div></Layout>
}

