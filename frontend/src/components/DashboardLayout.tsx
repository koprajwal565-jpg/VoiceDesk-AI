import {
  AudioLines,
  BarChart3,
  BookOpenText,
  Building2,
  CalendarDays,
  ChevronDown,
  CircleHelp,
  Headphones,
  LayoutDashboard,
  LogOut,
  Menu,
  Phone,
  Settings,
  UsersRound,
  UserRoundCheck,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/useAuth'
import { useToast } from '../contexts/useToast'

const navigation = [
  { label: 'Overview', path: '/app', icon: LayoutDashboard, end: true },
  { label: 'AI receptionist', path: '/app/receptionist', icon: AudioLines },
  { label: 'Live calls', path: '/app/live-calls', icon: Phone },
  { label: 'Call history', path: '/app/call-history', icon: Headphones },
  { label: 'Customers', path: '/app/customers', icon: UsersRound },
  { label: 'Appointments', path: '/app/appointments', icon: CalendarDays },
  { label: 'Knowledge base', path: '/app/knowledge', icon: BookOpenText },
  { label: 'Handoffs', path: '/app/handoffs', icon: UserRoundCheck },
  { label: 'Analytics', path: '/app/analytics', icon: BarChart3 },
]

export function DashboardLayout() {
  const { user, signOut } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const notify = useToast()
  const business = user?.business
  const initials = user?.full_name.split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase() ?? 'U'

  useEffect(() => {
    if (!sidebarOpen) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setSidebarOpen(false)
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [sidebarOpen])

  const handleSignOut = async () => {
    try {
      await signOut()
      navigate('/login', { replace: true })
    } catch {
      notify('You have been signed out on this device. The server could not confirm session revocation.', 'error')
      navigate('/login', { replace: true })
    }
  }

  const sectionName = location.pathname.split('/')[2]
  const pageTitle = sectionName ? navigation.find((item) => item.path === `/app/${sectionName}`)?.label
    ?? (sectionName === 'settings' ? 'Business settings' : sectionName.replaceAll('-', ' ')) : 'Overview'

  return (
    <div className="dashboard-shell">
      {sidebarOpen && <button className="sidebar-backdrop" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />}
      <aside className={sidebarOpen ? 'dashboard-sidebar sidebar-open' : 'dashboard-sidebar'}>
        <div className="sidebar-brand">
          <Link to="/" className="brand"><span className="brand-mark"><AudioLines size={19} /></span><span>voicedesk<span className="brand-ai">.ai</span></span></Link>
          <button className="sidebar-close" onClick={() => setSidebarOpen(false)} aria-label="Close navigation"><X size={19} /></button>
        </div>
        <div className="workspace-switcher">
          <div className="workspace-avatar"><Building2 size={18} /></div>
          <span><strong>{business?.name ?? 'Your workspace'}</strong><small>{business?.industry ?? 'Business workspace'}</small></span>
        </div>
        <div className="nav-section-label">Workspace</div>
        <nav className="dashboard-nav" aria-label="Workspace navigation">
          {navigation.map(({ label, path, icon: Icon, end }) => (
            <NavLink key={path} to={path} end={end} onClick={() => setSidebarOpen(false)} className={({ isActive }) => isActive ? 'dashboard-nav-link active' : 'dashboard-nav-link'}>
              <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
              {label === 'Live calls' && <span className="nav-soon">Soon</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="nav-section-label">Workspace settings</div>
          <NavLink to="/app/integrations" onClick={() => setSidebarOpen(false)} className={({ isActive }) => isActive ? 'dashboard-nav-link active' : 'dashboard-nav-link'}><Settings size={18} /><span>Integrations</span></NavLink>
          <NavLink to="/app/settings" onClick={() => setSidebarOpen(false)} className={({ isActive }) => isActive ? 'dashboard-nav-link active' : 'dashboard-nav-link'}><Building2 size={18} /><span>Business settings</span></NavLink>
          <a className="dashboard-nav-link" href="mailto:support@voicedesk.ai"><CircleHelp size={18} /><span>Help & support</span></a>
          <div className="sidebar-user">
            <span className="user-avatar">{initials}</span>
            <span className="user-meta"><strong>{user?.full_name}</strong><small>{user?.email}</small></span>
          </div>
        </div>
      </aside>
      <div className="dashboard-main">
        <header className="dashboard-header">
          <button className="mobile-menu-toggle dashboard-menu-toggle" aria-label="Open navigation" aria-expanded={sidebarOpen} onClick={() => setSidebarOpen(true)}><Menu size={21} /></button>
          <div className="breadcrumb"><span>Workspace</span><span>/</span><strong>{pageTitle}</strong></div>
          <div className="header-business"><span className="header-business-name">{business?.name ?? 'Workspace'}</span>
            <details className="account-menu">
              <summary aria-label="Open account menu"><span className="header-avatar">{initials}</span><ChevronDown size={14} /></summary>
              <div className="account-menu-panel">
                <strong>{user?.full_name}</strong><small>{user?.email}</small>
                <Link to="/app/settings">Business settings</Link>
                <button type="button" onClick={() => void handleSignOut()}><LogOut size={15} /> Sign out</button>
              </div>
            </details>
          </div>
        </header>
        <div className="dashboard-content"><Outlet /></div>
      </div>
    </div>
  )
}
