import { Menu, X } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { ProfilePicker } from './ProfilePicker'
import { BrandLogo } from './BrandLogo'

const links = [
  ['/', 'Home'],
  ['/credentials', 'For institutions'],
  ['/passport', 'My passport'],
  ['/verify', 'Verify a diploma'],
] as const

export function Layout({ children, dark = false }: { children: ReactNode; dark?: boolean }) {
  const [open, setOpen] = useState(false)
  return <div className={dark ? 'site-shell dark-shell' : 'site-shell'}>
    <header className="nav-wrap">
      <Link className="wordmark" to="/" aria-label="Wisdom home"><BrandLogo /></Link>
      <button className="mobile-menu" onClick={() => setOpen(!open)} aria-label="Toggle navigation">{open ? <X /> : <Menu />}</button>
      <nav className={open ? 'main-nav open' : 'main-nav'} aria-label="Main navigation">
        {links.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'} onClick={() => setOpen(false)}>{label}</NavLink>)}
        <div className="mobile-nav-actions"><ProfilePicker /><Link className="button button-light" to="/credentials/new" onClick={() => setOpen(false)}>Issue diploma</Link></div>
      </nav>
      <div className="nav-actions">
        <ProfilePicker />
        <Link className="button button-light button-small" to="/credentials/new">Issue diploma</Link>
      </div>
    </header>
    <main>{children}</main>
  </div>
}

export function Footer() {
  return <footer className="footer">
    <div><div className="wordmark"><BrandLogo /></div><p>Issue. Share. Verify.</p></div>
    <div className="footer-links"><Link to="/credentials">Institutions</Link><Link to="/passport">Passport</Link><Link to="/verify">Verification</Link></div>
    <p>Built for the Compellio BlockJump Open Innovation Challenge.</p>
  </footer>
}

