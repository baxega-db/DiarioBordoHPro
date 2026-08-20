# Diário de Bordo - Implantação

Sistema web interno para centralizar atendimentos, atividades e tarefas do Departamento de Implantação.

## Escopo implementado nesta etapa

- Ambiente Docker Compose com MariaDB, Redis, FastAPI, worker Celery e React;
- Autenticação por e-mail e senha com tokens de acesso e renovação;
- Solicitação e confirmação de recuperação de senha;
- Usuários, perfis e permissões;
- Usuário administrador inicial;
- Auditoria das operações iniciais;
- Tela de login e painel responsivo;
- Migrações de identidade e recuperação de senha;
- Testes iniciais de saúde, autenticação e permissões.
- Gestão de tarefas por cliente e projeto, com responsável, participantes, prioridade, prazo e situação;
- Etapas com cálculo automático do percentual concluído;
- Comentários e anexos de até 10 MB nas tarefas;
- Tela operacional de tarefas com filtros, indicadores e painel de detalhes.
- Cadastro completo de clientes, dados de contato, endereço e observações;
- Vários contatos por cliente, com indicação do contato principal;
- Cadastro e acompanhamento de vários projetos por cliente;
- Responsável, código interno, situação, datas e progresso dos projetos;
- Inativação segura de clientes e projetos sem apagar históricos.
- CNPJ armazenado com 14 números, máscara de preenchimento e validação no servidor;
- Seleção de UF com os 26 estados brasileiros e o Distrito Federal.
- Diário de bordo vinculado a cliente e projeto, com data, tipo de atendimento, horários e local/canal;
- Implantadores participantes, atividades executadas, resumo e próximos passos;
- Vínculo das tarefas tratadas no atendimento, mantendo responsável e situação atual visíveis;
- Fluxo de rascunho e finalização, com bloqueio de edição do registro finalizado;
- Reabertura controlada para coordenadores e administradores, com auditoria das alterações.
- Cadastro administrativo de usuários com os perfis Administrador e Implantador;
- Acesso total para administradores e carteira restrita de clientes e projetos para implantadores;
- Propagação automática do escopo de acesso para tarefas, anexos e diários relacionados.

## Execução

1. Copie `.env.example` para `.env`.
2. Troque todas as senhas e a `SECRET_KEY`.
3. Execute `docker compose up --build -d`.
4. Acesse `http://localhost:8080`.
5. A API estará em `http://localhost:8000/docs`.

O backend executa as migrações e cria o administrador inicial antes de iniciar a API.

Em desenvolvimento, a API devolve o token de recuperação para facilitar os testes. Em produção, o token não é exposto e deve ser entregue pelo serviço de e-mail a ser conectado na etapa de comunicações.

## Estrutura

- `backend/`: API, regras de segurança, persistência, migrações e testes;
- `frontend/`: interface React responsiva;
- `docker-compose.yml`: serviços da aplicação;
- `.env.example`: configurações sem credenciais reais.

## Segurança

Nunca utilize os valores de exemplo em produção. O administrador inicial deve trocar a senha no primeiro acesso.
