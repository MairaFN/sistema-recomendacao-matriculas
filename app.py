
import streamlit as st
from banco.conexao import obter_conexao
import json
from agente.historico import gerar_historico_analisado
from agente.utilidade import gerar_melhor_grade
from agente.feedback import registrar_feedback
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

# 2 - INICIALIZAR OS DADOS DO DISCENTE
if "historico" not in st.session_state:
    st.session_state.historico = {}

for disciplina in disciplinas:
    codigo = disciplina["codigo"]
    st.session_state.historico.setdefault(codigo, "Pendente")

def sincronizar_status(codigo, chave):
    st.session_state.historico[codigo] = st.session_state[chave]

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

    if chave not in st.session_state:
        st.session_state[chave] = st.session_state.historico.get(codigo, "Pendente")
        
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

                st.session_state.historico[codigo] = "Concluída"
                st.session_state[chave] = "Concluída"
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

# 5 - PÁGINA DE ENTRADA DA DISPONIBILIDADE DE HORÁRIO DO ALUNO
elif pagina == "Disponibilidade":

    st.title("Disponibilidade de Horários")
    st.write("Configure os horários em que você pode cursar disciplinas.")

    dias_semana = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"]

    horarios = ["08:00 às 10:00", "10:00 às 12:00", "18:00 às 20:00", "20:00 às 22:00"]

    if "disponibilidade" not in st.session_state:
        st.session_state.disponibilidade = {dia: [] for dia in dias_semana}

    if "carga_minima" not in st.session_state:
        st.session_state.carga_minima = 60

    if "carga_maxima" not in st.session_state:
        st.session_state.carga_maxima = 300

    disponibilidade = st.session_state.disponibilidade

    for dia in dias_semana:
        if dia not in disponibilidade:
            disponibilidade[dia] = []

    def atualizar_horario(dia, horario, chave, indice):

        selecionado = st.session_state[chave]
        horarios_dia = st.session_state.disponibilidade[dia]

        if selecionado:
            if horario not in horarios_dia:
                horarios_dia.append(horario)
        else:
            if horario in horarios_dia:
                horarios_dia.remove(horario)

        todos_marcados = all(horario_atual in st.session_state.disponibilidade[dia_atual] for dia_atual in dias_semana for horario_atual in [horarios[indice]])

        st.session_state[f"todos_{indice}"] = todos_marcados

    def atualizar_todos(indice, horario):

        marcado = st.session_state[f"todos_{indice}"]
        for dia in dias_semana:
            chave = f"{dia}_{indice}"
            st.session_state[chave] = marcado

            if marcado:
                if horario not in st.session_state.disponibilidade[dia]:
                    st.session_state.disponibilidade[dia].append(horario)
            else:
                if horario in st.session_state.disponibilidade[dia]:
                    st.session_state.disponibilidade[dia].remove(horario)

    for dia in dias_semana:
        for indice, horario in enumerate(horarios):
            chave = f"{dia}_{indice}"

            if chave not in st.session_state:
                st.session_state[chave] = (horario in st.session_state.disponibilidade[dia])

    colunas = st.columns([2, 1, 1, 1, 1])
    colunas[0].markdown("**Dia da semana**")

    for indice, horario in enumerate(horarios):
        chave_todos = f"todos_{indice}"
        if chave_todos not in st.session_state:
            st.session_state[chave_todos] = all(horario in st.session_state.disponibilidade[dia] for dia in dias_semana)
        colunas[indice + 1].checkbox(horario, key=chave_todos, on_change=atualizar_todos, args=(indice, horario))

    for dia in dias_semana:
        colunas = st.columns([2, 1, 1, 1, 1])
        colunas[0].write(dia)

        for indice, horario in enumerate(horarios):
            chave = f"{dia}_{indice}"
            colunas[indice + 1].checkbox("Disponível", key=chave, label_visibility="collapsed", on_change=atualizar_horario, args=(dia, horario, chave, indice))

    st.divider()
    st.subheader("Carga horária desejada")
    col1, col2 = st.columns(2)
    carga_minima = col1.number_input("Carga horária mínima (horas)", min_value=30, max_value=300, step=30, key="carga_minima")

    carga_maxima = col2.number_input("Carga horária máxima (horas)", min_value=60, max_value=420, step=30, key="carga_maxima")

    st.divider()

    if st.button("Salvar informações", type="primary"):

        if carga_minima > carga_maxima:
            st.error("A carga horária mínima não pode ser maior que a máxima.")

        else:
            dados_aluno = {"historico_academico": st.session_state.historico, "disponibilidade": st.session_state.disponibilidade, "carga_horaria_minima": carga_minima, "carga_horaria_maxima": carga_maxima}

            with open(ARQUIVO_DADOS, "w", encoding="utf-8") as arquivo:
                json.dump(dados_aluno, arquivo, ensure_ascii=False, indent=4)

            gerar_historico_analisado()

            with open("justificativas.txt", "r", encoding="utf-8") as arquivo:
                justificativas = arquivo.read()

            with open("disciplinas_aptas.txt", "r", encoding="utf-8") as arquivo:
                disciplinas_aptas = arquivo.read()

            st.success("Informações salvas com sucesso!")

            st.subheader("Download dos relatórios")
            col1, col2 = st.columns(2)

            with col1:
                st.download_button(label="Baixar justificativas", data=justificativas, file_name="justificativas.txt", mime="text/plain")

            with col2:
                st.download_button(label="Baixar disciplinas aptas", data=disciplinas_aptas, file_name="disciplinas_aptas.txt", mime="text/plain")
                
# 6 - PÁGINA DE SAÍDA DO HORÁRIO DO ALUNO 
elif pagina == "Resultado":

    st.title("Grade recomendada")

    aluno = st.text_input("Nome ou matrícula", key="aluno").strip()

    if st.button("Gerar grade recomendada"):
        for chave in [chaves for chaves in st.session_state if chaves.startswith("aceita_")]:
            del st.session_state[chave]
        st.session_state.grade = gerar_melhor_grade(aluno)

    if "grade" in st.session_state:
        melhor_grade = st.session_state.grade

        if melhor_grade:
            if melhor_grade["carga_minima_ajustada"] < melhor_grade["carga_minima_original"]:
                st.warning(f"A carga horária disponível é de {melhor_grade['carga_minima_ajustada']}h, menor que as {melhor_grade['carga_minima_original']}h mínimas solicitadas. A carga mínima foi ajustada automaticamente.")

            st.success("Grade recomendada encontrada!")
            st.subheader("Disciplinas selecionadas")

            dias_semana = {1: "Segunda-feira", 2: "Terça-feira", 3: "Quarta-feira", 4: "Quinta-feira", 5: "Sexta-feira"}
            turno = {0: "Manhã", 1: "Noite"}

            for item in melhor_grade["disciplinas"]:
                disciplina = item["disciplina"]

                st.markdown(f"**{disciplina['nome']}**")
                st.write(f"Carga horária: {disciplina['carga_horaria']}h")
                st.write(f"Dificuldade: {disciplina['peso']}")
                st.write(f"Turno: {turno[item['turma']]}")
                st.write("**Horários:**")

                for dia, inicio, fim in item["horarios"]:
                    st.write(f"{dias_semana[dia]}: {inicio} às {fim}")

                st.checkbox("Aceito cursar esta disciplina", value=True, key=f"aceita_{disciplina['codigo']}")
                st.divider()

            st.metric("Carga horária total", f"{melhor_grade['carga_horaria']}h")

            if st.button("Confirmar escolha", type="primary"):
                recomendadas = [item["disciplina"]["codigo"] for item in melhor_grade["disciplinas"]]
                aceitas = [codigo for codigo in recomendadas if st.session_state.get(f"aceita_{codigo}", True)]

                if not aluno:
                    st.error("Informe seu nome ou matrícula para registrar o feedback.")
                else:
                    registrar_feedback(aluno, recomendadas, aceitas)
                    st.success(f"Feedback registrado: {len(aceitas)} aceitas e {len(recomendadas) - len(aceitas)} recusadas.")
        else:
            st.warning("Não foi possível encontrar uma grade.")