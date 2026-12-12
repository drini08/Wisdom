// @vitest-environment jsdom
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from '../api'
import { VerifyPage } from './VerifyPage'

vi.mock('../api', () => ({ api: vi.fn() }))
vi.mock('../state/ProfileContext', () => ({
  useProfile: () => ({ profiles: [], selectedProfile: null, selectProfile: () => undefined, loading: false }),
}))

const check = (status: string, source = 'Compellio Registry') => ({ status, source })
const fixture = () => ({
  credential: {
    identifier: 'WIS-PROOF', qualification_title: 'Demonstration Diploma', recipient_name: 'Sample Graduate',
    registry_reference: 'urn:tar:proof:one', expiration_date: null,
    institution: { name: 'Fictional Institute', is_demo: true, trust_status: 'self_asserted' },
  },
  registry_evidence: {
    tar_id: 'urn:tar:proof:one', credential_tar_id: 'urn:tar:proof:one', reference_match: true,
    current_status: 'active', version: 1, checksum: '0x1234', checked_at: '2026-12-05T12:00:00Z',
  },
  registry_authenticity: check('verified'), document_integrity: check('verified'),
  registry_lifecycle: check('active'), credential_validity: check('active'),
  issuer_key_proof: check('verified', 'Compellio Registry + Ed25519'),
  issuer_trust: check('self_asserted', 'Wisdom application database'),
})

function openVerification(path = '/verify/urn%3Atar%3Aproof%3Aone') {
  render(<MemoryRouter initialEntries={[path]}>
    <Routes><Route path="/verify/:identifier" element={<VerifyPage />} /></Routes>
  </MemoryRouter>)
}
afterEach(() => { cleanup(); vi.resetAllMocks() })

describe('Registry proof presentation', () => {
  it('uses the saved TAR check for a Wisdom ID even when direct lookup was selected', async () => {
    vi.mocked(api).mockResolvedValue(fixture())
    openVerification('/verify/WIS-PROOF?source=registry')
    await screen.findByText('Exact reference match')
    expect(vi.mocked(api)).toHaveBeenCalledWith('/verify/WIS-PROOF/')
    const directLookup = screen.getByRole('checkbox', { name: 'Check TAR directly in Compellio' }) as HTMLInputElement
    expect(directLookup.disabled).toBe(true)
    expect(directLookup.checked).toBe(false)
  })

  it('shows an external TAR without presenting claimed issuer or award as verified', async () => {
    vi.mocked(api).mockResolvedValue({
      ...fixture(), credential: null, record_origin: 'external_registry',
      external_record: { title: 'Other Degree', recipient_name: 'Other Graduate', issuer_name: 'Other University', document_type: 'Diploma', is_demo: false },
      issuer_key_proof: check('unable_to_determine'), issuer_trust: check('unknown'),
      credential_validity: check('unable_to_determine'),
    })
    openVerification('/verify/urn%3Atar%3Aproof%3Aone?source=registry')
    await screen.findByText('External Compellio record')
    expect(vi.mocked(api)).toHaveBeenCalledWith('/verify/urn%3Atar%3Aproof%3Aone/?source=registry')
    expect(screen.getByText('Claimed issuer: Other University')).toBeTruthy()
    expect(screen.getByText('Registry payload intact')).toBeTruthy()
    expect(screen.getByText(/named issuer, recipient, award, and any original diploma file remain unverified/)).toBeTruthy()
    expect(screen.queryByText('View Registry versions')).toBeNull()
  })

  it('shows the identical issued and retrieved references while keeping issuer identity unconfirmed', async () => {
    vi.mocked(api).mockResolvedValue(fixture())
    openVerification()
    await screen.findByText('Exact reference match')
    expect(screen.getAllByText('urn:tar:proof:one')).toHaveLength(3)
    expect(screen.getByText('Fictional demo issuer')).toBeTruthy()
    expect(screen.getByText('Issuer identity assurance').parentElement?.textContent).toContain('Not independently confirmed')
    expect(screen.getByText('Current Registry status').parentElement?.textContent).toContain('Active')
    expect(vi.mocked(api)).toHaveBeenCalledWith('/verify/urn%3Atar%3Aproof%3Aone/')
  })

  it('does not turn a mismatched response into a successful status or overall proof', async () => {
    const response = fixture()
    response.registry_evidence = { ...response.registry_evidence, tar_id: 'urn:tar:wrong', reference_match: false }
    response.registry_authenticity = check('mismatch')
    response.document_integrity = check('unable_to_determine')
    response.registry_lifecycle = check('unable_to_determine')
    response.credential_validity = check('unable_to_determine')
    response.issuer_key_proof = check('unable_to_determine')
    vi.mocked(api).mockResolvedValue(response)
    openVerification()
    await screen.findByText('Reference mismatch')
    expect(screen.getByText('Evidence unconfirmed')).toBeTruthy()
    expect(screen.getByText('Current Registry status').parentElement?.textContent).toContain('Cannot confirm')
    expect(screen.queryByText('Exact reference match')).toBeNull()
  })

  it('keeps local active credentials separate from live Registry status', async () => {
    vi.mocked(api).mockResolvedValue({
      ...fixture(), registry_evidence: null, registry_authenticity: check('demo_evidence', 'Wisdom demonstration mode'),
      registry_lifecycle: check('demo_evidence', 'Wisdom demonstration mode'), issuer_key_proof: check('not_provided'),
    })
    openVerification()
    await screen.findByText('Live reference not confirmed')
    await waitFor(() => expect(screen.getByText('Current Registry status').parentElement?.textContent).toContain('Local demo evidence only'))
    expect(screen.getByText('Evidence unconfirmed')).toBeTruthy()
    expect(screen.queryByText('Exact reference match')).toBeNull()
  })
})
