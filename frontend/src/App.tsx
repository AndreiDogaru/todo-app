import { useEffect, useState } from 'react'
import { loadTokens, setLoggedOutHandler } from './api'
import { AuthForm } from './AuthForm'
import { TodoPage } from './TodoPage'

export default function App() {
  const [loggedIn, setLoggedIn] = useState(() => loadTokens() !== null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    setLoggedOutHandler(() => {
      setLoggedIn(false)
      setNotice('Your session has ended. Please log in again.')
    })
  }, [])

  function handleLoggedIn() {
    setNotice(null)
    setLoggedIn(true)
  }

  return (
    <main>
      <h1>Todo App</h1>
      {loggedIn ? (
        <TodoPage onLoggedOut={() => setLoggedIn(false)} />
      ) : (
        <AuthForm notice={notice} onLoggedIn={handleLoggedIn} />
      )}
    </main>
  )
}
