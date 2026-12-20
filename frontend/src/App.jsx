import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'

import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'

import StudentDashboard from './pages/student/StudentDashboard'
import ResumePage from './pages/student/ResumePage'
import InterviewSetupPage from './pages/student/InterviewSetupPage'
import InterviewRoomPage from './pages/student/InterviewRoomPage'
import ReportPage from './pages/student/ReportPage'
import HistoryPage from './pages/student/HistoryPage'
import ProfilePage from './pages/student/ProfilePage'

import OfficerDashboard from './pages/officer/OfficerDashboard'
import StudentsListPage from './pages/officer/StudentsListPage'
import StudentDetailPage from './pages/officer/StudentDetailPage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Student Portal */}
          <Route
            path="/student"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <StudentDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/resume"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <ResumePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/interview/new"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <InterviewSetupPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/interview/room/:interviewId"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <InterviewRoomPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/report/:interviewId"
            element={
              <ProtectedRoute allowedRoles={['student', 'officer']}>
                <ReportPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/history"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <HistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/profile"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <ProfilePage />
              </ProtectedRoute>
            }
          />

          {/* Placement Officer Portal */}
          <Route
            path="/officer"
            element={
              <ProtectedRoute allowedRoles={['officer']}>
                <OfficerDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/officer/students"
            element={
              <ProtectedRoute allowedRoles={['officer']}>
                <StudentsListPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/officer/student/:userId"
            element={
              <ProtectedRoute allowedRoles={['officer']}>
                <StudentDetailPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/officer/report/:interviewId"
            element={
              <ProtectedRoute allowedRoles={['officer']}>
                <ReportPage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
