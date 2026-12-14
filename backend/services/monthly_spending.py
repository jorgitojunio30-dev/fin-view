"""
Consolidação dos gastos de um mês: despesas + compras de cartão de crédito.

Função pura (sem acesso ao Firestore) para poder ser testada sem credenciais.

Regra de contabilização: o gasto de cartão é a soma das parcelas das compras
(cardPurchases) do mês. A fatura (invoices) é apenas o pagamento dessas compras
e por isso NÃO entra no total, para não contar o mesmo valor duas vezes
(ver o docstring de pay_invoice em routes/invoices.py).
"""


def _money(value) -> float:
    return round(float(value or 0), 2)


def _by_category(items: list) -> list:
    totals = {}
    for item in items:
        name = item.get("category") or "Outros"
        totals[name] = totals.get(name, 0) + (item.get("amount") or 0)
    result = [{"name": name, "value": _money(value)} for name, value in totals.items()]
    result.sort(key=lambda c: c["value"], reverse=True)
    return result


def _expense_item(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "date": e.get("date"),
        "description": e.get("description"),
        "category": e.get("category"),
        "amount": _money(e.get("amount")),
        "type": e.get("type"),
        "status": e.get("status", "realizado"),
        "accountId": e.get("accountId"),
    }


def _purchase_item(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "date": p.get("date"),
        "description": p.get("description"),
        "category": p.get("category"),
        "amount": _money(p.get("amount")),
        "currentInstallment": p.get("currentInstallment"),
        "installments": p.get("installments"),
        "totalAmount": _money(p.get("totalAmount")),
    }


def _invoice_summary(invoice):
    if not invoice:
        return None
    return {
        "id": invoice.get("id"),
        "status": invoice.get("status"),
        "totalAmount": _money(invoice.get("totalAmount")),
        "dueDate": invoice.get("dueDate"),
        "paidAt": invoice.get("paidAt"),
        "accountId": invoice.get("accountId"),
    }


def consolidar_gastos_mes(month: str, expenses: list, purchases: list,
                          cards: list, invoices: list) -> dict:
    expense_items = [_expense_item(e) for e in sorted(expenses, key=lambda e: e.get("date") or "")]

    exp_total = sum(e["amount"] for e in expense_items)
    exp_realized = sum(e["amount"] for e in expense_items if e["status"] == "realizado")
    exp_pending = sum(e["amount"] for e in expense_items if e["status"] == "pendente")
    exp_fixed = sum(e["amount"] for e in expense_items if e["type"] == "fixa")
    exp_variable = sum(e["amount"] for e in expense_items if e["type"] == "variavel")

    cards_by_id = {c["id"]: c for c in cards}
    invoices_by_card = {}
    for inv in invoices:
        invoices_by_card.setdefault(inv.get("cardId"), inv)

    purchases_by_card = {}
    for p in sorted(purchases, key=lambda p: p.get("date") or ""):
        purchases_by_card.setdefault(p.get("cardId"), []).append(p)

    card_ids = list(cards_by_id.keys())
    # Compras de um cartão que não existe mais ainda contam no total.
    card_ids += [cid for cid in purchases_by_card if cid not in cards_by_id]

    card_entries = []
    for card_id in card_ids:
        card = cards_by_id.get(card_id, {})
        card_purchases = purchases_by_card.get(card_id, [])
        invoice = invoices_by_card.get(card_id)
        total = sum(_money(p.get("amount")) for p in card_purchases)
        limit = card.get("limit") or 0
        card_entries.append({
            "cardId": card_id,
            "name": card.get("name"),
            "lastDigits": card.get("lastDigits"),
            "closingDay": card.get("closingDay"),
            "dueDay": card.get("dueDay"),
            "limit": _money(limit),
            "total": _money(total),
            "limitUsedPercent": round(total / limit * 100, 1) if limit else None,
            # Status registrado da fatura ("aberta", "fechada" ou "paga"), ou "nao_registrada" se ainda não existe fatura.
            "invoiceStatus": (invoice.get("status") or "aberta") if invoice else "nao_registrada",
            "invoice": _invoice_summary(invoice),
            "purchases": [_purchase_item(p) for p in card_purchases],
        })

    cards_total = sum(c["total"] for c in card_entries)

    return {
        "month": month,
        "totalSpending": _money(exp_total + cards_total),
        "expenses": {
            "total": _money(exp_total),
            "realized": _money(exp_realized),
            "pending": _money(exp_pending),
            "fixed": _money(exp_fixed),
            "variable": _money(exp_variable),
            "count": len(expense_items),
            "byCategory": _by_category(expense_items),
            "items": expense_items,
        },
        "cards": {
            "total": _money(cards_total),
            "items": card_entries,
        },
        # Despesas + compras de cartão, agrupadas por categoria.
        "byCategory": _by_category(
            expense_items + [{"category": p.get("category"), "amount": p.get("amount")} for p in purchases]
        ),
    }
