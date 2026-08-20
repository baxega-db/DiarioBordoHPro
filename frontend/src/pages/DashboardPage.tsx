import { Bell, BookOpenCheck, CalendarDays, CheckCircle2, ChevronDown, CircleUserRound, ClipboardList, Clock3, FolderKanban, LayoutDashboard, LogOut, Menu, Plus, Search, Settings, UserCog, Users, X } from 'lucide-react'
import { useState } from 'react'
import type { User } from '../types'
import { TasksPage } from './TasksPage'
import { ClientsPage } from './ClientsPage'
import { ProjectsPage } from './ProjectsPage'
import { DiariesPage } from './DiariesPage'
import { UsersPage } from './UsersPage'

type Props = { user: User; onLogout: () => void }

const indicators = [
  { label: 'Projetos em andamento', value: '0', helper: 'Nenhum projeto iniciado', icon: FolderKanban, tone: 'blue' },
  { label: 'Diários em rascunho', value: '0', helper: 'Tudo em dia', icon: BookOpenCheck, tone: 'amber' },
  { label: 'Minhas tarefas abertas', value: '0', helper: 'Nenhuma pendência', icon: ClipboardList, tone: 'purple' },
  { label: 'Tarefas vencidas', value: '0', helper: 'Sem atrasos', icon: Clock3, tone: 'green' },
]

export function DashboardPage({ user, onLogout }: Props) {
  const [mobileMenu, setMobileMenu] = useState(false)
  const [profileOpen, setProfileOpen] = useState(false)
  const [activePage, setActivePage] = useState<'dashboard' | 'diaries' | 'tasks' | 'projects' | 'clients' | 'users'>('dashboard')
  const role = user.roles[0]?.name || 'Usuário'
  const isAdmin = user.roles.some((item) => item.code === 'administrador')

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenu ? 'open' : ''}`}>
        <div className="sidebar-brand"><BookOpenCheck size={24} /><div><strong>Diário de Bordo</strong><span>Implantação</span></div><button className="icon-button mobile-close" onClick={() => setMobileMenu(false)} aria-label="Fechar menu"><X size={20} /></button></div>
        <nav>
          <button className={activePage === 'dashboard' ? 'active' : ''} onClick={() => { setActivePage('dashboard'); setMobileMenu(false) }}><LayoutDashboard size={19} />Visão geral</button>
          <button><CalendarDays size={19} />Agenda</button>
          <button className={activePage === 'diaries' ? 'active' : ''} onClick={() => { setActivePage('diaries'); setMobileMenu(false) }}><BookOpenCheck size={19} />Diários de bordo</button>
          <button className={activePage === 'tasks' ? 'active' : ''} onClick={() => { setActivePage('tasks'); setMobileMenu(false) }}><ClipboardList size={19} />Tarefas</button>
          <button className={activePage === 'projects' ? 'active' : ''} onClick={() => { setActivePage('projects'); setMobileMenu(false) }}><FolderKanban size={19} />Projetos</button>
          <button className={activePage === 'clients' ? 'active' : ''} onClick={() => { setActivePage('clients'); setMobileMenu(false) }}><Users size={19} />Clientes</button>
          {isAdmin && <button className={activePage === 'users' ? 'active' : ''} onClick={() => { setActivePage('users'); setMobileMenu(false) }}><UserCog size={19} />Usuários</button>}
        </nav>
        <nav className="sidebar-bottom">
          <button><Settings size={19} />Configurações</button>
        </nav>
      </aside>
      {mobileMenu && <button className="backdrop" onClick={() => setMobileMenu(false)} aria-label="Fechar menu" />}

      <div className="main-area">
        <header className="topbar">
          <button className="icon-button menu-button" onClick={() => setMobileMenu(true)} aria-label="Abrir menu"><Menu size={21} /></button>
          <div className="search-box"><Search size={18} /><input placeholder="Buscar projeto, cliente ou tarefa..." aria-label="Buscar" /></div>
          <div className="topbar-actions">
            <button className="icon-button notification" aria-label="Notificações"><Bell size={20} /><span /></button>
            <div className="profile-wrap">
              <button className="profile-button" onClick={() => setProfileOpen(!profileOpen)}>
                <span className="avatar">{user.name.slice(0, 2).toUpperCase()}</span>
                <span className="profile-copy"><strong>{user.name}</strong><small>{role}</small></span>
                <ChevronDown size={16} />
              </button>
              {profileOpen && <div className="profile-menu"><button onClick={onLogout}><LogOut size={17} />Sair do sistema</button></div>}
            </div>
          </div>
        </header>

        <main className="dashboard-content">
          {activePage === 'diaries' ? <DiariesPage currentUser={user} /> : activePage === 'tasks' ? <TasksPage /> : activePage === 'clients' ? <ClientsPage onOpenProjects={() => setActivePage('projects')} /> : activePage === 'projects' ? <ProjectsPage onOpenClients={() => setActivePage('clients')} /> : activePage === 'users' && isAdmin ? <UsersPage /> : <>
          <div className="page-heading">
            <div><span className="eyebrow">Visão geral</span><h1>Bom dia, {user.name.split(' ')[0]}.</h1><p>Acompanhe o andamento da implantação e os próximos compromissos.</p></div>
            <button className="primary-button compact" onClick={() => setActivePage('diaries')}><Plus size={18} />Novo diário</button>
          </div>

          {user.must_change_password && <div className="security-banner"><CircleUserRound size={21} /><div><strong>Proteja sua conta</strong><span>Altere a senha inicial antes de começar a registrar atendimentos.</span></div><button>Alterar senha</button></div>}

          <section className="indicator-grid">
            {indicators.map(({ label, value, helper, icon: Icon, tone }) => <article className="indicator-card" key={label}><div className={`indicator-icon ${tone}`}><Icon size={21} /></div><span>{label}</span><strong>{value}</strong><small><CheckCircle2 size={14} />{helper}</small></article>)}
          </section>

          <section className="dashboard-grid">
            <article className="panel wide">
              <div className="panel-heading"><div><h2>Próximos atendimentos</h2><p>Agenda dos próximos sete dias</p></div><button className="link-button">Ver agenda</button></div>
              <div className="empty-state"><div className="empty-icon"><CalendarDays size={27} /></div><h3>Nenhum atendimento agendado</h3><p>Quando houver compromissos, eles aparecerão aqui.</p><button className="secondary-button"><Plus size={17} />Agendar atendimento</button></div>
            </article>
            <article className="panel">
              <div className="panel-heading"><div><h2>Minhas tarefas</h2><p>Prioridades do momento</p></div></div>
              <div className="empty-state compact-state"><div className="empty-icon"><ClipboardList size={25} /></div><h3>Nenhuma tarefa atribuída</h3><p>Suas próximas demandas aparecerão aqui.</p></div>
            </article>
          </section>
          </>}
        </main>
      </div>
    </div>
  )
}
