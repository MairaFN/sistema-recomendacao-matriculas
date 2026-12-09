CONCLUIDA = "Concluída"
PENDENTE = "Pendente"


def _situacao_final(historico, codigo):
    return CONCLUIDA if historico.get(codigo) == CONCLUIDA else PENDENTE


def analisar_historico(historico, disciplinas):
    concluidas = []
    obrigatorias_pendentes = []
    optativas_pendentes = []

    for d in disciplinas:
        if _situacao_final(historico, d["codigo"]) == CONCLUIDA:
            concluidas.append(d)
        elif d["tipo"] == "optativa":
            optativas_pendentes.append(d)
        else:
            obrigatorias_pendentes.append(d)

    return {
        "concluidas": concluidas,
        "obrigatorias_pendentes": obrigatorias_pendentes,
        "optativas_pendentes": optativas_pendentes,
        "carga_horaria_concluida": sum(d["carga_horaria"] for d in concluidas),
    }