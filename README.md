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

## Deploy no Render

- **Backend (Web Service):** diretório raiz `backend`, build `pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT`. Defina `FIREBASE_CREDENTIALS_JSON` e `ALLOWED_ORIGINS` com a URL do frontend. O endpoint `/health` serve para health check.
- **Frontend (Static Site):** diretório raiz `frontend`, build `npm install && npm run build`, publicação `dist`. Defina `VITE_API_URL` com a URL do backend e configure um rewrite de `/*` para `/index.html` (necessário para o React Router).

## Scripts do frontend

- `npm run dev`: servidor de desenvolvimento
- `npm run build`: build de produção
- `npm run lint`: ESLint
- `npm run preview`: serve o build localmente
