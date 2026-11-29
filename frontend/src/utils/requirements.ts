export type RequirementBuilderValues = {
  title: string
  industry: string
  jurisdiction: string
  description: string
  minimumLevel: string
  qualification: string
  competency: string
}

export function buildOpportunityPayload(values: RequirementBuilderValues) {
  const requirements = [
    values.qualification && {
      key: 'required-qualification', kind: 'qualification', value: values.qualification,
      label: values.qualification, mandatory: true,
    },
    values.competency && {
      key: 'required-competency', kind: 'competency', value: values.competency,
      label: values.competency, mandatory: true,
    },
  ].filter(Boolean)
  return {
    title: values.title,
    industry: values.industry,
    jurisdiction: values.jurisdiction,
    description: values.description,
    minimum_qualification_level: Number(values.minimumLevel),
    requires_verified_credentials: true,
    requirements,
  }
}
