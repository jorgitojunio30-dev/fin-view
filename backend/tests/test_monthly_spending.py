from services.monthly_spending import consolidar_gastos_mes

CARTAO_DIA_7 = {"id": "c7", "name": "Itau do dia 7", "lastDigits": "0686",
                "closingDay": 30, "dueDay": 7, "limit": 4000.0}
CARTAO_MASTER = {"id": "cm", "name": "Itau Master Card", "lastDigits": "3491",
                 "closingDay": 9, "dueDay": 16, "limit": 4000.0}


def despesa(id, amount, status, tipo="fixa", categoria="Moradia", date="2026-12-10T00:00:00"):
    return {"id": id, "amount": amount, "status": status, "type": tipo,
            "category": categoria, "description": id, "date": date, "accountId": "a1"}


def compra(id, cartao, amount, categoria="Outros", date="2026-12-02T00:00:00"):
    return {"id": id, "cardId": cartao, "amount": amount, "category": categoria,
            "description": id, "date": date, "totalAmount": amount,
            "currentInstallment": 1, "installments": 1}


def test_total_soma_despesas_e_compras_de_cartao_sem_contar_a_fatura():
    expenses = [
        despesa("d1", 1303.05, "realizado", categoria="Educação"),
        despesa("d2", 604.17, "pendente"),
        despesa("d3", 651.52, "pendente", tipo="variavel", categoria="Alimentação"),
    ]
    purchases = [
        compra("p1", "c7", 3859.24, "Alimentação"),
        compra("p2", "c7", 1303.82),
        compra("p3", "cm", 626.44),
    ]
    invoices = [{"id": "i1", "cardId": "c7", "status": "paga", "totalAmount": 5163.06}]

    r = consolidar_gastos_mes("2026-12", expenses, purchases, [CARTAO_DIA_7, CARTAO_MASTER], invoices)

    assert r["expenses"]["total"] == 2558.74
    assert r["cards"]["total"] == 5789.50
    # A fatura (5163.06) não entra no total: ela só paga as compras já somadas.
    assert r["totalSpending"] == 8348.24


def test_despesas_por_status_e_tipo():
    expenses = [
        despesa("d1", 100.0, "realizado"),
        despesa("d2", 50.5, "pendente"),
        despesa("d3", 20.0, "pendente", tipo="variavel"),
    ]
    r = consolidar_gastos_mes("2026-12", expenses, [], [], [])
    e = r["expenses"]
    assert (e["realized"], e["pending"]) == (100.0, 70.5)
    assert (e["fixed"], e["variable"]) == (150.5, 20.0)
    assert e["count"] == 3


def test_cartao_sem_fatura_e_cartao_com_fatura_paga():
    purchases = [compra("p1", "c7", 100.0), compra("p2", "cm", 40.0)]
    invoices = [{"id": "i1", "cardId": "c7", "status": "paga", "totalAmount": 100.0}]

    r = consolidar_gastos_mes("2026-12", [], purchases, [CARTAO_DIA_7, CARTAO_MASTER], invoices)

    por_id = {c["cardId"]: c for c in r["cards"]["items"]}
    assert por_id["c7"]["invoiceStatus"] == "paga"
    assert por_id["cm"]["invoiceStatus"] == "nao_registrada"
    assert por_id["cm"]["invoice"] is None
    assert por_id["cm"]["limitUsedPercent"] == 1.0  # 40 de 4000


def test_cartao_sem_compras_no_mes_aparece_com_total_zero():
    r = consolidar_gastos_mes("2026-12", [], [], [CARTAO_MASTER], [])
    assert r["cards"]["items"][0]["total"] == 0.0
    assert r["cards"]["items"][0]["purchases"] == []
    assert r["totalSpending"] == 0.0


def test_compra_de_cartao_removido_ainda_conta_no_total():
    r = consolidar_gastos_mes("2026-12", [], [compra("p1", "removido", 30.0)], [], [])
    assert r["cards"]["total"] == 30.0
    assert r["cards"]["items"][0]["name"] is None


def test_categorias_combinam_despesas_e_cartoes_em_ordem_decrescente():
    expenses = [despesa("d1", 100.0, "realizado", categoria="Saúde")]
    purchases = [compra("p1", "c7", 250.0, "Saúde"), compra("p2", "c7", 80.0, "Lazer")]
    r = consolidar_gastos_mes("2026-12", expenses, purchases, [CARTAO_DIA_7], [])
    assert r["byCategory"] == [{"name": "Saúde", "value": 350.0}, {"name": "Lazer", "value": 80.0}]


def test_arredonda_centavos():
    purchases = [compra("p1", "c7", 0.1), compra("p2", "c7", 0.2)]
    r = consolidar_gastos_mes("2026-12", [], purchases, [CARTAO_DIA_7], [])
    assert r["totalSpending"] == 0.3
