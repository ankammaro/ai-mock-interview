import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, FileText } from 'lucide-react'
import Layout from '../../components/Layout'
import StatCard from '../../components/StatCard'
import { SubjectBarChart } from '../../components/ChartCards'
import { ScorePill, StatusBandBadge } from '../../components/ScoreBadge'
import { api } from '../../api'

export default function StudentDetailPage() {
  const { userId } = useParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get(`/officer/student/${userId}`)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [userId])

  const m = data?.metrics

  return (
    <Layout
      title={m ? m.name : 'Student Performance'}
      subtitle={m ? `${m.roll_number || ''} · ${m.branch} · CGPA ${m.cgpa} · Target: ${m.target_role || 'Software Engineer'}` : ''}
    >
      {loading ? (
        <div className="card p-12 text-center text-sm text-slate-500">Loading student report...</div>
      ) : !data ? (
        <div className="card p-12 text-center text-sm text-rose-600">Student record not found.</div>
      ) : (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <Link to="/officer/students" className="btn-secondary text-xs py-2 px-3">
              <ArrowLeft className="w-4 h-4" /> Back to Directory
            </Link>
            <StatusBandBadge band={m.status_band} />
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Readiness Score" value={`${m.readiness_score}/100`} subtext="Transparent formula" accent="indigo" />
            <StatCard label="Avg Interview Score" value={`${m.avg_score}%`} subtext={`${m.interviews_completed} completed`} accent="violet" />
            <StatCard label="Technical Avg" value={`${m.technical_score}%`} subtext={`HR: ${m.hr_score}%`} accent="emerald" />
            <StatCard label="Weakest Area" value={m.weakest_subject} subtext={`Improvement: ${m.improvement >= 0 ? '+' : ''}${m.improvement}%`} accent="rose" />
          </div>

          <div className="grid lg:grid-cols-12 gap-6">
            <div className="card p-6 lg:col-span-7">
              <h3 className="text-base font-bold text-slate-900 mb-4">Subject-Wise Scores</h3>
              <div className="h-64">
                {Object.keys(m.subject_scores || {}).length > 0 ? (
                  <SubjectBarChart subjectScores={m.subject_scores} />
                ) : (
                  <div className="h-full flex items-center justify-center text-sm text-slate-400">Not evaluated yet.</div>
                )}
              </div>
            </div>

            <div className="card p-6 lg:col-span-5 space-y-5">
              <div>
                <h3 className="text-base font-bold text-slate-900 mb-3">Mapped Skills</h3>
                <div className="space-y-2">
                  {data.skills.map((sk) => (
                    <div key={sk.name} className="text-xs">
                      <div className="flex justify-between font-semibold text-slate-700 mb-1">
                        <span>{sk.name}</span>
                        <span>{sk.proficiency}%</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                        <div className="h-full bg-indigo-600" style={{ width: `${sk.proficiency}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {data.resume_summary && (
                <div className="pt-4 border-t border-slate-100">
                  <p className="text-xs font-bold text-slate-700 flex items-center gap-1.5 mb-1">
                    <FileText className="w-3.5 h-3.5 text-indigo-600" /> Resume Summary ({data.resume_summary.filename})
                  </p>
                  <p className="text-xs text-slate-600 leading-relaxed">{data.resume_summary.summary}</p>
                </div>
              )}
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="p-5 border-b border-slate-100">
              <h3 className="text-base font-bold text-slate-900">Interview Sessions</h3>
            </div>
            <div className="divide-y divide-slate-100">
              {data.interviews.length === 0 ? (
                <p className="p-6 text-sm text-slate-400">No mock interviews completed yet.</p>
              ) : (
                data.interviews.map((iv) => (
                  <div key={iv.interview_id} className="px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-slate-900 capitalize">
                        #{iv.interview_id} · {iv.interview_type} ({iv.mode})
                      </p>
                      <p className="text-xs text-slate-500">
                        {iv.started_at ? new Date(iv.started_at).toLocaleDateString() : '-'}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      {iv.status === 'terminated' && (
                        <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 border border-rose-200">
                          Auto-Terminated
                        </span>
                      )}
                      <span
                        className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                          (iv.integrity_score ?? 100) >= 85
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-amber-50 text-amber-700'
                        }`}
                      >
                        Focus {Math.round(iv.integrity_score ?? 100)}%
                      </span>
                      {(iv.status === 'completed' || iv.status === 'terminated') && <ScorePill score={iv.overall_score || 0} outOf={100} />}
                      <Link
                        to={`/officer/report/${iv.interview_id}`}
                        className="text-xs font-semibold text-indigo-600 hover:underline flex items-center gap-1"
                      >
                        Full Report <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
