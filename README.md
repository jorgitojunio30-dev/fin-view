# FinView

Sistema web responsivo de gestão financeira pessoal e familiar. Registra receitas e despesas, controla carteiras e cartões de crédito (com parcelamento e faturas), projeta o próximo mês e gera relatórios e alertas. A especificação completa está em [financeiro.md](financeiro.md).

## Stack

| Camada | Tecnologia |
|--------|------------|
| Backend | Python 3.11, FastAPI, firebase-admin |
| Banco de dados | Firebase Firestore (dados em `users/{uid}/...`) |
| Autenticação | Firebase Auth (token validado no backend) |
| Frontend | React 19, Vite, React Router, Recharts |
| Deploy | Render.com |

## Estrutura

```
backend/    API REST (FastAPI)
  config/     inicialização do Firebase Admin
  middleware/ validação do token Bearer
  routes/     accounts, revenues, expenses, categories, cards, invoices, dashboard, reports, alerts
  services/   acesso genérico ao Firestore
frontend/   aplicação React
  src/pages, components, contexts, services, config
```

## Como rodar localmente

Pré-requisitos: Python 3.11, Node.js 20+ e um projeto Firebase com Authentication (e-mail/senha) e Firestore ativos.

### Backend

1. No console do Firebase, gere uma chave de conta de serviço e salve como `backend/firebase-credentials.json` (o arquivo está no `.gitignore`).
2. Instale e inicie:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

A documentação interativa fica em http://localhost:8000/docs.

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

O app abre em http://localhost:5173. Em desenvolvimento, o Vite redireciona `/api/*` para `http://localhost:8000`, então `VITE_API_URL` fica vazio. As chaves públicas do Firebase Web estão em `frontend/src/config/firebase.js`; troque pelas do seu projeto se usar outro.

## Rodar com banco local (Firebase Emulator)

Permite testar sem tocar no projeto Firebase real e sem credenciais. Requer Node.js, o Firebase CLI (`npm i -g firebase-tools`) e Java 21+.

```powershell
# 1. Emuladores de Auth (9099) e Firestore (8080); painel em http://127.0.0.1:4000
firebase emulators:start --only auth,firestore --project demo-finview

# 2. Backend apontando para os emuladores (não precisa de firebase-credentials.json)
cd backend
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8080"
$env:FIREBASE_AUTH_EMULATOR_HOST = "127.0.0.1:9099"
$env:GCLOUD_PROJECT = "demo-finview"
uvicorn main:app --reload --port 8000

# 3. Frontend: defina VITE_USE_EMULATOR=true no frontend/.env
cd frontend
npm run dev
```

Os dados do emulador somem quando ele é encerrado. Nunca defina `FIRESTORE_EMULATOR_HOST` em produção: com ela o backend ignora as credenciais reais.

## Variáveis de ambiente

### Backend (ver `backend/.env.example`)

| Variável | Uso |
|----------|-----|
| `FIREBASE_CREDENTIALS_JSON` | Conteúdo do JSON da conta de serviço. Usada em produção e tem prioridade sobre o arquivo. |
| `FIREBASE_CREDENTIALS_PATH` | Caminho do arquivo de credenciais. Padrão: `backend/firebase-credentials.json`. |
| `ALLOWED_ORIGINS` | Origens permitidas no CORS, separadas por vírgula. Padrão: `http://localhost:5173,http://localhost:3000,http://localhost:5174`. |

O backend não carrega arquivos `.env` sozinho. Defina as variáveis no ambiente do terminal ou do Render.

### Frontend (ver `frontend/.env.example`)

| Variável | Uso |
|----------|-----|
| `VITE_API_URL` | URL completa do backend em produção (ex.: `https://fin-view-api.onrender.com`). Vazia em desenvolvimento. |
| `VITE_USE_EMULATOR` | `true` para usar o Firebase Emulator em desenvolvimento. |

## Acesso via MCP

O backend expõe as funcionalidades (carteiras, receitas, despesas, categorias, cartões, faturas, dashboard, relatórios e alertas) como ferramentas MCP em `/mcp`, no mesmo servidor da API. A biblioteca usada é a [fastapi-mcp](https://github.com/tadata-org/fastapi_mcp).

1. Entre na plataforma, abra **Configurações > Acesso via MCP** e gere um token com um nome (ex.: "Claude Desktop"). O token começa com `fv_` e aparece uma única vez.
2. No cliente MCP, configure o servidor com a URL `https://<seu-backend>/mcp` e o header `Authorization: Bearer <token>`.
3. Para revogar o acesso, apague o token na mesma tela. Ele deixa de valer na hora.

Detalhes:
- Cada token pertence a um usuário e só acessa os dados dele. Ele tem as mesmas permissões do usuário, inclusive excluir dados.
- O banco guarda só o hash SHA-256 do token, na coleção `apiTokens` (acessada apenas pelo backend). Cada usuário pode ter até 10 tokens.
- As rotas de gerenciamento (`/api/tokens`) exigem login na plataforma e não são expostas como ferramentas MCP.
- Os nomes das ferramentas seguem o padrão `<grupo>_<função>` (ex.: `cards_get_cards`).

## Testes do backend

```powershell
cd backend
pip install -r requirements-dev.txt
pytest
```

Os testes atuais cobrem a consolidação dos gastos do mês (`services/monthly_spending.py`) e rodam sem credenciais do Firebase.

## Deploy no Render

- **Backend (Web Service):** diretório raiz `backend`, build `pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT`. Defina `FIREBASE_CREDENTIALS_JSON` e `ALLOWED_ORIGINS` com a URL do frontend. O endpoint `/health` serve para health check.
- **Frontend (Static Site):** diretório raiz `frontend`, build `npm install && npm run build`, publicação `dist`. Defina `VITE_API_URL` com a URL do backend e configure um rewrite de `/*` para `/index.html` (necessário para o React Router).

## Scripts do frontend

- `npm run dev`: servidor de desenvolvimento
- `npm run build`: build de produção
- `npm run lint`: ESLint
- `npm run preview`: serve o build localmente
