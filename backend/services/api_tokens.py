"""
Tokens de acesso pessoais (usados para conectar clientes MCP).

Ficam na coleção de nível raiz `apiTokens`, porque o login por token precisa
achar o dono a partir do token, sem saber o userId antes.
O token em texto puro nunca é salvo: guardamos apenas o hash SHA-256.
Como o token tem 256 bits aleatórios, o hash simples é suficiente.
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from google.cloud.firestore import SERVER_TIMESTAMP
from google.cloud.firestore_v1.base_query import FieldFilter

from config.firebase import db

COLLECTION = "apiTokens"
TOKEN_PREFIX = "fv_"
MAX_TOKENS_PER_USER = 10
# Evita uma escrita no Firestore a cada requisição feita com o token.
LAST_USED_UPDATE_INTERVAL = timedelta(minutes=5)


def is_api_token(value: str) -> bool:
    return value.startswith(TOKEN_PREFIX)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _to_iso(value):
    return value.isoformat() if isinstance(value, datetime) else None


def _serialize(doc) -> dict:
    data = doc.to_dict()
    return {
        "id": doc.id,
        "name": data.get("name"),
        "prefix": data.get("prefix"),
        "createdAt": _to_iso(data.get("createdAt")),
        "lastUsedAt": _to_iso(data.get("lastUsedAt")),
    }


def _user_docs(user_id: str):
    query = db.collection(COLLECTION).where(filter=FieldFilter("userId", "==", user_id))
    return list(query.stream())


def count_tokens(user_id: str) -> int:
    return len(_user_docs(user_id))


def create_token(user_id: str, name: str) -> dict:
    """Cria o token. O valor em texto puro só existe na resposta desta chamada."""
    token = TOKEN_PREFIX + secrets.token_urlsafe(32)
    doc_ref = db.collection(COLLECTION).document()
    doc_ref.set({
        "userId": user_id,
        "name": name,
        "prefix": token[:8],
        "tokenHash": hash_token(token),
        "createdAt": SERVER_TIMESTAMP,
        "lastUsedAt": None,
    })
    return {"id": doc_ref.id, "name": name, "prefix": token[:8], "token": token}


def list_tokens(user_id: str) -> list:
    tokens = [_serialize(doc) for doc in _user_docs(user_id)]
    tokens.sort(key=lambda t: t["createdAt"] or "", reverse=True)
    return tokens


def revoke_token(user_id: str, token_id: str) -> bool:
    doc_ref = db.collection(COLLECTION).document(token_id)
    doc = doc_ref.get()
    # Responde "não encontrado" também quando o token é de outro usuário.
    if not doc.exists or doc.to_dict().get("userId") != user_id:
        return False
    doc_ref.delete()
    return True


def resolve_token(token: str):
    """Devolve o userId dono do token, ou None se ele não existir (ou foi revogado)."""
    query = (
        db.collection(COLLECTION)
        .where(filter=FieldFilter("tokenHash", "==", hash_token(token)))
        .limit(1)
    )
    docs = list(query.stream())
    if not docs:
        return None

    doc = docs[0]
    data = doc.to_dict()

    last_used = data.get("lastUsedAt")
    now = datetime.now(timezone.utc)
    if last_used is None or now - last_used > LAST_USED_UPDATE_INTERVAL:
        doc.reference.update({"lastUsedAt": SERVER_TIMESTAMP})

    return data.get("userId")
