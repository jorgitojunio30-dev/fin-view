from fastapi import APIRouter, Depends, HTTPException, Request
from middleware.auth import verificar_token_firebase
from services.api_tokens import (
    MAX_TOKENS_PER_USER, count_tokens, create_token, list_tokens, revoke_token
)
from .schemas import ApiTokenCreate

# Rotas de gerenciamento exigem login na plataforma (Firebase) e não são
# expostas como ferramentas MCP (a tag "Tokens" fica fora do include_tags).
router = APIRouter(
    prefix="/tokens",
    tags=["Tokens"],
    dependencies=[Depends(verificar_token_firebase)]
)


@router.get("/")
def get_tokens(request: Request):
    return list_tokens(request.state.user_id)


@router.post("/")
def post_token(payload: ApiTokenCreate, request: Request):
    user_id = request.state.user_id
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Informe um nome para o token.")
    if count_tokens(user_id) >= MAX_TOKENS_PER_USER:
        raise HTTPException(
            status_code=400,
            detail=f"Limite de {MAX_TOKENS_PER_USER} tokens atingido. Revogue algum antes de criar outro."
        )
    # O token em texto puro só é devolvido aqui, uma única vez.
    return create_token(user_id, name)


@router.delete("/{token_id}")
def delete_token(token_id: str, request: Request):
    if not revoke_token(request.state.user_id, token_id):
        raise HTTPException(status_code=404, detail="Token não encontrado")
    return {"message": "Token revogado com sucesso"}
