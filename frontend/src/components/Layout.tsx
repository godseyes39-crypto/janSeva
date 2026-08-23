import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { useAuth } from '../auth'
import { api } from '../api'

const LINKS: Record<string, Array<{ to: string; label: string }>> = {
  CITIZEN: [
    { to: '/citizen', label: 'My grievances' },
    { to: '/citizen/new', label: 'Report an issue' },
    { to: '/track', label: 'Track' },
    { to: '/notifications', label: 'Notifications' },
  ],
  OFFICER: [
    { to: '/officer', label: 'Work queue' },
    { to: '/notifications', label: 'Notifications' },
  ],
  DEPARTMENT_ADMIN: [
    { to: '/admin', label: 'Analytics' },
    { to: '/officer', label: 'Department queue' },
    { to: '/notifications', label: 'Notifications' },
  ],
  SUPER_ADMIN: [
    { to: '/admin', label: 'Analytics' },
    { to: '/notifications', label: 'Notifications' },
  ],
}

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    if (!user) return
    api
      .notifications()
      .then((items) => setUnread(items.filter((item) => !item.is_read).length))
      .catch(() => setUnread(0))
  }, [user])

  if (!user) return null
  const links = LINKS[user.role] ?? []

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <span className="text-lg font-bold text-blue-700">JanSeva AI</span>
          <nav className="flex flex-1 flex-wrap gap-1">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.to === '/citizen' || link.to === '/officer' || link.to === '/admin'}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-1.5 text-sm font-medium ${
                    isActive ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-100'
                  }`
                }
              >
                {link.label}
                {link.to === '/notifications' && unread > 0 ? (
                  <span className="ml-1 rounded-full bg-red-500 px-1.5 text-xs text-white">{unread}</span>
                ) : null}
              </NavLink>
            ))}
          </nav>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-slate-500">
              {user.name} · <span className="font-medium text-slate-700">{user.role.replace('_', ' ')}</span>
            </span>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => {
                logout()
                navigate('/login')
              }}
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
