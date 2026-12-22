import { useState } from 'react'
import Sidebar from '../components/Sidebar.jsx'
import Navbar from '../components/Navbar.jsx'
import Icon from '../components/Icon.jsx'
export default function DashboardLayout({ tab, setTab, user, isAdmin, onLogout, onSearch, error, notice, children }) {
  const [menuOpen, setMenuOpen] = useState(false)
  return (
    <div className="shell">
      <Sidebar tab={tab} setTab={setTab} user={user} isAdmin={isAdmin} open={menuOpen} onClose={() => setMenuOpen(false)} />
      <div className="main-column">
        <Navbar tab={tab} user={user} onLogout={onLogout} onSearch={onSearch} onMenu={() => setMenuOpen(true)} />
        <main className="content page-enter" key={tab}>
          {error && <p className="error toast" role="alert"><Icon name="alert" />{error}</p>}
          {notice && <p className="notice toast" role="status"><Icon name="check" />{notice}</p>}
          {children}
        </main>
      </div>
    </div>
  )
}
