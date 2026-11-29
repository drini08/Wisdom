// @vitest-environment jsdom
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { StakeholderStrip } from './StakeholderStrip'

describe('StakeholderStrip', () => {
  it('routes each stakeholder to a working Wisdom module', () => {
    render(<MemoryRouter><StakeholderStrip /></MemoryRouter>)

    expect(screen.getByRole('link', { name: /institutions/i }).getAttribute('href')).toBe('/credentials/new')
    expect(screen.getByRole('link', { name: /individuals/i }).getAttribute('href')).toBe('/credentials')
    expect(screen.getByRole('link', { name: /employers/i }).getAttribute('href')).toBe('/opportunities')
  })
})
