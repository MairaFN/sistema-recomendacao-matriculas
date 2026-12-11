from banco.conexao import obter_conexao


def consultar_ofertas_com_horarios():
    conexao_banco = obter_conexao()
    try:
        linhas = conexao_banco.execute("""
            SELECT d.codigo AS disciplina_codigo,
                   t.id AS turma_id,
                   t.turno AS turno_turma,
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

    return ofertas_por_disciplina
