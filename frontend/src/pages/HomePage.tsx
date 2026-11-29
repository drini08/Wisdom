import { ArrowRight, BadgeCheck, FileCheck2, Layers3, Network, Sparkles, Target } from 'lucide-react'
import { Link } from 'react-router-dom'
import { DecisionUseCases } from '../components/DecisionUseCases'
import { Footer, Layout } from '../components/Layout'

const capabilities = [
  { number: '01', title: 'Credential Infrastructure', text: 'Issue and verify qualifications built on trust.', icon: BadgeCheck, to: '/credentials' },
  { number: '02', title: 'Qualification Intelligence', text: 'Understand the value behind every qualification.', icon: Network, to: '/intelligence' },
  { number: '03', title: 'Opportunity & Eligibility', text: 'Discover what verified qualifications unlock.', icon: Target, to: '/opportunities' },
]

export function HomePage() {
  return <Layout dark>
    <section className="hero">
      <img className="hero-artwork" src="/wisdom-hero-architecture.png" alt="" aria-hidden="true" />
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

    <DecisionUseCases />

    <section className="final-cta"><p className="eyebrow">Credential intelligence</p><h2>Turn qualifications<br />into <em>opportunities.</em></h2><Link className="button button-light" to="/credentials">Explore Wisdom <ArrowRight size={16} /></Link></section>
    <Footer />
  </Layout>
}

