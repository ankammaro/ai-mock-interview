import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  Award,
  Download,
  Info,
  TrendingUp,
  Users,
} from 'lucide-react'
import Layout from '../../components/Layout'
import StatCard from '../../components/StatCard'
import { ReadinessDoughnutChart, SubjectBarChart } from '../../components/ChartCards'
import { StatusBandBadge } from '../../components/ScoreBadge'
import { api, getToken } from '../../api'

export default function OfficerDashboard() {
  const [branch, setBranch] = useState('All')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadData = (selectedBranch) => {
    setLoading(true)
    const query = selectedBranch && selectedBranch !== 'All' ? `?branch=${encodeURIComponent(selectedBranch)}` : ''
    api.get(`/officer/dashboard${query}`)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadData(branch)
  }, [branch])

  const handleExportCsv = async () => {
    const res = await fetch(`${api.baseUrl}/officer/export`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    })
    if (!res.ok) return
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'placement_readiness_report.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  const k = data?.kpis || {}
  const gapMap = {}
  ;(data?.subject_skill_gaps || []).forEach((s) => {
    gapMap[s.subject] = s.avg_score
  })
  const branchMap = {}
  ;(data?.branch_averages || []).forEach((b) => {
    branchMap[b.branch] = b.avg_readiness
  })

  return (
    <Layout
      title="Placement Officer Dashboard"
      subtitle="Department-wide readiness analytics, subject skill gaps, and training priorities"
    >
      <div className="space-y-6">
        {/* Controls */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-slate-500">Filter Branch:</span>
            <select
              className="input-field py-2 w-auto"
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
            >
              <option value="All">All Branches</option>
              {(data?.branches || []).map((b) => (
                <option key={b} value={b}>{b}</option>
              ))}
            </select>
          </div>
          <button onClick={handleExportCsv} className="btn-primary text-xs py-2.5 px-4">
            <Download className="w-4 h-4" /> Export CSV Report
          </button>
        </div>

        {loading ? (
          <div className="card p-12 text-center text-sm text-slate-500">Loading department analytics...</div>
        ) : (
          <>
            {/* KPIs */}
            <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
              <StatCard label="Registered Students" value={k.total_students || 0} subtext={`${k.total_interviews || 0} total mock interviews`} icon={Users} accent="indigo" />
              <StatCard label="Avg Readiness Score" value={`${k.avg_readiness || 0}/100`} subtext={`Interview Avg: ${k.avg_interview_score || 0}%`} icon={TrendingUp} accent="violet" />
              <StatCard label="Placement Ready" value={k.ready_count || 0} subtext="Readiness ≥ 72" icon={Award} accent="emerald" />
              <StatCard label="Need Extra Training" value={k.needs_training_count || 0} subtext="Readiness < 52" icon={AlertTriangle} accent="rose" />
            </div>

            {/* Transparency Notice */}
            <div className="flex items-start gap-2.5 p-4 rounded-xl bg-indigo-50/60 border border-indigo-100 text-xs text-indigo-900">
              <Info className="w-4 h-4 shrink-0 mt-0.5 text-indigo-600" />
              <span>{data?.readiness_note}</span>
            </div>

            {/* Charts */}
            <div className="grid lg:grid-cols-12 gap-6">
              <div className="card p-6 lg:col-span-5">
                <h3 className="text-base font-bold text-slate-900">Readiness Distribution</h3>
                <p className="text-xs text-slate-500 mt-0.5 mb-4">Transparent status bands across filtered students</p>
                <div className="h-64">
                  <ReadinessDoughnutChart bands={data?.band_distribution} />
                </div>
              </div>

              <div className="card p-6 lg:col-span-7">
                <h3 className="text-base font-bold text-slate-900">Subject-Wise Skill Gaps</h3>
                <p className="text-xs text-slate-500 mt-0.5 mb-4">Sorted lowest → highest average score (/10) to guide training workshops</p>
                <div className="h-64">
                  {Object.keys(gapMap).length > 0 ? (
                    <SubjectBarChart subjectScores={gapMap} max={10} label="Dept Avg (/10)" />
                  ) : (
                    <div className="h-full flex items-center justify-center text-sm text-slate-400">No subject data yet.</div>
                  )}
                </div>
              </div>
            </div>

            {/* Branch Comparison + Needs Training */}
            <div className="grid lg:grid-cols-12 gap-6">
              <div className="card p-6 lg:col-span-5">
                <h3 className="text-base font-bold text-slate-900">Branch Readiness Comparison</h3>
                <p className="text-xs text-slate-500 mt-0.5 mb-4">Average preparation index (/100) by branch</p>
                <div className="h-56">
                  {Object.keys(branchMap).length > 0 ? (
                    <SubjectBarChart subjectScores={branchMap} max={100} label="Readiness (/100)" />
                  ) : (
                    <div className="h-full flex items-center justify-center text-sm text-slate-400">No branch data yet.</div>
                  )}
                </div>
              </div>

              <div className="card p-6 lg:col-span-7">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">Priority Training Cohort</h3>
                    <p className="text-xs text-slate-500">Students currently scoring below readiness threshold (52)</p>
                  </div>
                  <Link to="/officer/students" className="text-xs font-semibold text-indigo-600 hover:underline flex items-center gap-1">
                    All Students <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                <div className="space-y-2.5">
                  {data?.students_needing_training?.length ? (
                    data.students_needing_training.map((st) => (
                      <Link
                        key={st.user_id}
                        to={`/officer/student/${st.user_id}`}
                        className="flex flex-wrap items-center justify-between gap-3 p-3.5 rounded-xl bg-rose-50/40 border border-rose-100 hover:border-rose-200 transition"
                      >
                        <div>
                          <p className="text-sm font-bold text-slate-900">
                            {st.name} <span className="text-xs font-normal text-slate-500">· {st.roll_number || st.branch}</span>
                          </p>
                          <p className="text-xs text-slate-600 mt-0.5">
                            Weakest area: <strong>{st.weakest_subject}</strong> · {st.interviews_completed} interview(s)
                          </p>
                        </div>
                        <div className="flex items-center gap-2.5">
                          <span className="text-sm font-bold text-rose-700">{st.readiness_score}</span>
                          <StatusBandBadge band={st.status_band} />
                        </div>
                      </Link>
                    ))
                  ) : (
                    <div className="p-8 text-center text-sm text-emerald-700 bg-emerald-50 rounded-xl">
                      No students in this filter fall below the training threshold.
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Top Prepared Students Table */}
            <div className="card overflow-hidden">
              <div className="p-5 border-b border-slate-100 flex items-center justify-between">
                <h3 className="text-base font-bold text-slate-900">Student Readiness Overview</h3>
                <Link to="/officer/students" className="text-xs font-semibold text-indigo-600 hover:underline">
                  Manage & Filter Directory →
                </Link>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Student</th>
                      <th className="px-5 py-3">Branch</th>
                      <th className="px-5 py-3">Interviews</th>
                      <th className="px-5 py-3">Tech / HR</th>
                      <th className="px-5 py-3">Weakest Area</th>
                      <th className="px-5 py-3">Readiness</th>
                      <th className="px-5 py-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(data?.all_students || []).slice(0, 8).map((st) => (
                      <tr key={st.user_id} className="hover:bg-slate-50/70">
                        <td className="px-5 py-3.5">
                          <Link to={`/officer/student/${st.user_id}`} className="font-semibold text-indigo-700 hover:underline">
                            {st.name}
                          </Link>
                          <p className="text-[11px] text-slate-500">{st.roll_number || st.email}</p>
                        </td>
                        <td className="px-5 py-3.5 text-slate-700">{st.branch}</td>
                        <td className="px-5 py-3.5 text-slate-700">{st.interviews_completed}</td>
                        <td className="px-5 py-3.5 text-slate-700 text-xs">
                          {st.technical_score}% / {st.hr_score}%
                        </td>
                        <td className="px-5 py-3.5 text-slate-600 text-xs">{st.weakest_subject}</td>
                        <td className="px-5 py-3.5 font-bold text-slate-900">{st.readiness_score}</td>
                        <td className="px-5 py-3.5"><StatusBandBadge band={st.status_band} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </Layout>
  )
}
