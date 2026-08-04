import { createContext, useContext, useState } from 'react'
import { loginRequest, registerRequest } from '../api/auth.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('clarion_token'))
  const [username, setUsername] = useState(() => localStorage.getItem('clarion_username'))

  function persist(newToken, newUsername) {
    localStorage.setItem('clarion_token', newToken)
    localStorage.setItem('clarion_username', newUsername)
    setToken(newToken)
    setUsername(newUsername)
  }

  async function login(usernameInput, password) {
    const data = await loginRequest(usernameInput, password)
    persist(data.token, data.username)
    return data
  }

  async function register(usernameInput, password) {
    const data = await registerRequest(usernameInput, password)
    persist(data.token, data.username)
    return data
  }

  function logout() {
    localStorage.removeItem('clarion_token')
    localStorage.removeItem('clarion_username')
    setToken(null)
    setUsername(null)
  }

  return (
    <AuthContext.Provider
      value={{ token, username, isAuthenticated: !!token, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
