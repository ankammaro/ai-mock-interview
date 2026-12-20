import React, { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  Camera,
  CameraOff,
  CheckCircle2,
  Cpu,
  FileText,
  Gauge,
  Keyboard,
  Mic,
  ShieldCheck,
  Sparkles,
  Users,
  Volume2,
} from 'lucide-react'
import Layout from '../../components/Layout'
import { api } from '../../api'

const TOPIC_OPTIONS = ['Python', 'DBMS', 'SQL', 'OOP', 'DSA', 'Web', 'Projects', 'HR']

export default function InterviewSetupPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [config, setConfig] = useState(null)
  const [resumeInfo, setResumeInfo] = useState(null)
  const hasResume = Boolean(resumeInfo)
  const [interviewType, setInterviewType] = useState(
    searchParams.get('type') === 'resume' ? 'resume' : 'mixed'
  )
  const [mode, setMode] = useState('voice')
  const [totalQuestions, setTotalQuestions] = useState(5)
  const [initialDifficulty, setInitialDifficulty] = useState('easy')
  const [focusTopics, setFocusTopics] = useState([])
  const [useResume, setUseResume] = useState(true)
  const [audioConsent, setAudioConsent] = useState(true)
  const [voiceName, setVoiceName] = useState('en-IN-NeerjaNeural')
  const [maxTabSwitches, setMaxTabSwitches] = useState(1) // 1 = Strict Company Exam Mode default!
  const [cameraEnabled, setCameraEnabled] = useState(false)
  const [micReady, setMicReady] = useState(false)
  const [voiceTestStatus, setVoiceTestStatus] = useState('')
  const [testingVoice, setTestingVoice] = useState(false)
  const [error, setError] = useState('')
  const [starting, setStarting] = useState(false)

  const previewVideoRef = useRef(null)
  const previewStreamRef = useRef(null)
  const audioRef = useRef(null)

  useEffect(() => {
    api.get('/interview/config').then((c) => {
      setConfig(c)
      if (c.default_voice) setVoiceName(c.default_voice)
    }).catch(() => {})
    api.get('/resume/analysis').then((r) => setResumeInfo(r.has_resume ? r.analysis : null)).catch(() => {})

    return () => {
      if (previewStreamRef.current) {
        previewStreamRef.current.getTracks().forEach((t) => t.stop())
      }
    }
  }, [])

  const toggleTopic = (t) => {
    setFocusTopics((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]))
  }

  const handleTestVoice = async () => {
    setTestingVoice(true)
    setVoiceTestStatus('Generating neural AI voice...')
    try {
      const blob = await api.postBlob('/interview/tts', {
        text: 'Hello! I am Berri AI, your placement mock interviewer. If you can hear me clearly, your audio is ready!',
        voice_name: voiceName,
      })
      const url = URL.createObjectURL(blob)
      if (audioRef.current) {
        audioRef.current.src = url
        await audioRef.current.play()
      } else {
        const a = new Audio(url)
        await a.play()
      }
      setVoiceTestStatus('✓ Speaker working! Neural AI voice played clearly.')
    } catch {
      // Fallback to browser TTS
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel()
        const u = new SpeechSynthesisUtterance('Hello! I am Berri AI. Your browser speaker is working.')
        window.speechSynthesis.speak(u)
        setVoiceTestStatus('Played via browser voice fallback.')
      } else {
        setVoiceTestStatus('Could not play audio — please check system volume.')
      }
    } finally {
      setTestingVoice(false)
    }
  }

  const handleToggleCameraCheck = async () => {
    setError('')
    if (cameraEnabled && previewStreamRef.current) {
      previewStreamRef.current.getTracks().forEach((t) => t.stop())
      previewStreamRef.current = null
      setCameraEnabled(false)
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true })
      previewStreamRef.current = stream
      setCameraEnabled(true)
      setMicReady(true)
      setTimeout(() => {
        if (previewVideoRef.current) {
          previewVideoRef.current.srcObject = stream
        }
      }, 60)
    } catch {
      try {
        const audioOnly = await navigator.mediaDevices.getUserMedia({ audio: true })
        audioOnly.getTracks().forEach((t) => t.stop())
        setMicReady(true)
        setError('Camera not available, but microphone is ready! You can still join with voice.')
      } catch {
        setError('Camera/microphone access blocked. Allow permission in your browser bar or use Text mode.')
      }
    }
  }

  const handleStart = async () => {
    setError('')
    if (mode === 'voice' && !audioConsent) {
      setError('Please tick the voice & camera consent checkbox before joining.')
      return
    }
    if (interviewType === 'resume' && !hasResume) {
      setError('Please upload your resume in Resume Analyzer first to start a Resume Deep-Dive interview.')
      return
    }
    setStarting(true)
    if (previewStreamRef.current) {
      previewStreamRef.current.getTracks().forEach((t) => t.stop())
      previewStreamRef.current = null
    }
    try {
      const res = await api.post('/interview/start', {
        interview_type: interviewType,
        mode,
        total_questions: totalQuestions,
        focus_topics: focusTopics,
        use_resume: useResume,
        audio_consent: audioConsent,
        camera_enabled: cameraEnabled,
        voice_name: voiceName,
        max_tab_switches: maxTabSwitches,
        initial_difficulty: initialDifficulty,
      })
      navigate(`/student/interview/room/${res.interview_id}`, { state: { session: res } })
    } catch (err) {
      setError(err.message || 'Could not start interview session.')
      setStarting(false)
    }
  }

  const voices = config?.voices || [
    { id: 'en-IN-NeerjaNeural', label: 'Neerja (Indian English · Female)' },
    { id: 'en-IN-PrabhatNeural', label: 'Prabhat (Indian English · Male)' },
    { id: 'en-US-AriaNeural', label: 'Aria (US English · Female)' },
  ]

  return (
    <Layout
      title="Berri AI Interview Lobby"
      subtitle="Pre-interview system check, neural AI voice test, and adaptive configuration"
    >
      <audio ref={audioRef} className="hidden" />

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 space-y-6">
          {error && (
            <div className="flex items-center gap-2 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              <AlertCircle className="w-4 h-4 shrink-0" /> {error}
            </div>
          )}

          {/* Interview Type */}
          <div className="card p-6">
            <h2 className="text-sm font-bold text-slate-900 mb-3">1. Interview Type</h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {[
                { id: 'resume', label: 'Resume Deep-Dive', desc: '100% questions from your resume', icon: FileText },
                { id: 'mixed', label: 'Mixed (Berri AI)', desc: 'Resume + Technical + HR blend', icon: Sparkles },
                { id: 'technical', label: 'Technical', desc: 'Python, DBMS, SQL, OOP, DSA', icon: Cpu },
                { id: 'hr', label: 'HR & Behavioral', desc: 'STAR answers & communication', icon: Users },
              ].map((opt) => {
                const Icon = opt.icon
                const active = interviewType === opt.id
                return (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setInterviewType(opt.id)}
                    className={`p-4 rounded-xl border text-left transition ${
                      active
                        ? 'border-indigo-500 bg-indigo-50/70 ring-2 ring-indigo-100'
                        : 'border-slate-200 hover:border-slate-300 bg-white'
                    }`}
                  >
                    <Icon className={`w-5 h-5 mb-2 ${active ? 'text-indigo-600' : 'text-slate-500'}`} />
                    <p className="text-sm font-bold text-slate-900">{opt.label}</p>
                    <p className="text-xs text-slate-500 mt-1">{opt.desc}</p>
                  </button>
                )
              })}
            </div>

            {hasResume && (interviewType === 'resume' || useResume) && (
              <div className="mt-4 p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-200/80 text-xs text-emerald-900 flex flex-wrap items-center justify-between gap-2">
                <span>
                  <strong>Active Resume:</strong> {resumeInfo.filename} ({resumeInfo.projects?.length || 0} project(s) · {resumeInfo.skills?.length || 0} skills detected)
                </span>
                <span className="font-semibold text-emerald-700">
                  {interviewType === 'resume'
                    ? 'Every question will be from this resume!'
                    : 'Q1 & key follow-ups will be from this resume!'}
                </span>
              </div>
            )}
          </div>

          {/* Mode + Voice Picker */}
          <div className="card p-6 space-y-4">
            <h2 className="text-sm font-bold text-slate-900">2. Mode & Neural AI Voice</h2>
            <div className="grid sm:grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setMode('voice')}
                className={`p-4 rounded-xl border text-left flex items-start gap-3 transition ${
                  mode === 'voice'
                    ? 'border-indigo-500 bg-indigo-50/70 ring-2 ring-indigo-100'
                    : 'border-slate-200 hover:border-slate-300'
                }`}
              >
                <Mic className={`w-5 h-5 mt-0.5 ${mode === 'voice' ? 'text-indigo-600' : 'text-slate-500'}`} />
                <div>
                  <p className="text-sm font-bold text-slate-900">Berri AI Video & Voice</p>
                  <p className="text-xs text-slate-500 mt-0.5">Animated AI interviewer speaks with real neural voice + live mic captions.</p>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setMode('text')}
                className={`p-4 rounded-xl border text-left flex items-start gap-3 transition ${
                  mode === 'text'
                    ? 'border-indigo-500 bg-indigo-50/70 ring-2 ring-indigo-100'
                    : 'border-slate-200 hover:border-slate-300'
                }`}
              >
                <Keyboard className={`w-5 h-5 mt-0.5 ${mode === 'text' ? 'text-indigo-600' : 'text-slate-500'}`} />
                <div>
                  <p className="text-sm font-bold text-slate-900">Text & Coding Mode</p>
                  <p className="text-xs text-slate-500 mt-0.5">Type responses with optional audio playback & code scratchpad.</p>
                </div>
              </button>
            </div>

            {/* Voice selector + live Test Speaker button */}
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/80 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-end gap-3">
                <div className="flex-1">
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">AI Interviewer Voice (Neural TTS)</label>
                  <select
                    className="input-field py-2"
                    value={voiceName}
                    onChange={(e) => setVoiceName(e.target.value)}
                  >
                    {voices.map((v) => (
                      <option key={v.id} value={v.id}>{v.label}</option>
                    ))}
                  </select>
                </div>
                <button
                  type="button"
                  onClick={handleTestVoice}
                  disabled={testingVoice}
                  className="btn-secondary py-2 px-4 shrink-0"
                >
                  <Volume2 className="w-4 h-4 text-indigo-600" />
                  {testingVoice ? 'Testing...' : 'Test AI Voice'}
                </button>
              </div>
              {voiceTestStatus && (
                <p className={`text-xs font-medium ${voiceTestStatus.startsWith('✓') ? 'text-emerald-700' : 'text-slate-600'}`}>
                  {voiceTestStatus}
                </p>
              )}
            </div>

            {mode === 'voice' && (
              <label className="flex items-start gap-2.5 p-3.5 rounded-xl bg-indigo-50/60 border border-indigo-200/80 cursor-pointer">
                <input
                  type="checkbox"
                  checked={audioConsent}
                  onChange={(e) => setAudioConsent(e.target.checked)}
                  className="mt-0.5 rounded border-indigo-400 text-indigo-600 focus:ring-indigo-500"
                />
                <span className="text-xs text-slate-700 leading-relaxed">
                  <strong>Consent & Integrity Notice:</strong> I consent to microphone/optional camera use for this practice interview. Tab switches and paste attempts are logged transparently as a session focus indicator (voice tone/personality is never judged).
                </span>
              </label>
            )}
          </div>

          {/* Topics & Length */}
          <div className="card p-6 space-y-5">
            <div>
              <h2 className="text-sm font-bold text-slate-900 mb-2">3. Focus Topics & Length</h2>
              <div className="flex flex-wrap gap-2 mb-4">
                {TOPIC_OPTIONS.map((t) => {
                  const selected = focusTopics.includes(t)
                  return (
                    <button
                      key={t}
                      type="button"
                      onClick={() => toggleTopic(t)}
                      className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border transition ${
                        selected
                          ? 'bg-indigo-600 text-white border-indigo-600'
                          : 'bg-white text-slate-600 border-slate-200 hover:border-indigo-300'
                      }`}
                    >
                      {t}
                    </button>
                  )
                })}
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Questions</label>
                  <select className="input-field py-2" value={totalQuestions} onChange={(e) => setTotalQuestions(Number(e.target.value))}>
                    {[3, 4, 5, 6, 8, 10].map((n) => (
                      <option key={n} value={n}>{n} questions</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Starting Difficulty</label>
                  <select className="input-field py-2" value={initialDifficulty} onChange={(e) => setInitialDifficulty(e.target.value)}>
                    <option value="easy">Easy (Adaptive)</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>
              </div>
            </div>

            <label className="flex items-center gap-2.5 cursor-pointer pt-2 border-t border-slate-100">
              <input
                type="checkbox"
                checked={useResume}
                onChange={(e) => setUseResume(e.target.checked)}
                className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              <span className="text-sm text-slate-700 flex items-center gap-1.5">
                <FileText className="w-4 h-4 text-indigo-600" />
                Ask personalized questions from my resume
                <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${hasResume ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
                  {hasResume ? 'Resume Ready' : 'Upload Optional'}
                </span>
              </span>
            </label>
          </div>
        </div>

        {/* Right Column: Live Camera Check + Join CTA */}
        <div className="lg:col-span-4 space-y-4">
          <div className="card p-5 space-y-4 sticky top-24">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Camera className="w-4 h-4 text-indigo-600" /> Environment Check
            </h3>

            {/* Webcam Preview Box */}
            <div className="aspect-video rounded-xl bg-slate-900 overflow-hidden relative flex items-center justify-center border border-slate-800">
              {cameraEnabled ? (
                <video ref={previewVideoRef} autoPlay muted playsInline className="w-full h-full object-cover scale-x-[-1]" />
              ) : (
                <div className="text-center px-4">
                  <CameraOff className="w-8 h-8 text-slate-500 mx-auto mb-2" />
                  <p className="text-xs text-slate-400">Camera preview off (optional)</p>
                </div>
              )}
              {cameraEnabled && (
                <span className="absolute top-2.5 left-2.5 px-2 py-0.5 rounded-full bg-emerald-500/90 text-white text-[10px] font-bold">
                  CAM LIVE
                </span>
              )}
            </div>

            <button type="button" onClick={handleToggleCameraCheck} className="btn-secondary w-full py-2 text-xs">
              {cameraEnabled ? <CameraOff className="w-4 h-4" /> : <Camera className="w-4 h-4" />}
              {cameraEnabled ? 'Turn Off Camera Preview' : 'Enable Camera & Mic Check'}
            </button>

            <div className="space-y-1.5 text-xs text-slate-600 pt-2 border-t border-slate-100">
              <p className="flex items-center gap-2">
                <CheckCircle2 className={`w-3.5 h-3.5 ${voiceTestStatus.startsWith('✓') ? 'text-emerald-600' : 'text-slate-300'}`} />
                AI Voice speaker test
              </p>
              <p className="flex items-center gap-2">
                <CheckCircle2 className={`w-3.5 h-3.5 ${micReady ? 'text-emerald-600' : 'text-slate-300'}`} />
                Microphone permission {micReady ? 'verified' : '(will prompt in room)'}
              </p>
              <p className="flex items-center gap-2">
                <ShieldCheck className="w-3.5 h-3.5 text-indigo-600" />
                Berri-style tab/paste focus monitor ready
              </p>
            </div>

            <div className="space-y-2 pt-2 border-t border-slate-100">
              <p className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-rose-600" /> Anti-Cheat Tab-Switch Policy
              </p>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setMaxTabSwitches(1)}
                  className={`p-2 rounded-xl border text-[11px] font-bold transition ${
                    maxTabSwitches === 1
                      ? 'border-rose-500 bg-rose-50 text-rose-700'
                      : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  Strict Exam (1st Switch = Stop)
                </button>
                <button
                  type="button"
                  onClick={() => setMaxTabSwitches(3)}
                  className={`p-2 rounded-xl border text-[11px] font-bold transition ${
                    maxTabSwitches === 3
                      ? 'border-amber-500 bg-amber-50 text-amber-800'
                      : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  Practice (3rd Switch = Stop)
                </button>
              </div>
              <p className="text-[11px] text-slate-500">
                {maxTabSwitches === 1
                  ? 'Like a real company exam: switching tabs or minimizing immediately stops the interview.'
                  : 'Allows 2 warnings before automatically terminating the interview on the 3rd switch.'}
              </p>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 text-[11px] text-slate-600 space-y-1">
              <p className="font-bold text-slate-800 flex items-center gap-1">
                <Gauge className="w-3.5 h-3.5 text-indigo-600" /> Adaptive Difficulty
              </p>
              <p>0–{config?.adaptive_thresholds?.easy_max ?? 3.9}: Easy · 4–{config?.adaptive_thresholds?.same_max ?? 6.9}: Same · {config?.adaptive_thresholds?.increase_min ?? 7.0}+: Level Up ↑</p>
            </div>

            <button
              type="button"
              onClick={handleStart}
              disabled={starting}
              className="btn-primary w-full py-3.5 text-sm shadow-md"
            >
              {starting ? 'Joining Studio...' : 'Join Berri AI Interview Room'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </Layout>
  )
}
