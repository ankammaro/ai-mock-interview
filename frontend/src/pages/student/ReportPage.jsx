import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, CheckCircle2, Printer, Sparkles, AlertTriangle } from 'lucide-react'
import Layout from '../../components/Layout'
import StatCard from '../../components/StatCard'
import { RubricRadarChart, SubjectBarChart } from '../../components/ChartCards'
import { DifficultyBadge, ScorePill } from '../../components/ScoreBadge'
import { api } from '../../api'
import { useAuth } from '../../context/AuthContext'

export default function ReportPage() {
  const { interviewId } = useParams()
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get(`/interview/report/${interviewId}`)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [interviewId])

  const backPath = user?.role === 'officer' ? '/officer/students' : '/student/history'

  return (
    <Layout
      title={`Performance Report #${interviewId}`}
      subtitle={
        data
          ? `${data.interview.student_name} · ${data.interview.interview_type.toUpperCase()} · ${data.interview.mode.toUpperCase()} Mode`
          : 'Detailed interview evaluation & recommendations'
      }
    >
      {loading ? (
        <div className="card p-12 text-center text-sm text-slate-500">Generating report view...</div>
      ) : !data ? (
        <div className="card p-12 text-center text-sm text-rose-600">Report not found or access denied.</div>
      ) : (
        <div className="space-y-6">
          <div className="no-print flex flex-wrap items-center justify-between gap-3">
            <Link to={backPath} className="btn-secondary text-xs py-2 px-3">
              <ArrowLeft className="w-4 h-4" /> Back
            </Link>
            <button onClick={() => window.print()} className="btn-primary text-xs py-2 px-4">
              <Printer className="w-4 h-4" /> Print / Save PDF
            </button>
          </div>

          {data.interview.status === 'terminated' && (
            <div className="card p-5 border-rose-300 bg-rose-50 text-rose-900">
              <p className="text-sm font-bold flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-rose-600" />
                Interview Auto-Terminated (Proctoring Violation)
              </p>
              <p className="text-xs text-rose-800 mt-1">
                {data.interview.termination_reason || 'Session was closed automatically due to tab switching.'}
              </p>
            </div>
          )}

          {/* Summary KPIs */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Overall Score" value={`${data.report.total_score}/100`} subtext={`${data.questions_and_answers.length} evaluated answers`} accent="indigo" />
            <StatCard label="Technical Score" value={data.report.technical_score != null ? `${data.report.technical_score}%` : 'N/A'} subtext="Core & project answers" accent="violet" />
            <StatCard label="HR Score" value={data.report.hr_score != null ? `${data.report.hr_score}%` : 'N/A'} subtext="Behavioral & STAR depth" accent="amber" />
            <StatCard
              label="Session Focus Score"
              value={`${Math.round(data.interview.integrity_score ?? 100)}%`}
              subtext={`${data.interview.proctor_events?.length || 0} integrity notice(s)`}
              accent={(data.interview.integrity_score ?? 100) >= 85 ? 'emerald' : 'rose'}
            />
          </div>

          {data.interview.proctor_events?.length > 0 && (
            <div className="card p-5 border-amber-200 bg-amber-50/40">
              <h3 className="text-sm font-bold text-amber-900 mb-2">Session Integrity Log (Transparent Focus Events)</h3>
              <div className="space-y-1.5 text-xs text-amber-800">
                {data.interview.proctor_events.map((ev, i) => (
                  <div key={i} className="flex items-center justify-between gap-2">
                    <span>• <strong>{ev.type.replace('_', ' ')}:</strong> {ev.detail}</span>
                    <span className="text-amber-600 shrink-0">{ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString() : ''}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="card p-5 bg-indigo-50/50 border-indigo-100">
            <p className="text-sm text-slate-800 leading-relaxed">{data.report.summary}</p>
          </div>

          {/* Charts */}
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="card p-6">
              <h3 className="text-base font-bold text-slate-900 mb-4">Rubric Criteria Breakdown</h3>
              <div className="h-64">
                <RubricRadarChart
                  rubric={{
                    correctness: data.report.correctness_avg,
                    relevance: data.report.relevance_avg,
                    completeness: data.report.completeness_avg,
                    clarity: data.report.clarity_avg,
                  }}
                />
              </div>
            </div>

            <div className="card p-6">
              <h3 className="text-base font-bold text-slate-900 mb-4">Subject Performance</h3>
              <div className="h-64">
                <SubjectBarChart subjectScores={data.report.subject_scores} />
              </div>
            </div>
          </div>

          {/* Strengths / Weaknesses */}
          <div className="grid md:grid-cols-2 gap-6">
            <div className="card p-6">
              <h3 className="text-sm font-bold text-emerald-700 flex items-center gap-2 mb-3">
                <CheckCircle2 className="w-4 h-4" /> Key Strengths
              </h3>
              <ul className="space-y-2 text-sm text-slate-700">
                {data.report.strengths.map((st, i) => <li key={i}>• {st}</li>)}
              </ul>
            </div>
            <div className="card p-6">
              <h3 className="text-sm font-bold text-rose-700 flex items-center gap-2 mb-3">
                <AlertTriangle className="w-4 h-4" /> Areas to Improve
              </h3>
              <ul className="space-y-2 text-sm text-slate-700">
                {data.report.weaknesses.map((w, i) => <li key={i}>• {w}</li>)}
              </ul>
            </div>
          </div>

          {/* Detailed Q&A Breakdown */}
          <div className="space-y-4">
            <h3 className="text-lg font-bold text-slate-900">Question-by-Question Review</h3>
            {data.questions_and_answers.map((qa) => (
              <div key={qa.sequence_no} className="card p-6 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-bold text-slate-400">Q{qa.sequence_no}</span>
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700">{qa.category}</span>
                    <DifficultyBadge level={qa.difficulty_asked} />
                    {qa.is_resume_personalized && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-violet-50 text-violet-700">
                        <Sparkles className="w-3 h-3" /> Resume-Based
                      </span>
                    )}
                  </div>
                  {qa.evaluation && <ScorePill score={qa.evaluation.weighted_score} outOf={10} />}
                </div>

                <p className="text-sm font-bold text-slate-900">{qa.question_text}</p>

                <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-100 text-sm text-slate-700">
                  <p className="text-[11px] font-bold uppercase text-slate-400 mb-1">Your Answer ({qa.transcript_source})</p>
                  {qa.answer_text}
                </div>

                {qa.code_snippet && (
                  <pre className="p-3.5 rounded-xl bg-slate-900 text-cyan-100 text-xs font-mono overflow-x-auto">
                    {qa.code_snippet}
                  </pre>
                )}

                {qa.evaluation && (
                  <div className="space-y-3 text-xs">
                    {qa.evaluation.detected_errors?.length > 0 && (
                      <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800">
                        <p className="font-bold mb-1">⚠ Incorrect / Misconception Detected:</p>
                        {qa.evaluation.detected_errors.map((errMsg, idx) => (
                          <p key={idx}>• {errMsg.replaceAll('**', '')}</p>
                        ))}
                      </div>
                    )}
                    <div className="grid md:grid-cols-2 gap-3">
                      <div className="p-3.5 rounded-xl bg-amber-50/50 border border-amber-100">
                        <p className="font-bold text-amber-800 mb-1">
                          {qa.evaluation.verdict_label || 'Feedback'}
                        </p>
                        <p className="text-slate-700 leading-relaxed">{qa.evaluation.feedback}</p>
                        <p className="text-slate-500 mt-1.5">
                          Correctness {qa.evaluation.correctness} · Relevance {qa.evaluation.relevance} · Completeness {qa.evaluation.completeness} · Clarity {qa.evaluation.clarity}
                        </p>
                      </div>
                      <div className="p-3.5 rounded-xl bg-emerald-50/50 border border-emerald-100">
                        <p className="font-bold text-emerald-800 mb-1">✓ Correct Answer</p>
                        <p className="text-slate-700 leading-relaxed">{qa.evaluation.correct_answer || qa.evaluation.improved_answer}</p>
                      </div>
                    </div>
                  </div>
                )}

                {qa.adaptation_reason && (
                  <p className="text-[11px] text-indigo-600 font-medium">Adaptive decision: {qa.adaptation_reason}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </Layout>
  )
}
