import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './hooks/useAuth.js'
import GuestLanding from './pages/GuestLanding.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import MainApp from './pages/MainApp.jsx'

function PrivateRoute({ children }) {
  const { isAuthenticated } = useAuth()
  return isAuthenticated ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<GuestLanding />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route
        path="/app"
        element={
          <PrivateRoute>
            <MainApp />
          </PrivateRoute>
        }
      />
      <Route
        path="/app/session/:sessionId"
        element={
          <PrivateRoute>
            <MainApp />
          </PrivateRoute>
        }
      />
    </Routes>
  )
}
