import { useEffect, useMemo, useState } from 'react'
import { Check, Pencil, Plus, Search, ShieldCheck, UserRound, X } from 'lucide-react'
import { createUser, listClients, listProjects, listUsers, updateUser } from '../services/api'
import type { Client, Project, User } from '../types'

type FormState = {
  name: string
  email: string
  password: string
  role: 'administrador' | 'implantador'
  clientIds: number[]
  projectIds: number[]
  isActive: boolean
}

const emptyForm: FormState = {
  name: '', email: '', password: '', role: 'implantador', clientIds: [], projectIds: [], isActive: true,
}

export function UsersPage() {
  const [users, setUsers] = useState<User[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [search, setSearch] = useState('')
  const [editing, setEditing] = useState<User | 'new' | null>(null)
  const [form, setForm] = useState<FormState>(emptyForm)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const [userData, clientData, projectData] = await Promise.all([listUsers(), listClients(), listProjects()])
      setUsers(userData); setClients(clientData); setProjects(projectData); setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível carregar os usuários.')
    } finally { setLoading(false) }
  }

  useEffect(() => { void load() }, [])

  const filtered = useMemo(() => {
    const term = search.trim().toLocaleLowerCase('pt-BR')
    return users.filter((user) => !term || `${user.name} ${user.email} ${user.roles.map((role) => role.name).join(' ')}`.toLocaleLowerCase('pt-BR').includes(term))
  }, [search, users])

  const openForm = (user: User | 'new') => {
    setEditing(user)
    setError('')
    setForm(user === 'new' ? emptyForm : {
      name: user.name,
      email: user.email,
      password: '',
      role: user.roles.some((role) => role.code === 'administrador') ? 'administrador' : 'implantador',
      clientIds: user.assigned_clients.map((item) => item.id),
      projectIds: user.assigned_projects.map((item) => item.id),
      isActive: user.is_active,
    })
  }

  const toggleId = (field: 'clientIds' | 'projectIds', id: number) => {
    setForm((current) => ({
      ...current,
      [field]: current[field].includes(id) ? current[field].filter((item) => item !== id) : [...current[field], id],
    }))
  }

  const save = async (event: React.FormEvent) => {
    event.preventDefault()
    setSaving(true); setError('')
    const assignments = form.role === 'implantador' ? { client_ids: form.clientIds, project_ids: form.projectIds } : { client_ids: [], project_ids: [] }
    try {
      if (editing === 'new') {
        await createUser({
          name: form.name, email: form.email, password: form.password, role_codes: [form.role], ...assignments,
        })
      } else if (editing) {
        await updateUser(editing.id, {
          name: form.name, email: form.email, role_codes: [form.role], is_active: form.isActive,
          ...(form.password ? { password: form.password } : {}), ...assignments,
        })
      }
      setEditing(null)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível salvar o usuário.')
    } finally { setSaving(false) }
  }

  return <>
    <div className="page-heading tasks-heading">
      <div><span className="eyebrow">Administração</span><h1>Usuários</h1><p>Controle perfis e o acesso dos implantadores à carteira de clientes e projetos.</p></div>
      <button className="primary-button compact" onClick={() => openForm('new')}><Plus size={18} />Novo usuário</button>
    </div>
    <section className="panel entity-panel users-panel">
      <div className="entity-toolbar"><label className="task-search"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar por nome, e-mail ou perfil" /></label></div>
      {error && !editing && <div className="form-error task-error">{error}</div>}
      {loading ? <div className="tasks-loading"><div className="spinner" />Carregando usuários...</div> :
        <div className="users-list">{filtered.map((user) => {
          const admin = user.roles.some((role) => role.code === 'administrador')
          return <article key={user.id} className="user-row">
            <span className={`user-avatar ${admin ? 'admin' : ''}`}>{admin ? <ShieldCheck size={20} /> : <UserRound size={20} />}</span>
            <div className="user-main"><strong>{user.name}</strong><small>{user.email}</small></div>
            <span className={`status-badge ${user.is_active ? 'concluida' : 'cancelada'}`}>{user.is_active ? 'Ativo' : 'Inativo'}</span>
            <div className="user-scope"><strong>{admin ? 'Acesso total' : 'Acesso vinculado'}</strong><small>{admin ? 'Todos os clientes e projetos' : `${user.assigned_clients.length} clientes · ${user.assigned_projects.length} projetos`}</small></div>
            <button className="icon-button" onClick={() => openForm(user)} title="Editar usuário"><Pencil size={17} /></button>
          </article>
        })}</div>}
    </section>

    {editing && <div className="modal-backdrop" onMouseDown={() => setEditing(null)}><form className="task-modal user-modal" onSubmit={save} onMouseDown={(event) => event.stopPropagation()}>
      <div className="modal-heading"><div><span className="eyebrow">Controle de acesso</span><h2>{editing === 'new' ? 'Novo usuário' : 'Editar usuário'}</h2></div><button type="button" className="icon-button" onClick={() => setEditing(null)}><X size={20} /></button></div>
      <div className="form-grid">
        <label>Nome completo<input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required minLength={3} /></label>
        <label>E-mail<input type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} required /></label>
        <label>Perfil<select value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value as FormState['role'] })}><option value="implantador">Implantador</option><option value="administrador">Administrador</option></select></label>
        <label>{editing === 'new' ? 'Senha inicial' : 'Nova senha (opcional)'}<input type="password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} required={editing === 'new'} minLength={12} autoComplete="new-password" /></label>
        {editing !== 'new' && <label className="full checkbox-line"><input type="checkbox" checked={form.isActive} onChange={(event) => setForm({ ...form, isActive: event.target.checked })} />Usuário ativo</label>}
        {form.role === 'administrador' ? <div className="full access-notice"><ShieldCheck size={21} /><div><strong>Acesso administrativo total</strong><span>Este usuário poderá visualizar e administrar todos os clientes, projetos, tarefas e diários.</span></div></div> : <>
          <div className="full assignment-heading"><strong>Clientes vinculados</strong><span>O implantador verá todos os projetos pertencentes a estes clientes.</span></div>
          <div className="full assignment-grid">{clients.map((client) => <label key={client.id} className={form.clientIds.includes(client.id) ? 'selected' : ''}><input type="checkbox" checked={form.clientIds.includes(client.id)} onChange={() => toggleId('clientIds', client.id)} /><span>{form.clientIds.includes(client.id) && <Check size={14} />}</span><div><strong>{client.trade_name || client.name}</strong><small>{client.document || client.city || 'Cliente ativo'}</small></div></label>)}</div>
          <div className="full assignment-heading"><strong>Projetos vinculados diretamente</strong><span>Use para liberar apenas projetos específicos de um cliente.</span></div>
          <div className="full assignment-grid">{projects.map((project) => <label key={project.id} className={form.projectIds.includes(project.id) ? 'selected' : ''}><input type="checkbox" checked={form.projectIds.includes(project.id)} onChange={() => toggleId('projectIds', project.id)} /><span>{form.projectIds.includes(project.id) && <Check size={14} />}</span><div><strong>{project.name}</strong><small>{project.client.trade_name || project.client.name}</small></div></label>)}</div>
        </>}
        {error && <div className="form-error full">{error}</div>}
      </div>
      <div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setEditing(null)}>Cancelar</button><button className="primary-button compact" disabled={saving}>{saving ? 'Salvando...' : 'Salvar usuário'}</button></div>
    </form></div>}
  </>
}
