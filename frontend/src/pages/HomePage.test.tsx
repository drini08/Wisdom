// @vitest-environment jsdom

import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { HomePage } from './HomePage'

vi.mock('../state/ProfileContext', () => ({
  useProfile: () => ({ profiles: [], selectedProfile: null, selectProfile: () => undefined, loading: false }),
}))

describe('HomePage', () => {
  it('renders the supplied glass-pane artwork inside the hero', () => {
    const { container } = render(<MemoryRouter><HomePage /></MemoryRouter>)

    expect(container.querySelector('.hero > img.hero-artwork')?.getAttribute('src')).toBe('/wisdom-hero-glass-panes.png')
  })
})
