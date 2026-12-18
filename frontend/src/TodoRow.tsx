import { useState, type FormEvent } from 'react'
import type { Todo } from './api'

type Props = {
  todo: Todo
  isLast: boolean
  onToggle: () => void
  onRename: (name: string) => Promise<boolean>
  onMove: (position: number) => void
  onDelete: () => void
}

export function TodoRow({ todo, isLast, onToggle, onRename, onMove, onDelete }: Props) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(todo.name)

  function startEditing() {
    setDraft(todo.name)
    setEditing(true)
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (await onRename(draft)) setEditing(false)
  }

  return (
    <li className={todo.done ? 'todo done' : 'todo'}>
      <span className="position">{todo.position}</span>
      <input
        type="checkbox"
        aria-label={todo.done ? 'Mark as open' : 'Mark as done'}
        checked={todo.done}
        onChange={onToggle}
      />
      {editing ? (
        <form className="row grow" onSubmit={save}>
          <input
            aria-label="Name"
            autoFocus
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => e.key === 'Escape' && setEditing(false)}
          />
          <button type="submit">Save</button>
          <button type="button" className="secondary" onClick={() => setEditing(false)}>
            Cancel
          </button>
        </form>
      ) : (
        <span className="name grow" onDoubleClick={startEditing}>
          {todo.name}
        </span>
      )}
      <span className="actions">
        {!editing && (
          <button className="secondary" onClick={startEditing}>
            Rename
          </button>
        )}
        <button
          className="secondary"
          aria-label="Move up"
          disabled={todo.position === 1}
          onClick={() => onMove(todo.position - 1)}
        >
          ↑
        </button>
        <button
          className="secondary"
          aria-label="Move down"
          disabled={isLast}
          onClick={() => onMove(todo.position + 1)}
        >
          ↓
        </button>
        <button className="danger" onClick={onDelete}>
          Delete
        </button>
      </span>
    </li>
  )
}
