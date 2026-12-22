import Icon from './Icon.jsx'
import { Avatar } from './ui.jsx'
export const NAV = [
  ['dashboard', 'Dashboard'], ['clients', 'Clients'], ['cases', 'Cases'],
  ['doctors', 'Doctors', true], ['employees', 'Employees', true],
  ['reports', 'Reports', true], ['settings', 'Settings'],
]
export default function Sidebar({ tab, setTab, user, isAdmin, open, onClose }) {
  return (
    <>
      {open && <button type="button" className="sidebar-scrim" aria-label="Close menu" onClick={onClose} />}
      <aside className={`sidebar${open ? ' open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-mark" aria-hidden="true">S</div>
          <div><strong>SmartCase</strong><span>Case Management</span></div>
        </div>
        <p className="nav-section">Workspace</p>
        <nav>
          {NAV.filter(([, , adminOnly]) => !adminOnly || isAdmin).map(([key, label]) => (
            <button key={key} type="button" className={tab === key ? 'nav active' : 'nav'}
              onClick={() => { setTab(key); onClose() }}>
              <Icon name={key} /><span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-user">
          <Avatar name={user.name || user.username} />
          <div><strong>{user.name || user.username}</strong><span>{user.role}</span></div>
        </div>
      </aside>
    </>
  )
}
