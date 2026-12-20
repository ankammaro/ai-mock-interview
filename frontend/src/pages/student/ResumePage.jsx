import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  Award,
  Briefcase,
  CheckCircle2,
  Code2,
  FileText,
  FolderGit2,
  GraduationCap,
  Mic,
  Sparkles,
  Upload,
} from 'lucide-react'
import Layout from '../../components/Layout'
import { api } from '../../api'
import { useAuth } from '../../context/AuthContext'

export default function ResumePage() {
  const { refreshUser } = useAuth()
  const [analysis, setAnalysis] = useState(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    api.get('/resume/analysis')
      .then((res) => setAnalysis(res.analysis))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const handleUpload = async (file) => {
    if (!file) return
    setError('')
    setSuccess('')
    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)
    try {
      const res = await api.post('/resume/upload', formData)
      setAnalysis(res)
      setSuccess(`Successfully parsed "${res.filename}" and synced skills to your profile!`)
      await refreshUser()
    } catch (err) {
      setError(err.message || 'Resume upload failed.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <Layout
      title="AI Resume Analyzer"
      subtitle="Upload your PDF or DOCX resume to extract skills, projects, and personalize interview questions"
    >
      <div className="space-y-6">
        {/* Upload Zone */}
        <div className="card p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">Upload Resume (PDF, DOCX, or TXT)</h2>
              <p className="text-xs text-slate-500 mt-1">
                Extracts name, education, technical skills, programming languages, projects, internships, and certifications.
              </p>
            </div>
            <label className="btn-primary cursor-pointer shrink-0">
              <Upload className="w-4 h-4" />
              {uploading ? 'Analyzing...' : 'Choose Resume File'}
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                disabled={uploading}
                onChange={(e) => handleUpload(e.target.files?.[0])}
              />
            </label>
          </div>

          {error && (
            <div className="mt-4 flex items-center gap-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              <AlertCircle className="w-4 h-4 shrink-0" /> {error}
            </div>
          )}
          {success && (
            <div className="mt-4 flex items-center gap-2 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm">
              <CheckCircle2 className="w-4 h-4 shrink-0" /> {success}
            </div>
          )}
        </div>

        {loading ? (
          <div className="card p-10 text-center text-sm text-slate-500">Loading resume analysis...</div>
        ) : !analysis ? (
          <div className="card p-12 text-center">
            <FileText className="w-10 h-10 text-slate-300 mx-auto mb-3" />
            <p className="text-base font-bold text-slate-800">No resume analyzed yet</p>
            <p className="text-sm text-slate-500 mt-1 max-w-md mx-auto">
              Upload your latest resume above so the AI Interview Engine can ask tailored questions about your real projects and stack.
            </p>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Summary + Sample Question */}
            <div className="grid lg:grid-cols-12 gap-6">
              <div className="card p-6 lg:col-span-7">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600">Latest Analysis</span>
                    <h3 className="text-lg font-bold text-slate-900 mt-0.5">{analysis.filename}</h3>
                    {analysis.extracted_name && (
                      <p className="text-xs text-slate-500 mt-0.5">Detected candidate: {analysis.extracted_name}</p>
                    )}
                  </div>
                  <Link to="/student/interview/new?type=resume" className="btn-primary text-xs py-2.5 px-4 shrink-0">
                    <Mic className="w-4 h-4" /> Start Resume Interview
                  </Link>
                </div>
                <p className="text-sm text-slate-700 mt-4 leading-relaxed bg-slate-50 p-4 rounded-xl border border-slate-100">
                  {analysis.summary}
                </p>

                <div className="mt-5">
                  <p className="text-xs font-bold uppercase text-slate-500 mb-2.5 flex items-center gap-1.5">
                    <Code2 className="w-4 h-4 text-indigo-600" /> Extracted Technical Skills ({analysis.skills?.length || 0})
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {analysis.skills?.length ? (
                      analysis.skills.map((sk) => (
                        <span key={sk} className="px-3 py-1 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700 border border-indigo-100">
                          {sk}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-slate-400">No skills detected.</span>
                    )}
                  </div>
                </div>
              </div>

              <div className="card p-6 lg:col-span-5 bg-gradient-to-br from-indigo-50 to-white border-indigo-200/70">
                <p className="text-xs font-bold uppercase text-indigo-700 flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4" /> Sample Personalized Question
                </p>
                <p className="text-sm font-semibold text-slate-900 mt-3 leading-relaxed">
                  {analysis.sample_personalized_question || 'Upload a resume with a Projects section to preview personalized AI questions.'}
                </p>
                <p className="text-xs text-slate-500 mt-4">
                  During Technical & Mixed interviews, the AI Engine automatically grounds follow-up questions in these extracted details.
                </p>
                {analysis.languages?.length > 0 && (
                  <div className="mt-5 pt-4 border-t border-indigo-100">
                    <p className="text-[11px] font-bold uppercase text-slate-500 mb-2">Programming Languages</p>
                    <div className="flex flex-wrap gap-1.5">
                      {analysis.languages.map((lang) => (
                        <span key={lang} className="px-2.5 py-0.5 rounded-md bg-white border border-indigo-200 text-xs font-semibold text-slate-700">
                          {lang}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Projects */}
            <div className="card p-6">
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2 mb-4">
                <FolderGit2 className="w-5 h-5 text-indigo-600" /> Extracted Projects
              </h3>
              {analysis.projects?.length ? (
                <div className="grid md:grid-cols-2 gap-4">
                  {analysis.projects.map((p, i) => (
                    <div key={i} className="p-4 rounded-xl bg-slate-50 border border-slate-100">
                      <p className="text-sm font-bold text-slate-900">{p.title}</p>
                      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{p.description}</p>
                      {p.technologies?.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 mt-3">
                          {p.technologies.map((t) => (
                            <span key={t} className="px-2 py-0.5 rounded bg-white border border-slate-200 text-[11px] font-semibold text-slate-600">
                              {t}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-400">No structured project entries detected. Include a "Projects" heading in your resume.</p>
              )}
            </div>

            {/* Education / Internships / Certifications */}
            <div className="grid md:grid-cols-3 gap-6">
              <div className="card p-5">
                <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
                  <GraduationCap className="w-4 h-4 text-emerald-600" /> Education
                </h4>
                <ul className="space-y-2 text-xs text-slate-600">
                  {analysis.education?.length ? analysis.education.map((e, i) => <li key={i} className="leading-relaxed">• {e}</li>) : <li className="text-slate-400">Not extracted</li>}
                </ul>
              </div>
              <div className="card p-5">
                <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
                  <Briefcase className="w-4 h-4 text-amber-600" /> Internships
                </h4>
                <ul className="space-y-2 text-xs text-slate-600">
                  {analysis.internships?.length ? analysis.internships.map((e, i) => <li key={i} className="leading-relaxed">• {e}</li>) : <li className="text-slate-400">Not extracted</li>}
                </ul>
              </div>
              <div className="card p-5">
                <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
                  <Award className="w-4 h-4 text-violet-600" /> Certifications
                </h4>
                <ul className="space-y-2 text-xs text-slate-600">
                  {analysis.certifications?.length ? analysis.certifications.map((e, i) => <li key={i} className="leading-relaxed">• {e}</li>) : <li className="text-slate-400">Not extracted</li>}
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
