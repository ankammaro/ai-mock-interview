import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Search } from 'lucide-react'
import Layout from '../../components/Layout'
import { StatusBandBadge } from '../../components/ScoreBadge'
import { api } from '../../api'

export default function StudentsListPage() {
  const [students, setStudents] = useState([])
  const [search, setSearch] = useState('')
  const [branch, setBranch] = useState('All')
  const [band, setBand] = useState('All')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (branch !== 'All') params.set('branch', branch)
    if (band !== 'All') params.set('status_band', band)
    setLoading(true)
    api.get(`/officer/students?${params.toString()}`)
      .then(setStudents)
      .catch(() => setStudents([]))
      .finally(() => setLoading(false))
  }, [search, branch, band])

  return (
    <Layout title="Students Directory" subtitle="Search, filter, and inspect individual placement readiness reports">
      <div className="space-y-5">
        <div className="card p-4 flex flex-wrap gap-3 items-center">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              className="input-field pl-10 py-2"
              placeholder="Search by name, roll number, or email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select className="input-field py-2 w-auto" value={branch} onChange={(e) => setBranch(e.target.value)}>
            <option value="All">All Branches</option>
            {['CSE', 'IT', 'AIML', 'DS', 'ECE', 'EEE', 'MECH', 'CIVIL'].map((b) => (
              <option key={b} value={b}>{b}</option>
            ))}
          </select>
          <select className="input-field py-2 w-auto" value={band} onChange={(e) => setBand(e.target.value)}>
            <option value="All">All Statuses</option>
            <option value="Ready">Ready</option>
            <option value="Developing">Developing</option>
            <option value="Needs Training">Needs Training</option>
          </select>
        </div>

        <div className="card overflow-hidden">
          {loading ? (
            <div className="p-10 text-center text-sm text-slate-500">Loading students...</div>
          ) : students.length === 0 ? (
            <div className="p-12 text-center text-sm text-slate-400">No students match the current filter.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Student</th>
                    <th className="px-5 py-3">Branch</th>
                    <th className="px-5 py-3">CGPA</th>
                    <th className="px-5 py-3">Interviews</th>
                    <th className="px-5 py-3">Avg Score</th>
                    <th className="px-5 py-3">Readiness</th>
                    <th className="px-5 py-3">Status</th>
                    <th className="px-5 py-3 text-right">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {students.map((st) => (
                    <tr key={st.user_id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3.5">
                        <p className="font-semibold text-slate-900">{st.name}</p>
                        <p className="text-xs text-slate-500">{st.roll_number || st.email}</p>
                      </td>
                      <td className="px-5 py-3.5 text-slate-700">{st.branch}</td>
                      <td className="px-5 py-3.5 text-slate-700">{st.cgpa}</td>
                      <td className="px-5 py-3.5 text-slate-700">{st.interviews_completed}</td>
                      <td className="px-5 py-3.5 text-slate-700">{st.avg_score}%</td>
                      <td className="px-5 py-3.5 font-bold text-slate-900">{st.readiness_score}</td>
                      <td className="px-5 py-3.5"><StatusBandBadge band={st.status_band} /></td>
                      <td className="px-5 py-3.5 text-right">
                        <Link
                          to={`/officer/student/${st.user_id}`}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-800"
                        >
                          View <ArrowRight className="w-3.5 h-3.5" />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </Layout>
  )
}
