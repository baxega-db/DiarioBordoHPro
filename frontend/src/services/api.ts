import type { Client, ClientContact, Diary, Project, Task, TaskComment, TaskStep, Tokens, User, UserSummary } from '../types'

const API_URL = import.meta.env.VITE_API_URL || '/api/v1'
const TOKEN_KEY = 'diario_bordo_tokens'

export function getTokens(): Tokens | null {
  const stored = localStorage.getItem(TOKEN_KEY)
  if (!stored) return null
  try {
    return JSON.parse(stored) as Tokens
  } catch {
    localStorage.removeItem(TOKEN_KEY)
    return null
  }
}

function storeTokens(tokens: Tokens | null) {
  if (tokens) localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens))
  else localStorage.removeItem(TOKEN_KEY)
}

async function parseError(response: Response): Promise<string> {
  try {
    const payload = await response.json()
    if (Array.isArray(payload.detail)) {
      return payload.detail.map((item: { msg?: string }) => item.msg || 'Campo inválido').join(' ')
    }
    return typeof payload.detail === 'string' ? payload.detail : 'Não foi possível concluir a operação.'
  } catch {
    return 'Não foi possível conectar ao servidor.'
  }
}

async function requestJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await apiFetch(path, init)
  if (!response.ok) throw new Error(await parseError(response))
  return response.json() as Promise<T>
}

export async function login(email: string, password: string): Promise<Tokens> {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  if (!response.ok) throw new Error(await parseError(response))
  const tokens = (await response.json()) as Tokens
  storeTokens(tokens)
  return tokens
}

export async function requestPasswordReset(email: string): Promise<string> {
  const response = await fetch(`${API_URL}/auth/password-reset/request`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  })
  if (!response.ok) throw new Error(await parseError(response))
  const payload = (await response.json()) as { message: string }
  return payload.message
}

async function refreshTokens(tokens: Tokens): Promise<Tokens> {
  const response = await fetch(`${API_URL}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: tokens.refresh_token }),
  })
  if (!response.ok) {
    storeTokens(null)
    throw new Error('Sua sessão expirou. Entre novamente.')
  }
  const renewed = (await response.json()) as Tokens
  storeTokens(renewed)
  return renewed
}

export async function apiFetch(path: string, init: RequestInit = {}, allowRefresh = true): Promise<Response> {
  const tokens = getTokens()
  const headers = new Headers(init.headers)
  if (tokens) headers.set('Authorization', `Bearer ${tokens.access_token}`)
  const isFormData = typeof FormData !== 'undefined' && init.body instanceof FormData
  if (init.body && !isFormData && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const response = await fetch(`${API_URL}${path}`, { ...init, headers })
  if (response.status === 401 && tokens && allowRefresh) {
    const renewed = await refreshTokens(tokens)
    headers.set('Authorization', `Bearer ${renewed.access_token}`)
    return fetch(`${API_URL}${path}`, { ...init, headers })
  }
  return response
}

export async function currentUser(): Promise<User> {
  const response = await apiFetch('/auth/me')
  if (!response.ok) throw new Error(await parseError(response))
  return response.json()
}

export async function logout() {
  const tokens = getTokens()
  if (tokens) {
    await fetch(`${API_URL}/auth/logout`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    }).catch(() => undefined)
  }
  storeTokens(null)
}

export const listTasks = () => requestJson<Task[]>('/tasks')
export const listClients = () => requestJson<Client[]>('/clients')
export const listProjects = () => requestJson<Project[]>('/projects')
export const listUserOptions = () => requestJson<UserSummary[]>('/users/options')
export const listUsers = () => requestJson<User[]>('/users')
export const listDiaries = () => requestJson<Diary[]>('/diaries')

export type UserPayload = {
  name: string; email: string; password?: string; role_codes: ('administrador' | 'implantador')[]
  client_ids: number[]; project_ids: number[]; is_active?: boolean
}
export const createUser = (payload: UserPayload & { password: string }) => requestJson<User>('/users', { method: 'POST', body: JSON.stringify(payload) })
export const updateUser = (userId: number, payload: Partial<UserPayload>) => requestJson<User>(`/users/${userId}`, { method: 'PATCH', body: JSON.stringify(payload) })

export type ClientPayload = Omit<Client, 'id' | 'is_active' | 'contacts' | 'project_count' | 'open_task_count'>
export const createClient = (payload: string | Partial<ClientPayload>) => requestJson<Client>('/clients', {
  method: 'POST', body: JSON.stringify(typeof payload === 'string' ? { name: payload } : payload),
})
export const updateClient = (clientId: number, payload: Partial<ClientPayload> & { is_active?: boolean }) => requestJson<Client>(`/clients/${clientId}`, { method: 'PATCH', body: JSON.stringify(payload) })
export async function deactivateClient(clientId: number) {
  const response = await apiFetch(`/clients/${clientId}`, { method: 'DELETE' }); if (!response.ok) throw new Error(await parseError(response))
}
export const createClientContact = (clientId: number, payload: Partial<ClientContact>) => requestJson<ClientContact>(`/clients/${clientId}/contacts`, { method: 'POST', body: JSON.stringify(payload) })
export const updateClientContact = (clientId: number, contactId: number, payload: Partial<ClientContact>) => requestJson<ClientContact>(`/clients/${clientId}/contacts/${contactId}`, { method: 'PATCH', body: JSON.stringify(payload) })
export async function deactivateClientContact(clientId: number, contactId: number) {
  const response = await apiFetch(`/clients/${clientId}/contacts/${contactId}`, { method: 'DELETE' }); if (!response.ok) throw new Error(await parseError(response))
}

export type ProjectPayload = {
  client_id: number; coordinator_id?: number | null; internal_code?: string | null; name: string; description?: string | null
  status?: string; start_date?: string | null; expected_end_date?: string | null; actual_end_date?: string | null; notes?: string | null
}
export function createProject(clientId: number, name: string): Promise<Project>
export function createProject(payload: ProjectPayload): Promise<Project>
export function createProject(clientOrPayload: number | ProjectPayload, name?: string) {
  const payload = typeof clientOrPayload === 'number' ? { client_id: clientOrPayload, name: name || '' } : clientOrPayload
  return requestJson<Project>('/projects', { method: 'POST', body: JSON.stringify(payload) })
}
export const updateProject = (projectId: number, payload: Partial<ProjectPayload> & { is_active?: boolean }) => requestJson<Project>(`/projects/${projectId}`, { method: 'PATCH', body: JSON.stringify(payload) })
export async function deactivateProject(projectId: number) {
  const response = await apiFetch(`/projects/${projectId}`, { method: 'DELETE' }); if (!response.ok) throw new Error(await parseError(response))
}

export type NewTask = {
  project_id: number; title: string; description: string | null; responsible_id: number | null
  participant_ids: number[]; priority: string; due_date: string | null; steps: { title: string }[]
}

export const createTask = (payload: NewTask) => requestJson<Task>('/tasks', { method: 'POST', body: JSON.stringify(payload) })
export const updateTask = (taskId: number, payload: Record<string, unknown>) => requestJson<Task>(`/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify(payload) })
export const addTaskStep = (taskId: number, title: string) => requestJson<TaskStep>(`/tasks/${taskId}/steps`, { method: 'POST', body: JSON.stringify({ title }) })
export const updateTaskStep = (taskId: number, stepId: number, isCompleted: boolean) => requestJson<TaskStep>(`/tasks/${taskId}/steps/${stepId}`, { method: 'PATCH', body: JSON.stringify({ is_completed: isCompleted }) })
export const addTaskComment = (taskId: number, content: string) => requestJson<TaskComment>(`/tasks/${taskId}/comments`, { method: 'POST', body: JSON.stringify({ content }) })

export async function uploadTaskAttachment(taskId: number, file: File): Promise<void> {
  const data = new FormData()
  data.append('file', file)
  const response = await apiFetch(`/tasks/${taskId}/attachments`, { method: 'POST', body: data })
  if (!response.ok) throw new Error(await parseError(response))
}

export async function downloadTaskAttachment(taskId: number, attachmentId: number, filename: string): Promise<void> {
  const response = await apiFetch(`/tasks/${taskId}/attachments/${attachmentId}`)
  if (!response.ok) throw new Error(await parseError(response))
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export type DiaryPayload = {
  project_id: number; service_date: string; service_type: string; start_time: string | null; end_time: string | null
  location: string | null; summary: string | null; next_steps: string | null; participant_ids: number[]
  task_ids: number[]; activities: { title: string; description?: string | null }[]
}
export const createDiary = (payload: DiaryPayload) => requestJson<Diary>('/diaries', { method: 'POST', body: JSON.stringify(payload) })
export const updateDiary = (diaryId: number, payload: Partial<DiaryPayload>) => requestJson<Diary>(`/diaries/${diaryId}`, { method: 'PATCH', body: JSON.stringify(payload) })
export const finalizeDiary = (diaryId: number) => requestJson<Diary>(`/diaries/${diaryId}/finalize`, { method: 'POST' })
export const reopenDiary = (diaryId: number) => requestJson<Diary>(`/diaries/${diaryId}/reopen`, { method: 'POST' })
