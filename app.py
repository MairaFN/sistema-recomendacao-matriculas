
import streamlit as st
from banco.conexao import obter_conexao
import json
from agente.historico import analisar_historico
from agente.historico import gerar_historico_analisado
import os
from agente.historico import analisar_historico, separar_por_disponibilidade

st.set_page_config(
    page_title="Sistema de Matrícula",
    layout="wide"
)

st.sidebar.title("Sistema de Matrícula")
pagina = st.sidebar.radio("Navegação", ["Histórico acadêmico", "Disponibilidade", "Resultado"] )

ARQUIVO_DADOS = "dados_aluno.json"

# 1 - COLETAR AS INFORMAÇÕES DAS DISCIPLINAS DO BANCO 
@st.cache_data
def carregar_disciplinas():
    conexao_banco = obter_conexao()
    disciplinas = conexao_banco.execute("""SELECT * FROM disciplinas""").fetchall()
    conexao_banco.close()

    return [dict(disciplina) for disciplina in disciplinas]

disciplinas = carregar_disciplinas()

# 2 - INICIALIZAR OS DADOS DO HISTÓRICO
if "historico" not in st.session_state:
    st.session_state.historico = {}

for disciplina in disciplinas:
    codigo = disciplina["codigo"]
    chave = f"status_{codigo}"

    if chave not in st.session_state:
        st.session_state[chave] = st.session_state.historico.get(codigo, "Pendente")

# 3 - ORGANIZAR DISCIPLINAS ENTRE OBRIGATORIAS E OPTATIVAS 
if not disciplinas:
        st.error("Nenhuma disciplina encontrada no banco de dados.")
else:
    disciplinas_por_periodo = {}
    disciplinas_optativas = []

    for disciplina in disciplinas:
        if disciplina["tipo"] == "optativa":
            disciplinas_optativas.append(disciplina)
        else:
            periodo = disciplina["periodo"]
            if periodo not in disciplinas_por_periodo:
                disciplinas_por_periodo[periodo] = []
            disciplinas_por_periodo[periodo].append(disciplina)

# 4 - PÁGINA DE ENTRADA DO HISTÓRICO DO ALUNO 
def exibir_disciplina(disciplina):
    codigo = disciplina["codigo"]
    nome = disciplina["nome"]
    chave = f"status_{codigo}"

    col1, col2 = st.columns([3, 2])

    with col1:
        st.write(f"**{nome}**")
        st.caption(f"Código: {codigo} | Carga horária: {disciplina['carga_horaria']}h")

    with col2:
        status = st.radio( "Situação",["Concluída", "Pendente"],horizontal=True,key=chave,label_visibility="collapsed")
        st.session_state.historico[codigo] = status
    
    st.divider()

if pagina == "Histórico acadêmico":

    st.title("Histórico Acadêmico")
    st.write("Informe a situação das disciplinas.")
    
    periodos = sorted(disciplinas_por_periodo.keys())

    for periodo in periodos:
        disciplinas_periodo = disciplinas_por_periodo[periodo]
        st.subheader(f"{periodo}º Período")

        if st.button(
            "Marcar todo o período como concluído",
            key=f"concluir_periodo_{periodo}"
        ):
            for disciplina in disciplinas_periodo:
                codigo = disciplina["codigo"]
                chave = f"status_{codigo}"

                st.session_state[chave] = "Concluída"
                st.session_state.historico[codigo] = "Concluída"
            st.rerun()

        for disciplina in disciplinas_periodo:
            exibir_disciplina(disciplina)

    if disciplinas_optativas:
        st.subheader("Optativas / Eletivas")
        for disciplina in disciplinas_optativas:
            exibir_disciplina(disciplina)

    total_obrigatorias = sum(len(lista) for lista in disciplinas_por_periodo.values())
    obrigatorias_concluidas = sum(st.session_state.historico.get(disciplina["codigo"], "Pendente") == "Concluída" for lista in disciplinas_por_periodo.values() for disciplina in lista)
    obrigatorias_pendentes = total_obrigatorias - obrigatorias_concluidas

    horas_optativas_concluidas = sum(disciplina["carga_horaria"] for disciplina in disciplinas_optativas if st.session_state.historico.get(disciplina["codigo"], "Pendente") == "Concluída")
    horas_restantes = max(0, 300 - horas_optativas_concluidas)

    st.subheader("Resumo do histórico")
    st.markdown("### Disciplinas obrigatórias")
    col1, col2, col3 = st.columns(3)

    col1.metric("Total", total_obrigatorias)
    col2.metric("Concluídas", obrigatorias_concluidas)
    col3.metric("Pendentes", obrigatorias_pendentes)

    st.divider()

    st.markdown("### Carga horária optativa")
    col1, col2, col3 = st.columns(3)

    col1.metric("Exigência", "300 h")
    col2.metric("Concluídas", f"{horas_optativas_concluidas} h")
    col3.metric("Restantes", f"{horas_restantes} h")

    if horas_optativas_concluidas >= 300:
        st.success(f"Carga horária optativa cumprida!")
    else:
        st.warning(f"Faltam {horas_restantes} horas de disciplinas optativas.")

# 5 - PÁGINA DE ENTRADA DA DISPOLIBILIDADE DE HORÁRIO DO ALUNO
elif pagina == "Disponibilidade":

    st.title("Disponibilidade de Horários")
    st.write("Configure os horários em que você pode cursar disciplinas.")

    dias_semana = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"]
    horarios = ["08:00 às 10:00", "10:00 às 12:00"]

    disponibilidade = {}

    col1, col2, col3 = st.columns([2, 1, 1])
    col1.markdown("**Dia da semana**")
    col2.markdown("**08h–10h**")
    col3.markdown("**10h–12h**")

    for dia in dias_semana:
        col1, col2, col3 = st.columns([2, 1, 1])
        col1.write(dia)

        disponibilidade[dia] = [horarios[indice] for indice, coluna in enumerate([col2, col3]) if coluna.checkbox("Disponível", key=f"{dia}_{indice}", label_visibility="collapsed")]

    st.divider()

    st.subheader("Carga horária desejada")
    col1, col2 = st.columns(2)
    carga_minima = col1.number_input("Carga horária mínima (horas)", 30, 300, 60, 30)
    carga_maxima = col2.number_input("Carga horária máxima (horas)", 60, 420, 300, 30)

    st.divider()

    if st.button("Salvar informações", type="primary"):
        if carga_minima > carga_maxima:
            st.error("A carga horária mínima não pode ser maior que a máxima.")

        else:
            dados_aluno = {"historico_academico": st.session_state.historico, "disponibilidade": disponibilidade, "carga_horaria_minima": carga_minima, "carga_horaria_maxima": carga_maxima}

            with open(ARQUIVO_DADOS, "w", encoding="utf-8") as arquivo:
                json.dump(dados_aluno, arquivo, ensure_ascii=False, indent=4)

            gerar_historico_analisado()

            st.success("Informações salvas com sucesso!")

            st.download_button(label="Baixar dados coletados", data=json.dumps(dados_aluno, ensure_ascii=False, indent=4), file_name="dados_aluno.json", mime="application/json")
            
            

# 6 - PÁGINA DE SAÍDA DO HORÁRIO DO ALUNO 
elif pagina == "Resultado":

    st.title("Resultado")
    st.write("Página destinada à exibição da sugestão de matrícula.")
    analise = analisar_historico(st.session_state.historico, disciplinas)

    if not os.path.exists(ARQUIVO_DADOS):
        st.warning("Salve suas informações na página Disponibilidade primeiro.")
    else:
        with open(ARQUIVO_DADOS, encoding="utf-8") as arquivo:
            disponibilidade = json.load(arquivo)["disponibilidade"]

        conexao_banco = obter_conexao()
        linhas = conexao_banco.execute("""
            SELECT t.disciplina_codigo, t.id AS turma_id, h.dia_semana, h.inicio, h.fim
            FROM turmas t JOIN horarios h ON h.turma_id = t.id
        """).fetchall()
        conexao_banco.close()

        turmas = {}
        for linha in linhas:
            turmas.setdefault(linha["disciplina_codigo"], {}).setdefault(linha["turma_id"], []).append(
                (linha["dia_semana"], linha["inicio"], linha["fim"])
            )
        turmas_por_disciplina = {codigo: list(t.values()) for codigo, t in turmas.items()}

        pendentes = analise["obrigatorias_pendentes"] + analise["optativas_pendentes"]
        disponiveis, indisponiveis = separar_por_disponibilidade(
            pendentes, turmas_por_disciplina, disponibilidade
        )

        st.subheader("Disciplinas fora do horário selecionado")
        for d in indisponiveis:
            st.write(f"{d['codigo']} - {d['nome']}")