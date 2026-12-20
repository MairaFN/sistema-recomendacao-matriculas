from agente.historico import analisar_historico, normalizar_situacao
from banco.conexao import obter_conexao

# Retorna os códigos de pré-requisito de uma disciplina
def buscar_prerequisitos(conn, codigo_disciplina: str) -> list[str]:
    linhas = conn.execute(
        """
        SELECT requisito_codigo
        FROM pre_requisitos
        WHERE disciplina_codigo = ?
        ORDER BY requisito_codigo
        """,
        (codigo_disciplina,),
    ).fetchall()
    return [linha["requisito_codigo"] for linha in linhas]

# Retorna os pré-requisitos que ainda não foram concluídos
def verificar_prerequisitos(codigo_disciplina: str, concluidas: set[str], conn) -> list[str]:
    requisitos = buscar_prerequisitos(conn, codigo_disciplina)
    return [req for req in requisitos if req not in concluidas]


def avaliar_disciplinas(
    periodo_atual: int,
    situacoes_por_codigo: dict[str, str] | None = None,
    estudante_id: int | None = None,
    conn=None,
) -> dict:
    """
    Filtra disciplinas pendentes, valida pré-requisitos e separa
    elegíveis de bloqueadas, marcando quais estão atrasadas.
    """
    fechar_aqui = conn is None
    if conn is None:
        conn = obter_conexao()

    try:
        historico = analisar_historico(
            periodo_atual=periodo_atual,
            situacoes_por_codigo=situacoes_por_codigo,
            estudante_id=estudante_id,
            conn=conn,
        )
        concluidas = set(historico["codigos_concluidos"])
        situacoes = historico["situacoes"]

        disciplinas = conn.execute(
            """
            SELECT codigo, nome, periodo, carga_horaria, peso
            FROM disciplinas
            ORDER BY periodo, codigo
            """
        ).fetchall()

        elegiveis = []
        bloqueadas = []

        for d in disciplinas:
            codigo = d["codigo"]
            situacao = normalizar_situacao(situacoes.get(codigo, "pendente"))

            if situacao == "concluida":
                continue

            periodo = int(d["periodo"] or 0)
            atrasada = 0 < periodo < periodo_atual
            faltantes = verificar_prerequisitos(codigo, concluidas, conn)

            registro = {
                "codigo": codigo,
                "nome": d["nome"],
                "periodo": periodo,
                "carga_horaria": int(d["carga_horaria"] or 0),
                "peso": int(d["peso"] or 1),
                "atrasada": atrasada,
                "prerequisitos_faltantes": faltantes,
            }

            if faltantes:
                bloqueadas.append(registro)
            else:
                elegiveis.append(registro)

        ordenacao = lambda item: (not item["atrasada"], item["periodo"], item["codigo"])
        elegiveis.sort(key=ordenacao)
        bloqueadas.sort(key=ordenacao)

        return {
            "periodo_atual": periodo_atual,
            "concluidas": sorted(concluidas),
            "elegiveis": elegiveis,
            "bloqueadas": bloqueadas,
            "atrasadas_elegiveis": [item for item in elegiveis if item["atrasada"]],
        }
    finally:
        if fechar_aqui:
            conn.close()