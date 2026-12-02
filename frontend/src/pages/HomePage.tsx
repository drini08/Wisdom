import { ArrowRight, BadgeCheck, FileCheck2, Share2, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer, Layout } from '../components/Layout'

const capabilities = [
  { number: '01', title: 'Issue with evidence', text: 'Institutions register diploma records through Compellio.', icon: FileCheck2, to: '/credentials' },
  { number: '02', title: 'Share your passport', text: 'Graduates share a diploma with a simple QR link.', icon: Share2, to: '/passport' },
  { number: '03', title: 'Verify at the source', text: 'Employers check the latest Registry record and its status.', icon: ShieldCheck, to: '/verify' },
]

export function HomePage() {
  return <Layout dark>
    <section className="hero">
      <img className="hero-artwork" src="/wisdom-hero-glass-panes.png" alt="" aria-hidden="true" />
      <div className="hero-inner"><div className="hero-copy">
        <p className="eyebrow">Verifiable diploma passport</p>
        <h1>Issue. Share.<br /><em>Verify.</em></h1>
        <p className="hero-lede">A diploma graduates can carry and employers can check against the Compellio Registry.</p>
        <div className="hero-actions"><Link to="/verify" className="button button-light">Verify a diploma <ArrowRight size={16} /></Link><Link to="/passport" className="button button-ghost">View passport</Link></div>
      </div></div>
      <div className="capability-rail">
        {capabilities.map(({ number, title, text, icon: Icon, to }) => <Link to={to} className="capability" key={number}>
          <div className="capability-icon"><Icon size={23} /></div><div><span>{number}</span><h2>{title}</h2><p>{text}</p></div><ArrowRight className="capability-arrow" size={17} />
        </Link>)}
      </div>
    </section>
    <section className="lifecycle section-light">
      <p className="eyebrow dark center">One record, a clear history</p>
      <h2>From issuance to<br /><em>the next verification.</em></h2>
      <div className="lifecycle-line" aria-hidden="true" />
      <div className="lifecycle-steps">
        <article><div className="step-icon"><FileCheck2 /></div><span>01</span><h3>Register</h3><p>An institution creates a diploma and receives a Registry TAR identifier and checksum.</p></article>
        <article><div className="step-icon"><BadgeCheck /></div><span>02</span><h3>Present</h3><p>The graduate shares a certificate or verification link with a third party.</p></article>
        <article><div className="step-icon"><ShieldCheck /></div><span>03</span><h3>Check again</h3><p>The verifier reads the latest Registry version, including any later revocation.</p></article>
      </div>
    </section>
    <section className="final-cta"><p className="eyebrow">Registry backed verification</p><h2>Trust the record.<br /><em>Check its source.</em></h2><Link className="button button-light" to="/verify">Verify a diploma <ArrowRight size={16} /></Link></section>
    <Footer />
  </Layout>
}
