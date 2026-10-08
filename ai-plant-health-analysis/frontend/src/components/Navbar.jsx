import { useState } from 'react'
import { House, Leaf, Menu, ScanSearch, Sprout, UsersRound, X } from 'lucide-react'
import { NavLink } from 'react-router-dom'

const links = [
  { to: '/', label: 'Home', icon: House, end: true },
  { to: '/people', label: 'People', icon: UsersRound },
  { to: '/my-plants', label: 'My Plant', icon: Sprout },
  { to: '/plant-check', label: 'Plant Check', icon: ScanSearch },
]

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <header className="site-header">
      <div className="shell nav-inner">
        <NavLink className="brand" to="/" onClick={() => setMenuOpen(false)} aria-label="AI Plant Health home">
          <span className="brand-icon"><Leaf size={20} strokeWidth={2.4} aria-hidden="true" /></span>
          <span>AI Plant Health</span>
        </NavLink>
        <button className="menu-toggle" type="button" aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'} aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={() => setMenuOpen(open => !open)}>
          {menuOpen ? <X size={23} /> : <Menu size={23} />}
        </button>
        <nav id="primary-navigation" className={`nav-links${menuOpen ? ' is-open' : ''}`} aria-label="Main navigation">
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} onClick={() => setMenuOpen(false)} className={({ isActive }) => `nav-link${isActive ? ' is-active' : ''}`}>
              <Icon size={17} strokeWidth={2} aria-hidden="true" />{label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}
