import { FormEvent, useEffect, useMemo, useState } from 'react'
import { AlertCircle, Building2, FolderKanban, Mail, MapPin, Pencil, Phone, Plus, Search, Star, Trash2, UserRound, X } from 'lucide-react'
import { createClient, createClientContact, deactivateClient, deactivateClientContact, listClients, listProjects, updateClient } from '../services/api'
import type { Client, Project } from '../types'

const emptyClient = { name: '', trade_name: '', document: '', email: '', phone: '', website: '', postal_code: '', address: '', address_number: '', complement: '', district: '', city: '', state: '', notes: '' }
const emptyContact = { name: '', position: '', email: '', phone: '', is_primary: false }
const brazilianStates = [
  ['AC', 'Acre'], ['AL', 'Alagoas'], ['AP', 'Amapá'], ['AM', 'Amazonas'], ['BA', 'Bahia'], ['CE', 'Ceará'], ['DF', 'Distrito Federal'],
  ['ES', 'Espírito Santo'], ['GO', 'Goiás'], ['MA', 'Maranhão'], ['MT', 'Mato Grosso'], ['MS', 'Mato Grosso do Sul'], ['MG', 'Minas Gerais'],
  ['PA', 'Pará'], ['PB', 'Paraíba'], ['PR', 'Paraná'], ['PE', 'Pernambuco'], ['PI', 'Piauí'], ['RJ', 'Rio de Janeiro'],
  ['RN', 'Rio Grande do Norte'], ['RS', 'Rio Grande do Sul'], ['RO', 'Rondônia'], ['RR', 'Roraima'], ['SC', 'Santa Catarina'],
  ['SP', 'São Paulo'], ['SE', 'Sergipe'], ['TO', 'Tocantins'],
]

function formatCnpj(value: string | null) {
  const digits = (value || '').replace(/\D/g, '').slice(0, 14)
  return digits.replace(/^(\d{2})(\d)/, '$1.$2').replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3').replace(/\.(\d{3})(\d)/, '.$1/$2').replace(/(\d{4})(\d)/, '$1-$2')
}

export function ClientsPage({ onOpenProjects }: { onOpenProjects: () => void }) {
  const [clients, setClients] = useState<Client[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [editing, setEditing] = useState<Client | 'new' | null>(null)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [form, setForm] = useState(emptyClient)
  const [contact, setContact] = useState(emptyContact)
  const [saving, setSaving] = useState(false)

  async function load() {
    setLoading(true); setError('')
    try { const [clientData, projectData] = await Promise.all([listClients(), listProjects()]); setClients(clientData); setProjects(projectData) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível carregar os clientes.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])
  const selected = clients.find((item) => item.id === selectedId) || null
  const clientProjects = selected ? projects.filter((project) => project.client_id === selected.id) : []
  const filtered = useMemo(() => clients.filter((client) => `${client.name} ${client.trade_name || ''} ${client.document || ''} ${formatCnpj(client.document)} ${client.city || ''}`.toLocaleLowerCase('pt-BR').includes(search.toLocaleLowerCase('pt-BR'))), [clients, search])

  function openForm(client?: Client) {
    if (client) {
      const values = Object.fromEntries(Object.keys(emptyClient).map((key) => [key, key === 'document' ? formatCnpj(client.document) : String(client[key as keyof Client] || '')])) as typeof emptyClient
      setForm(values); setEditing(client)
    } else { setForm(emptyClient); setEditing('new') }
  }

  async function saveClient(event: FormEvent) {
    event.preventDefault(); setSaving(true); setError('')
    try {
      const payload = Object.fromEntries(Object.entries(form).map(([key, value]) => [key, value.trim() || null]))
      if (editing === 'new') await createClient(payload)
      else if (editing) await updateClient(editing.id, payload)
      setEditing(null); await load()
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível salvar o cliente.') }
    finally { setSaving(false) }
  }

  async function removeClient(client: Client) {
    if (!window.confirm(`Deseja inativar o cliente ${client.name}? Os projetos e históricos serão preservados.`)) return
    try { await deactivateClient(client.id); setSelectedId(null); await load() }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível inativar o cliente.') }
  }

  async function addContact(event: FormEvent) {
    event.preventDefault(); if (!selected) return
    try { await createClientContact(selected.id, { ...contact, email: contact.email || null, phone: contact.phone || null, position: contact.position || null }); setContact(emptyContact); await load(); setSelectedId(selected.id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível adicionar o contato.') }
  }

  async function removeContact(contactId: number) {
    if (!selected) return
    try { await deactivateClientContact(selected.id, contactId); await load(); setSelectedId(selected.id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Não foi possível remover o contato.') }
  }

  return <>
    <div className="page-heading"><div><span className="eyebrow">Relacionamento</span><h1>Clientes</h1><p>Centralize dados cadastrais, contatos e projetos de cada cliente.</p></div><button className="primary-button compact" onClick={() => openForm()}><Plus size={18} />Novo cliente</button></div>
    <section className="entity-summary"><div><Building2 size={20} /><span>Clientes ativos</span><strong>{clients.length}</strong></div><div><FolderKanban size={20} /><span>Projetos vinculados</span><strong>{projects.length}</strong></div><div><AlertCircle size={20} /><span>Demandas abertas</span><strong>{clients.reduce((total, item) => total + item.open_task_count, 0)}</strong></div></section>
    <section className="panel entity-panel">
      <div className="entity-toolbar"><label className="task-search"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar por nome, CNPJ ou cidade" /></label></div>
      {error && <div className="form-error task-error"><AlertCircle size={17} />{error}</div>}
      {loading ? <div className="tasks-loading"><div className="spinner" />Carregando clientes...</div> : filtered.length === 0 ? <div className="empty-state"><div className="empty-icon"><Building2 size={26} /></div><h3>Nenhum cliente cadastrado</h3><p>Cadastre o primeiro cliente para iniciar os projetos.</p><button className="secondary-button" onClick={() => openForm()}><Plus size={17} />Cadastrar cliente</button></div> :
        <div className="entity-grid">{filtered.map((client) => <button className="entity-card" key={client.id} onClick={() => setSelectedId(client.id)}><span className="entity-avatar"><Building2 size={22} /></span><span className="entity-title"><strong>{client.trade_name || client.name}</strong><small>{client.trade_name ? client.name : client.document ? formatCnpj(client.document) : 'CNPJ não informado'}</small></span><span><small>Projetos</small><strong>{client.project_count}</strong></span><span><small>Demandas abertas</small><strong>{client.open_task_count}</strong></span><span className="entity-location"><MapPin size={15} />{client.city ? `${client.city}${client.state ? `/${client.state}` : ''}` : 'Local não informado'}</span></button>)}</div>}
    </section>

    {editing && <div className="modal-backdrop" onMouseDown={() => setEditing(null)}><form className="task-modal entity-modal" onSubmit={saveClient} onMouseDown={(event) => event.stopPropagation()}><div className="modal-heading"><div><span className="eyebrow">Dados cadastrais</span><h2>{editing === 'new' ? 'Novo cliente' : 'Editar cliente'}</h2></div><button type="button" className="icon-button" onClick={() => setEditing(null)}><X size={20} /></button></div><div className="form-grid">
      <label className="full">Razão social / Nome<input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></label><label>Nome fantasia<input value={form.trade_name} onChange={(e) => setForm({ ...form, trade_name: e.target.value })} /></label><label>CNPJ<input value={form.document} inputMode="numeric" maxLength={18} placeholder="00.000.000/0000-00" onChange={(e) => setForm({ ...form, document: formatCnpj(e.target.value) })} /></label><label>E-mail<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label><label>Telefone<input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></label><label>Site<input value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} placeholder="https://" /></label><label>CEP<input value={form.postal_code} onChange={(e) => setForm({ ...form, postal_code: e.target.value })} /></label><label className="full">Endereço<input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} /></label><label>Número<input value={form.address_number} onChange={(e) => setForm({ ...form, address_number: e.target.value })} /></label><label>Complemento<input value={form.complement} onChange={(e) => setForm({ ...form, complement: e.target.value })} /></label><label>Bairro<input value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} /></label><label>Cidade<input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} /></label><label>UF<select value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })}><option value="">Selecione o estado</option>{brazilianStates.map(([code, name]) => <option key={code} value={code}>{code} — {name}</option>)}</select></label><label className="full">Observações<textarea rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></label>
    </div><div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setEditing(null)}>Cancelar</button><button className="primary-button compact" disabled={saving}>{saving ? 'Salvando...' : 'Salvar cliente'}</button></div></form></div>}

    {selected && <div className="drawer-backdrop" onMouseDown={() => setSelectedId(null)}><aside className="task-drawer entity-drawer" onMouseDown={(event) => event.stopPropagation()}><div className="drawer-heading"><div><span className="status-badge em_andamento">Cliente ativo</span><h2>{selected.trade_name || selected.name}</h2><p>{selected.trade_name ? selected.name : selected.document ? formatCnpj(selected.document) : 'CNPJ não informado'}</p></div><button className="icon-button" onClick={() => setSelectedId(null)}><X size={20} /></button></div>
      <div className="entity-actions"><button onClick={() => openForm(selected)}><Pencil size={16} />Editar</button><button className="danger" onClick={() => void removeClient(selected)}><Trash2 size={16} />Inativar</button></div>
      <section className="drawer-section entity-info"><h3>Informações</h3>{selected.document && <p><strong>CNPJ</strong><span>{formatCnpj(selected.document)}</span></p>}{selected.email && <p><Mail size={15} /><strong>E-mail</strong><span>{selected.email}</span></p>}{selected.phone && <p><Phone size={15} /><strong>Telefone</strong><span>{selected.phone}</span></p>}{selected.city && <p><MapPin size={15} /><strong>Localização</strong><span>{selected.city}/{selected.state}</span></p>}</section>
      <section className="drawer-section"><div className="section-title"><h3><UserRound size={17} />Contatos</h3></div><div className="contact-list">{selected.contacts.map((item) => <article key={item.id}><span className="mini-avatar">{item.name.slice(0, 2).toUpperCase()}</span><div><strong>{item.name}{item.is_primary && <Star size={13} fill="currentColor" />}</strong><small>{item.position || 'Cargo não informado'}</small><p>{item.email || item.phone || 'Sem dados de contato'}</p></div><button className="icon-button" onClick={() => void removeContact(item.id)} title="Remover contato"><Trash2 size={15} /></button></article>)}</div><form className="contact-form" onSubmit={addContact}><input value={contact.name} onChange={(e) => setContact({ ...contact, name: e.target.value })} placeholder="Nome do contato" required /><input value={contact.position} onChange={(e) => setContact({ ...contact, position: e.target.value })} placeholder="Cargo" /><input type="email" value={contact.email} onChange={(e) => setContact({ ...contact, email: e.target.value })} placeholder="E-mail" /><input value={contact.phone} onChange={(e) => setContact({ ...contact, phone: e.target.value })} placeholder="Telefone" /><label><input type="checkbox" checked={contact.is_primary} onChange={(e) => setContact({ ...contact, is_primary: e.target.checked })} />Contato principal</label><button className="secondary-button"><Plus size={16} />Adicionar contato</button></form></section>
      <section className="drawer-section"><div className="section-title"><h3><FolderKanban size={17} />Projetos</h3><button className="link-button" onClick={onOpenProjects}>Ver todos</button></div><div className="compact-projects">{clientProjects.length ? clientProjects.map((project) => <div key={project.id}><span><strong>{project.name}</strong><small>{project.open_task_count} demandas abertas</small></span><span className={`status-badge ${project.status}`}>{project.status.replace('_', ' ')}</span></div>) : <p>Nenhum projeto vinculado.</p>}</div></section>
    </aside></div>}
  </>
}
