import { Background, Controls, Handle, MiniMap, Position, ReactFlow, type Edge, type Node, type NodeProps } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { BadgeCheck, BookOpen, Building2, GitCompareArrows, Network, Sparkles } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { Layout } from '../components/Layout'
import { ErrorState, Loading, PageHeader } from '../components/Ui'
import type { GraphData, Qualification } from '../types'

type IntelligenceNodeData = { label: string; kind: 'qualification' | 'competency' | 'institution'; subtitle: string }

function IntelligenceNode({ data }: NodeProps<Node<IntelligenceNodeData>>) {
  const Icon = data.kind === 'qualification' ? BookOpen : data.kind === 'competency' ? Sparkles : Building2
  return <div className={`graph-node graph-${data.kind}`}><Handle type="target" position={Position.Left} /><Icon size={16} /><div><strong>{data.label}</strong><small>{data.subtitle}</small></div><Handle type="source" position={Position.Right} /></div>
}
const nodeTypes = { intelligence: IntelligenceNode }

export function IntelligencePage() {
  const [data, setData] = useState<GraphData | null>(null)
  const [selected, setSelected] = useState<Qualification | null>(null)
  const [first, setFirst] = useState(''); const [second, setSecond] = useState('')
  const [comparison, setComparison] = useState<{ shared_competencies: string[]; distinct_competencies: string[][]; equivalence: { message: string } } | null>(null)
  const [aiExplanation, setAiExplanation] = useState<{ summary: string; disclaimer: string } | null>(null)
  const [aiMessage, setAiMessage] = useState('')
  const [filter, setFilter] = useState('all'); const [error, setError] = useState('')
  useEffect(() => { api<GraphData>('/qualifications/graph/').then((result) => { setData(result); setSelected(result.qualifications[0] ?? null) }).catch((err: Error) => setError(err.message)) }, [])
  const graph = useMemo(() => {
    if (!data) return { nodes: [], edges: [] }
    const qualifications = data.qualifications
    const nodes: Node<IntelligenceNodeData>[] = qualifications.map((qualification, index) => ({
      id: `q-${qualification.id}`, type: 'intelligence', position: { x: 60 + (index % 3) * 330, y: 40 + Math.floor(index / 3) * 260 },
      data: { label: qualification.title, kind: 'qualification', subtitle: `Level ${qualification.level} · ${qualification.jurisdiction}` },
    }))
    const shownSkills = new Map<string, string>()
    qualifications.forEach((qualification) => qualification.competencies.slice(0, 3).forEach((competency) => {
      if (!shownSkills.has(competency.name)) shownSkills.set(competency.name, `c-${competency.id}`)
    }))
    Array.from(shownSkills.entries()).forEach(([label, id], index) => nodes.push({ id, type: 'intelligence', position: { x: 180 + (index % 4) * 260, y: 560 + Math.floor(index / 4) * 150 }, data: { label, kind: 'competency', subtitle: 'Competency' } }))
    const edges: Edge[] = []
    qualifications.forEach((qualification) => qualification.competencies.slice(0, 3).forEach((competency) => edges.push({ id: `qc-${qualification.id}-${competency.id}`, source: `q-${qualification.id}`, target: `c-${competency.id}`, animated: false, style: { stroke: '#795669', strokeWidth: 1.2 } })))
    data.relationships.filter((relationship) => filter === 'all' || relationship.relationship_type === filter).forEach((relationship) => edges.push({ id: `r-${relationship.id}`, source: `q-${relationship.source}`, target: `q-${relationship.target}`, label: relationship.relationship_type.replaceAll('_', ' '), style: { stroke: '#301024', strokeWidth: 2 }, labelStyle: { fill: '#301024', fontSize: 10 } }))
    return { nodes, edges }
  }, [data, filter])
  async function compare() {
    if (!first || !second || first === second) return
    setComparison(await api(`/qualifications/compare/?first=${first}&second=${second}`))
  }
  async function explain() {
    if (!selected) return
    setAiMessage('Generating a clearly labelled interpretation…')
    try {
      const response = await api<{ source: string; suggestion: { summary: string; disclaimer: string } }>(`/qualifications/${selected.id}/explain/`, { method: 'POST' })
      setAiExplanation(response.suggestion); setAiMessage('')
    } catch { setAiMessage('Gemini is not configured in this environment. Catalogue evidence remains available without AI.') }
  }
  if (error) return <Layout><div className="page-container"><ErrorState message={error} /></div></Layout>
  return <Layout><div className="page-container intelligence-page">
    <PageHeader eyebrow="02 — Qualification Intelligence" title="Qualification Explorer" description="Inspect the structured network behind qualifications, competencies, institutions and professional pathways." />
    {!data ? <Loading label="Building qualification network" /> : <>
      <div className="explorer-layout"><div className="graph-shell"><div className="graph-toolbar"><div><Network size={16} /><span>Knowledge graph</span></div><select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="all">All relationships</option><option value="related">Related</option><option value="progresses_to">Progression</option><option value="official_equivalence">Official equivalence</option></select></div><ReactFlow nodes={graph.nodes} edges={graph.edges} nodeTypes={nodeTypes} fitView onNodeClick={(_, node) => { const id = Number(node.id.replace('q-', '')); const qualification = data.qualifications.find((item) => item.id === id); if (qualification) setSelected(qualification) }}><Background color="#ded9d5" gap={24} /><Controls /><MiniMap nodeColor="#795669" maskColor="rgba(245,242,235,.75)" /></ReactFlow></div>
        <aside className="inspector">{selected && <><p className="panel-kicker">Selected qualification</p><h2>{selected.title}</h2><p>{selected.description}</p><dl><div><dt>Level</dt><dd>{selected.level}</dd></div><div><dt>Jurisdiction</dt><dd>{selected.jurisdiction}</dd></div><div><dt>Issuer</dt><dd>{selected.institution?.name ?? 'Catalogue entry'}</dd></div><div><dt>Recognition</dt><dd>{selected.recognition_status.replaceAll('_', ' ')}</dd></div></dl><h3>Competencies</h3><div className="competency-list">{selected.competencies.map((skill) => <span key={skill.id}>{skill.name}</span>)}</div><div className="ai-note"><Sparkles size={16} /><div><strong>AI-assisted interpretation</strong>{aiExplanation ? <><p>{aiExplanation.summary}</p><small>{aiExplanation.disclaimer}</small></> : <><p>Ask Gemini to explain potential relationships and pathways. AI never establishes authenticity or official recognition.</p><button className="text-button" onClick={explain}>Generate explanation</button>{aiMessage && <small>{aiMessage}</small>}</>}</div></div></>}</aside>
      </div>
      <section className="comparison-panel"><div className="comparison-heading"><GitCompareArrows /><div><p className="panel-kicker">Qualification comparison</p><h2>Compare what two qualifications represent</h2></div></div><div className="comparison-controls"><select value={first} onChange={(e) => setFirst(e.target.value)}><option value="">First qualification</option>{data.qualifications.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select><span>and</span><select value={second} onChange={(e) => setSecond(e.target.value)}><option value="">Second qualification</option>{data.qualifications.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select><button className="button button-small" onClick={compare}>Compare</button></div>
        {comparison && <div className="comparison-result"><div><span>Shared competencies</span><div className="competency-list">{comparison.shared_competencies.length ? comparison.shared_competencies.map((item) => <span key={item}>{item}</span>) : <small>None identified</small>}</div></div><div><span>Distinct competencies</span><p>{comparison.distinct_competencies.flat().join(' · ') || 'None identified'}</p></div><div className="equivalence-warning"><BadgeCheck /><p>{comparison.equivalence.message}</p></div></div>}
      </section>
    </>}
  </div></Layout>
}

