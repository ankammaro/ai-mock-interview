import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Award,
  BookOpen,
  FileText,
  Mic,
  TrendingUp,
  Target,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react'
import Layout from '../../components/Layout'
import StatCard from '../../components/StatCard'
import { RubricRadarChart, ScoreTrendChart, SubjectBarChart } from '../../components/ChartCards'
import { ScorePill } from '../../components/ScoreBadge'
import { api } from '../../api'
import { useAuth } from '../../context/AuthContext'

export default function StudentDashboard() {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/student/dashboard')
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [])

  const s = data?.summary || {}

  return (
    <Layout
      title={`Welcome back, ${user?.name?.split(' ')[0] || 'Student'}`}
      subtitle="Track your interview readiness, subject strengths, and personalized improvement plan"
    >
      {loading ? (
        <div className="card p-12 text-center text-slate-500 text-sm">Loading analytics...</div>
      ) : (
        <div className="space-y-6">
          {/* Quick Action Banner */}
          <div className="rounded-2xl bg-gradient-to-r from-indigo-600 via-indigo-600 to-violet-600 p-6 text-white flex flex-col md:flex-row md:items-center md:justify-between gap-4 shadow-soft">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-indigo-200">Ready for your next mock?</p>
              <h2 className="text-xl font-bold mt-1">Adaptive Technical, HR & Voice Interviews</h2>
              <p className="text-sm text-indigo-100 mt-1">
                {s.has_resume
                  ? 'Your resume is analyzed — AI questions will personalize around your projects and skills.'
                  : 'Upload your resume first so AI can tailor questions around your projects.'}
              </p>
            </div>
            <div className="flex flex-wrap gap-3 shrink-0">
              {!s.has_resume && (
                <Link to="/student/resume" className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 text-white text-sm font-semibold transition">
                  <FileText className="w-4 h-4" /> Upload Resume
                </Link>
              )}
              <Link to="/student/interview/new" className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white text-indigo-700 hover:bg-indigo-50 text-sm font-bold shadow-sm transition">
                <Mic className="w-4 h-4" /> Start Interview <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>

          {/* KPI Cards */}
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              label="Overall Score"
              value={`${s.overall_score || 0}%`}
              subtext={`Best: ${s.best_score || 0}% · ${s.total_interviews || 0} completed`}
              icon={Award}
              accent="indigo"
            />
            <StatCard
              label="Improvement"
              value={`${s.improvement > 0 ? '+' : ''}${s.improvement || 0}%`}
              subtext="Latest vs first interview"
              icon={TrendingUp}
              accent={s.improvement >= 0 ? 'emerald' : 'rose'}
            />
            <StatCard
              label="Technical Avg"
              value={`${s.technical_score || 0}%`}
              subtext="Python, DBMS, SQL, OOP, DSA"
              icon={Target}
              accent="violet"
            />
            <StatCard
              label="HR Performance"
              value={`${s.hr_score || 0}%`}
              subtext={`${s.skills_count || 0} skills mapped on profile`}
              icon={BookOpen}
              accent="amber"
            />
          </div>

          {/* Charts Row */}
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="card p-6 lg:col-span-7">
              <h3 className="text-base font-bold text-slate-900">Improvement Over Time</h3>
              <p className="text-xs text-slate-500 mt-0.5 mb-4">Your rubric score progression across completed mock interviews</p>
              <div className="h-64">
                {data?.score_trend?.length ? (
                  <ScoreTrendChart data={data.score_trend} />
                ) : (
                  <div className="h-full flex items-center justify-center text-sm text-slate-400">
                    Complete an interview to see your score trend.
                  </div>
                )}
              </div>
            </div>

            <div className="card p-6 lg:col-span-5">
              <h3 className="text-base font-bold text-slate-900">Rubric Breakdown</h3>
              <p className="text-xs text-slate-500 mt-0.5 mb-4">Weighted evaluation criteria (average /10)</p>
              <div className="h-64">
                {s.total_interviews > 0 ? (
                  <RubricRadarChart rubric={data.rubric_breakdown} />
                ) : (
                  <div className="h-full flex items-center justify-center text-sm text-slate-400">
                    No rubric evaluations yet.
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Subject Scores + Recommendations */}
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="card p-6 lg:col-span-7">
              <h3 className="text-base font-bold text-slate-900">Subject-Wise Performance</h3>
              <p className="text-xs text-slate-500 mt-0.5 mb-4">Green ≥ 7.2 · Amber ≥ 5.5 · Rose needs focus</p>
              <div className="h-64">
                {Object.keys(data?.subject_scores || {}).length > 0 ? (
                  <SubjectBarChart subjectScores={data.subject_scores} />
                ) : (
                  <div className="h-full flex items-center justify-center text-sm text-slate-400">
                    No subject data yet.
                  </div>
                )}
              </div>

              <div className="grid sm:grid-cols-2 gap-4 mt-5 pt-5 border-t border-slate-100">
                <div>
                  <p className="text-xs font-bold uppercase text-emerald-700 flex items-center gap-1.5 mb-2">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Strong Subjects
                  </p>
                  {data?.strong_subjects?.length ? (
                    <div className="flex flex-wrap gap-2">
                      {data.strong_subjects.map((it) => (
                        <span key={it.subject} className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-emerald-50 text-emerald-700">
                          {it.subject} ({it.score}/10)
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">Keep practicing to build strong areas.</p>
                  )}
                </div>
                <div>
                  <p className="text-xs font-bold uppercase text-rose-700 flex items-center gap-1.5 mb-2">
                    <AlertTriangle className="w-3.5 h-3.5" /> Weak Subjects
                  </p>
                  {data?.weak_subjects?.length ? (
                    <div className="flex flex-wrap gap-2">
                      {data.weak_subjects.map((it) => (
                        <span key={it.subject} className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-rose-50 text-rose-700">
                          {it.subject} ({it.score}/10)
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">No major weak subjects right now!</p>
                  )}
                </div>
              </div>
            </div>

            <div className="card p-6 lg:col-span-5 flex flex-col">
              <h3 className="text-base font-bold text-slate-900">Recommended Study Topics</h3>
              <p className="text-xs text-slate-500 mt-0.5 mb-4">Generated from your weakest rubric & skill scores</p>

              <div className="space-y-3 flex-1">
                {data?.recommendations?.length ? (
                  data.recommendations.map((rec) => (
                    <div key={rec.id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-100">
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-sm font-bold text-slate-900">{rec.topic}</p>
                        <span
                          className={`text-[11px] font-bold uppercase px-2 py-0.5 rounded-full ${
                            rec.priority === 'high'
                              ? 'bg-rose-100 text-rose-700'
                              : 'bg-amber-100 text-amber-700'
                          }`}
                        >
                          {rec.priority}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 mt-1 leading-relaxed">{rec.reason}</p>
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-slate-400 py-8 text-center">No recommendations yet. Take a mock interview!</p>
                )}
              </div>

              <div className="mt-5 pt-4 border-t border-slate-100">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-sm font-bold text-slate-900">Recent Interviews</h4>
                  <Link to="/student/history" className="text-xs font-semibold text-indigo-600 hover:underline">
                    View all
                  </Link>
                </div>
                <div className="space-y-2">
                  {data?.recent_interviews?.slice(0, 3).map((iv) => (
                    <Link
                      key={iv.interview_id}
                      to={`/student/report/${iv.interview_id}`}
                      className="flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-50 transition border border-transparent hover:border-slate-200"
                    >
                      <div>
                        <p className="text-sm font-semibold text-slate-800 capitalize">
                          {iv.interview_type} · {iv.mode}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {iv.completed_at ? new Date(iv.completed_at).toLocaleDateString() : 'Completed'}
                        </p>
                      </div>
                      <ScorePill score={iv.overall_score || 0} outOf={100} />
                    </Link>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
