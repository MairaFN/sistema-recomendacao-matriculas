import json
from agente.combinacoes import gerar_combinacoes

ARQUIVO_DADOS = "dados_aluno.json"
ARQUIVO_ANALISADO = "historico_analisado.json"
ARQUIVO_RESULTADO = "grade_recomendada.json"

# 1 - CALCULAR A PONTUAÇÃO DE UMA GRADE
def calcular_pontuacao(grade, carga_minima, carga_maxima, maior_periodo):

    disciplinas = grade["disciplinas"]
    carga_horaria = grade["carga_horaria"]

    pontuacao = 0

    for item in disciplinas:

        disciplina = item["disciplina"]

        periodo = int(disciplina.get("periodo") or maior_periodo)
        tipo = disciplina["tipo"]

        if tipo != "optativa":
            pontuacao += 2000
        else:
            pontuacao += 500

        bonus_periodo = (maior_periodo - periodo) * 100
        pontuacao += bonus_periodo

    if not carga_minima <= carga_horaria <= carga_maxima:
        pontuacao -= 500
    
    if carga_maxima == carga_minima:
        pontuacao_carga = 500
    else:
        pontuacao_carga = ((carga_horaria - carga_minima)/ (carga_maxima - carga_minima)) * 500
    pontuacao += pontuacao_carga

    dificuldades = [int(item["disciplina"]["dificuldade"]) for item in disciplinas]

    if dificuldades:
        dificuldade_media = (sum(dificuldades) / len(dificuldades))
        penalidade_dificuldade = ((dificuldade_media - 1) / 4) * 500
        pontuacao -= penalidade_dificuldade
    return pontuacao

# 2 - ESCOLHER E SALVAR A MELHOR GRADE
def gerar_melhor_grade():

    with open("dados_aluno.json", "r", encoding="utf-8") as arquivo:
        dados_aluno = json.load(arquivo)

    with open("historico_analisado.json", "r", encoding="utf-8") as arquivo:
        historico = json.load(arquivo)

    carga_minima = dados_aluno["carga_horaria_minima"]
    carga_maxima = dados_aluno["carga_horaria_maxima"]

    disciplinas = historico["disciplinas_disponiveis"]
    maior_periodo = max([int(disciplina["periodo"]) for disciplina in disciplinas if disciplina.get("periodo") is not None], default=1)

    grades = gerar_combinacoes(disciplinas, carga_minima, carga_maxima)

    if not grades:
        return None

    for grade in grades:

        grade["pontuacao"] = calcular_pontuacao(grade, carga_minima, carga_maxima, maior_periodo)

    melhor_grade = max(grades, key=lambda grade: grade["pontuacao"])

    with open("grade_recomendada.json", "w", encoding="utf-8") as arquivo:
        json.dump(melhor_grade, arquivo, ensure_ascii=False, indent=4)

    return melhor_grade