import { ArrowRight, BadgeCheck, BriefcaseBusiness, Building2, FileCheck2, Layers3, Network, ScanSearch, Sparkles, Target } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer, Layout } from '../components/Layout'
import { StakeholderStrip } from '../components/StakeholderStrip'

const capabilities = [
  { number: '01', title: 'Credential Infrastructure', text: 'Issue and verify qualifications built on trust.', icon: BadgeCheck, to: '/credentials' },
  { number: '02', title: 'Qualification Intelligence', text: 'Understand the value behind every qualification.', icon: Network, to: '/intelligence' },
  { number: '03', title: 'Opportunity & Eligibility', text: 'Discover what verified qualifications unlock.', icon: Target, to: '/opportunities' },
]

export function HomePage() {
  return <Layout dark>
    <section className="hero">
      <div className="hero-glow" aria-hidden="true"><div className="arc arc-one" /><div className="arc arc-two" /><div className="arc-lines" /></div>
      <div className="hero-copy">
        <p className="eyebrow">Credential intelligence platform</p>
        <h1>Verify, Understand<br />and <em>Enable.</em></h1>
        <p className="hero-lede">Transform verified qualifications into meaningful insights and real opportunities.</p>
        <div className="hero-actions"><Link to="/credentials" className="button button-light">Explore Wisdom <ArrowRight size={16} /></Link><Link to="/verify" className="button button-ghost">Verify a Credential</Link></div>
      </div>
      <div className="capability-rail">
        {capabilities.map(({ number, title, text, icon: Icon, to }) => <Link to={to} className="capability" key={number}>
          <div className="capability-icon"><Icon size={23} /></div><div><span>{number}</span><h2>{title}</h2><p>{text}</p></div><ArrowRight className="capability-arrow" size={17} />
        </Link>)}
      </div>
    </section>

    <section className="lifecycle section-light">
      <p className="eyebrow dark center">How it works</p>
      <h2>From a qualification to<br /><em>real opportunities.</em></h2>
      <div className="lifecycle-line" aria-hidden="true" />
      <div className="lifecycle-steps">
        <article><div className="step-icon"><FileCheck2 /></div><span>01</span><h3>Issue with evidence</h3><p>Wisdom structures a qualification, anchors its canonical record, and generates a public certificate.</p></article>
        <article><div className="step-icon"><Layers3 /></div><span>02</span><h3>Understand its value</h3><p>Competencies, prerequisites, and relationships turn a document into interpretable qualification intelligence.</p></article>
        <article><div className="step-icon"><Sparkles /></div><span>03</span><h3>Enable the next step</h3><p>A deterministic engine maps verified evidence to configured professional requirements and visible gaps.</p></article>
      </div>
    </section>

    <StakeholderStrip />

    <section className="applications section-light">
      <div className="section-heading"><div><p className="eyebrow dark">Real-world applications</p><h2>One trust layer.<br /><em>Many decisions.</em></h2></div><p>Wisdom connects credential evidence to the context in which qualifications matter.</p></div>
      <div className="application-grid">
        <article className="application-card dark-card"><Building2 /><span>01</span><h3>Education and academic recognition</h3><p>Make qualification structure and progression pathways easier to understand across institutions.</p></article>
        <article className="application-card neutral-card"><ScanSearch /><span>02</span><h3>Professional licensing and compliance</h3><p>Separate verified credential evidence from accreditation, validity, and jurisdiction-specific requirements.</p></article>
        <article className="application-card plum-card"><BriefcaseBusiness /><span>03</span><h3>Employment and career advancement</h3><p>Show what a person already satisfies and the precise qualification gap standing between them and an opportunity.</p></article>
      </div>
    </section>

    <section className="final-cta"><p className="eyebrow">Credential intelligence</p><h2>Turn qualifications<br />into <em>opportunities.</em></h2><Link className="button button-light" to="/credentials">Explore Wisdom <ArrowRight size={16} /></Link></section>
    <Footer />
  </Layout>
}

