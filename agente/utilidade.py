import json
from agente.busca import gerar_combinacoes
from agente.feedback import calcular_bonus

ARQUIVO_DADOS = "dados_aluno.json"
ARQUIVO_ANALISADO = "historico_analisado.json"
ARQUIVO_RESULTADO = "grade_recomendada.json"

# 1 - CALCULAR A PONTUAÇÃO DE UMA GRADE
def calcular_pontuacao(grade, carga_minima, carga_maxima, maior_periodo, bonus_feedback=None):
    bonus_feedback = bonus_feedback or {}

    disciplinas = grade["disciplinas"]
    carga_horaria = grade["carga_horaria"]

    pontuacao = 0

    for item in disciplinas:

        pontuacao += bonus_feedback.get(disciplina["codigo"], 0)

        
        disciplina = item["disciplina"]

        periodo = int(disciplina.get("periodo") or maior_periodo)
        tipo = disciplina["tipo"]

        if tipo != "optativa":
            pontuacao += 2000
        else:
            pontuacao += 500

        bonus_periodo = (maior_periodo - periodo) * 500
        pontuacao += bonus_periodo

    if carga_maxima == carga_minima:
        pontuacao_carga = 500
    else:
        pontuacao_carga = ((carga_horaria - carga_minima)/ (carga_maxima - carga_minima)) * 500
    pontuacao += pontuacao_carga

    dificuldades = [int(item["disciplina"]["peso"]) for item in disciplinas]

    if dificuldades:
        dificuldade_media = (sum(dificuldades) / len(dificuldades))
        penalidade_dificuldade = ((dificuldade_media - 1) / 4) * 500
        pontuacao -= penalidade_dificuldade
    return pontuacao

# 2 - CALCULAR O CRITÉRIO DE BLOQUEAMENTO DA GRADE
def calcular_criterio_blocagem(grade, obrigatorias_pendentes):

    total_por_periodo = {}
    selecionadas_por_periodo = {}

    for disciplina in obrigatorias_pendentes:
        periodo = disciplina.get("periodo")

        if periodo is None:
            continue

        periodo = str(periodo)
        total_por_periodo[periodo] = total_por_periodo.get(periodo, 0) + 1

    for item in grade["disciplinas"]:
        disciplina = item["disciplina"]

        if disciplina["tipo"] == "optativa":
            continue

        periodo = disciplina.get("periodo")

        if periodo is None:
            continue

        periodo = str(periodo)
        selecionadas_por_periodo[periodo] = selecionadas_por_periodo.get(periodo, 0) + 1

    periodos_completos = 0
    periodos_parciais = 0

    for periodo, total in total_por_periodo.items():
        selecionadas = selecionadas_por_periodo.get(periodo, 0)

        if selecionadas == total:
            periodos_completos += 1

        elif selecionadas > 0:
            periodos_parciais += 1

    return (periodos_completos, -periodos_parciais, len(grade["disciplinas"]), grade["pontuacao"])

# 3 - ESCOLHER E SALVAR A MELHOR GRADE
def gerar_melhor_grade(aluno=None):

    with open(ARQUIVO_DADOS, "r", encoding="utf-8") as arquivo:
        dados_aluno = json.load(arquivo)

    with open(ARQUIVO_ANALISADO, "r", encoding="utf-8") as arquivo:
        historico = json.load(arquivo)

    carga_minima = dados_aluno["carga_horaria_minima"]
    carga_maxima = dados_aluno["carga_horaria_maxima"]

    disciplinas = historico["disciplinas_disponiveis"]
    obrigatorias_pendentes = historico["obrigatorias_pendentes"]
    
    maior_periodo = max([int(disciplina["periodo"]) for disciplina in disciplinas if disciplina.get("periodo") is not None], default=1)

    carga_disponivel = sum(int(disciplina["carga_horaria"]) for disciplina in disciplinas)
    carga_minima_original = carga_minima

    if carga_disponivel < carga_minima:
        carga_minima = carga_disponivel

    if carga_disponivel < carga_maxima:
        carga_maxima = carga_disponivel
    
    grades = gerar_combinacoes(disciplinas, carga_minima, carga_maxima)
    
    if not grades:
            return None
        bonus_feedback = calcular_bonus(aluno) if aluno else {}
    for grade in grades:
      grade["pontuacao"] = calcular_pontuacao(grade, carga_minima, carga_maxima, maior_periodo, bonus_feedback)

    melhor_grade = max(grades, key=lambda grade: calcular_criterio_blocagem(grade, obrigatorias_pendentes))

    with open("grade_recomendada.json", "w", encoding="utf-8") as arquivo:
           json.dump(melhor_grade, arquivo, ensure_ascii=False, indent=4)

    melhor_grade["carga_minima_original"] = carga_minima_original
    melhor_grade["carga_minima_ajustada"] = carga_minima
   
    return melhor_grade