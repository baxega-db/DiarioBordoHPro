import { FormEvent, useEffect, useMemo, useState } from 'react'
import { AlertCircle, Building2, Calendar, CheckCircle2, ClipboardList, FolderKanban, Pencil, Plus, Search, Trash2, UserRound, X } from 'lucide-react'
import { createProject, deactivateProject, listClients, listProjects, listUserOptions, updateProject } from '../services/api'
import type { Client, Project, UserSummary } from '../types'

const labels: Record<string, string> = { planejamento: 'Planejamento', em_andamento: 'Em andamento', pausado: 'Pausado', concluido: 'Concluído', cancelado: 'Cancelado' }
const emptyForm = { client_id: '', coordinator_id: '', internal_code: '', name: '', description: '', status: 'planejamento', start_date: '', expected_end_date: '', notes: '' }

export function ProjectsPage({ onOpenClients }: { onOpenClients: () => void }) {
  const [projects, setProjects] = useState<Project[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [users, setUsers] = useState<UserSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('ativos')
  const [editing, setEditing] = useState<Project | 'new' | null>(null)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)

  async function load() {
    setLoading(true); setError('')
    try { const [projectData, clientData, userData] = await Promise.all([listProjects(), listClients(), listUserOptions()]); setProjects(projectData); setClients(clientData); setUsers(userData) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível carregar os projetos.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])
  const selected = projects.find((item) => item.id === selectedId) || null
  const filtered = useMemo(() => projects.filter((project) => {
    const matches = `${project.name} ${project.internal_code || ''} ${project.client.name} ${project.coordinator?.name || ''}`.toLocaleLowerCase('pt-BR').includes(search.toLocaleLowerCase('pt-BR'))
    return matches && (statusFilter === 'ativos' ? !['concluido', 'cancelado'].includes(project.status) : statusFilter === 'todos' || project.status === statusFilter)
  }), [projects, search, statusFilter])

  function openForm(project?: Project) {
    setForm(project ? {
      client_id: String(project.client_id), coordinator_id: project.coordinator_id ? String(project.coordinator_id) : '', internal_code: project.internal_code || '', name: project.name,
      description: project.description || '', status: project.status, start_date: project.start_date || '', expected_end_date: project.expected_end_date || '', notes: project.notes || '',
    } : emptyForm)
    setEditing(project || 'new')
  }

  async function save(event: FormEvent) {
    event.preventDefault(); setSaving(true); setError('')
    try {
      const payload = {
        client_id: Number(form.client_id), coordinator_id: form.coordinator_id ? Number(form.coordinator_id) : null,
        internal_code: form.internal_code.trim() || null, name: form.name.trim(), description: form.description.trim() || null,
        status: form.status, start_date: form.start_date || null, expected_end_date: form.expected_end_date || null, notes: form.notes.trim() || null,
      }
      if (editing === 'new') await createProject(payload)
      else if (editing) await updateProject(editing.id, payload)
      setEditing(null); await load()
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível salvar o projeto.') }
    finally { setSaving(false) }
  }

  async function changeStatus(project: Project, projectStatus: string) {
    try { const updated = await updateProject(project.id, { status: projectStatus }); setProjects((items) => items.map((item) => item.id === updated.id ? updated : item)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível alterar a situação.') }
  }

  async function remove(project: Project) {
    if (!window.confirm(`Deseja inativar o projeto ${project.name}? As tarefas e históricos serão preservados.`)) return
    try { await deactivateProject(project.id); setSelectedId(null); await load() }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível inativar o projeto.') }
  }

  return <>
    <div className="page-heading"><div><span className="eyebrow">Implantação</span><h1>Projetos</h1><p>Acompanhe responsáveis, datas, progresso e demandas por projeto.</p></div><button className="primary-button compact" onClick={() => openForm()}><Plus size={18} />Novo projeto</button></div>
    <section className="entity-summary project-summary"><div><FolderKanban size={20} /><span>Projetos ativos</span><strong>{projects.filter((item) => !['concluido', 'cancelado'].includes(item.status)).length}</strong></div><div><ClipboardList size={20} /><span>Demandas abertas</span><strong>{projects.reduce((total, item) => total + item.open_task_count, 0)}</strong></div><div><CheckCircle2 size={20} /><span>Concluídos</span><strong>{projects.filter((item) => item.status === 'concluido').length}</strong></div></section>
    <section className="panel entity-panel"><div className="entity-toolbar"><label className="task-search"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar projeto, cliente, código ou responsável" /></label><label className="task-filter"><select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="ativos">Projetos ativos</option><option value="todos">Todos</option>{Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label></div>
      {error && <div className="form-error task-error"><AlertCircle size={17} />{error}</div>}
      {loading ? <div className="tasks-loading"><div className="spinner" />Carregando projetos...</div> : clients.length === 0 ? <div className="empty-state"><div className="empty-icon"><Building2 size={26} /></div><h3>Cadastre um cliente primeiro</h3><p>Todo projeto precisa estar vinculado a um cliente.</p><button className="secondary-button" onClick={onOpenClients}><Plus size={17} />Cadastrar cliente</button></div> : filtered.length === 0 ? <div className="empty-state"><div className="empty-icon"><FolderKanban size={26} /></div><h3>Nenhum projeto encontrado</h3><p>Crie o primeiro projeto ou altere os filtros.</p><button className="secondary-button" onClick={() => openForm()}><Plus size={17} />Criar projeto</button></div> :
        <div className="project-table"><div className="project-table-head"><span>Projeto</span><span>Cliente</span><span>Responsável</span><span>Prazo</span><span>Progresso</span><span>Situação</span></div>{filtered.map((project) => <button key={project.id} onClick={() => setSelectedId(project.id)}><span className="project-name"><i><FolderKanban size={18} /></i><span><strong>{project.name}</strong><small>{project.internal_code || 'Sem código interno'}</small></span></span><span>{project.client.trade_name || project.client.name}</span><span>{project.coordinator?.name || 'Não definido'}</span><span>{project.expected_end_date ? new Date(`${project.expected_end_date}T12:00:00`).toLocaleDateString('pt-BR') : 'Sem previsão'}</span><span className="progress-compact"><span><i style={{ width: `${project.completion_percentage}%` }} /></span><small>{project.completion_percentage}%</small></span><span className={`status-badge ${project.status}`}>{labels[project.status]}</span></button>)}</div>}
    </section>

    {editing && <div className="modal-backdrop" onMouseDown={() => setEditing(null)}><form className="task-modal" onSubmit={save} onMouseDown={(event) => event.stopPropagation()}><div className="modal-heading"><div><span className="eyebrow">Planejamento</span><h2>{editing === 'new' ? 'Novo projeto' : 'Editar projeto'}</h2></div><button type="button" className="icon-button" onClick={() => setEditing(null)}><X size={20} /></button></div><div className="form-grid"><label>Cliente<select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} required><option value="">Selecione</option>{clients.map((client) => <option key={client.id} value={client.id}>{client.trade_name || client.name}</option>)}</select></label><label>Código interno<input value={form.internal_code} onChange={(e) => setForm({ ...form, internal_code: e.target.value })} placeholder="Ex.: IMP-2026-001" /></label><label className="full">Nome do projeto<input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></label><label>Responsável<select value={form.coordinator_id} onChange={(e) => setForm({ ...form, coordinator_id: e.target.value })}><option value="">Não definido</option>{users.map((user) => <option key={user.id} value={user.id}>{user.name}</option>)}</select></label><label>Situação<select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>{Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label>Data de início<input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} /></label><label>Previsão de término<input type="date" value={form.expected_end_date} onChange={(e) => setForm({ ...form, expected_end_date: e.target.value })} /></label><label className="full">Descrição<textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label><label className="full">Observações internas<textarea rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></label></div><div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setEditing(null)}>Cancelar</button><button className="primary-button compact" disabled={saving}>{saving ? 'Salvando...' : 'Salvar projeto'}</button></div></form></div>}

    {selected && <div className="drawer-backdrop" onMouseDown={() => setSelectedId(null)}><aside className="task-drawer entity-drawer" onMouseDown={(event) => event.stopPropagation()}><div className="drawer-heading"><div><span className={`status-badge ${selected.status}`}>{labels[selected.status]}</span><h2>{selected.name}</h2><p>{selected.client.trade_name || selected.client.name} {selected.internal_code && `· ${selected.internal_code}`}</p></div><button className="icon-button" onClick={() => setSelectedId(null)}><X size={20} /></button></div><div className="entity-actions"><button onClick={() => openForm(selected)}><Pencil size={16} />Editar</button><button className="danger" onClick={() => void remove(selected)}><Trash2 size={16} />Inativar</button></div><div className="drawer-meta project-meta"><label>Situação<select value={selected.status} onChange={(event) => void changeStatus(selected, event.target.value)}>{Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><div><span>Responsável</span><strong>{selected.coordinator?.name || 'Não definido'}</strong></div><div><span>Início</span><strong>{selected.start_date ? new Date(`${selected.start_date}T12:00:00`).toLocaleDateString('pt-BR') : 'Não informado'}</strong></div><div><span>Previsão</span><strong>{selected.expected_end_date ? new Date(`${selected.expected_end_date}T12:00:00`).toLocaleDateString('pt-BR') : 'Não informada'}</strong></div></div><div className="drawer-progress"><div><strong>Progresso médio das tarefas</strong><span>{selected.completion_percentage}%</span></div><span><i style={{ width: `${selected.completion_percentage}%` }} /></span></div>{selected.description && <section className="drawer-section"><h3>Descrição</h3><p>{selected.description}</p></section>}<section className="drawer-section project-numbers"><h3>Resumo do projeto</h3><div><span><ClipboardList size={18} /><strong>{selected.task_count}</strong><small>Tarefas</small></span><span><AlertCircle size={18} /><strong>{selected.open_task_count}</strong><small>Em aberto</small></span><span><Calendar size={18} /><strong>{selected.actual_end_date ? new Date(`${selected.actual_end_date}T12:00:00`).toLocaleDateString('pt-BR') : '—'}</strong><small>Conclusão</small></span></div></section>{selected.notes && <section className="drawer-section"><h3>Observações internas</h3><p>{selected.notes}</p></section>}</aside></div>}
  </>
}
