import { useState, type FormEvent } from 'react'
import type { Tag } from './api'

type Props = {
  tags: Tag[]
  selected: string | null
  onSelect: (id: string | null) => void
  onCreate: (name: string) => Promise<boolean>
  onRename: (id: string, name: string) => void
  onDelete: (id: string) => void
}

/** Your tags: click one to show only its todos, and add, rename or delete them. */
export function TagBar({ tags, selected, onSelect, onCreate, onRename, onDelete }: Props) {
  const [newName, setNewName] = useState('')

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (await onCreate(newName)) setNewName('')
  }

  function rename(tag: Tag) {
    const name = window.prompt(`Rename the tag "${tag.name}" to:`, tag.name)
    if (name !== null && name !== tag.name) onRename(tag.id, name)
  }

  function remove(tag: Tag) {
    if (window.confirm(`Delete the tag "${tag.name}"? It will be taken off every todo.`)) {
      onDelete(tag.id)
    }
  }

  return (
    <section className="row tag-bar" aria-label="Tags">
      <button
        className={selected === null ? 'active' : 'secondary'}
        aria-pressed={selected === null}
        onClick={() => onSelect(null)}
      >
        Any tag
      </button>
      {tags.map((tag) => (
        <span key={tag.id} className="tag-group">
          <button
            className={tag.id === selected ? 'active' : 'secondary'}
            aria-pressed={tag.id === selected}
            onClick={() => onSelect(tag.id)}
          >
            #{tag.name}
          </button>
          <button
            className="secondary small"
            aria-label={`Rename tag ${tag.name}`}
            onClick={() => rename(tag)}
          >
            ✎
          </button>
          <button
            className="danger small"
            aria-label={`Delete tag ${tag.name}`}
            onClick={() => remove(tag)}
          >
            ×
          </button>
        </span>
      ))}
      <form className="row" onSubmit={add}>
        <input
          aria-label="New tag"
          placeholder="New tag"
          className="tag-input"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
        />
        <button type="submit" className="secondary">
          Add tag
        </button>
      </form>
    </section>
  )
}
