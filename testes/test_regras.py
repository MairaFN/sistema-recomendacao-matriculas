import pytest

from agente.regras import (
    aplicar_prerequisitos_em_disponiveis,
    avaliar_disciplinas,
    filtrar_por_prerequisitos,
    verificar_prerequisitos,
)


@pytest.fixture
def mapa_reqs():
    return {
        "GRAD.02891": ["GRAD.00112"],
        "GRAD.03095": ["GRAD.00112"],
        "GRAD.02893": ["GRAD.02891", "GRAD.03095"],
        "GRAD.00589": ["GRAD.03114"],
        "GRAD.05431": ["GRAD.00353"],
    }


@pytest.fixture
def catalogo_exemplo():
    return [
        {
            "codigo": "GRAD.00112",
            "nome": "ALGORITMOS",
            "tipo": "obrigatoria",
            "periodo": 1,
            "carga_horaria": 60,
            "peso": 5,
        },
        {
            "codigo": "GRAD.02640",
            "nome": "INGLÊS INSTRUMENTAL",
            "tipo": "obrigatoria",
            "periodo": 1,
            "carga_horaria": 60,
            "peso": 3,
        },
        {
            "codigo": "GRAD.02891",
            "nome": "LABORATÓRIO DE PROGRAMAÇÃO I",
            "tipo": "obrigatoria",
            "periodo": 2,
            "carga_horaria": 30,
            "peso": 5,
        },
        {
            "codigo": "GRAD.03095",
            "nome": "LINGUAGEM DE PROGRAMAÇÃO I",
            "tipo": "obrigatoria",
            "periodo": 2,
            "carga_horaria": 60,
            "peso": 5,
        },
        {
            "codigo": "GRAD.03114",
            "nome": "LINGUAGENS FORMAIS E TEORIA DA COMPUTAÇÃO",
            "tipo": "obrigatoria",
            "periodo": 5,
            "carga_horaria": 60,
            "peso": 4,
        },
        {
            "codigo": "GRAD.00589",
            "nome": "COMPILADORES",
            "tipo": "obrigatoria",
            "periodo": 8,
            "carga_horaria": 60,
            "peso": 5,
        },
        {
            "codigo": "GRAD.00033",
            "nome": "ADMINISTRAÇÃO DE EMPRESAS",
            "tipo": "optativa",
            "periodo": 0,
            "carga_horaria": 60,
            "peso": 2,
        },
        {
            "codigo": "GRAD.05431",
            "nome": "TÓPICOS ESPECIAIS EM BANCO DE DADOS I",
            "tipo": "optativa",
            "periodo": 0,
            "carga_horaria": 60,
            "peso": 4,
        },
    ]


def test_verificar_prerequisitos_retorna_faltantes_e_vazio_quando_cumpridos(mapa_reqs):
    assert verificar_prerequisitos("GRAD.02893", {"GRAD.02891"}, mapa_reqs) == [
        "GRAD.03095"
    ]
    assert verificar_prerequisitos(
        "GRAD.02893", {"GRAD.02891", "GRAD.03095"}, mapa_reqs
    ) == []


def test_filtrar_por_prerequisitos_separa_e_deduplica(catalogo_exemplo, mapa_reqs):
    candidatas = [
        catalogo_exemplo[2],  # GRAD.02891 (falta GRAD.00112)
        catalogo_exemplo[2],  # duplicata
        catalogo_exemplo[6],  # GRAD.00033 (optativa sem req)
        catalogo_exemplo[7],  # GRAD.05431 (falta GRAD.00353)
    ]
    aptas, bloqueadas = filtrar_por_prerequisitos(
        candidatas,
        concluidas=set(),
        mapa_reqs=mapa_reqs,
    )

    assert [d["codigo"] for d in aptas] == ["GRAD.00033"]
    assert [d["codigo"] for d in bloqueadas] == ["GRAD.02891", "GRAD.05431"]
    assert bloqueadas[0]["prerequisitos_faltantes"] == ["GRAD.00112"]
    assert bloqueadas[1]["prerequisitos_faltantes"] == ["GRAD.00353"]


def test_avaliar_disciplinas_prioriza_obrigatorias_e_separa_bloqueadas(
    catalogo_exemplo, mapa_reqs
):
    historico = {
        "GRAD.00112": "Pendente",
        "GRAD.02640": "Concluída",
    }
    resultado = avaliar_disciplinas(
        historico=historico,
        disciplinas=catalogo_exemplo,
        mapa_reqs=mapa_reqs,
    )

    assert resultado["concluidas"] == ["GRAD.02640"]
    assert [d["codigo"] for d in resultado["elegiveis"]] == [
        "GRAD.00112",
        "GRAD.03114",
        "GRAD.00033",
    ]
    assert all("atrasada" not in d for d in resultado["elegiveis"])
    assert "atrasadas_elegiveis" not in resultado

    bloqueadas_por_cod = {d["codigo"]: d for d in resultado["bloqueadas"]}
    assert set(bloqueadas_por_cod.keys()) == {
        "GRAD.02891",
        "GRAD.03095",
        "GRAD.00589",
        "GRAD.05431",
    }
    assert bloqueadas_por_cod["GRAD.02891"]["prerequisitos_faltantes"] == ["GRAD.00112"]


def test_avaliar_disciplinas_sem_concluidas(catalogo_exemplo, mapa_reqs):
    resultado = avaliar_disciplinas(
        historico={},
        disciplinas=catalogo_exemplo,
        mapa_reqs=mapa_reqs,
    )

    assert resultado["concluidas"] == []
    assert [d["codigo"] for d in resultado["elegiveis"]] == [
        "GRAD.00112",
        "GRAD.02640",
        "GRAD.03114",
        "GRAD.00033",
    ]


def test_aplicar_prerequisitos_em_disponiveis_mantem_contrato_e_ordem(
    catalogo_exemplo, mapa_reqs
):
    historico_academico = {
        "GRAD.00112": "Concluída",
        "GRAD.02640": "Concluída",
    }
    payload_original = {
        "concluidas": [catalogo_exemplo[0], catalogo_exemplo[1]],
        "disciplinas_disponiveis": [
            catalogo_exemplo[6],  # GRAD.00033 (optativa)
            catalogo_exemplo[5],  # GRAD.00589 (bloqueada)
            catalogo_exemplo[2],  # GRAD.02891 (obrigatoria, apta)
        ],
        "disciplinas_fora_horario": [],
    }

    filtrado = aplicar_prerequisitos_em_disponiveis(
        historico_analisado=payload_original,
        historico_academico=historico_academico,
        disciplinas=catalogo_exemplo,
        mapa_reqs=mapa_reqs,
    )

    assert set(filtrado.keys()) == set(payload_original.keys())
    assert [d["codigo"] for d in filtrado["disciplinas_disponiveis"]] == [
        "GRAD.02891",
        "GRAD.00033",
    ]
    assert len(payload_original["disciplinas_disponiveis"]) == 3