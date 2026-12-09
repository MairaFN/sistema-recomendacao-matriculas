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

# 4 - CRIAR ARQUIVO COM HISTÓRICO ANALISADO 
def gerar_historico_analisado():

    with open("dados_aluno.json", "r", encoding="utf-8") as arquivo:
        dados_aluno = json.load(arquivo)

    historico = dados_aluno["historico_academico"]
    disciplinas = carregar_disciplinas()
    resultado = analisar_historico(historico, disciplinas)

    dados_analisados = {
        "concluidas": resultado["concluidas"],
        "obrigatorias_pendentes": resultado["obrigatorias_pendentes"],
        "optativas_pendentes": resultado["optativas_pendentes"],
    }

    with open("historico_analisado.json", "w", encoding="utf-8") as arquivo:
        json.dump(dados_analisados, arquivo,ensure_ascii=False, indent=4)
        
    return dados_analisados