from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi_mcp import AuthConfig, FastApiMCP
from middleware.auth import verificar_token
from routes.accounts import router as accounts_router
from routes.revenues import router as revenues_router
from routes.expenses import router as expenses_router
from routes.categories import router as categories_router
from routes.cards import router as cards_router
from routes.invoices import router as invoices_router
from routes.dashboard import router as dashboard_router
from routes.reports import router as reports_router
from routes.alerts import router as alerts_router
from routes.api_tokens import router as api_tokens_router

import os


def gerar_operation_id(route: APIRoute) -> str:
    # Vira o nome da ferramenta MCP (ex.: cards_get_cards).
    tag = route.tags[0].lower() if route.tags else "api"
    return f"{tag}_{route.name}"


app = FastAPI(
    title="FinView API",
    description="API do Sistema de Gestão Financeira Familiar",
    version="1.0.0",
    generate_unique_id_function=gerar_operation_id,
)

# CORS
allowed_origins_raw = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000,http://localhost:5174")
allowed_origins = [origin.strip() for origin in allowed_origins_raw.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Captura erros de credenciais do Firestore antes que derrubem o servidor
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    error_str = str(exc)
    if "invalid_grant" in error_str or "Invalid JWT" in error_str:
        return JSONResponse(
            status_code=503,
            content={"detail": "Serviço temporariamente indisponível. Erro de autenticação com o banco de dados."}
        )
    if "RetryError" in type(exc).__name__ or "ServiceUnavailable" in type(exc).__name__:
        return JSONResponse(
            status_code=503,
            content={"detail": "Serviço temporariamente indisponível. Tente novamente em instantes."}
        )
    raise exc


@app.get("/")
def raiz():
    return {"mensagem": "FinView API está funcionando!", "versao": "1.0.0"}


@app.head("/")
def raiz_head():
    return {}


@app.get("/health")
def verificar_saude():
    return {"status": "ok"}


@app.head("/health")
def verificar_saude_head():
    return {}

# Registrar rotas
app.include_router(accounts_router, prefix="/api")
app.include_router(revenues_router, prefix="/api")
app.include_router(expenses_router, prefix="/api")
app.include_router(categories_router, prefix="/api")
app.include_router(cards_router, prefix="/api")
app.include_router(invoices_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(alerts_router, prefix="/api")
app.include_router(api_tokens_router, prefix="/api")

# Servidor MCP em /mcp: expõe as rotas de negócio como ferramentas.
# Deve ser criado depois de registrar todas as rotas.
# A autenticação aceita o token de acesso pessoal (Authorization: Bearer fv_...)
# e o mesmo header é repassado às rotas, que isolam os dados por usuário.
# A tag "Tokens" fica de fora de include_tags de propósito.
mcp = FastApiMCP(
    app,
    name="FinView",
    description="Gestão financeira: carteiras, receitas, despesas, cartões, faturas, relatórios e alertas.",
    include_tags=[
        "Accounts", "Revenues", "Expenses", "Categories",
        "Cards", "Invoices", "Dashboard", "Reports", "Alerts",
    ],
    auth_config=AuthConfig(dependencies=[Depends(verificar_token)]),
)
mcp.mount_http()
