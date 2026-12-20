import React, { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  Camera,
  CameraOff,
  CheckCircle2,
  Code2,
  MessageSquareText,
  Mic,
  MicOff,
  PhoneOff,
  RotateCcw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  Volume2,
  VolumeX,
} from 'lucide-react'
import BerriAvatar from '../../components/BerriAvatar'
import { DifficultyBadge, ScorePill } from '../../components/ScoreBadge'
import { api } from '../../api'
import { useAuth } from '../../context/AuthContext'

export default function InterviewRoomPage() {
  const { interviewId } = useParams()
  const location = useLocation()
  const navigate = useNavigate()
  const { user } = useAuth()

  const initialSession = location.state?.session || null

  const [mode, setMode] = useState(initialSession?.mode || 'voice')
  const [totalQuestions, setTotalQuestions] = useState(initialSession?.total_questions || 5)
  const [question, setQuestion] = useState(initialSession?.question || null)
  const [currentDifficulty, setCurrentDifficulty] = useState(initialSession?.current_difficulty || 'easy')
  const [voiceName, setVoiceName] = useState(initialSession?.voice_name || 'en-IN-NeerjaNeural')

  // AI Studio States
  const [aiState, setAiState] = useState('idle') // 'idle' | 'speaking' | 'listening' | 'thinking'
  const [caption, setCaption] = useState(initialSession?.greeting || initialSession?.question?.question_text || '')
  const [muted, setMuted] = useState(false)
  const [audioBlocked, setAudioBlocked] = useState(false)
  const [ttsSource, setTtsSource] = useState('neural') // 'neural' | 'browser'

  // Candidate Answer & Code States
  const [answerText, setAnswerText] = useState('')
  const [codeSnippet, setCodeSnippet] = useState('')
  const [showCodeDrawer, setShowCodeDrawer] = useState(false)
  const [showTranscriptDrawer, setShowTranscriptDrawer] = useState(true)
  const [transcriptSource, setTranscriptSource] = useState('typed')
  const [submitting, setSubmitting] = useState(false)
  const [loadingNext, setLoadingNext] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  // Camera & Mic
  const [cameraOn, setCameraOn] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [micLevel, setMicLevel] = useState(0)
  const [voiceNote, setVoiceNote] = useState('')

  // Integrity / Proctor Monitor (with real exam-style auto-termination!)
  const [integrityScore, setIntegrityScore] = useState(initialSession?.integrity_score ?? 100)
  const [proctorFlags, setProctorFlags] = useState(initialSession?.proctor_events?.length || 0)
  const [maxTabSwitches, setMaxTabSwitches] = useState(initialSession?.max_tab_switches ?? 1)
  const [tabSwitchCount, setTabSwitchCount] = useState(initialSession?.tab_switch_count ?? 0)
  const [warningModal, setWarningModal] = useState(null)       // {count, max, warningsLeft, detail}
  const [terminatedInfo, setTerminatedInfo] = useState(null)   // {reason, count, max, timestamp}
  const [proctorToast, setProctorToast] = useState('')
  const lastTabEventRef = useRef(0)
  const terminatedRef = useRef(false)

  // Timer
  const [elapsedSec, setElapsedSec] = useState(0)

  const audioRef = useRef(null)
  const currentAudioUrlRef = useRef(null)
  const videoRef = useRef(null)
  const cameraStreamRef = useRef(null)
  const recognitionRef = useRef(null)
  const mediaRecorderRef = useRef(null)
  const audioChunksRef = useRef([])
  const audioCtxRef = useRef(null)
  const rafRef = useRef(null)
  const startTimeRef = useRef(Date.now())
  const greetPlayedRef = useRef(false)
  const mutedRef = useRef(muted)
  mutedRef.current = muted

  // Elapsed call timer
  useEffect(() => {
    const id = setInterval(() => setElapsedSec((s) => s + 1), 1000)
    return () => clearInterval(id)
  }, [])

  // Restore session metadata if page refreshed directly
  useEffect(() => {
    if (!interviewId) return
    api.get(`/interview/session/${interviewId}`)
      .then((s) => {
        setMode(s.mode)
        setTotalQuestions(s.total_questions)
        setCurrentDifficulty(s.current_difficulty)
        setVoiceName(s.voice_name || 'en-IN-NeerjaNeural')
        setIntegrityScore(s.integrity_score ?? 100)
        setProctorFlags(s.proctor_events?.length || 0)
        setMaxTabSwitches(s.max_tab_switches ?? 1)
        setTabSwitchCount(s.tab_switch_count ?? 0)
        if (s.status === 'terminated') {
          terminatedRef.current = true
          setTerminatedInfo({
            reason: s.termination_reason || 'Auto-terminated due to tab switching policy.',
            count: s.tab_switch_count ?? 1,
            max: s.max_tab_switches ?? 1,
            timestamp: new Date().toLocaleTimeString(),
          })
          return
        }
        if (!question) {
          return api.post('/interview/next-question', { interview_id: Number(interviewId) }).then((res) => {
            if (res.done) {
              navigate(`/student/report/${interviewId}`, { replace: true })
            } else {
              setQuestion(res.question)
              setCaption(res.question.question_text)
            }
          })
        }
      })
      .catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interviewId])

  // Start optional webcam preview if chosen in lobby
  useEffect(() => {
    if (initialSession?.camera_enabled) {
      startCamera(true)
    }
    return () => {
      stopCamera(false)
      stopSpeaking()
      stopRecording()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Strict Company-Exam Style Tab-Switch Monitor
  const triggerTerminationUI = (reason, count, max) => {
    if (terminatedRef.current) return
    terminatedRef.current = true
    stopRecording()
    stopCamera(false)
    setWarningModal(null)
    setTerminatedInfo({
      reason: reason || 'Auto-terminated due to tab switching violation.',
      count,
      max,
      timestamp: new Date().toLocaleTimeString(),
    })
    speakText(
      'Attention. Tab switching violation detected. Your interview has been automatically terminated as per the exam proctoring policy.'
    )
  }

  const reportProctorEvent = async (eventType, detail) => {
    if (terminatedRef.current) return
    if (eventType === 'tab_switch') {
      const now = Date.now()
      if (now - lastTabEventRef.current < 1200) return // avoid duplicate rapid fire
      lastTabEventRef.current = now
    }
    setProctorToast(detail)
    setTimeout(() => setProctorToast(''), 4500)
    try {
      const res = await api.post('/interview/proctor-event', {
        interview_id: Number(interviewId),
        event_type: eventType,
        detail,
      })
      setIntegrityScore(res.integrity_score)
      setProctorFlags(res.event_count)
      setTabSwitchCount(res.tab_switch_count ?? tabSwitchCount)
      setMaxTabSwitches(res.max_tab_switches ?? maxTabSwitches)

      if (res.terminated) {
        triggerTerminationUI(
          res.termination_reason,
          res.tab_switch_count,
          res.max_tab_switches
        )
      } else if (eventType === 'tab_switch') {
        setWarningModal({
          count: res.tab_switch_count,
          max: res.max_tab_switches,
          warningsLeft: res.warnings_left,
          detail,
        })
      }
    } catch {
      // ignore network glitches
    }
  }

  useEffect(() => {
    const onVisibility = () => {
      if (document.hidden && !result?.is_last && !terminatedRef.current) {
        reportProctorEvent('tab_switch', 'Tab switch or window minimized during interview')
      }
    }
    document.addEventListener('visibilitychange', onVisibility)
    return () => document.removeEventListener('visibilitychange', onVisibility)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interviewId, result?.is_last])

  // ---------- TTS (Real Neural MP3 via edge-tts + Browser fallback) ----------
  const stopSpeaking = () => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    setAiState((prev) => (prev === 'speaking' ? 'idle' : prev))
  }

  const speakWithBrowserFallback = (text) => {
    if (!('speechSynthesis' in window)) {
      setAiState('idle')
      return
    }
    setTtsSource('browser')
    window.speechSynthesis.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = voiceName.startsWith('en-IN') ? 'en-IN' : 'en-US'
    utter.rate = 0.96
    const voices = window.speechSynthesis.getVoices()
    const preferred =
      voices.find((v) => v.lang === utter.lang) ||
      voices.find((v) => v.lang.startsWith('en')) ||
      null
    if (preferred) utter.voice = preferred
    utter.onstart = () => setAiState('speaking')
    utter.onend = () => setAiState('idle')
    utter.onerror = () => setAiState('idle')
    setAiState('speaking')
    window.speechSynthesis.speak(utter)
  }

  const speakText = async (text) => {
    if (!text) return
    setCaption(text)
    if (mutedRef.current) {
      setAiState('idle')
      return
    }
    stopSpeaking()
    setAiState('thinking')
    setAudioBlocked(false)

    try {
      const blob = await api.postBlob('/interview/tts', { text, voice_name: voiceName })
      if (currentAudioUrlRef.current) URL.revokeObjectURL(currentAudioUrlRef.current)
      const url = URL.createObjectURL(blob)
      currentAudioUrlRef.current = url

      if (!audioRef.current) {
        audioRef.current = new Audio()
      }
      audioRef.current.src = url
      audioRef.current.onended = () => setAiState('idle')
      audioRef.current.onerror = () => speakWithBrowserFallback(text)
      setTtsSource('neural')
      setAiState('speaking')
      try {
        await audioRef.current.play()
      } catch {
        // Browser autoplay blocked — show clear 1-click unlock button
        setAudioBlocked(true)
        setAiState('idle')
      }
    } catch {
      speakWithBrowserFallback(text)
    }
  }

  // Speak greeting + first question when entering room
  useEffect(() => {
    if (!question) return
    startTimeRef.current = Date.now()
    const spokenLine =
      !greetPlayedRef.current && initialSession?.greeting
        ? `${initialSession.greeting} ${question.question_text}`
        : question.question_text
    greetPlayedRef.current = true
    setCaption(spokenLine)
    if (mode === 'voice' && !mutedRef.current) {
      speakText(spokenLine)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question?.question_id])

  // ---------- Camera ----------
  const startCamera = async (silent = false) => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false })
      cameraStreamRef.current = stream
      setCameraOn(true)
      setTimeout(() => {
        if (videoRef.current) videoRef.current.srcObject = stream
      }, 60)
    } catch {
      if (!silent) setVoiceNote('Camera permission unavailable — continuing audio-only.')
    }
  }

  const stopCamera = (logEvent = true) => {
    if (cameraStreamRef.current) {
      cameraStreamRef.current.getTracks().forEach((t) => t.stop())
      cameraStreamRef.current = null
    }
    if (cameraOn && logEvent) {
      reportProctorEvent('camera_off', 'Camera turned off during live session')
    }
    setCameraOn(false)
  }

  // ---------- Microphone Level Meter + Speech-to-Text ----------
  const stopMicMeter = () => {
    if (rafRef.current) cancelAnimationFrame(rafRef.current)
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {})
      audioCtxRef.current = null
    }
    setMicLevel(0)
  }

  const startMicMeter = (stream) => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext
      const ctx = new AudioCtx()
      audioCtxRef.current = ctx
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 256
      const source = ctx.createMediaStreamSource(stream)
      source.connect(analyser)
      const data = new Uint8Array(analyser.frequencyBinCount)

      const tick = () => {
        analyser.getByteFrequencyData(data)
        const avg = data.reduce((a, b) => a + b, 0) / data.length
        setMicLevel(Math.min(100, Math.round(avg * 2.1)))
        rafRef.current = requestAnimationFrame(tick)
      }
      tick()
    } catch {
      // ignore if AudioContext unsupported
    }
  }

  const startRecording = async () => {
    setError('')
    setVoiceNote('')
    stopSpeaking() // Never record AI speaking over candidate!

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
    if (SpeechRec) {
      const rec = new SpeechRec()
      rec.lang = voiceName.startsWith('en-IN') ? 'en-IN' : 'en-US'
      rec.continuous = true
      rec.interimResults = true

      let finalTranscript = answerText ? answerText.trim() + ' ' : ''
      rec.onresult = (event) => {
        let interim = ''
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const piece = event.results[i][0].transcript
          if (event.results[i].isFinal) {
            finalTranscript += piece + ' '
          } else {
            interim += piece
          }
        }
        setAnswerText((finalTranscript + interim).trim())
        setTranscriptSource('browser_stt')
      }
      rec.onerror = (ev) => {
        setVoiceNote(`Mic notice: ${ev.error}. You can edit your answer directly.`)
      }
      rec.onend = () => {
        setIsRecording(false)
        setAiState('idle')
      }
      recognitionRef.current = rec
      try {
        rec.start()
      } catch {
        // ignore already started
      }
      setIsRecording(true)
      setAiState('listening')
      setVoiceNote('Listening... Speak naturally; live captions update below.')
      setShowTranscriptDrawer(true)
    } else {
      setVoiceNote('Live browser captions unavailable — recording audio for server Whisper.')
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      startMicMeter(stream)
      const recorder = new MediaRecorder(stream)
      audioChunksRef.current = []
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data)
      }
      recorder.onstop = async () => {
        stream.getTracks().forEach((tr) => tr.stop())
        stopMicMeter()
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        if (blob.size > 1000 && !SpeechRec) {
          const fd = new FormData()
          fd.append('audio', blob, 'answer.webm')
          try {
            const tr = await api.post('/interview/transcribe', fd)
            if (tr.ok && tr.text) {
              setAnswerText(tr.text)
              setTranscriptSource('whisper')
              setVoiceNote('Transcribed with server Whisper!')
            } else {
              setVoiceNote(tr.message)
            }
          } catch {
            setVoiceNote('Audio saved. Please review/type your answer to submit.')
          }
        }
      }
      mediaRecorderRef.current = recorder
      recorder.start()
      setIsRecording(true)
      setAiState('listening')
    } catch {
      if (!SpeechRec) {
        setError('Microphone permission denied. You can type your answer in the Transcript panel.')
      }
    }
  }

  const stopRecording = () => {
    if (recognitionRef.current) {
      try { recognitionRef.current.stop() } catch {}
      recognitionRef.current = null
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try { mediaRecorderRef.current.stop() } catch {}
    }
    stopMicMeter()
    setIsRecording(false)
    setAiState((prev) => (prev === 'listening' ? 'idle' : prev))
    setVoiceNote((prev) => (prev.startsWith('Listening') ? 'Paused. Review transcript & click Submit.' : prev))
  }

  // ---------- Submit & Next ----------
  const handleSubmitAnswer = async () => {
    if (!answerText.trim() && !codeSnippet.trim()) {
      setError('Speak or type your answer (or write code in the Scratchpad) before submitting.')
      return
    }
    if (isRecording) stopRecording()
    setError('')
    setSubmitting(true)
    setAiState('thinking')

    const duration = Math.round((Date.now() - startTimeRef.current) / 1000)
    try {
      const res = await api.post('/interview/submit-answer', {
        interview_id: Number(interviewId),
        question_id: question.question_id,
        answer_text: answerText.trim() || 'Submitted solution in the coding scratchpad.',
        code_snippet: codeSnippet.trim(),
        transcript_source: transcriptSource,
        duration_seconds: duration,
      })
      setResult(res)
      setCurrentDifficulty(res.adaptive.next_difficulty)
      if (res.verbal_bridge) {
        speakText(res.verbal_bridge)
      } else {
        setAiState('idle')
      }
    } catch (err) {
      setError(err.message || 'Evaluation failed.')
      setAiState('idle')
    } finally {
      setSubmitting(false)
    }
  }

  const handleNext = async () => {
    stopSpeaking()
    if (result?.is_last) {
      navigate(`/student/report/${interviewId}`)
      return
    }
    setLoadingNext(true)
    setError('')
    try {
      const res = await api.post('/interview/next-question', { interview_id: Number(interviewId) })
      if (res.done) {
        navigate(`/student/report/${interviewId}`)
      } else {
        setQuestion(res.question)
        setCurrentDifficulty(res.current_difficulty)
        setAnswerText('')
        setCodeSnippet('')
        setTranscriptSource('typed')
        setResult(null)
        setVoiceNote('')
      }
    } catch (err) {
      setError(err.message || 'Could not load next question.')
    } finally {
      setLoadingNext(false)
    }
  }

  const handleEndEarly = async () => {
    stopSpeaking()
    stopRecording()
    stopCamera(false)
    try {
      await api.post('/interview/complete', { interview_id: Number(interviewId) })
      navigate(`/student/report/${interviewId}`)
    } catch {
      navigate('/student')
    }
  }

  const fmtTime = (sec) => {
    const m = String(Math.floor(sec / 60)).padStart(2, '0')
    const s = String(sec % 60).padStart(2, '0')
    return `${m}:${s}`
  }

  const seq = question?.sequence_no || 1
  const statusLabel =
    aiState === 'speaking'
      ? `Berri AI Speaking (${ttsSource === 'neural' ? 'Neural Voice' : 'Browser Voice'})`
      : aiState === 'listening'
      ? 'Listening to you...'
      : aiState === 'thinking'
      ? 'Thinking & Evaluating...'
      : 'Ready for your response'

  return (
    <div className="min-h-screen bg-[#0b1020] text-slate-100 flex flex-col">
      <audio ref={audioRef} className="hidden" />

      {/* Top Studio Bar */}
      <header className="px-4 sm:px-6 py-3 border-b border-white/10 bg-[#0f162d]/90 backdrop-blur flex flex-wrap items-center justify-between gap-3 sticky top-0 z-20">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow">
            <Sparkles className="w-4 h-4 text-white" />
          </div>
          <div>
            <p className="text-sm font-bold text-white leading-tight flex items-center gap-2">
              Berri AI Interview Studio
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-rose-500/20 border border-rose-500/40 text-rose-300 text-[10px] font-bold">
                <span className="w-1.5 h-1.5 rounded-full bg-rose-400 animate-pulse" />
                LIVE · {fmtTime(elapsedSec)}
              </span>
            </p>
            <p className="text-[11px] text-slate-400">
              Session #{interviewId} · Q{seq} of {totalQuestions} · Voice: {voiceName.split('-')[2] || voiceName}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/5 border border-white/10 text-xs">
            <span className="text-slate-400">Level:</span>
            <DifficultyBadge level={currentDifficulty} />
          </div>

          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${
              integrityScore >= 85
                ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                : integrityScore >= 65
                ? 'bg-amber-500/15 border-amber-500/30 text-amber-300'
                : 'bg-rose-500/15 border-rose-500/30 text-rose-300'
            }`}
            title="Anti-cheat tab switch limit & session focus score"
          >
            {proctorFlags > 0 ? <ShieldAlert className="w-3.5 h-3.5" /> : <ShieldCheck className="w-3.5 h-3.5" />}
            {maxTabSwitches === 1 ? 'Strict Exam' : `Tab ${tabSwitchCount}/${maxTabSwitches}`} · Focus {Math.round(integrityScore)}%
          </div>

          <button
            type="button"
            onClick={handleEndEarly}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition"
          >
            <PhoneOff className="w-3.5 h-3.5" /> End & Report
          </button>
        </div>
      </header>

      {/* Subtle Proctor Toast */}
      {proctorToast && !terminatedInfo && (
        <div className="fixed top-16 right-4 z-40 flex items-center gap-2 px-4 py-2.5 rounded-xl bg-amber-500/95 text-slate-950 text-xs font-bold shadow-xl">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          Integrity notice logged: {proctorToast}
        </div>
      )}

      {/* Warning Modal (Practice Mode: before final strike) */}
      {warningModal && !terminatedInfo && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="max-w-md w-full rounded-3xl border border-amber-400/50 bg-[#141b33] p-7 text-center space-y-4 shadow-2xl">
            <div className="w-16 h-16 rounded-full bg-amber-500/20 text-amber-300 flex items-center justify-center mx-auto">
              <ShieldAlert className="w-8 h-8" />
            </div>
            <h2 className="text-xl font-bold text-white">
              Warning {warningModal.count} of {warningModal.max - 1} — Tab Switch Detected!
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              Leaving or minimizing the interview tab is not allowed. You have{' '}
              <strong className="text-amber-300">{warningModal.warningsLeft} strike(s) left</strong> — switching tabs again will automatically terminate your interview.
            </p>
            <button
              type="button"
              onClick={() => setWarningModal(null)}
              className="w-full py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-sm font-bold transition"
            >
              I Understand — Return to Interview
            </button>
          </div>
        </div>
      )}

      {/* FULL-SCREEN AUTO-TERMINATED LOCK MODAL (Real Company Exam Style!) */}
      {terminatedInfo && (
        <div className="fixed inset-0 z-[60] bg-[#090d1a]/95 backdrop-blur-md flex items-center justify-center p-4">
          <div className="max-w-lg w-full rounded-3xl border-2 border-rose-500/70 bg-[#1a1020] p-8 text-center space-y-5 shadow-[0_0_80px_rgba(244,63,94,0.35)]">
            <div className="w-20 h-20 rounded-full bg-rose-500/20 border border-rose-400/40 text-rose-400 flex items-center justify-center mx-auto">
              <ShieldAlert className="w-10 h-10" />
            </div>
            <div>
              <span className="inline-block px-3 py-1 rounded-full bg-rose-500/20 border border-rose-400/40 text-rose-300 text-xs font-bold uppercase tracking-wider mb-3">
                Proctoring Violation · Auto-Stopped
              </span>
              <h2 className="text-2xl font-extrabold text-white">Interview Terminated</h2>
            </div>
            <p className="text-sm text-rose-100/90 leading-relaxed">
              {terminatedInfo.reason}
            </p>
            <div className="grid grid-cols-2 gap-3 text-xs bg-black/40 p-4 rounded-2xl border border-rose-500/20">
              <div>
                <p className="text-slate-400">Tab Switches</p>
                <p className="text-base font-bold text-rose-300 mt-0.5">
                  {terminatedInfo.count} / {terminatedInfo.max}
                </p>
              </div>
              <div>
                <p className="text-slate-400">Terminated At</p>
                <p className="text-base font-bold text-white mt-0.5">{terminatedInfo.timestamp}</p>
              </div>
            </div>
            <p className="text-xs text-slate-400">
              This event has been recorded on your Performance Report and is visible to the Placement Officer.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 pt-1">
              <button
                type="button"
                onClick={() => navigate(`/student/report/${interviewId}`, { replace: true })}
                className="flex-1 py-3 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-sm font-bold transition"
              >
                View Termination Report
              </button>
              <button
                type="button"
                onClick={() => navigate('/student', { replace: true })}
                className="py-3 px-5 rounded-xl bg-white/10 hover:bg-white/20 text-white text-sm font-semibold transition"
              >
                Dashboard
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Main Split-Screen Video Stage */}
      <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto grid lg:grid-cols-12 gap-5 items-start">
        {/* Left / Primary Stage: Berri AI Avatar + Live Question + Evaluation */}
        <div className={`${showCodeDrawer || showTranscriptDrawer ? 'lg:col-span-7 xl:col-span-8' : 'lg:col-span-12'} space-y-4`}>
          <div className="relative rounded-3xl border border-white/10 bg-gradient-to-b from-[#131b35] to-[#0d1326] p-6 sm:p-8 flex flex-col items-center justify-center min-h-[340px] overflow-hidden">
            {/* Ambient radial glow */}
            <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(99,102,241,0.16),transparent_65%)] pointer-events-none" />

            {/* Top question tags */}
            {question && (
              <div className="relative z-10 w-full flex flex-wrap items-center justify-between gap-2 mb-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-400/30">
                    {question.category}
                  </span>
                  <span className="text-xs text-slate-400">{question.topic}</span>
                  {question.is_resume_personalized && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-violet-500/20 text-violet-300 border border-violet-400/30">
                      <Sparkles className="w-3 h-3" /> Resume-Based
                    </span>
                  )}
                </div>

                <span className={`px-3 py-1 rounded-full text-[11px] font-semibold border ${
                  aiState === 'speaking'
                    ? 'bg-indigo-500/20 text-indigo-200 border-indigo-400/40'
                    : aiState === 'listening'
                    ? 'bg-emerald-500/20 text-emerald-200 border-emerald-400/40'
                    : aiState === 'thinking'
                    ? 'bg-amber-500/20 text-amber-200 border-amber-400/40'
                    : 'bg-white/5 text-slate-300 border-white/10'
                }`}>
                  {statusLabel}
                </span>
              </div>
            )}

            {/* Animated AI Orb */}
            <div className="relative z-10 my-5">
              <BerriAvatar state={aiState} size="lg" />
            </div>

            {/* Autoplay unlock CTA if browser blocked audio */}
            {audioBlocked && (
              <button
                type="button"
                onClick={() => speakText(caption || question?.question_text)}
                className="relative z-10 mb-4 inline-flex items-center gap-2 px-4 py-2 rounded-full bg-indigo-500 hover:bg-indigo-400 text-white text-xs font-bold shadow-lg animate-bounce"
              >
                <Volume2 className="w-4 h-4" /> Click to Enable AI Voice Audio
              </button>
            )}

            {/* Live Subtitle Caption Box */}
            <div className="relative z-10 w-full max-w-2xl mt-2 p-4 sm:p-5 rounded-2xl bg-black/35 border border-white/10 backdrop-blur text-center">
              <p className="text-[11px] uppercase tracking-wider font-semibold text-indigo-300 mb-1.5">
                {result ? 'Berri AI Feedback' : `Question ${seq} · Live Captions`}
              </p>
              <p className="text-base sm:text-lg font-semibold text-white leading-relaxed">
                {result?.verbal_bridge || caption || question?.question_text || 'Loading question...'}
              </p>
              {question && (
                <button
                  type="button"
                  onClick={() => speakText(result?.verbal_bridge || question.question_text)}
                  className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-300 hover:text-white transition"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> Replay AI Voice
                </button>
              )}
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 p-3.5 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-200 text-sm">
              <AlertTriangle className="w-4 h-4 shrink-0" /> {error}
            </div>
          )}

          {/* Evaluation Result Scorecard right beneath stage */}
          {result && (() => {
            const verdict = result.evaluation.verdict || 'related'
            const isCorrect = verdict === 'correct'
            const isIncorrect = verdict === 'incorrect'
            const borderCls = isCorrect
              ? 'border-emerald-400/40'
              : isIncorrect
              ? 'border-rose-400/50'
              : 'border-amber-400/40'
            const badgeCls = isCorrect
              ? 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40'
              : isIncorrect
              ? 'bg-rose-500/20 text-rose-300 border-rose-400/40'
              : 'bg-amber-500/20 text-amber-300 border-amber-400/40'

            return (
              <div className={`rounded-3xl border ${borderCls} bg-[#121a33] p-5 sm:p-6 space-y-4`}>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div
                      className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                        isCorrect
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : isIncorrect
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-amber-500/20 text-amber-300'
                      }`}
                    >
                      {isIncorrect ? <AlertTriangle className="w-5 h-5" /> : <CheckCircle2 className="w-5 h-5" />}
                    </div>
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-base font-bold text-white">
                          {result.evaluation.verdict_label || 'Answer Evaluated'}
                        </h3>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase border ${badgeCls}`}>
                          {isCorrect ? 'Exact' : isIncorrect ? 'Correction Needed' : 'Related Accepted'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400">Rubric source: {result.evaluation.evaluator_source}</p>
                    </div>
                  </div>
                  <ScorePill score={result.evaluation.weighted_score} outOf={10} />
                </div>

                {/* Explicit Wrong-Answer / Misconception Alert Box */}
                {result.evaluation.detected_errors?.length > 0 && (
                  <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/35 space-y-1.5">
                    <p className="text-xs font-bold uppercase tracking-wider text-rose-300 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 shrink-0" /> What Was Wrong
                    </p>
                    {result.evaluation.detected_errors.map((errMsg, idx) => (
                      <p key={idx} className="text-sm text-rose-100 leading-relaxed">
                        • {errMsg.replaceAll('**', '')}
                      </p>
                    ))}
                  </div>
                )}

                <div
                  className={`flex items-center gap-2 p-3 rounded-xl text-xs font-semibold border ${
                    result.adaptive.action === 'increase' || result.adaptive.action === 'mastery'
                      ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                      : result.adaptive.action === 'decrease' || result.adaptive.action === 'reinforce'
                      ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                      : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                  }`}
                >
                  {result.adaptive.action === 'increase' || result.adaptive.action === 'mastery' ? (
                    <ArrowUpRight className="w-4 h-4 shrink-0" />
                  ) : result.adaptive.action === 'decrease' ? (
                    <TrendingDown className="w-4 h-4 shrink-0" />
                  ) : (
                    <Sparkles className="w-4 h-4 shrink-0" />
                  )}
                  <span>{result.adaptive.reason}</span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  {[
                    ['Correctness (40%)', result.evaluation.correctness, 'bg-indigo-500'],
                    ['Relevance (25%)', result.evaluation.relevance, 'bg-emerald-500'],
                    ['Completeness (20%)', result.evaluation.completeness, 'bg-amber-500'],
                    ['Clarity (15%)', result.evaluation.clarity, 'bg-violet-500'],
                  ].map(([lbl, val, bar]) => (
                    <div key={lbl} className="p-3 rounded-xl bg-white/5 border border-white/10">
                      <div className="flex justify-between text-slate-200 font-semibold mb-1.5">
                        <span className="truncate pr-1">{lbl.split(' ')[0]}</span>
                        <span>{val}/10</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
                        <div className={`h-full ${bar}`} style={{ width: `${Math.min(100, val * 10)}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="grid md:grid-cols-2 gap-3 text-xs">
                  <div className="p-3.5 rounded-xl bg-white/5 border border-white/10 space-y-2">
                    <p className="font-bold text-indigo-300">Constructive Feedback</p>
                    <p className="text-slate-200 leading-relaxed">{result.evaluation.feedback}</p>
                    {result.evaluation.matched_concepts?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {result.evaluation.matched_concepts.map((mc) => (
                          <span key={mc} className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-[10px] font-semibold">
                            ✓ {mc}
                          </span>
                        ))}
                      </div>
                    )}
                    {result.evaluation.missing_concepts?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {result.evaluation.missing_concepts.map((mc) => (
                          <span key={mc} className="px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-300 text-[10px] font-semibold">
                            + Add: {mc}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className={`p-3.5 rounded-xl border ${isIncorrect ? 'bg-emerald-500/15 border-emerald-400/45' : 'bg-emerald-500/10 border-emerald-500/25'}`}>
                    <p className="font-bold text-emerald-300 mb-1">
                      {isIncorrect ? '✓ Correct Answer (Learn This)' : 'Suggested Improved Answer'}
                    </p>
                    <p className="text-white leading-relaxed">{result.evaluation.correct_answer || result.evaluation.improved_answer}</p>
                  </div>
                </div>

                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={handleNext}
                    disabled={loadingNext}
                    className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-indigo-500 hover:bg-indigo-400 text-white text-sm font-bold shadow-lg transition"
                  >
                    {result.is_last ? 'Open Full Scorecard & Report' : loadingNext ? 'Loading...' : 'Next Adaptive Question'}
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )
          })()}
        </div>

        {/* Right Side Panel: Candidate Camera + Transcript + Optional Code Editor */}
        {(showTranscriptDrawer || showCodeDrawer) && (
          <div className="lg:col-span-5 xl:col-span-4 space-y-4">
            {/* Candidate Video PiP */}
            <div className="rounded-2xl border border-white/10 bg-[#121a33] overflow-hidden">
              <div className="aspect-video relative bg-slate-950 flex items-center justify-center">
                {cameraOn ? (
                  <video ref={videoRef} autoPlay muted playsInline className="w-full h-full object-cover scale-x-[-1]" />
                ) : (
                  <div className="flex flex-col items-center gap-2">
                    <div className="w-16 h-16 rounded-full bg-indigo-500/25 border border-indigo-400/40 text-indigo-200 flex items-center justify-center text-2xl font-bold">
                      {user?.name?.charAt(0)?.toUpperCase() || 'S'}
                    </div>
                    <p className="text-xs text-slate-400">{user?.name || 'Candidate'} (Camera off)</p>
                  </div>
                )}

                <span className="absolute bottom-2.5 left-2.5 px-2.5 py-1 rounded-lg bg-black/60 backdrop-blur text-[11px] font-semibold text-white">
                  You · {user?.profile?.branch || 'Candidate'}
                </span>

                {/* Live Mic Level Bar */}
                {isRecording && (
                  <div className="absolute bottom-2.5 right-2.5 flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-600/85 backdrop-blur">
                    <Mic className="w-3 h-3 text-white" />
                    <div className="w-14 h-1.5 bg-white/30 rounded-full overflow-hidden">
                      <div className="h-full bg-white transition-all duration-75" style={{ width: `${Math.max(8, micLevel)}%` }} />
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Live Transcript / Response Box */}
            {showTranscriptDrawer && !result && (
              <div className="rounded-2xl border border-white/10 bg-[#121a33] p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                    <MessageSquareText className="w-4 h-4 text-indigo-400" /> Your Answer Transcript
                  </span>
                  <span className="text-[11px] text-slate-400">{transcriptSource}</span>
                </div>

                {voiceNote && (
                  <p className="text-[11px] text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 rounded-lg px-2.5 py-1.5">
                    {voiceNote}
                  </p>
                )}

                <textarea
                  rows={5}
                  className="w-full rounded-xl bg-slate-950/70 border border-white/15 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-indigo-400 resize-y leading-relaxed"
                  placeholder="Click the Mic button below to speak your answer, or type directly here..."
                  value={answerText}
                  onPaste={() => reportProctorEvent('paste_attempt', 'Text pasted into answer transcript')}
                  onChange={(e) => setAnswerText(e.target.value)}
                />

                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] text-slate-400">
                    {answerText.trim() ? answerText.trim().split(/\s+/).length : 0} words
                  </span>
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={handleSubmitAnswer}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-500 hover:bg-indigo-400 disabled:opacity-50 text-white text-xs font-bold transition"
                  >
                    <Send className="w-3.5 h-3.5" />
                    {submitting ? 'Evaluating...' : 'Submit Answer'}
                  </button>
                </div>
              </div>
            )}

            {/* Optional Coding Scratchpad */}
            {showCodeDrawer && !result && (
              <div className="rounded-2xl border border-cyan-500/30 bg-[#0a1224] p-4 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-cyan-300 flex items-center gap-1.5">
                    <Code2 className="w-4 h-4" /> Coding / SQL Scratchpad
                  </span>
                  <button
                    type="button"
                    onClick={() => setShowCodeDrawer(false)}
                    className="text-[11px] text-slate-400 hover:text-white"
                  >
                    Hide
                  </button>
                </div>
                <textarea
                  rows={7}
                  spellCheck={false}
                  className="w-full rounded-xl bg-black/60 border border-white/10 px-3 py-2.5 text-xs font-mono text-cyan-100 placeholder-slate-500 outline-none focus:border-cyan-400"
                  placeholder="# Optional: write Python, Java, or SQL code here..."
                  value={codeSnippet}
                  onPaste={() => reportProctorEvent('paste_attempt', 'Code pasted into coding scratchpad')}
                  onChange={(e) => setCodeSnippet(e.target.value)}
                />
              </div>
            )}
          </div>
        )}
      </main>

      {/* Bottom Video-Call Control Dock */}
      <footer className="sticky bottom-0 z-20 px-4 py-3.5 border-t border-white/10 bg-[#0f162d]/95 backdrop-blur">
        <div className="max-w-4xl mx-auto flex flex-wrap items-center justify-center gap-2.5 sm:gap-3">
          {/* Mic Record Button */}
          {!result && (
            <button
              type="button"
              onClick={isRecording ? stopRecording : startRecording}
              className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-full text-sm font-bold transition shadow-lg ${
                isRecording
                  ? 'bg-emerald-500 hover:bg-emerald-600 text-slate-950 ring-4 ring-emerald-500/30'
                  : 'bg-indigo-600 hover:bg-indigo-500 text-white'
              }`}
            >
              {isRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
              {isRecording ? 'Stop Mic' : 'Speak Answer'}
            </button>
          )}

          {/* Camera Toggle */}
          <button
            type="button"
            onClick={() => (cameraOn ? stopCamera(true) : startCamera(false))}
            className={`p-2.5 rounded-full border transition ${
              cameraOn
                ? 'bg-white/10 border-white/20 text-white hover:bg-white/20'
                : 'bg-rose-500/20 border-rose-500/30 text-rose-300 hover:bg-rose-500/30'
            }`}
            title={cameraOn ? 'Turn off camera' : 'Turn on camera'}
          >
            {cameraOn ? <Camera className="w-4 h-4" /> : <CameraOff className="w-4 h-4" />}
          </button>

          {/* Speaker Mute Toggle */}
          <button
            type="button"
            onClick={() => {
              if (!muted) stopSpeaking()
              setMuted((m) => !m)
            }}
            className={`p-2.5 rounded-full border transition ${
              muted
                ? 'bg-amber-500/20 border-amber-500/30 text-amber-300'
                : 'bg-white/10 border-white/20 text-white hover:bg-white/20'
            }`}
            title={muted ? 'Unmute AI voice' : 'Mute AI voice'}
          >
            {muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>

          {/* Transcript Toggle */}
          <button
            type="button"
            onClick={() => setShowTranscriptDrawer((v) => !v)}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full text-xs font-semibold border transition ${
              showTranscriptDrawer
                ? 'bg-indigo-500/25 border-indigo-400/40 text-indigo-200'
                : 'bg-white/5 border-white/15 text-slate-300 hover:bg-white/10'
            }`}
          >
            <MessageSquareText className="w-3.5 h-3.5" /> Transcript
          </button>

          {/* Coding Scratchpad Toggle */}
          <button
            type="button"
            onClick={() => setShowCodeDrawer((v) => !v)}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full text-xs font-semibold border transition ${
              showCodeDrawer
                ? 'bg-cyan-500/25 border-cyan-400/40 text-cyan-200'
                : 'bg-white/5 border-white/15 text-slate-300 hover:bg-white/10'
            }`}
          >
            <Code2 className="w-3.5 h-3.5" /> Code Pad
          </button>
        </div>
      </footer>
    </div>
  )
}
