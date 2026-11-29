
import streamlit as st
from banco.conexao import obter_conexao

st.set_page_config(
    page_title="Sistema de Matrícula",
    layout="wide"
)

st.sidebar.title("Sistema de Matrícula")

pagina = st.sidebar.radio("Navegação", ["Histórico acadêmico", "Disponibilidade", "Resultado"] )

# 1 - COLETAR AS INFORMAÇÕES DAS DISCIPLINAS DO BANCO 
conexao_banco = obter_conexao()
disciplinas = conexao_banco.execute("""SELECT * FROM disciplinas""").fetchall()
conexao_banco.close()
disciplinas = [dict(disciplina) for disciplina in disciplinas]

print("DISCIPLINAS CARREGADAS DO BANCO:")
for disciplina in disciplinas:
    print(disciplina, '\n')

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

    horas_optativas_concluidas = sum(d["carga_horaria"] for d in disciplinas_optativas if st.session_state.historico.get(d["codigo"], "Pendente") == "Concluída")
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

    st.title("Disponibilidade")
    st.write(
        "Página destinada à configuração da disponibilidade do aluno para cursar disciplinas."
    )

# 6 - PÁGINA DE SAÍDA DO HORÁRIO DO ALUNO 
elif pagina == "Resultado":

    st.title("Resultado")
    st.write(
        "Página destinada à exibição da sugestão de matrícula."
    )
