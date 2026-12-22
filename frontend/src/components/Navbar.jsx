import Icon from './Icon.jsx'
import SearchBar from './SearchBar.jsx'
import { Avatar } from './ui.jsx'
const TITLES = { dashboard: 'Dashboard', clients: 'Clients', cases: 'Cases', doctors: 'Doctors', employees: 'Employees', reports: 'Reports', settings: 'Settings' }
export default function Navbar({ tab, user, onLogout, onSearch, onMenu }) {
  return (
    <header className="navbar">
      <button type="button" className="icon-button menu-button" aria-label="Open menu" onClick={onMenu}><Icon name="menu" /></button>
      <h1 className="navbar-title">{TITLES[tab] || 'Dashboard'}</h1>
      <div className="navbar-search">
        <SearchBar value="" onChange={onSearch} placeholder="Search clients…" />
      </div>
      <div className="navbar-user">
        <Avatar name={user.name || user.username} />
        <div className="navbar-user-text"><strong>{user.name || user.username}</strong><span>{user.role}</span></div>
        <button type="button" className="secondary small" onClick={onLogout}><Icon name="logout" /> Logout</button>
      </div>
    </header>
  )
}
