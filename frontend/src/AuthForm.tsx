import { useState, type FormEvent } from 'react'
import { errorText, logIn, signUp } from './api'
import { ErrorMessage } from './ErrorMessage'

type Props = {
  notice: string | null
  onLoggedIn: () => void
}

export function AuthForm({ notice, onLoggedIn }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    // Which button was pressed: "Log in" or "Sign up".
    const submitter = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null
    const isSignUp = submitter?.value === 'signup'
    setError(null)
    setBusy(true)
    try {
      if (isSignUp) await signUp(email, password)
      await logIn(email, password)
      onLoggedIn()
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>Log in or sign up</h2>
      {notice && <p className="notice">{notice}</p>}
      <label>
        Email
        <input
          type="email"
          autoComplete="username"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </label>
      <label>
        Password
        <input
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
      </label>
      <ErrorMessage error={error} />
      <div className="row">
        <button type="submit" value="login" disabled={busy}>
          Log in
        </button>
        <button type="submit" value="signup" className="secondary" disabled={busy}>
          Sign up
        </button>
      </div>
    </form>
  )
}
