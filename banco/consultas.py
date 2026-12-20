from banco.conexao import obter_conexao


def consultar_ofertas_com_horarios(turno: str | None = None) -> dict[str, list[list[tuple]]]:
    conexao_banco = obter_conexao()
    try:
        sql = """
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
        """
        parametros: list[object] = []
        if turno in ("manha", "noite"):
            sql += " AND t.turno = ?"
            parametros.append(turno)

        sql += " ORDER BY d.codigo, t.id, h.dia_semana, h.inicio"
        linhas = conexao_banco.execute(sql, parametros).fetchall()
    finally:
        conexao_banco.close()

    horarios_por_turma: dict[tuple[str, int], list[tuple]] = {}
    for linha in linhas:
        chave = (linha["disciplina_codigo"], linha["turma_id"])
        slot = (
            linha["dia_semana"],
            str(linha["inicio"]).strip().zfill(5),
            str(linha["fim"]).strip().zfill(5),
        )
        lista_slots = horarios_por_turma.setdefault(chave, [])
        if slot not in lista_slots:
            lista_slots.append(slot)

    ofertas_por_disciplina: dict[str, list[list[tuple]]] = {}
    for (codigo, _), horarios in horarios_por_turma.items():
        ofertas_por_disciplina.setdefault(codigo, []).append(horarios)

    return ofertas_por_disciplina


def consultar_prerequisitos() -> dict[str, list[str]]:
    conexao_banco = obter_conexao()
    try:
        linhas = conexao_banco.execute(
            """
            SELECT disciplina_codigo, requisito_codigo
            FROM pre_requisitos
            ORDER BY disciplina_codigo, requisito_codigo
            """
        ).fetchall()
    finally:
        conexao_banco.close()

    mapa: dict[str, list[str]] = {}
    for linha in linhas:
        mapa.setdefault(linha["disciplina_codigo"], []).append(
            linha["requisito_codigo"]
        )
    return mapa


def consultar_disciplinas() -> list[dict]:
    conexao_banco = obter_conexao()
    try:
        linhas = conexao_banco.execute(
            "SELECT * FROM disciplinas ORDER BY periodo, codigo"
        ).fetchall()
    finally:
        conexao_banco.close()

    return [dict(linha) for linha in linhas]