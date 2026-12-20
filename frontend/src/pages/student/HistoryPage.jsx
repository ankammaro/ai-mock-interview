import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Mic } from 'lucide-react'
import Layout from '../../components/Layout'
import { DifficultyBadge, ScorePill } from '../../components/ScoreBadge'
import { api } from '../../api'

export default function HistoryPage() {
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/interview/history')
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoading(false))
  }, [])

  return (
    <Layout title="Interview History" subtitle="Review your past mock sessions and open detailed rubric reports">
      <div className="card overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900">All Sessions ({rows.length})</h2>
          <Link to="/student/interview/new" className="btn-primary text-xs py-2 px-3.5">
            <Mic className="w-3.5 h-3.5" /> New Interview
          </Link>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading history...</div>
        ) : rows.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-400">No interviews yet. Start your first mock interview!</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">ID</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Mode</th>
                  <th className="px-5 py-3">Final Level</th>
                  <th className="px-5 py-3">Score</th>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((iv) => (
                  <tr key={iv.interview_id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5 font-semibold text-slate-700">#{iv.interview_id}</td>
                    <td className="px-5 py-3.5 capitalize font-medium text-slate-900">{iv.interview_type}</td>
                    <td className="px-5 py-3.5 capitalize text-slate-600">{iv.mode}</td>
                    <td className="px-5 py-3.5"><DifficultyBadge level={iv.current_difficulty} /></td>
                    <td className="px-5 py-3.5">
                      {iv.status === 'completed' ? (
                        <ScorePill score={iv.overall_score || 0} outOf={100} />
                      ) : iv.status === 'terminated' ? (
                        <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">
                          Terminated
                        </span>
                      ) : (
                        <span className="text-xs font-semibold text-amber-600">In Progress</span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-slate-500 text-xs">
                      {iv.started_at ? new Date(iv.started_at).toLocaleDateString() : '-'}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Link
                        to={
                          iv.status === 'completed' || iv.status === 'terminated'
                            ? `/student/report/${iv.interview_id}`
                            : `/student/interview/room/${iv.interview_id}`
                        }
                        className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-800"
                      >
                        {iv.status === 'completed' || iv.status === 'terminated' ? 'View Report' : 'Resume'} <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  )
}
