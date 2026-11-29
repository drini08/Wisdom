import { BriefcaseBusiness, Building2, UserRound } from 'lucide-react'
import { Link } from 'react-router-dom'

const stakeholders = [
  {
    title: 'Institutions',
    description: 'Issue and manage trusted qualifications.',
    to: '/credentials/new',
    icon: Building2,
    tone: 'institution',
  },
  {
    title: 'Individuals',
    description: 'Build a verified, recognized profile.',
    to: '/credentials',
    icon: UserRound,
    tone: 'individual',
  },
  {
    title: 'Employers',
    description: 'Make faster, confident qualification decisions.',
    to: '/opportunities',
    icon: BriefcaseBusiness,
    tone: 'employer',
  },
] as const

export function StakeholderStrip() {
  return <section className="stakeholders section-light" aria-labelledby="stakeholder-heading">
    <p className="eyebrow dark" id="stakeholder-heading">For every stakeholder</p>
    <div className="stakeholder-grid">
      {stakeholders.map(({ title, description, to, icon: Icon, tone }) => <Link className={`stakeholder-card stakeholder-${tone}`} to={to} key={title}>
        <div className="stakeholder-architecture" aria-hidden="true"><i /><i /><i /></div>
        <Icon size={25} strokeWidth={1.55} aria-hidden="true" />
        <div><h3>{title}</h3><p>{description}</p></div>
      </Link>)}
    </div>
  </section>
}

