from banco.consultas import consultar_disciplinas, consultar_prerequisitos


def _situacao_concluida(historico: dict[str, str], codigo: str) -> bool:
    return historico.get(codigo) == "Concluída"


def verificar_prerequisitos(
    codigo: str,
    concluidas: set[str],
    mapa_reqs: dict[str, list[str]] | None = None,
) -> list[str]:
    mapa = mapa_reqs if mapa_reqs is not None else consultar_prerequisitos()
    return [req for req in mapa.get(codigo, []) if req not in concluidas]


def filtrar_por_prerequisitos(
    disciplinas_disponiveis: list[dict],
    concluidas: set[str],
    conn=None,
    mapa_reqs: dict[str, list[str]] | None = None,
) -> tuple[list[dict], list[dict]]:
    
    mapa = mapa_reqs if mapa_reqs is not None else consultar_prerequisitos()

    aptas, bloqueadas = [], []
    vistas = set()

    for d in disciplinas_disponiveis:
        codigo = d["codigo"]
        if codigo in vistas:
            continue
        vistas.add(codigo)

        faltantes = verificar_prerequisitos(codigo, concluidas, mapa)
        item = {**d, "prerequisitos_faltantes": faltantes}
        (bloqueadas if faltantes else aptas).append(item)

    return aptas, bloqueadas


def avaliar_disciplinas(
    historico: dict[str, str],
    periodo_atual: int,
    disciplinas: list[dict] | None = None,
    candidatas: list[dict] | None = None,
    mapa_reqs: dict[str, list[str]] | None = None,
) -> dict:

    catalogo = disciplinas if disciplinas is not None else consultar_disciplinas()

    concluidas = {
        d["codigo"]
        for d in catalogo
        if _situacao_concluida(historico, d["codigo"])
    }

    if candidatas is not None:
        base = candidatas
    else:
        base = [
            d
            for d in catalogo
            if not _situacao_concluida(historico, d["codigo"])
        ]

    mapa = mapa_reqs if mapa_reqs is not None else consultar_prerequisitos()

    elegiveis, bloqueadas = [], []
    vistas = set()

    for d in base:
        codigo = d["codigo"]
        if codigo in vistas or _situacao_concluida(historico, codigo):
            continue
        vistas.add(codigo)

        faltantes = verificar_prerequisitos(codigo, concluidas, mapa)
        periodo = int(d["periodo"])
        atrasada = d["tipo"] == "obrigatoria" and 0 < periodo < periodo_atual

        item = {
            **d,
            "periodo": periodo,
            "atrasada": atrasada,
            "prerequisitos_faltantes": faltantes,
        }
        (bloqueadas if faltantes else elegiveis).append(item)

    ordem = lambda x: (not x["atrasada"], x["periodo"], x["codigo"])
    elegiveis.sort(key=ordem)
    bloqueadas.sort(key=ordem)

    return {
        "periodo_atual": periodo_atual,
        "concluidas": sorted(concluidas),
        "elegiveis": elegiveis,
        "bloqueadas": bloqueadas,
        "atrasadas_elegiveis": [x for x in elegiveis if x["atrasada"]],
    }


def aplicar_prerequisitos_em_disponiveis(
    historico_analisado: dict,
    historico_academico: dict[str, str],
    periodo_atual: int,
    disciplinas: list[dict] | None = None,
    mapa_reqs: dict[str, list[str]] | None = None,
) -> dict:
    
    disponiveis = historico_analisado["disciplinas_disponiveis"]
    avaliacao = avaliar_disciplinas(
        historico_academico, periodo_atual, disciplinas, disponiveis, mapa_reqs
    )
    return {
        **historico_analisado,
        "disciplinas_disponiveis": avaliacao["elegiveis"],
    }