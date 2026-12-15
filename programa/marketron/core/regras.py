"""Motor de regras editável: condição -> ação, sem programação.

A condição é um JSON simples, avaliado contra um contexto de fatos:
    {"campo": "ctr", "op": "<", "valor": 0.01}

As ações são nomes conhecidos pelo programa. Cada execução fica registrada em
`eventos`, para que o histórico de automações mostre o que foi decidido.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from . import db

OPERADORES: dict[str, Callable[[Any, Any], bool]] = {
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}

DESCRICAO_ACOES = {
    "preparar_campanha": "Prepara uma campanha de lançamento com os materiais disponíveis.",
    "suspender_divulgacao": "Suspende a divulgação do link ou material afetado.",
    "bloquear_publicacao": "Bloqueia a publicação por conteúdo repetido.",
    "testar_alternativa": "Enfileira um teste A/B com um formato alternativo.",
    "priorizar_formato": "Marca o formato vencedor como prioritário na agenda.",
    "adiar_tarefa": "Adia a tarefa para o próximo período livre.",
    "bloquear_integracao": "Desliga a integração que passou a cobrar.",
    "solicitar_material": "Cria uma pendência de material para o produto.",
    "remover_email": "Remove o contato das campanhas de e-mail.",
    "suspender_automacao": "Suspende a automação afetada até revisão.",
}


def _avaliar(condicao: dict, contexto: dict) -> bool:
    campo = condicao.get("campo")
    if campo not in contexto:
        return False
    valor = contexto.get(campo)
    alvo = condicao.get("valor")
    op = condicao.get("op", "==")
    try:
        if isinstance(valor, str) and isinstance(alvo, str) and op in ("==", "!="):
            iguais = valor.strip().lower() == alvo.strip().lower()
            return iguais if op == "==" else not iguais
        if op == "contem":
            return str(alvo).lower() in str(valor).lower()
        if op == "existe":
            return (valor is not None) == bool(alvo)
        comparador = OPERADORES.get(op)
        if comparador is None:
            return False
        return bool(comparador(float(valor), float(alvo)))
    except (TypeError, ValueError):
        return False


def executar_acao(acao: str, contexto: dict) -> dict:
    """Aplica a ação e devolve o que foi feito, sem efeito externo."""
    detalhe = {
        "preparar_campanha": f"Campanha preparada para {contexto.get('produto', 'produto')}.",
        "suspender_divulgacao": "Divulgação suspensa até a verificação do link.",
        "bloquear_publicacao": "Publicação bloqueada por similaridade com material anterior.",
        "testar_alternativa": "Alternativa de formato enfileirada para teste.",
        "priorizar_formato": "Formato com bom desempenho priorizado.",
        "adiar_tarefa": "Tarefa adiada para a próxima janela livre.",
        "bloquear_integracao": "Integração paga bloqueada preventivamente.",
        "solicitar_material": "Pendência de imagens criada.",
        "remover_email": "Contato removido das campanhas de e-mail.",
        "suspender_automacao": "Automação suspensa até revisão das regras da plataforma.",
    }.get(acao, f"Ação '{acao}' registrada.")
    db.registrar_evento("regra", "motor_de_regras", detalhe)
    return {"acao": acao, "detalhe": detalhe}


def executar(contexto: dict) -> list[dict]:
    """Roda todas as regras ativas, em ordem de prioridade."""
    resultados: list[dict] = []
    regras = db.consultar(
        "SELECT * FROM regras WHERE ativa = 1 ORDER BY prioridade ASC, id ASC"
    )
    for regra in regras:
        try:
            condicao = json.loads(regra["condicao"] or "{}")
        except json.JSONDecodeError:
            continue
        if _avaliar(condicao, contexto):
            resultado = executar_acao(regra["acao"], contexto)
            resultado["regra"] = regra["nome"]
            resultados.append(resultado)
    return resultados


def salvar(regra_id: int | None, nome: str, condicao: str, acao: str,
           prioridade: int = 5, ativa: bool = True) -> int:
    if regra_id:
        db.atualizar(
            "UPDATE regras SET nome = ?, condicao = ?, acao = ?, prioridade = ?, ativa = ? WHERE id = ?",
            (nome, condicao, acao, prioridade, 1 if ativa else 0, regra_id),
        )
        return regra_id
    return db.inserir(
        "INSERT INTO regras (nome, condicao, acao, prioridade, ativa, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
        (nome, condicao, acao, prioridade, 1 if ativa else 0, db.agora()),
    )


def alternar(regra_id: int) -> None:
    db.atualizar("UPDATE regras SET ativa = 1 - ativa WHERE id = ?", (regra_id,))
