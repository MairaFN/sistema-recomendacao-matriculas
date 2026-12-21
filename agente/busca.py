import json
from banco.consultas import consultar_ofertas_com_horarios

MAX_DIFICULDADE_5 = 3
ARQUIVO_GRADES = "grades.json"

def horarios_conflitam(horario1, horario2):
    dia1, inicio1, fim1 = horario1
    dia2, inicio2, fim2 = horario2

    if dia1 != dia2:
        return False

    return inicio1 <= fim2 and inicio2 <= fim1

def verificar_conflitos(novos_horarios, horarios_ocupados):
    for novo in novos_horarios:
        for ocupado in horarios_ocupados:
            if horarios_conflitam(novo, ocupado):
                return True
    return False

def gerar_combinacoes(disciplinas, carga_minima, carga_maxima):
    ofertas = consultar_ofertas_com_horarios()
    grades = []

    def buscar(indice, grade_atual,carga_atual, dificuldade_5, horarios_ocupados):

        if carga_atual > carga_maxima:
            return

        if dificuldade_5 > MAX_DIFICULDADE_5:
            return

        if indice == len(disciplinas):
            if carga_atual >= carga_minima and carga_atual <= carga_maxima:
                grades.append({"disciplinas": grade_atual.copy(), "carga_horaria": carga_atual, "disciplinas_dificuldade_5": dificuldade_5 })
           
            return

        disciplina = disciplinas[indice]
        codigo = disciplina["codigo"]
        carga = int(disciplina["carga_horaria"])
        dificuldade = int(disciplina["peso"])

        turmas = ofertas.get(codigo, [])

        soma_dificuldades = dificuldade_5 + (1 if dificuldade == 5 else 0)
        if ( soma_dificuldades <= MAX_DIFICULDADE_5):

            for numero_turma, horarios_turma in enumerate(turmas):

                if verificar_conflitos(horarios_turma, horarios_ocupados):
                    continue

                nova_grade = grade_atual + [{"disciplina": disciplina, "turma": numero_turma, "horarios": horarios_turma}]
                novos_horarios = (horarios_ocupados + horarios_turma)

                buscar(indice + 1, nova_grade, carga_atual + carga, soma_dificuldades, novos_horarios)

        buscar(indice + 1, grade_atual, carga_atual, dificuldade_5, horarios_ocupados)

    buscar(indice=0, grade_atual=[], carga_atual=0, dificuldade_5=0,horarios_ocupados=[])

    with open(ARQUIVO_GRADES, "w", encoding="utf-8") as arquivo:
        json.dump(grades, arquivo, ensure_ascii=False, indent=4)

    return grades