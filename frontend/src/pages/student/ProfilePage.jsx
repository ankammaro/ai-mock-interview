import React, { useState } from 'react'
import { CheckCircle2, Plus, Save, Trash2 } from 'lucide-react'
import Layout from '../../components/Layout'
import { api } from '../../api'
import { useAuth } from '../../context/AuthContext'

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const p = user?.profile || {}

  const [name, setName] = useState(user?.name || '')
  const [rollNumber, setRollNumber] = useState(p.roll_number || '')
  const [branch, setBranch] = useState(p.branch || 'CSE')
  const [cgpa, setCgpa] = useState(String(p.cgpa ?? 0))
  const [gradYear, setGradYear] = useState(String(p.graduation_year ?? 2027))
  const [targetRole, setTargetRole] = useState(p.target_role || 'Software Engineer')
  const [bio, setBio] = useState(p.bio || '')
  const [certsText, setCertsText] = useState((p.certifications || []).join(', '))
  const [skills, setSkills] = useState(user?.skills || [])
  const [newSkill, setNewSkill] = useState('')
  const [saving, setSaving] = useState(false)
  const [savedMsg, setSavedMsg] = useState('')

  const addSkill = () => {
    const trimmed = newSkill.trim()
    if (!trimmed) return
    if (skills.some((s) => s.name.toLowerCase() === trimmed.toLowerCase())) return
    setSkills((prev) => [...prev, { name: trimmed, category: 'Technical', proficiency: 70, source: 'manual' }])
    setNewSkill('')
  }

  const removeSkill = (idx) => setSkills((prev) => prev.filter((_, i) => i !== idx))

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    setSavedMsg('')
    try {
      await api.put('/auth/profile', {
        name,
        roll_number: rollNumber,
        branch,
        cgpa: parseFloat(cgpa) || 0,
        graduation_year: parseInt(gradYear, 10) || 2027,
        target_role: targetRole,
        bio,
        certifications: certsText.split(',').map((c) => c.trim()).filter(Boolean),
        skills,
      })
      await refreshUser()
      setSavedMsg('Profile & skills updated successfully!')
    } catch {
      setSavedMsg('Error saving profile.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Layout title="Student Profile" subtitle="Manage your academic details, certifications, and technical skills">
      <form onSubmit={handleSave} className="max-w-3xl space-y-6">
        {savedMsg && (
          <div className="flex items-center gap-2 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm">
            <CheckCircle2 className="w-4 h-4" /> {savedMsg}
          </div>
        )}

        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Academic & Personal Details</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input className="input-field" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Roll Number</label>
              <input className="input-field" value={rollNumber} onChange={(e) => setRollNumber(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Branch</label>
              <select className="input-field" value={branch} onChange={(e) => setBranch(e.target.value)}>
                {['CSE', 'IT', 'AIML', 'DS', 'ECE', 'EEE', 'MECH', 'CIVIL'].map((b) => (
                  <option key={b} value={b}>{b}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">CGPA</label>
              <input type="number" step="0.01" min="0" max="10" className="input-field" value={cgpa} onChange={(e) => setCgpa(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Graduation Year</label>
              <input type="number" className="input-field" value={gradYear} onChange={(e) => setGradYear(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Target Role</label>
              <input className="input-field" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Certifications (comma-separated)</label>
            <input className="input-field" value={certsText} onChange={(e) => setCertsText(e.target.value)} placeholder="AWS Cloud Practitioner, Python Essentials" />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Short Bio</label>
            <textarea rows={3} className="input-field" value={bio} onChange={(e) => setBio(e.target.value)} />
          </div>
        </div>

        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Technical Skills</h2>
          <div className="flex gap-2">
            <input
              className="input-field flex-1"
              placeholder="Add skill (e.g., React, SQL, Docker)"
              value={newSkill}
              onChange={(e) => setNewSkill(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault()
                  addSkill()
                }
              }}
            />
            <button type="button" onClick={addSkill} className="btn-secondary">
              <Plus className="w-4 h-4" /> Add
            </button>
          </div>

          <div className="space-y-2.5">
            {skills.map((sk, idx) => (
              <div key={`${sk.name}-${idx}`} className="flex items-center gap-3 p-3 rounded-xl bg-slate-50 border border-slate-100">
                <span className="text-sm font-semibold text-slate-800 w-36 truncate">{sk.name}</span>
                <input
                  type="range"
                  min="10"
                  max="100"
                  value={sk.proficiency}
                  onChange={(e) => {
                    const val = Number(e.target.value)
                    setSkills((prev) => prev.map((it, i) => (i === idx ? { ...it, proficiency: val } : it)))
                  }}
                  className="flex-1 accent-indigo-600"
                />
                <span className="text-xs font-bold text-indigo-700 w-10 text-right">{sk.proficiency}%</span>
                <button type="button" onClick={() => removeSkill(idx)} className="text-slate-400 hover:text-rose-600">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        <button type="submit" disabled={saving} className="btn-primary px-6 py-3">
          <Save className="w-4 h-4" /> {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>
    </Layout>
  )
}
