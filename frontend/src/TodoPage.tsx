import { useEffect, useState, type FormEvent } from 'react'
import {
  createTodo,
  deleteTodo,
  errorText,
  getMe,
  listTodos,
  logOut,
  moveTodo,
  renameTodo,
  setTodoDone,
  setTodoDueDate,
  type Filter,
  type Todo,
} from './api'
import { ErrorMessage } from './ErrorMessage'
import { TodoRow } from './TodoRow'

const FILTERS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'open', label: 'Open' },
  { value: 'done', label: 'Done' },
  { value: 'overdue', label: 'Overdue' },
  { value: 'today', label: 'Due today' },
]

export function TodoPage({ onLoggedOut }: { onLoggedOut: () => void }) {
  const [email, setEmail] = useState<string | null>(null)
  const [todos, setTodos] = useState<Todo[]>([])
  const [filter, setFilter] = useState<Filter>('all')
  const [newName, setNewName] = useState('')
  const [newDueDate, setNewDueDate] = useState('')
  const [error, setError] = useState<string | null>(null)
  // Bumped after every change, so the list is read again from the API.
  const [version, setVersion] = useState(0)

  useEffect(() => {
    getMe()
      .then((user) => setEmail(user.email))
      .catch((e: unknown) => setError(errorText(e)))
  }, [])

  useEffect(() => {
    let stale = false
    listTodos(filter)
      .then((list) => !stale && setTodos(list))
      .catch((e: unknown) => !stale && setError(errorText(e)))
    return () => {
      stale = true
    }
  }, [filter, version])

  /** Runs a change, shows its error if any, then reloads the list. Returns whether it worked. */
  async function change(action: () => Promise<unknown>): Promise<boolean> {
    setError(null)
    let ok = true
    try {
      await action()
    } catch (e) {
      setError(errorText(e))
      ok = false
    }
    setVersion((v) => v + 1)
    return ok
  }

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (await change(() => createTodo(newName, newDueDate || null))) {
      setNewName('')
      setNewDueDate('')
    }
  }

  async function handleLogOut() {
    try {
      await logOut()
    } finally {
      onLoggedOut()
    }
  }

  return (
    <>
      <header className="row">
        <span>
          Logged in as <strong>{email ?? '…'}</strong>
        </span>
        <button className="secondary" onClick={handleLogOut}>
          Log out
        </button>
      </header>

      <form className="row" onSubmit={add}>
        <input
          aria-label="New todo"
          placeholder="What needs doing?"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
        />
        <input
          type="date"
          aria-label="Due date"
          className="date"
          value={newDueDate}
          onChange={(e) => setNewDueDate(e.target.value)}
        />
        <button type="submit">Add</button>
      </form>

      <div className="row filters" role="group" aria-label="Filter">
        {FILTERS.map(({ value, label }) => (
          <button
            key={value}
            className={value === filter ? 'active' : 'secondary'}
            aria-pressed={value === filter}
            onClick={() => setFilter(value)}
          >
            {label}
          </button>
        ))}
      </div>

      <ErrorMessage error={error} />

      {todos.length === 0 ? (
        <p className="empty">No todos here.</p>
      ) : (
        <ul className="todos">
          {todos.map((todo, index) => (
            <TodoRow
              key={todo.id}
              todo={todo}
              // Only the full list knows which todo is last overall.
              isLast={filter === 'all' && index === todos.length - 1}
              onToggle={() => change(() => setTodoDone(todo.id, !todo.done))}
              onRename={(name) => change(() => renameTodo(todo.id, name))}
              onSetDueDate={(dueDate) => change(() => setTodoDueDate(todo.id, dueDate))}
              onMove={(position) => change(() => moveTodo(todo.id, position))}
              onDelete={() => change(() => deleteTodo(todo.id))}
            />
          ))}
        </ul>
      )}
    </>
  )
}
