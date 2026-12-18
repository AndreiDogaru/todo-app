import { useEffect, useRef, useState, type FormEvent } from 'react'
import { today, type Tag, type Todo } from './api'

type Props = {
  todo: Todo
  isLast: boolean
  allTags: Tag[]
  onToggle: () => void
  onRename: (name: string) => Promise<boolean>
  onSetDueDate: (dueDate: string | null) => void
  onSetTags: (tagIds: string[]) => void
  onMove: (position: number) => void
  onDelete: () => void
}

export function TodoRow({
  todo,
  isLast,
  allTags,
  onToggle,
  onRename,
  onSetDueDate,
  onSetTags,
  onMove,
  onDelete,
}: Props) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(todo.name)
  // Saved when the field loses focus, so typing a date doesn't send one request per digit.
  const [dueDraft, setDueDraft] = useState(todo.due_date ?? '')
  const overdue = !todo.done && todo.due_date !== null && todo.due_date < today()

  function saveDueDate() {
    if (dueDraft !== (todo.due_date ?? '')) onSetDueDate(dueDraft || null)
  }

  const tagIds = todo.tags.map((tag) => tag.id)
  const picker = useRef<HTMLDetailsElement>(null)

  // Close the tag picker when you click anywhere outside it.
  useEffect(() => {
    function closeIfOutside(event: MouseEvent) {
      const details = picker.current
      if (details?.open && !details.contains(event.target as Node)) details.open = false
    }
    document.addEventListener('mousedown', closeIfOutside)
    return () => document.removeEventListener('mousedown', closeIfOutside)
  }, [])

  function toggleTag(id: string) {
    onSetTags(tagIds.includes(id) ? tagIds.filter((t) => t !== id) : [...tagIds, id])
  }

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
      <input
        type="date"
        aria-label="Due date"
        className={overdue ? 'date overdue' : 'date'}
        title={overdue ? 'Overdue' : undefined}
        value={dueDraft}
        onChange={(e) => setDueDraft(e.target.value)}
        onBlur={saveDueDate}
        onKeyDown={(e) => e.key === 'Enter' && saveDueDate()}
      />
      {todo.tags.length > 0 && (
        <span className="tags">
          {todo.tags.map((tag) => (
            <span key={tag.id} className="tag">
              #{tag.name}
            </span>
          ))}
        </span>
      )}
      <span className="actions">
        {allTags.length > 0 && (
          <details className="tag-picker" ref={picker}>
            <summary className="secondary">Tags</summary>
            <div className="tag-picker-list">
              {allTags.map((tag) => (
                <label key={tag.id}>
                  <input
                    type="checkbox"
                    checked={tagIds.includes(tag.id)}
                    onChange={() => toggleTag(tag.id)}
                  />
                  {tag.name}
                </label>
              ))}
            </div>
          </details>
        )}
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
