import streamlit as st
import json
from banco.conexao import obter_conexao

# 1 - COLETAR AS INFORMAÇÕES DAS DISCIPLINAS DO BANCO 
@st.cache_data
def carregar_disciplinas():
    conexao_banco = obter_conexao()
    disciplinas = conexao_banco.execute("""SELECT * FROM disciplinas""").fetchall()
    conexao_banco.close()

    return [dict(disciplina) for disciplina in disciplinas]

# 2 - VERIFICAR A SITUAÇÃO DE CADA DISCIPLINA
def situacao_final(historico, codigo):
    return "Concluída" if historico.get(codigo) == "Concluída" else "Pendente"

# 3 - CRIAR LISTA PARA CADA SITUAÇÃO
def analisar_historico(historico, disciplinas):
    concluidas = []
    obrigatorias_pendentes = []
    optativas_pendentes = []

    for disciplina in disciplinas:
        if situacao_final(historico, disciplina["codigo"]) == "Concluída":
            concluidas.append(disciplina)
        elif disciplina["tipo"] == "optativa":
            optativas_pendentes.append(disciplina)
        else:
            obrigatorias_pendentes.append(disciplina)
    return {
        "concluidas": concluidas,
        "obrigatorias_pendentes": obrigatorias_pendentes,
        "optativas_pendentes": optativas_pendentes,
    }

# 4 - CRIAR LISTA DE DISPONIBILIDADE 
DIAS = {
    "Segunda-feira": 1,
    "Terça-feira": 2,
    "Quarta-feira": 3,
    "Quinta-feira": 4,
    "Sexta-feira": 5,
}

def janelas_livres(disponibilidade):
    livres = set()
    for dia, janelas in disponibilidade.items():
        for janela in janelas:
            inicio, fim = janela.split(" às ")
            livres.add((DIAS[dia], inicio, fim))
    return livres

def separar_por_disponibilidade(pendentes, disponibilidade):
    livres = janelas_livres(disponibilidade)
    conexao_banco = obter_conexao()
    try:
        linhas = conexao_banco.execute("""
            SELECT d.codigo AS disciplina_codigo,
                   t.id AS turma_id,
                   h.dia_semana,
                   h.inicio,
                   h.fim
            FROM disciplinas AS d
            JOIN turmas AS t ON t.disciplina_codigo = d.codigo
            JOIN horarios AS h ON h.turma_id = t.id
            WHERE t.semestre = (SELECT MAX(semestre) FROM turmas)
            ORDER BY d.codigo, t.id, h.dia_semana, h.inicio
        """).fetchall()
    finally:
        conexao_banco.close()

    horarios_por_turma = {}
    for linha in linhas:
        chave = (linha["disciplina_codigo"], linha["turma_id"])
        horarios_por_turma.setdefault(chave, []).append(
            (linha["dia_semana"], linha["inicio"], linha["fim"])
        )

    ofertas_por_disciplina = {}
    for (codigo, _), horarios in horarios_por_turma.items():
        ofertas_por_disciplina.setdefault(codigo, []).append(horarios)

    disponiveis = []
    indisponiveis = []

    for disciplina in pendentes:
        turmas = ofertas_por_disciplina.get(disciplina["codigo"], [])
        cabe = any(horarios and all(horario in livres for horario in horarios) for horarios in turmas)
        if cabe:
            disponiveis.append(disciplina)
        else:
            indisponiveis.append(disciplina)

    return disponiveis, indisponiveis

# 5 - CRIAR ARQUIVO COM HISTÓRICO ANALISADO 
def gerar_historico_analisado():

    with open("dados_aluno.json", "r", encoding="utf-8") as arquivo:
        dados_aluno = json.load(arquivo)

    historico = dados_aluno["historico_academico"]
    disponibilidade = dados_aluno["disponibilidade"]

    disciplinas = carregar_disciplinas()
    resultado = analisar_historico(historico, disciplinas)

    pendentes = (resultado["obrigatorias_pendentes"] + resultado["optativas_pendentes"])
    
    disponiveis, indisponiveis = separar_por_disponibilidade(
        pendentes, disponibilidade
    )

    dados_analisados = {
        "concluidas": resultado["concluidas"],
        "obrigatorias_pendentes": resultado["obrigatorias_pendentes"],
        "optativas_pendentes": resultado["optativas_pendentes"],
        "disciplinas_disponiveis": disponiveis,
        "disciplinas_indisponiveis": indisponiveis
    }

    with open("historico_analisado.json", "w", encoding="utf-8") as arquivo:
        json.dump(dados_analisados, arquivo,ensure_ascii=False, indent=4)
        
    return dados_analisados