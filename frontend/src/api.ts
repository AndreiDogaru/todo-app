// Talks to the FastAPI app. Every call goes through the Vite proxy (see vite.config.ts).

export type Tokens = {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
}

export type User = {
  id: string
  email: string
}

export type Todo = {
  id: string
  name: string
  done: boolean
  position: number
  // A day such as "2026-12-24", or null when there is none.
  due_date: string | null
  // In alphabetical order, ignoring case.
  tags: Tag[]
  created_at: string
}

export type Tag = {
  id: string
  name: string
}

export type Filter = 'all' | 'open' | 'done' | 'overdue' | 'today'

/** Today's date where the browser is, as "2026-12-24". The API doesn't know the time zone. */
export function today(): string {
  const now = new Date()
  // Not toISOString(), which gives the date in UTC and can be a day off.
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

type ErrorBody = {
  detail?: string | { msg: string }[]
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// localStorage is fine for a testing tool; a real app would keep tokens in HttpOnly cookies.
const TOKENS_KEY = 'todo-app-tokens'

export function loadTokens(): Tokens | null {
  const saved = localStorage.getItem(TOKENS_KEY)
  return saved ? (JSON.parse(saved) as Tokens) : null
}

function saveTokens(tokens: Tokens | null): void {
  if (tokens) {
    localStorage.setItem(TOKENS_KEY, JSON.stringify(tokens))
  } else {
    localStorage.removeItem(TOKENS_KEY)
  }
}

let onLoggedOut = () => {}

/** Called when the tokens can't be refreshed, so the page can show the login form. */
export function setLoggedOutHandler(handler: () => void): void {
  onLoggedOut = handler
}

/** The message to show for anything a call threw. */
export function errorText(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as ErrorBody
    if (typeof body.detail === 'string') return body.detail
    // FastAPI's 422 validation errors are a list, one entry per problem.
    if (Array.isArray(body.detail)) return body.detail.map((d) => d.msg).join('; ')
  } catch {
    // Not JSON, for example when the API isn't running and the proxy answers.
  }
  return `${response.status} ${response.statusText}`.trim()
}

async function refresh(): Promise<boolean> {
  const tokens = loadTokens()
  if (!tokens) return false
  const response = await fetch('/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: tokens.refresh_token }),
  })
  if (!response.ok) return false
  saveTokens((await response.json()) as Tokens)
  return true
}

// Each refresh token works only once, and reusing one cancels the login. So when
// several requests get a 401 at the same time, they all wait for this one refresh.
let refreshing: Promise<boolean> | null = null

function refreshOnce(): Promise<boolean> {
  refreshing ??= refresh().finally(() => {
    refreshing = null
  })
  return refreshing
}

function withBearer(init: RequestInit, accessToken: string | undefined): RequestInit {
  const headers = new Headers(init.headers)
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  return { ...init, headers }
}

/** Sends the request with the access token; on a 401, refreshes once and retries once. */
async function fetchWithAuth(path: string, init: RequestInit): Promise<Response> {
  const sentToken = loadTokens()?.access_token
  const response = await fetch(path, withBearer(init, sentToken))
  if (response.status !== 401 || !sentToken) return response

  // Another request may have refreshed while this one was on its way.
  const currentToken = loadTokens()?.access_token
  const refreshed = currentToken !== sentToken || (await refreshOnce())
  if (!refreshed || !loadTokens()) {
    saveTokens(null)
    onLoggedOut()
    return response
  }
  return fetch(path, withBearer(init, loadTokens()?.access_token))
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const init: RequestInit = { method }
  if (body !== undefined) {
    init.headers = { 'Content-Type': 'application/json' }
    init.body = JSON.stringify(body)
  }
  const response = await fetchWithAuth(path, init)
  if (!response.ok) throw new ApiError(response.status, await readError(response))
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

// Auth

export async function signUp(email: string, password: string): Promise<void> {
  const response = await fetch('/auth/signup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  if (!response.ok) throw new ApiError(response.status, await readError(response))
}

export async function logIn(email: string, password: string): Promise<void> {
  // The login route follows OAuth2, which sends form data and calls the email "username".
  const response = await fetch('/auth/login', {
    method: 'POST',
    body: new URLSearchParams({ username: email, password }),
  })
  if (!response.ok) throw new ApiError(response.status, await readError(response))
  saveTokens((await response.json()) as Tokens)
}

export async function logOut(): Promise<void> {
  const tokens = loadTokens()
  try {
    if (tokens) {
      await request<void>('POST', '/auth/logout', { refresh_token: tokens.refresh_token })
    }
  } finally {
    saveTokens(null)
  }
}

export function getMe(): Promise<User> {
  return request('GET', '/auth/me')
}

// Todos

const FILTER_QUERIES: Record<Filter, () => Record<string, string>> = {
  all: () => ({}),
  open: () => ({ done: 'false' }),
  done: () => ({ done: 'true' }),
  // Overdue means due before today and not done yet.
  overdue: () => ({ done: 'false', due_before: today() }),
  today: () => ({ due_on: today() }),
}

export function listTodos(filter: Filter, tagId: string | null): Promise<Todo[]> {
  const params = { ...FILTER_QUERIES[filter](), ...(tagId ? { tag: tagId } : {}) }
  const query = new URLSearchParams(params).toString()
  return request('GET', query ? `/todos?${query}` : '/todos')
}

export function createTodo(name: string, dueDate: string | null): Promise<{ id: string }> {
  return request('POST', '/todos', dueDate ? { name, due_date: dueDate } : { name })
}

export function setTodoDueDate(id: string, dueDate: string | null): Promise<Todo> {
  return request('PUT', `/todos/${id}/due-date`, { due_date: dueDate })
}

export function renameTodo(id: string, name: string): Promise<Todo> {
  return request('PUT', `/todos/${id}`, { name })
}

export function setTodoDone(id: string, done: boolean): Promise<Todo> {
  return request('PUT', `/todos/${id}/done`, { done })
}

export function moveTodo(id: string, position: number): Promise<Todo> {
  return request('PUT', `/todos/${id}/position`, { position })
}

export function deleteTodo(id: string): Promise<void> {
  return request('DELETE', `/todos/${id}`)
}

export function setTodoTags(id: string, tagIds: string[]): Promise<Todo> {
  return request('PUT', `/todos/${id}/tags`, { tag_ids: tagIds })
}

// Tags

export function listTags(): Promise<Tag[]> {
  return request('GET', '/tags')
}

export function createTag(name: string): Promise<{ id: string }> {
  return request('POST', '/tags', { name })
}

export function renameTag(id: string, name: string): Promise<Tag> {
  return request('PUT', `/tags/${id}`, { name })
}

export function deleteTag(id: string): Promise<void> {
  return request('DELETE', `/tags/${id}`)
}
