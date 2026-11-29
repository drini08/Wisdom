import { Menu, X } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useProfile } from '../state/ProfileContext'

const links = [
  ['/credentials', 'Credentials'],
  ['/intelligence', 'Intelligence'],
  ['/opportunities', 'Opportunities'],
  ['/verify', 'Verify'],
] as const

export function Layout({ children, dark = false }: { children: ReactNode; dark?: boolean }) {
  const [open, setOpen] = useState(false)
  const { profiles, selectedProfile, selectProfile } = useProfile()
  return <div className={dark ? 'site-shell dark-shell' : 'site-shell'}>
    <header className="nav-wrap">
      <Link className="wordmark" to="/" aria-label="Wisdom home">Wisdom<span>.</span></Link>
      <button className="mobile-menu" onClick={() => setOpen(!open)} aria-label="Toggle navigation">{open ? <X /> : <Menu />}</button>
      <nav className={open ? 'main-nav open' : 'main-nav'} aria-label="Main navigation">
        {links.map(([to, label]) => <NavLink key={to} to={to} onClick={() => setOpen(false)}>{label}</NavLink>)}
      </nav>
      <div className="nav-actions">
        <label className="profile-picker">
          <span className="sr-only">Demonstration profile</span>
          <select value={selectedProfile?.id ?? ''} onChange={(event) => {
            const profile = profiles.find((item) => item.id === Number(event.target.value))
            if (profile) selectProfile(profile)
          }}>
            {profiles.map((profile) => <option key={profile.id} value={profile.id}>{profile.name}</option>)}
          </select>
        </label>
        <Link className="button button-small" to="/credentials/new">Issue Credential</Link>
      </div>
    </header>
    <main>{children}</main>
  </div>
}

export function Footer() {
  return <footer className="footer">
    <div><div className="wordmark">Wisdom<span>.</span></div><p>Verify. Understand. Enable.</p></div>
    <div className="footer-links"><Link to="/credentials">Credentials</Link><Link to="/intelligence">Intelligence</Link><Link to="/opportunities">Opportunities</Link><Link to="/verify">Verify</Link></div>
    <p>Built for the Compellio BlockJump Open Innovation Challenge.</p>
  </footer>
}

