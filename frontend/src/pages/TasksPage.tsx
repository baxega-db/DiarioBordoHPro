import { FormEvent, useEffect, useMemo, useState } from 'react'
import { AlertCircle, Calendar, Check, ChevronRight, CircleDot, Download, FileText, Filter, MessageSquare, Paperclip, Plus, Search, UserRound, X } from 'lucide-react'
import {
  addTaskComment, addTaskStep, createClient, createProject, createTask, downloadTaskAttachment, listClients, listProjects,
  listTasks, listUserOptions, updateTask, updateTaskStep, uploadTaskAttachment,
} from '../services/api'
import type { Client, Project, Task, UserSummary } from '../types'

const statusLabels: Record<string, string> = {
  aberta: 'Aberta', em_andamento: 'Em andamento', aguardando: 'Aguardando', bloqueada: 'Bloqueada', concluida: 'Concluída', cancelada: 'Cancelada',
}
const priorityLabels: Record<string, string> = { baixa: 'Baixa', media: 'Média', alta: 'Alta', critica: 'Crítica' }

const emptyForm = {
  title: '', description: '', clientId: '', projectId: '', newClient: '', newProject: '', responsibleId: '',
  priority: 'media', dueDate: '', steps: '',
}

export function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [users, setUsers] = useState<UserSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('ativas')
  const [creating, setCreating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [newStep, setNewStep] = useState('')
  const [newComment, setNewComment] = useState('')

  async function loadAll() {
    setLoading(true)
    setError('')
    try {
      const [taskData, clientData, projectData, userData] = await Promise.all([listTasks(), listClients(), listProjects(), listUserOptions()])
      setTasks(taskData); setClients(clientData); setProjects(projectData); setUsers(userData)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Não foi possível carregar as tarefas.')
    } finally { setLoading(false) }
  }

  useEffect(() => { void loadAll() }, [])
  const selected = tasks.find((task) => task.id === selectedId) || null
  const filteredProjects = form.clientId === '__new__' ? [] : projects.filter((project) => !form.clientId || project.client_id === Number(form.clientId))
  const filteredTasks = useMemo(() => tasks.filter((task) => {
    const term = search.toLocaleLowerCase('pt-BR')
    const matchesText = !term || `${task.title} ${task.project.name} ${task.project.client.name} ${task.responsible?.name || ''}`.toLocaleLowerCase('pt-BR').includes(term)
    const matchesStatus = statusFilter === 'todas' || (statusFilter === 'ativas' ? !['concluida', 'cancelada'].includes(task.status) : task.status === statusFilter)
    return matchesText && matchesStatus
  }), [tasks, search, statusFilter])

  async function reloadTasks(selectId?: number) {
    const data = await listTasks()
    setTasks(data)
    if (selectId) setSelectedId(selectId)
  }

  async function handleCreate(event: FormEvent) {
    event.preventDefault(); setSaving(true); setError('')
    try {
      let clientId = Number(form.clientId)
      if (form.clientId === '__new__' || !clientId) clientId = (await createClient(form.newClient.trim())).id
      let projectId = Number(form.projectId)
      if (form.projectId === '__new__' || !projectId) projectId = (await createProject(clientId, form.newProject.trim())).id
      const task = await createTask({
        project_id: projectId, title: form.title.trim(), description: form.description.trim() || null,
        responsible_id: form.responsibleId ? Number(form.responsibleId) : null, participant_ids: [], priority: form.priority,
        due_date: form.dueDate || null, steps: form.steps.split('\n').map((title) => title.trim()).filter(Boolean).map((title) => ({ title })),
      })
      setCreating(false); setForm(emptyForm); await loadAll(); setSelectedId(task.id)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível criar a tarefa.') }
    finally { setSaving(false) }
  }

  async function changeStatus(task: Task, nextStatus: string) {
    try { const updated = await updateTask(task.id, { status: nextStatus }); setTasks((items) => items.map((item) => item.id === updated.id ? updated : item)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível atualizar a situação.') }
  }

  async function toggleStep(task: Task, stepId: number, checked: boolean) {
    try { await updateTaskStep(task.id, stepId, checked); await reloadTasks(task.id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível atualizar a etapa.') }
  }

  async function handleAddStep(event: FormEvent) {
    event.preventDefault(); if (!selected || !newStep.trim()) return
    try { await addTaskStep(selected.id, newStep.trim()); setNewStep(''); await reloadTasks(selected.id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível adicionar a etapa.') }
  }

  async function handleAddComment(event: FormEvent) {
    event.preventDefault(); if (!selected || !newComment.trim()) return
    try { await addTaskComment(selected.id, newComment.trim()); setNewComment(''); await reloadTasks(selected.id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível registrar o comentário.') }
  }

  async function handleFile(file?: File) {
    if (!selected || !file) return
    try { await uploadTaskAttachment(selected.id, file); await reloadTasks(selected.id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível anexar o arquivo.') }
  }

  async function handleDownload(attachmentId: number, filename: string) {
    if (!selected) return
    try { await downloadTaskAttachment(selected.id, attachmentId, filename) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível baixar o arquivo.') }
  }

  return <>
    <div className="page-heading tasks-heading">
      <div><span className="eyebrow">Acompanhamento</span><h1>Tarefas</h1><p>Organize responsáveis, prazos e o avanço das demandas de implantação.</p></div>
      <button className="primary-button compact" onClick={() => setCreating(true)}><Plus size={18} />Nova tarefa</button>
    </div>

    <section className="task-summary">
      <div><span>Em aberto</span><strong>{tasks.filter((item) => !['concluida', 'cancelada'].includes(item.status)).length}</strong></div>
      <div><span>Sem responsável</span><strong>{tasks.filter((item) => !item.responsible && !['concluida', 'cancelada'].includes(item.status)).length}</strong></div>
      <div><span>Vencidas</span><strong>{tasks.filter((item) => item.due_date && item.due_date < new Date().toISOString().slice(0, 10) && !['concluida', 'cancelada'].includes(item.status)).length}</strong></div>
      <div><span>Concluídas</span><strong>{tasks.filter((item) => item.status === 'concluida').length}</strong></div>
    </section>

    <section className="task-workspace panel">
      <div className="task-toolbar">
        <label className="task-search"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar tarefa, cliente, projeto ou responsável" /></label>
        <label className="task-filter"><Filter size={16} /><select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="ativas">Tarefas ativas</option><option value="todas">Todas</option>{Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      </div>
      {error && <div className="form-error task-error"><AlertCircle size={17} />{error}</div>}
      {loading ? <div className="tasks-loading"><div className="spinner" />Carregando tarefas...</div> : filteredTasks.length === 0 ?
        <div className="empty-state"><div className="empty-icon"><CircleDot size={25} /></div><h3>Nenhuma tarefa encontrada</h3><p>Crie a primeira tarefa ou altere os filtros utilizados.</p><button className="secondary-button" onClick={() => setCreating(true)}><Plus size={17} />Criar tarefa</button></div> :
        <div className="task-list">{filteredTasks.map((task) => <button className="task-row" key={task.id} onClick={() => setSelectedId(task.id)}>
          <span className={`priority-dot ${task.priority}`} title={`Prioridade ${priorityLabels[task.priority]}`} />
          <span className="task-main"><strong>{task.title}</strong><small>{task.project.client.name} · {task.project.name}</small></span>
          <span className="task-owner"><UserRound size={15} />{task.responsible?.name || 'Aguardando atribuição'}</span>
          <span className="task-date"><Calendar size={15} />{task.due_date ? new Date(`${task.due_date}T12:00:00`).toLocaleDateString('pt-BR') : 'Sem prazo'}</span>
          <span className="progress-compact"><span><i style={{ width: `${task.completion_percentage}%` }} /></span><small>{task.completion_percentage}%</small></span>
          <span className={`status-badge ${task.status}`}>{statusLabels[task.status]}</span><ChevronRight size={17} />
        </button>)}</div>}
    </section>

    {creating && <div className="modal-backdrop" onMouseDown={() => setCreating(false)}><form className="task-modal" onSubmit={handleCreate} onMouseDown={(event) => event.stopPropagation()}>
      <div className="modal-heading"><div><span className="eyebrow">Nova demanda</span><h2>Criar tarefa</h2></div><button type="button" className="icon-button" onClick={() => setCreating(false)}><X size={20} /></button></div>
      <div className="form-grid">
        <label className="full">Título<input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Ex.: Validar parametrização fiscal" required minLength={3} /></label>
        <label>Cliente<select value={form.clientId} onChange={(e) => setForm({ ...form, clientId: e.target.value, projectId: '' })} required><option value="">Selecione</option>{clients.map((client) => <option key={client.id} value={client.id}>{client.name}</option>)}<option value="__new__">+ Novo cliente</option></select></label>
        {form.clientId === '__new__' && <label>Nome do novo cliente<input value={form.newClient} onChange={(e) => setForm({ ...form, newClient: e.target.value })} required /></label>}
        <label>Projeto<select value={form.projectId} onChange={(e) => setForm({ ...form, projectId: e.target.value })} required><option value="">Selecione</option>{filteredProjects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}<option value="__new__">+ Novo projeto</option></select></label>
        {form.projectId === '__new__' && <label>Nome do novo projeto<input value={form.newProject} onChange={(e) => setForm({ ...form, newProject: e.target.value })} required /></label>}
        <label>Responsável<select value={form.responsibleId} onChange={(e) => setForm({ ...form, responsibleId: e.target.value })}><option value="">Aguardando atribuição</option>{users.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <label>Prioridade<select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}><option value="baixa">Baixa</option><option value="media">Média</option><option value="alta">Alta</option><option value="critica">Crítica</option></select></label>
        <label>Prazo<input type="date" value={form.dueDate} onChange={(e) => setForm({ ...form, dueDate: e.target.value })} /></label>
        <label className="full">Descrição<textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} rows={3} placeholder="Contexto, resultado esperado e observações" /></label>
        <label className="full">Etapas iniciais <small>Uma por linha</small><textarea value={form.steps} onChange={(e) => setForm({ ...form, steps: e.target.value })} rows={3} placeholder={'Levantar informações\nConfigurar ambiente\nValidar com o usuário'} /></label>
      </div>
      <div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setCreating(false)}>Cancelar</button><button className="primary-button compact" disabled={saving}>{saving ? 'Salvando...' : 'Criar tarefa'}</button></div>
    </form></div>}

    {selected && <div className="drawer-backdrop" onMouseDown={() => setSelectedId(null)}><aside className="task-drawer" onMouseDown={(event) => event.stopPropagation()}>
      <div className="drawer-heading"><div><span className={`status-badge ${selected.status}`}>{statusLabels[selected.status]}</span><h2>{selected.title}</h2><p>{selected.project.client.name} · {selected.project.name}</p></div><button className="icon-button" onClick={() => setSelectedId(null)}><X size={20} /></button></div>
      <div className="drawer-meta"><label>Situação<select value={selected.status} onChange={(event) => void changeStatus(selected, event.target.value)}>{Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><div><span>Responsável</span><strong>{selected.responsible?.name || 'Aguardando atribuição'}</strong></div><div><span>Prioridade</span><strong>{priorityLabels[selected.priority]}</strong></div><div><span>Prazo</span><strong>{selected.due_date ? new Date(`${selected.due_date}T12:00:00`).toLocaleDateString('pt-BR') : 'Sem prazo'}</strong></div></div>
      <div className="drawer-progress"><div><strong>Progresso</strong><span>{selected.completion_percentage}%</span></div><span><i style={{ width: `${selected.completion_percentage}%` }} /></span></div>
      {selected.description && <section className="drawer-section"><h3>Descrição</h3><p>{selected.description}</p></section>}
      <section className="drawer-section"><h3>Etapas</h3><div className="step-list">{selected.steps.map((step) => <label key={step.id}><input type="checkbox" checked={step.is_completed} onChange={(event) => void toggleStep(selected, step.id, event.target.checked)} /><span>{step.is_completed && <Check size={14} />}{step.title}</span></label>)}</div><form className="inline-add" onSubmit={handleAddStep}><input value={newStep} onChange={(e) => setNewStep(e.target.value)} placeholder="Adicionar uma etapa" /><button><Plus size={17} /></button></form></section>
      <section className="drawer-section"><h3><MessageSquare size={17} />Comentários</h3><div className="comment-list">{selected.comments.map((comment) => <article key={comment.id}><span className="mini-avatar">{comment.user.name.slice(0, 2).toUpperCase()}</span><div><strong>{comment.user.name}</strong><small>{new Date(comment.created_at).toLocaleString('pt-BR')}</small><p>{comment.content}</p></div></article>)}</div><form className="comment-form" onSubmit={handleAddComment}><textarea value={newComment} onChange={(e) => setNewComment(e.target.value)} placeholder="Registrar comentário..." rows={2} /><button className="secondary-button">Comentar</button></form></section>
      <section className="drawer-section"><h3><Paperclip size={17} />Anexos</h3><div className="attachment-list">{selected.attachments.map((file) => <div key={file.id}><FileText size={17} /><span>{file.original_name}</span><small>{Math.ceil(file.size_bytes / 1024)} KB</small><button type="button" title={`Baixar ${file.original_name}`} aria-label={`Baixar ${file.original_name}`} onClick={() => void handleDownload(file.id, file.original_name)}><Download size={16} /></button></div>)}</div><label className="attachment-button"><Paperclip size={16} />Adicionar arquivo<input type="file" onChange={(event) => void handleFile(event.target.files?.[0])} /></label></section>
    </aside></div>}
  </>
}
