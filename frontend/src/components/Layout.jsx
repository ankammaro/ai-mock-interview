import React from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import {
  BarChart3,
  BookOpen,
  FileText,
  GraduationCap,
  History,
  LayoutDashboard,
  LogOut,
  Mic,
  Sparkles,
  UserCircle2,
  Users,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Layout({ children, title, subtitle }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const isOfficer = user?.role === 'officer'

  const studentNav = [
    { to: '/student', label: 'Dashboard', icon: LayoutDashboard, end: true },
    { to: '/student/interview/new', label: 'Start Interview', icon: Mic },
    { to: '/student/resume', label: 'Resume Analyzer', icon: FileText },
    { to: '/student/history', label: 'Interview History', icon: History },
    { to: '/student/profile', label: 'My Profile', icon: UserCircle2 },
  ]

  const officerNav = [
    { to: '/officer', label: 'Department Overview', icon: BarChart3, end: true },
    { to: '/officer/students', label: 'Students Directory', icon: Users },
  ]

  const navItems = isOfficer ? officerNav : studentNav

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside className="no-print hidden lg:flex w-64 flex-col bg-white border-r border-slate-200/80 fixed inset-y-0 left-0 z-20">
        <div className="px-5 py-5 border-b border-slate-100 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white flex items-center justify-center shadow-sm">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <p className="text-sm font-bold text-slate-900 leading-tight">PrepPulse AI</p>
            <p className="text-[11px] font-medium text-slate-500">
              {isOfficer ? 'Placement Officer Portal' : 'Student Portal'}
            </p>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition ${
                    isActive
                      ? 'bg-indigo-50 text-indigo-700'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="p-4 border-t border-slate-100">
          <div className="flex items-center gap-3 px-2 py-2 mb-2">
            <div className="w-9 h-9 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center font-bold text-sm shrink-0">
              {user?.name?.charAt(0)?.toUpperCase() || 'U'}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-900 truncate">{user?.name}</p>
              <p className="text-xs text-slate-500 truncate flex items-center gap-1">
                <GraduationCap className="w-3 h-3" />
                {isOfficer ? 'Placement Cell' : user?.profile?.branch || 'CSE'}
              </p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm font-medium text-slate-600 hover:bg-rose-50 hover:text-rose-600 transition"
          >
            <LogOut className="w-4 h-4" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        {/* Top bar (mobile nav + page title) */}
        <header className="no-print sticky top-0 z-10 bg-white/85 backdrop-blur border-b border-slate-200/70 px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-xl font-bold text-slate-900 tracking-tight">{title}</h1>
              {subtitle && <p className="text-sm text-slate-500 mt-0.5">{subtitle}</p>}
            </div>

            <div className="flex lg:hidden items-center gap-2 overflow-x-auto">
              {navItems.map((item) => {
                const Icon = item.icon
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      `p-2 rounded-lg text-xs font-medium ${
                        isActive ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
                      }`
                    }
                    title={item.label}
                  >
                    <Icon className="w-4 h-4" />
                  </NavLink>
                )
              })}
              <button
                onClick={handleLogout}
                className="p-2 rounded-lg text-slate-600 hover:bg-rose-50 hover:text-rose-600"
                title="Sign out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  )
}
