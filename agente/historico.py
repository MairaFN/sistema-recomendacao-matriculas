import streamlit as st
import json
from banco.consultas import consultar_ofertas_com_horarios
from banco.conexao import obter_conexao
from agente.regras import filtrar_por_prerequisitos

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
    ofertas_por_disciplina = consultar_ofertas_com_horarios()

    disponiveis = []
    indisponiveis = []
    nao_ofertadas = []

    for disciplina in pendentes:

        turmas = ofertas_por_disciplina.get(disciplina["codigo"], [])
        if not turmas:
            nao_ofertadas.append(disciplina)
            continue
    
        cabe = any(horarios and all(horario in livres for horario in horarios) for horarios in turmas)
        if cabe:
            disponiveis.append(disciplina)
        else:
            indisponiveis.append(disciplina)

    return disponiveis, indisponiveis, nao_ofertadas

# 5 - CRIAR ARQUIVO COM HISTÓRICO ANALISADO 
def gerar_historico_analisado():

    with open("dados_aluno.json", "r", encoding="utf-8") as arquivo:
        dados_aluno = json.load(arquivo)

    historico = dados_aluno["historico_academico"]

    disponibilidade = dados_aluno["disponibilidade"]

    disciplinas = carregar_disciplinas()

    resultado = analisar_historico(historico, disciplinas)

    pendentes = (resultado["obrigatorias_pendentes"] + resultado["optativas_pendentes"])
    
    disponiveis, indisponiveis, nao_ofertadas = separar_por_disponibilidade(pendentes, disponibilidade)

    concluidas_codigos = {disciplina["codigo"] for disciplina in resultado["concluidas"]}

    conexao = obter_conexao()

    try:
        disponiveis, bloqueadas_prerequisitos = (filtrar_por_prerequisitos(disciplinas_disponiveis=disponiveis, concluidas=concluidas_codigos, conn=conexao))
    finally:
        conexao.close()

    dados_analisados = {
        "concluidas": resultado["concluidas"],
        "obrigatorias_pendentes": resultado["obrigatorias_pendentes"],
        "optativas_pendentes": resultado["optativas_pendentes"],
        "disciplinas_disponiveis": disponiveis,
        "disciplinas_fora_horario": indisponiveis,
        "disciplinas_nao_ofertadas": nao_ofertadas,
        "disciplinas_bloqueadas_prerequisitos": bloqueadas_prerequisitos
    }

    with open("historico_analisado.json", "w", encoding="utf-8") as arquivo:
        json.dump(dados_analisados, arquivo,ensure_ascii=False, indent=4)

    gerar_justificativas_txt(dados_analisados)
    gerar_disciplinas_aptas_txt(dados_analisados)
    
    return dados_analisados

# 6. GERAR DADOS
def gerar_justificativas_txt(dados_analisados):

    linhas = []

    def adicionar_secao(titulo, disciplinas, justificativa=None):
        linhas.append("\n" + "=" * 55)
        linhas.append(titulo.upper())
        linhas.append("=" * 55)

        if not disciplinas:
            linhas.append("Nenhuma disciplina nesta categoria.")
            return

        for disciplina in disciplinas:
            linhas.append(f"\n- {disciplina['nome']} ({disciplina['codigo']})")

            if justificativa:
                linhas.append(f"  Justificativa: {justificativa(disciplina)}")

    adicionar_secao(
        "Disciplinas concluídas",
        dados_analisados["concluidas"],
    )

    adicionar_secao(
        "Disciplinas fora do horário de disponibilidade",
        dados_analisados["disciplinas_fora_horario"],
    )

    adicionar_secao(
        "Disciplinas não ofertadas",
        dados_analisados["disciplinas_nao_ofertadas"],
    )

    adicionar_secao(
        "Disciplinas bloqueadas por pré-requisitos",
        dados_analisados["disciplinas_bloqueadas_prerequisitos"],
    )

    with open("justificativas.txt", "w", encoding="utf-8") as arquivo:
        arquivo.write(
            "RELATÓRIO DE ANÁLISE DO HISTÓRICO ACADÊMICO\n"
        )
        arquivo.write("\n".join(linhas))

    return "justificativas.txt"

def gerar_disciplinas_aptas_txt(dados_analisados):

    linhas = []

    linhas.append("=" * 55)
    linhas.append("DISCIPLINAS APTAS PARA CURSAR")
    linhas.append("=" * 55)

    disciplinas = dados_analisados["disciplinas_disponiveis"]

    if not disciplinas:
        linhas.append("\nNenhuma disciplina apta para cursar no momento.")
    else:
        for disciplina in disciplinas:
            linhas.append(
                f"\n- {disciplina['nome']} ({disciplina['codigo']})"
            )

    with open("disciplinas_aptas.txt", "w", encoding="utf-8") as arquivo:
        arquivo.write("\n".join(linhas))

    return "disciplinas_aptas.txt"