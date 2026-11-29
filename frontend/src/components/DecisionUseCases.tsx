import { BriefcaseBusiness, Building2, ScanSearch } from 'lucide-react'

const useCases = [
  {
    title: 'Education and academic recognition',
    description: 'Make qualification structure and progression pathways easier to understand across institutions.',
    icon: Building2,
    tone: 'education',
  },
  {
    title: 'Professional licensing and compliance',
    description: 'Separate verified credential evidence from accreditation, validity, and jurisdiction-specific requirements.',
    icon: ScanSearch,
    tone: 'licensing',
  },
  {
    title: 'Employment and career advancement',
    description: 'Show what a person already satisfies and the precise qualification gap standing between them and an opportunity.',
    icon: BriefcaseBusiness,
    tone: 'employment',
  },
]

export function DecisionUseCases() {
  return <section className="decision-use-cases section-light" aria-labelledby="decision-use-cases-title">
    <header className="decision-use-cases__header">
      <h2 id="decision-use-cases-title">One trust layer.<br /><em>Many decisions.</em></h2>
      <p>Wisdom connects credential evidence to the context in which qualifications matter.</p>
    </header>

    <div className="decision-use-cases__grid">
      {useCases.map(({ title, description, icon: Icon, tone }) => <article className={`decision-use-case decision-use-case--${tone}`} key={title}>
        <div className="decision-use-case__architecture" aria-hidden="true"><i /><i /><i /></div>
        <Icon className="decision-use-case__icon" aria-hidden="true" />
        <div className="decision-use-case__copy">
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
      </article>)}
    </div>
  </section>
}
