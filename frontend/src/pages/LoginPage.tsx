import { FormEvent, useState } from 'react'
import { ArrowRight, BookOpenCheck, CheckCircle2, LockKeyhole, Mail } from 'lucide-react'
import { currentUser, login, requestPasswordReset } from '../services/api'
import type { User } from '../types'

type Props = { onAuthenticated: (user: User) => void }

export function LoginPage({ onAuthenticated }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [recovering, setRecovering] = useState(false)
  const [message, setMessage] = useState('')

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email, password)
      onAuthenticated(await currentUser())
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Não foi possível entrar.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRecovery(event: FormEvent) {
    event.preventDefault()
    setError('')
    setMessage('')
    setSubmitting(true)
    try {
      setMessage(await requestPasswordReset(email))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Não foi possível solicitar a recuperação.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-shell">
      <section className="login-story">
        <div className="brand-mark"><BookOpenCheck size={24} /><span>Diário de Bordo</span></div>
        <div className="story-content">
          <span className="eyebrow">Departamento de Implantação</span>
          <h1>Tudo o que aconteceu no cliente, em um só lugar.</h1>
          <p>Atendimentos, atividades e tarefas organizados para dar visibilidade ao time e segurança às decisões.</p>
          <ul className="benefits">
            <li><CheckCircle2 size={18} /> Histórico completo dos atendimentos</li>
            <li><CheckCircle2 size={18} /> Demandas com responsável e prazo</li>
            <li><CheckCircle2 size={18} /> Informação centralizada e auditável</li>
          </ul>
        </div>
        <small>Ambiente interno e protegido</small>
      </section>

      <section className="login-panel">
        <form className="login-card" onSubmit={recovering ? handleRecovery : handleSubmit}>
          <div className="mobile-brand"><BookOpenCheck size={22} /><span>Diário de Bordo</span></div>
          <div>
            <span className="eyebrow">{recovering ? 'Recuperação de acesso' : 'Bem-vindo'}</span>
            <h2>{recovering ? 'Redefina sua senha' : 'Acesse sua conta'}</h2>
            <p>{recovering ? 'Informe seu e-mail para receber as instruções.' : 'Use seu e-mail corporativo para continuar.'}</p>
          </div>

          <label>
            E-mail
            <span className="input-wrap"><Mail size={18} /><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="nome@empresa.com.br" autoComplete="email" required /></span>
          </label>
          {!recovering && <label>
              Senha
              <span className="input-wrap"><LockKeyhole size={18} /><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Digite sua senha" autoComplete="current-password" minLength={8} required /></span>
            </label>}

          {error && <div className="form-error" role="alert">{error}</div>}
          {message && <div className="form-success" role="status">{message}</div>}

          <button className="primary-button" type="submit" disabled={submitting}>
            {submitting ? 'Aguarde...' : recovering ? 'Enviar instruções' : 'Entrar'} {!submitting && <ArrowRight size={18} />}
          </button>
          <button className="link-button" type="button" onClick={() => { setRecovering(!recovering); setError(''); setMessage('') }}>
            {recovering ? 'Voltar para o acesso' : 'Esqueci minha senha'}
          </button>
        </form>
      </section>
    </main>
  )
}
