import { useEffect, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { CircleHelp, LoaderCircle } from 'lucide-react'
import { useAuth } from '../hooks/useAuth.js'
import { deleteRepo, listRepos } from '../api/repository.js'
import { listSessions, getSessionHistory, askQuestion } from '../api/chat.js'
import Sidebar from '../components/workspace/Sidebar.jsx'
import TopBar from '../components/workspace/TopBar.jsx'
import ChatWindow from '../components/shared/ChatWindow.jsx'
import MigrationPanel from '../components/migration/MigrationPanel.jsx'

export default function MainApp() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [workspaceTool, setWorkspaceTool] = useState('chat')
  const { token, username, logout } = useAuth()
  const navigate = useNavigate()
  const { sessionId } = useParams()
  const [repositories, setRepositories] = useState([])
  const [sessions, setSessions] = useState([])
  const [activeRepositoryId, setActiveRepositoryId] = useState(null)
  const [activeRepositoryName, setActiveRepositoryName] = useState(null)
  const [activeSessionId, setActiveSessionId] = useState(sessionId ? Number(sessionId) : null)
  const [initialMessages, setInitialMessages] = useState([])
  const [workspaceLoading, setWorkspaceLoading] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [workspaceError, setWorkspaceError] = useState(null)
  const [historyError, setHistoryError] = useState(null)

  const loadSidebarData = useCallback(async () => {
    setWorkspaceError(null)
    try {
      const [repoData, sessionData] = await Promise.all([
        listRepos(token),
        listSessions(token),
      ])
      setRepositories(repoData.repositories)
      setSessions(sessionData.sessions)
      return repoData.repositories
    } catch (err) {
      setWorkspaceError(err.message)
      throw err
    } finally {
      setWorkspaceLoading(false)
    }
  }, [token])

  useEffect(() => {
    loadSidebarData().catch(() => {})
  }, [loadSidebarData])

  useEffect(() => {
    if (!sessionId) {
      setHistoryError(null)
      setHistoryLoading(false)
      setActiveSessionId(null)
      return
    }
    if (workspaceLoading) return

    let cancelled = false
    const selectedSessionId = Number(sessionId)
    const selectedSession = sessions.find((item) => item.session_id === selectedSessionId)
    setHistoryLoading(true)
    setHistoryError(null)

    if (selectedSession) {
      setActiveRepositoryId(selectedSession.repository_id)
      setActiveRepositoryName(selectedSession.repository_name)
    }

    getSessionHistory(sessionId, token)
      .then((data) => {
        if (cancelled) return
        setActiveSessionId(selectedSessionId)
        setInitialMessages(
          data.messages.flatMap((message) => [
            { role: 'user', question: message.question },
            { role: 'assistant', answer: message.answer, sources: message.sources },
          ])
        )
      })
      .catch((err) => {
        if (!cancelled) setHistoryError(err.message)
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false)
      })

    return () => { cancelled = true }
  }, [sessionId, token, sessions, workspaceLoading])

  function handleSelectRepo(repo) {
    setActiveRepositoryId(repo.repository_id)
    setActiveRepositoryName(repo.name)
    setWorkspaceTool('chat')
    setActiveSessionId(null)
    setInitialMessages([])
    setHistoryError(null)
    setSidebarOpen(false)
    navigate('/app')
  }

  function handleSelectSession(session) {
    setSidebarOpen(false)
    navigate(`/app/session/${session.session_id}`)
  }

  function handleNewSession() {
    setActiveSessionId(null)
    setInitialMessages([])
    setHistoryError(null)
    setWorkspaceTool('chat')
    navigate('/app')
  }

  async function handleIndexed(repoName) {
    const updatedRepositories = await loadSidebarData()
    const repository = updatedRepositories.find((item) => item.name === repoName)
    if (repository) {
      setActiveRepositoryId(repository.repository_id)
      setActiveRepositoryName(repository.name)
    }
  }

  async function handleDeleteRepo(repo) {
    await deleteRepo(repo.repository_id, token)

    const openSessionId = Number(sessionId) || activeSessionId
    const openSession = sessions.find(
      (session) => session.session_id === openSessionId
    )
    const shouldClearWorkspace = (
      activeRepositoryId === repo.repository_id ||
      openSession?.repository_id === repo.repository_id
    )

    try {
      await loadSidebarData()
    } finally {
      if (shouldClearWorkspace) {
        setActiveRepositoryId(null)
        setActiveRepositoryName(null)
        setActiveSessionId(null)
        setInitialMessages([])
        setHistoryError(null)
        setWorkspaceTool('chat')
        navigate('/app')
      }
    }
  }

  async function handleAsk(question) {
    const result = await askQuestion(
      { repository: activeRepositoryName, question, sessionId: activeSessionId },
      token
    )
    if (result.session_id && result.session_id !== activeSessionId) {
      setActiveSessionId(result.session_id)
      loadSidebarData().catch(() => {})
    }
    return result
  }

  const activeRepository = repositories.find((repo) => repo.repository_id === activeRepositoryId)

  return (
    <div className="workspace-layout">
      <Sidebar
        repositories={repositories}
        sessions={sessions}
        activeRepositoryId={activeRepositoryId}
        activeSessionId={Number(sessionId) || activeSessionId}
        onSelectRepo={handleSelectRepo}
        onSelectSession={handleSelectSession}
        onDeleteRepo={handleDeleteRepo}
        onIndexed={handleIndexed}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />
      <div className="workspace-main">
        <TopBar
          activeRepoName={activeRepositoryName}
          username={username}
          onNewSession={handleNewSession}
          onLogout={logout}
          onToggleSidebar={() => setSidebarOpen((value) => !value)}
        />

        <main className="workspace-content">
          {workspaceLoading ? (
            <div className="workspace-loading"><LoaderCircle size={20} className="spin" /> Loading your workspace…</div>
          ) : workspaceError ? (
            <div className="workspace-state-card glass" role="alert">
              <CircleHelp size={25} />
              <h1>We couldn’t load your workspace</h1>
              <p>{workspaceError}</p>
              <button className="btn btn-primary" onClick={() => loadSidebarData().catch(() => {})} type="button">Try again</button>
            </div>
          ) : activeRepositoryName ? (
            <section className="conversation-view">
              <div className="conversation-heading">
                <h1>{activeRepositoryName}</h1>
                <div className="workspace-tool-switch" role="group" aria-label="Repository tools">
                  <button
                    type="button"
                    className="btn btn-ghost"
                    aria-pressed={workspaceTool === 'chat'}
                    onClick={() => setWorkspaceTool('chat')}
                  >
                    Chat
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    aria-pressed={workspaceTool === 'migration'}
                    onClick={() => setWorkspaceTool('migration')}
                  >
                    Migration
                  </button>
                </div>
              </div>
              {historyError && <div className="inline-error history-error" role="alert">{historyError}</div>}
              {historyLoading ? (
                <div className="workspace-loading history-loading"><LoaderCircle size={18} className="spin" /> Reopening conversation…</div>
              ) : (
                <>
                  <div id="repository-chat" className="workspace-tool-panel" hidden={workspaceTool !== 'chat'}>
                    {activeRepository?.status !== 'indexed' ? (
                      <div className="workspace-state-card repo-not-ready glass">
                        <h2>Index required</h2>
                        <p>Use the repository panel to index this repository before asking questions.</p>
                      </div>
                    ) : (
                      <ChatWindow
                        onAsk={handleAsk}
                        initialMessages={initialMessages}
                        placeholder="Ask anything about your project…"
                      />
                    )}
                  </div>
                  <div id="repository-migration" className="workspace-tool-panel" hidden={workspaceTool !== 'migration'}>
                    <MigrationPanel
                      key={activeRepositoryId}
                      repository={activeRepositoryId}
                      token={token}
                    />
                  </div>
                </>
              )}
            </section>
          ) : (
            <section className="workspace-overview">
              <div className="overview-intro">
                <h1>No repository selected</h1>
                <p>Add a public GitHub repository from the sidebar to start.</p>
                {historyError && <div className="inline-error history-error" role="alert">{historyError}</div>}
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  )
}
