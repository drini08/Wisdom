import { describe, expect, it } from 'vitest'
import { buildOpportunityPayload } from './requirements'

describe('buildOpportunityPayload', () => {
  it('keeps mandatory requirements explicit in the API payload', () => {
    const payload = buildOpportunityPayload({
      title: 'Plant Systems Engineer',
      industry: 'Industrial Engineering',
      jurisdiction: 'XK',
      description: 'Operate production systems safely.',
      minimumLevel: '6',
      qualification: 'BSc Electrical Engineering',
      competency: 'Hazard Control',
    })

    expect(payload).toEqual({
      title: 'Plant Systems Engineer',
      industry: 'Industrial Engineering',
      jurisdiction: 'XK',
      description: 'Operate production systems safely.',
      minimum_qualification_level: 6,
      requires_verified_credentials: true,
      requirements: [
        { key: 'required-qualification', kind: 'qualification', value: 'BSc Electrical Engineering', label: 'BSc Electrical Engineering', mandatory: true },
        { key: 'required-competency', kind: 'competency', value: 'Hazard Control', label: 'Hazard Control', mandatory: true },
      ],
    })
  })
})
