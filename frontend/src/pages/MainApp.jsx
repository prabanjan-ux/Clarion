import { useEffect, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth.js'
import { listRepos } from '../api/repository.js'
import { listSessions, getSessionHistory, askQuestion } from '../api/chat.js'
import Sidebar from '../components/workspace/Sidebar.jsx'
import TopBar from '../components/workspace/TopBar.jsx'
import ChatWindow from '../components/shared/ChatWindow.jsx'

export default function MainApp() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { token, logout } = useAuth()
  const navigate = useNavigate()
  const { sessionId } = useParams()

  const [repositories, setRepositories] = useState([])
  const [sessions, setSessions] = useState([])
  const [activeRepositoryId, setActiveRepositoryId] = useState(null)
  const [activeRepositoryName, setActiveRepositoryName] = useState(null)
  const [activeSessionId, setActiveSessionId] = useState(sessionId ? Number(sessionId) : null)
  const [initialMessages, setInitialMessages] = useState([])

  const loadSidebarData = useCallback(async () => {
    const [repoData, sessionData] = await Promise.all([
      listRepos(token),
      listSessions(token),
    ])
    setRepositories(repoData.repositories)
    setSessions(sessionData.sessions)
  }, [token])

  useEffect(() => {
    loadSidebarData()
  }, [loadSidebarData])

  useEffect(() => {
    if (!sessionId) return
    getSessionHistory(sessionId, token).then((data) => {
      const session = sessions.find((s) => s.session_id === Number(sessionId))
      if (session) {
        setActiveRepositoryId(session.repository_id)
        setActiveRepositoryName(session.repository_name)
      }
      setActiveSessionId(Number(sessionId))
      setInitialMessages(
        data.messages.flatMap((m) => [
          { role: 'user', question: m.question },
          { role: 'assistant', answer: m.answer, sources: m.sources },
        ])
      )
    })
  }, [sessionId, token, sessions])

  function handleSelectRepo(repo) {
    setActiveRepositoryId(repo.repository_id)
    setActiveRepositoryName(repo.name)
    setActiveSessionId(null)
    setInitialMessages([])
    navigate('/app')
  }

  function handleSelectSession(session) {
    navigate(`/app/session/${session.session_id}`)
  }

  function handleNewSession() {
    setActiveSessionId(null)
    setInitialMessages([])
    navigate('/app')
  }

  async function handleIndexed(repoName) {
    await loadSidebarData()
    setActiveRepositoryName(repoName)
  }

  async function handleAsk(question) {
    const result = await askQuestion(
      { repository: activeRepositoryName, question, sessionId: activeSessionId },
      token
    )
    if (result.session_id && result.session_id !== activeSessionId) {
      setActiveSessionId(result.session_id)
      loadSidebarData()
    }
    return result
  }

  return (
    <div style={{ display: 'flex', height: '100vh' }}>
      <Sidebar
        repositories={repositories}
        sessions={sessions}
        activeRepositoryId={activeRepositoryId}
        onSelectRepo={handleSelectRepo}
        onSelectSession={handleSelectSession}
        onIndexed={handleIndexed}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <TopBar
          activeRepoName={activeRepositoryName}
          onNewSession={handleNewSession}
          onLogout={logout}
          onToggleSidebar={() => setSidebarOpen((v) => !v)}
        />

        <div style={{ flex: 1, padding: 'var(--space-6)', overflow: 'hidden' }}>
          {activeRepositoryName ? (
            <ChatWindow
              key={activeSessionId || 'new'}
              onAsk={handleAsk}
              initialMessages={initialMessages}
              placeholder={`Ask about ${activeRepositoryName}...`}
            />
          ) : (
            <div style={{ color: 'var(--color-text-dim)', textAlign: 'center', marginTop: 'var(--space-12)' }}>
              Select a repository, or clone a new one to get started.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
