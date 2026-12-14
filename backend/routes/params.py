"""Parâmetros de consulta reutilizados nas rotas, com descrição.

As descrições aparecem na documentação (/docs) e nas ferramentas MCP.
"""
from typing import Annotated, Optional

from fastapi import Query

MonthQuery = Annotated[
    Optional[str],
    Query(description="Mês de referência no formato YYYY-MM (ex.: 2026-12). Se omitido, usa o mês atual ou não filtra, conforme a rota.")
]

# Versão rígida, usada onde um mês inválido deve ser rejeitado.
StrictMonthQuery = Annotated[
    Optional[str],
    Query(
        description="Mês de referência no formato YYYY-MM (ex.: 2026-12). Se omitido, usa o mês atual.",
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
    )
]

AccountIdQuery = Annotated[
    Optional[str],
    Query(description="ID da carteira (campo 'id' de accounts_get_accounts) para filtrar.")
]

CardIdQuery = Annotated[
    Optional[str],
    Query(description="ID do cartão (campo 'id' de cards_get_cards) para filtrar.")
]

ScopeQuery = Annotated[
    str,
    Query(description='Alcance em séries recorrentes: "single" (somente este registro, padrão) ou "future" (este e os próximos da série).')
]
