import json
import os
from datetime import datetime

ARQUIVO_FEEDBACK = "feedback.json"


def _ler(caminho):
    if not os.path.exists(caminho):
        return {}
    with open(caminho, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def registrar_feedback(aluno, recomendadas, aceitas, caminho=ARQUIVO_FEEDBACK):
    dados = _ler(caminho)
    recusadas = [codigo for codigo in recomendadas if codigo not in aceitas]

    dados.setdefault(aluno, []).append({
        "data": datetime.now().isoformat(timespec="seconds"),
        "recomendadas": recomendadas,
        "aceitas": aceitas,
        "recusadas": recusadas,
    })

    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=4)


def analisar_feedbacks(aluno, caminho=ARQUIVO_FEEDBACK):
    vezes_recomendada = {}
    vezes_aceita = {}

    for registro in _ler(caminho).get(aluno, []):
        for codigo in registro["recomendadas"]:
            vezes_recomendada[codigo] = vezes_recomendada.get(codigo, 0) + 1
        for codigo in registro["aceitas"]:
            vezes_aceita[codigo] = vezes_aceita.get(codigo, 0) + 1

    return {codigo: vezes_aceita.get(codigo, 0) / total for codigo, total in vezes_recomendada.items()}


def calcular_bonus(aluno, fator=400, caminho=ARQUIVO_FEEDBACK):
    taxas = analisar_feedbacks(aluno, caminho)
    return {codigo: (taxa - 0.5) * 2 * fator for codigo, taxa in taxas.items()}