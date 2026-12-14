from fastapi import Request, HTTPException
from fastapi.concurrency import run_in_threadpool
from firebase_admin import auth

from services.api_tokens import is_api_token, resolve_token


def _extrair_bearer(request: Request) -> str:
    authorization = request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Token de autenticação não fornecido."
        )
    return authorization.split("Bearer ", 1)[1].strip()


def _autenticar_firebase(request: Request, token: str):
    try:
        decoded_token = auth.verify_id_token(token)
        request.state.user_id = decoded_token["uid"]
        request.state.user_email = decoded_token.get("email", "")
        request.state.auth_method = "firebase"
        return decoded_token
    except auth.ExpiredIdTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token expirado. Faça login novamente."
        )
    except auth.InvalidIdTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido."
        )
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Erro ao verificar autenticação."
        )


async def verificar_token(request: Request):
    """
    Autentica a requisição. Aceita dois tipos de token no header
    Authorization: Bearer <token>:
      - ID token do Firebase (login pelo navegador)
      - token de acesso pessoal, com prefixo "fv_" (clientes MCP)
    """
    token = _extrair_bearer(request)

    if is_api_token(token):
        try:
            # A consulta ao Firestore é bloqueante: roda fora do event loop.
            user_id = await run_in_threadpool(resolve_token, token)
        except Exception:
            raise HTTPException(
                status_code=401,
                detail="Erro ao verificar autenticação."
            )
        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="Token de acesso inválido ou revogado."
            )
        request.state.user_id = user_id
        request.state.user_email = ""
        request.state.auth_method = "api_token"
        return {"uid": user_id}

    return _autenticar_firebase(request, token)


async def verificar_token_firebase(request: Request):
    """
    Aceita somente o ID token do Firebase. Usada no gerenciamento dos tokens
    de acesso, para que um token de acesso não consiga criar ou listar outros.
    """
    token = _extrair_bearer(request)
    if is_api_token(token):
        raise HTTPException(
            status_code=403,
            detail="Esta ação exige login na plataforma."
        )
    return _autenticar_firebase(request, token)
