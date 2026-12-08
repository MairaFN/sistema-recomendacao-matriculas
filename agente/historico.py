import json
from pathlib import Path

CAMINHO_JSON = Path(__file__).resolve().parent.parent / "dados" / "disciplinas.json"

APROVADO = "aprovado"
REPROVADO = "reprovado"
CURSANDO = "cursando"


def carregar_disciplinas(caminho=CAMINHO_JSON):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)["disciplinas"]


def _situacao_final(historico):
    # Uma situação por disciplina (aprovado > cursando > reprovado)
    prioridade = {APROVADO: 3, CURSANDO: 2, REPROVADO: 1}
    resultado = {}
    for registro in historico:
        codigo = registro["codigo"]
        situacao = registro["situacao"].strip().lower()
        atual = resultado.get(codigo)
        if atual is None or prioridade.get(situacao, 0) > prioridade.get(atual, 0):
            resultado[codigo] = situacao
    return resultado


def analisar_historico(historico, disciplinas=None):
    # historico: [{"codigo": "GRAD.00112", "situacao": "aprovado"}, ...]
    if disciplinas is None:
        disciplinas = carregar_disciplinas()

    situacoes = _situacao_final(historico)

    aprovadas = [d for d in disciplinas if situacoes.get(d["codigo"]) == APROVADO]
    cursando = [d for d in disciplinas if situacoes.get(d["codigo"]) == CURSANDO]
    reprovadas = [d for d in disciplinas if situacoes.get(d["codigo"]) == REPROVADO]

    # Pendente: não aprovada nem cursando (periodo 0 = optativa)
    nao_concluidas = [
        d for d in disciplinas if situacoes.get(d["codigo"]) not in (APROVADO, CURSANDO)
    ]
    pendentes = [d for d in nao_concluidas if d["periodo"] > 0]
    optativas_pendentes = [d for d in nao_concluidas if d["periodo"] == 0]

    return {
        "aprovadas": aprovadas,
        "cursando": cursando,
        "reprovadas": reprovadas,
        "pendentes": pendentes,
        "optativas_pendentes": optativas_pendentes,
        "carga_horaria_aprovada": sum(d["carga_horaria"] for d in aprovadas),
    }

