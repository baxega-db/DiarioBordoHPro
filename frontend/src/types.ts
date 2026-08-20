export type Role = {
  code: string
  name: string
}

export type User = {
  id: number
  name: string
  email: string
  is_active: boolean
  must_change_password: boolean
  last_login_at: string | null
  roles: Role[]
  assigned_clients: AssignmentSummary[]
  assigned_projects: AssignmentSummary[]
}

export type AssignmentSummary = { id: number; name: string }

export type Tokens = {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export type ClientContact = { id: number; name: string; position: string | null; email: string | null; phone: string | null; is_primary: boolean; is_active: boolean }
export type Client = {
  id: number; name: string; trade_name: string | null; document: string | null; email: string | null; phone: string | null
  website: string | null; postal_code: string | null; address: string | null; address_number: string | null
  complement: string | null; district: string | null; city: string | null; state: string | null; notes: string | null
  is_active: boolean; contacts: ClientContact[]; project_count: number; open_task_count: number
}
export type Project = {
  id: number; client_id: number; coordinator_id: number | null; internal_code: string | null; name: string
  description: string | null; status: string; start_date: string | null; expected_end_date: string | null
  actual_end_date: string | null; notes: string | null; is_active: boolean
  client: Pick<Client, 'id' | 'name' | 'trade_name' | 'document'>; coordinator: UserSummary | null
  task_count: number; open_task_count: number; completion_percentage: number
}
export type UserSummary = { id: number; name: string; email: string }
export type TaskStep = { id: number; title: string; position: number; is_completed: boolean; completed_at: string | null }
export type TaskComment = { id: number; content: string; created_at: string; user: UserSummary }
export type TaskAttachment = { id: number; original_name: string; content_type: string | null; size_bytes: number; created_at: string; uploaded_by: UserSummary }
export type Task = {
  id: number; project_id: number; title: string; description: string | null; status: string; priority: string
  due_date: string | null; completion_percentage: number; completed_at: string | null; created_at: string; updated_at: string
  project: Project; responsible: UserSummary | null; participants: UserSummary[]; steps: TaskStep[]
  comments: TaskComment[]; attachments: TaskAttachment[]
}
export type DiaryActivity = { id: number; title: string; description: string | null; position: number }
export type DiaryTask = {
  id: number; title: string; status: string; priority: string; due_date: string | null
  completion_percentage: number; responsible: UserSummary | null
}
export type Diary = {
  id: number; code: string; project_id: number; service_date: string; service_type: string
  start_time: string | null; end_time: string | null; location: string | null; summary: string | null
  next_steps: string | null; status: string; finalized_at: string | null; created_at: string; updated_at: string
  project: Project; created_by: UserSummary; participants: UserSummary[]; related_tasks: DiaryTask[]; activities: DiaryActivity[]
}
