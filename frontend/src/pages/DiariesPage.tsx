import { FormEvent, useEffect, useMemo, useState } from 'react'
import { AlertCircle, BookOpenCheck, CheckCircle2, Clock3, FileCheck2, MapPin, Monitor, Pencil, Plus, RotateCcw, Search, UsersRound, X } from 'lucide-react'
import { createDiary, finalizeDiary, listClients, listDiaries, listProjects, listTasks, listUserOptions, reopenDiary, updateDiary } from '../services/api'
import type { Client, Diary, Project, Task, User, UserSummary } from '../types'

const typeLabels: Record<string, string> = {
  presencial: 'Visita presencial', remoto: 'Atendimento remoto', reuniao_interna: 'Reunião interna', treinamento: 'Treinamento de usuários',
}
const taskLabels: Record<string, string> = {
  aberta: 'Aberta', em_andamento: 'Em andamento', aguardando: 'Aguardando', bloqueada: 'Bloqueada', concluida: 'Concluída', cancelada: 'Cancelada',
}
const today = () => new Date().toISOString().slice(0, 10)
const emptyForm = {
  clientId: '', projectId: '', serviceDate: today(), serviceType: 'presencial', startTime: '', endTime: '',
  location: '', summary: '', nextSteps: '', participantIds: [] as number[], taskIds: [] as number[], activities: '',
}

export function DiariesPage({ currentUser }: { currentUser: User }) {
  const [diaries, setDiaries] = useState<Diary[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [tasks, setTasks] = useState<Task[]>([])
  const [users, setUsers] = useState<UserSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('todos')
  const [typeFilter, setTypeFilter] = useState('todos')
  const [editing, setEditing] = useState<Diary | 'new' | null>(null)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [form, setForm] = useState(emptyForm)

  async function loadAll() {
    setLoading(true); setError('')
    try {
      const [diaryData, clientData, projectData, taskData, userData] = await Promise.all([listDiaries(), listClients(), listProjects(), listTasks(), listUserOptions()])
      setDiaries(diaryData); setClients(clientData); setProjects(projectData); setTasks(taskData); setUsers(userData)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível carregar os diários.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void loadAll() }, [])

  const selected = diaries.find((item) => item.id === selectedId) || null
  const filteredProjects = projects.filter((project) => !form.clientId || project.client_id === Number(form.clientId))
  const projectTasks = tasks.filter((task) => task.project_id === Number(form.projectId))
  const canReopen = currentUser.roles.some((role) => ['administrador', 'coordenador'].includes(role.code))
  const filtered = useMemo(() => diaries.filter((diary) => {
    const term = search.toLocaleLowerCase('pt-BR')
    const matchesSearch = !term || `${diary.code} ${diary.project.name} ${diary.project.client.name} ${diary.summary || ''}`.toLocaleLowerCase('pt-BR').includes(term)
    return matchesSearch && (statusFilter === 'todos' || diary.status === statusFilter) && (typeFilter === 'todos' || diary.service_type === typeFilter)
  }), [diaries, search, statusFilter, typeFilter])

  function openForm(diary?: Diary) {
    if (diary) {
      setForm({
        clientId: String(diary.project.client_id), projectId: String(diary.project_id), serviceDate: diary.service_date,
        serviceType: diary.service_type, startTime: diary.start_time?.slice(0, 5) || '', endTime: diary.end_time?.slice(0, 5) || '',
        location: diary.location || '', summary: diary.summary || '', nextSteps: diary.next_steps || '',
        participantIds: diary.participants.map((item) => item.id), taskIds: diary.related_tasks.map((item) => item.id),
        activities: diary.activities.map((item) => item.title).join('\n'),
      }); setEditing(diary)
    } else {
      setForm({ ...emptyForm, serviceDate: today(), participantIds: [currentUser.id] }); setEditing('new')
    }
  }

  function toggleId(field: 'participantIds' | 'taskIds', id: number) {
    setForm((current) => ({ ...current, [field]: current[field].includes(id) ? current[field].filter((item) => item !== id) : [...current[field], id] }))
  }

  async function save(event: FormEvent) {
    event.preventDefault(); setSaving(true); setError('')
    try {
      const payload = {
        project_id: Number(form.projectId), service_date: form.serviceDate, service_type: form.serviceType,
        start_time: form.startTime || null, end_time: form.endTime || null, location: form.location.trim() || null,
        summary: form.summary.trim() || null, next_steps: form.nextSteps.trim() || null, participant_ids: form.participantIds,
        task_ids: form.taskIds, activities: form.activities.split('\n').map((title) => title.trim()).filter(Boolean).map((title) => ({ title })),
      }
      const saved = editing === 'new' ? await createDiary(payload) : await updateDiary(editing!.id, payload)
      setEditing(null); await loadAll(); setSelectedId(saved.id)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível salvar o diário.') }
    finally { setSaving(false) }
  }

  async function finish(diary: Diary) {
    if (!window.confirm('Finalizar este diário? Ele ficará bloqueado para edição.')) return
    try { const updated = await finalizeDiary(diary.id); setDiaries((items) => items.map((item) => item.id === updated.id ? updated : item)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível finalizar o diário.') }
  }

  async function reopen(diary: Diary) {
    if (!window.confirm('Reabrir este diário para edição?')) return
    try { const updated = await reopenDiary(diary.id); setDiaries((items) => items.map((item) => item.id === updated.id ? updated : item)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível reabrir o diário.') }
  }

  return <>
    <div className="page-heading"><div><span className="eyebrow">Registro de atendimentos</span><h1>Diários de bordo</h1><p>Documente o trabalho realizado e as demandas tratadas em cada atendimento.</p></div><button className="primary-button compact" onClick={() => openForm()}><Plus size={18} />Novo diário</button></div>
    <section className="entity-summary diary-summary"><div><BookOpenCheck size={20} /><span>Total registrado</span><strong>{diaries.length}</strong></div><div><Clock3 size={20} /><span>Em rascunho</span><strong>{diaries.filter((item) => item.status === 'rascunho').length}</strong></div><div><CheckCircle2 size={20} /><span>Finalizados</span><strong>{diaries.filter((item) => item.status === 'finalizado').length}</strong></div></section>
    <section className="panel entity-panel"><div className="entity-toolbar diary-toolbar"><label className="task-search"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar diário, cliente, projeto ou resumo" /></label><label className="task-filter"><select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="todos">Todas as situações</option><option value="rascunho">Rascunhos</option><option value="finalizado">Finalizados</option></select></label><label className="task-filter"><select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}><option value="todos">Todos os tipos</option>{Object.entries(typeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label></div>
      {error && <div className="form-error task-error"><AlertCircle size={17} />{error}</div>}
      {loading ? <div className="tasks-loading"><div className="spinner" />Carregando diários...</div> : projects.length === 0 ? <div className="empty-state"><div className="empty-icon"><BookOpenCheck size={26} /></div><h3>Cadastre um projeto primeiro</h3><p>Todo diário deve estar vinculado a um projeto de implantação.</p></div> : filtered.length === 0 ? <div className="empty-state"><div className="empty-icon"><BookOpenCheck size={26} /></div><h3>Nenhum diário encontrado</h3><p>Crie o primeiro registro ou altere os filtros.</p><button className="secondary-button" onClick={() => openForm()}><Plus size={17} />Criar diário</button></div> :
        <div className="diary-list">{filtered.map((diary) => <button key={diary.id} className="diary-row" onClick={() => setSelectedId(diary.id)}><span className="diary-date"><strong>{new Date(`${diary.service_date}T12:00:00`).toLocaleDateString('pt-BR', { day: '2-digit', month: 'short' })}</strong><small>{diary.service_date.slice(0, 4)}</small></span><span className="task-main"><strong>{diary.project.client.trade_name || diary.project.client.name}</strong><small>{diary.project.name} · {diary.code}</small></span><span className="diary-kind">{diary.service_type === 'remoto' ? <Monitor size={16} /> : <MapPin size={16} />}{typeLabels[diary.service_type]}</span><span className="diary-activities">{diary.activities.length} atividade{diary.activities.length === 1 ? '' : 's'}</span><span className={`status-badge ${diary.status}`}>{diary.status === 'rascunho' ? 'Rascunho' : 'Finalizado'}</span></button>)}</div>}
    </section>

    {editing && <div className="modal-backdrop" onMouseDown={() => setEditing(null)}><form className="task-modal diary-modal" onSubmit={save} onMouseDown={(event) => event.stopPropagation()}><div className="modal-heading"><div><span className="eyebrow">Atendimento</span><h2>{editing === 'new' ? 'Novo diário de bordo' : 'Editar diário'}</h2></div><button type="button" className="icon-button" onClick={() => setEditing(null)}><X size={20} /></button></div>{error && <div className="form-error task-error"><AlertCircle size={17} />{error}</div>}<div className="form-grid">
      <label>Cliente<select value={form.clientId} onChange={(event) => setForm({ ...form, clientId: event.target.value, projectId: '', taskIds: [] })} required><option value="">Selecione</option>{clients.filter((item) => item.is_active).map((client) => <option key={client.id} value={client.id}>{client.trade_name || client.name}</option>)}</select></label>
      <label>Projeto<select value={form.projectId} onChange={(event) => setForm({ ...form, projectId: event.target.value, taskIds: [] })} required><option value="">Selecione</option>{filteredProjects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}</select></label>
      <label>Data do atendimento<input type="date" value={form.serviceDate} onChange={(event) => setForm({ ...form, serviceDate: event.target.value })} required /></label>
      <label>Tipo de atendimento<select value={form.serviceType} onChange={(event) => setForm({ ...form, serviceType: event.target.value })}>{Object.entries(typeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      <label>Horário de início<input type="time" value={form.startTime} onChange={(event) => setForm({ ...form, startTime: event.target.value })} /></label><label>Horário de término<input type="time" value={form.endTime} onChange={(event) => setForm({ ...form, endTime: event.target.value })} /></label>
      <label className="full">Local, sala ou canal<input value={form.location} onChange={(event) => setForm({ ...form, location: event.target.value })} placeholder="Ex.: Sede do cliente, Microsoft Teams" /></label>
      <fieldset className="full diary-options"><legend><UsersRound size={16} />Implantadores participantes</legend><div>{users.map((user) => <label key={user.id}><input type="checkbox" checked={form.participantIds.includes(user.id)} onChange={() => toggleId('participantIds', user.id)} />{user.name}</label>)}</div></fieldset>
      <label className="full">Atividades executadas <small>Informe uma atividade por linha</small><textarea rows={5} value={form.activities} onChange={(event) => setForm({ ...form, activities: event.target.value })} placeholder={'Levantamento dos cadastros iniciais\nConfiguração dos parâmetros fiscais\nTreinamento da equipe financeira'} /></label>
      <label className="full">Resumo do atendimento<textarea rows={4} value={form.summary} onChange={(event) => setForm({ ...form, summary: event.target.value })} placeholder="Descreva resultados, decisões e informações relevantes." /></label>
      <label className="full">Próximos passos<textarea rows={3} value={form.nextSteps} onChange={(event) => setForm({ ...form, nextSteps: event.target.value })} placeholder="Registre o que deverá ser feito após este atendimento." /></label>
      {form.projectId && <fieldset className="full diary-options"><legend>Demandas tratadas neste atendimento</legend><div className="diary-task-options">{projectTasks.length === 0 ? <p>Nenhuma tarefa cadastrada neste projeto.</p> : projectTasks.map((task) => <label key={task.id}><input type="checkbox" checked={form.taskIds.includes(task.id)} onChange={() => toggleId('taskIds', task.id)} /><span><strong>{task.title}</strong><small>{taskLabels[task.status]} · {task.responsible?.name || 'Aguardando atribuição'}</small></span></label>)}</div></fieldset>}
    </div><div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setEditing(null)}>Cancelar</button><button className="primary-button compact" disabled={saving}>{saving ? 'Salvando...' : 'Salvar rascunho'}</button></div></form></div>}

    {selected && <div className="drawer-backdrop" onMouseDown={() => setSelectedId(null)}><aside className="task-drawer diary-drawer" onMouseDown={(event) => event.stopPropagation()}><div className="drawer-heading"><div><span className={`status-badge ${selected.status}`}>{selected.status === 'rascunho' ? 'Rascunho' : 'Finalizado'}</span><h2>{selected.code}</h2><p>{selected.project.client.trade_name || selected.project.client.name} · {selected.project.name}</p></div><button className="icon-button" onClick={() => setSelectedId(null)}><X size={20} /></button></div>{error && <div className="form-error task-error"><AlertCircle size={17} />{error}</div>}<div className="entity-actions">{selected.status === 'rascunho' ? <><button onClick={() => openForm(selected)}><Pencil size={16} />Editar</button><button onClick={() => void finish(selected)}><FileCheck2 size={16} />Finalizar diário</button></> : canReopen && <button onClick={() => void reopen(selected)}><RotateCcw size={16} />Reabrir</button>}</div>
      <div className="drawer-meta"><div><span>Data</span><strong>{new Date(`${selected.service_date}T12:00:00`).toLocaleDateString('pt-BR')}</strong></div><div><span>Atendimento</span><strong>{typeLabels[selected.service_type]}</strong></div><div><span>Horário</span><strong>{selected.start_time ? `${selected.start_time.slice(0, 5)}${selected.end_time ? ` às ${selected.end_time.slice(0, 5)}` : ''}` : 'Não informado'}</strong></div><div><span>Registrado por</span><strong>{selected.created_by.name}</strong></div></div>
      {selected.location && <section className="drawer-section"><h3><MapPin size={17} />Local ou canal</h3><p>{selected.location}</p></section>}
      <section className="drawer-section"><h3>Atividades executadas</h3><div className="diary-activity-list">{selected.activities.length ? selected.activities.map((activity, index) => <article key={activity.id}><span>{index + 1}</span><div><strong>{activity.title}</strong>{activity.description && <p>{activity.description}</p>}</div></article>) : <p>Nenhuma atividade informada.</p>}</div></section>
      <section className="drawer-section"><h3>Resumo do atendimento</h3><p>{selected.summary || 'Resumo ainda não informado.'}</p></section>
      {selected.next_steps && <section className="drawer-section"><h3>Próximos passos</h3><p>{selected.next_steps}</p></section>}
      <section className="drawer-section"><h3><UsersRound size={17} />Participantes</h3><div className="diary-chips">{selected.participants.length ? selected.participants.map((user) => <span key={user.id}>{user.name}</span>) : <p>Nenhum participante selecionado.</p>}</div></section>
      <section className="drawer-section"><h3>Demandas relacionadas</h3><div className="diary-related-tasks">{selected.related_tasks.length ? selected.related_tasks.map((task) => <article key={task.id}><div><strong>{task.title}</strong><small>{task.responsible?.name || 'Aguardando atribuição'}</small></div><span className={`status-badge ${task.status}`}>{taskLabels[task.status]}</span></article>) : <p>Nenhuma demanda relacionada.</p>}</div></section>
      {selected.status === 'finalizado' && <div className="diary-final-note"><CheckCircle2 size={18} /><div><strong>Registro finalizado</strong><span>Este diário está bloqueado para alterações.</span></div></div>}
    </aside></div>}
  </>
}
