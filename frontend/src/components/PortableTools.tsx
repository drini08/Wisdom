import { useState } from 'react'
import { api, ApiError, downloadUrl } from '../api'

type Comparison = { status: string; file_type: string; method: string; registry_checksum_valid: boolean; fields: Record<string, boolean> | null }

export function PortableTools({ tarId }: { tarId: string }) {
  const [comparison, setComparison] = useState<Comparison | null>(null)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [days, setDays] = useState(7)
  const [share, setShare] = useState<{ url: string; revokeToken: string; expiresAt: string; token: string } | null>(null)

  async function compare(file: File | undefined) {
    if (!file) return
    setBusy(true); setMessage(''); setComparison(null)
    try {
      const body = new FormData()
      body.append('file', file)
      body.append('tar_id', tarId)
      const response = await fetch(downloadUrl('/verify/compare/upload/'), { method: 'POST', body })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error?.message ?? 'Could not compare the file.')
      setComparison(data.comparison)
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not compare the file.') }
    finally { setBusy(false) }
  }

  async function createShare() {
    setBusy(true); setMessage('')
    try {
      const response = await api<{ token: string; revoke_token: string; expires_at: string }>('/shares/', {
        method: 'POST', body: JSON.stringify({ tar_id: tarId, days }),
      })
      setShare({ token: response.token, revokeToken: response.revoke_token,
        expiresAt: response.expires_at, url: `${window.location.origin}/share/${response.token}` })
    } catch (error) { setMessage(error instanceof ApiError ? error.message : 'Could not create a share link.') }
    finally { setBusy(false) }
  }

  async function revokeShare() {
    if (!share) return
    setBusy(true); setMessage('')
    try {
      await api(`/shares/${share.token}/revoke/`, { method: 'POST', body: JSON.stringify({ revoke_token: share.revokeToken }) })
      setShare(null); setMessage('Share link revoked.')
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not revoke the link.') }
    finally { setBusy(false) }
  }

  return <div className="portable-tools">
    <div><h3>Compare a credential file</h3><p>Upload a JSON credential or readable PDF. Wisdom checks the latest Compellio TAR. PDF text matching does not authenticate the PDF itself.</p>
      <input aria-label="Upload credential file" type="file" accept=".json,.pdf,application/json,application/pdf" disabled={busy} onChange={event => compare(event.target.files?.[0])} />
      {comparison && <p role="status"><strong>{comparison.status === 'match' ? 'File details match' : comparison.status === 'mismatch' ? 'File details differ' : 'Registry integrity unconfirmed'}</strong> · {comparison.file_type} · {comparison.method}</p>}
      {comparison?.fields && <p>{Object.entries(comparison.fields).map(([key, value]) => `${key}: ${value ? 'matches' : 'different'}`).join(' · ')}</p>}
    </div>
    <div><h3>Share this live check</h3><p>Choose how long the employer can open this Registry result. Keep the management token private to revoke the link.</p>
      <label>Expires after <select value={days} onChange={event => setDays(Number(event.target.value))}><option value={1}>1 day</option><option value={7}>7 days</option><option value={30}>30 days</option></select></label>
      <button className="button button-small" disabled={busy} onClick={createShare}>Create share link</button>
      {share && <div className="share-result"><a href={share.url}>{share.url}</a><p>Expires {new Date(share.expiresAt).toLocaleString()}</p><p>Private revoke token (save if needed later): <code>{share.revokeToken}</code></p><button className="button button-outline button-small" onClick={revokeShare} disabled={busy}>Revoke link</button></div>}
    </div>
    {message && <p role="alert">{message}</p>}
  </div>
}
