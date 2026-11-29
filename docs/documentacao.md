# Modelo de dados

Banco SQLite em `banco/disciplinas.db`, criado por `python -m banco.criar_tabelas` a partir de
`dados/disciplinas.json` (matriz e pré-requisitos) e `dados/Horário.xlsx` (oferta do semestre).
O esquema está em `banco/esquema.sql`.

## Fluxo dos dados

```mermaid
flowchart LR
    A[disciplinas.json] --> C[criar_tabelas.py]
    B[Horário.xlsx] --> C
    C --> D[(disciplinas.db)]
    D -->|SELECT * FROM disciplinas| E[app.py - Streamlit]
    E --> F[st.session_state.historico]
```

* **Carga (uma vez, ou ao mudar os arquivos):** `criar_tabelas.py` grava matriz, pré-requisitos, turmas e horários.
* **App (a cada execução da tela):** `app.py` lê as disciplinas do banco. O histórico informado pelo aluno fica só na sessão do Streamlit (`st.session_state.historico`) e **ainda não é gravado no banco**.

## Modelo entidade-relacionamento

```mermaid
erDiagram
    disciplinas ||--o{ pre_requisitos : "exige / é exigida"
    disciplinas ||--o{ turmas : "ofertada em"
    professores ||--o{ turmas : leciona
    turmas ||--|{ horarios : "tem encontros"
    estudantes ||--o{ historico : cursou
    estudantes ||--o| preferencias : define
    estudantes ||--o{ feedback : avalia
    disciplinas ||--o{ historico : ""
    disciplinas ||--o{ feedback : ""
```

## Tabelas

| Tabela | O que guarda | Usada pelo app hoje? |
|---|---|---|
| `disciplinas` | Matriz curricular: `codigo`, `nome`, `tipo` (`obrigatoria`/`optativa`), `periodo`, `carga_horaria`, `peso`, `ajuste_peso` | **Sim.** A tela de histórico usa `codigo`, `nome`, `tipo`, `periodo` e `carga_horaria`. |
| `pre_requisitos` | Pares (disciplina, requisito), sempre idênticos ao JSON | Ainda não (será usada pelas regras). |
| `professores` | Nomes dos professores | Ainda não. |
| `turmas` | Disciplina ofertada em um semestre (ex.: `2026.2`); `periodo_oferta` é o período da linha da planilha | Ainda não. |
| `horarios` | Encontros semanais: `dia_semana` (1 = segunda ... 5 = sexta), `inicio`, `fim`, `turno`, `sala`. A sala fica aqui porque a mesma turma muda de sala entre teoria e laboratório. | Ainda não (será usada na página Disponibilidade e no Resultado). |
| `estudantes` | Quem pede a recomendação; `periodo_atual` indica se está dentro ou fora do fluxo | Ainda não. |
| `historico` | `aprovado` ou `reprovado` por disciplina | Ainda não (hoje o histórico fica na sessão). |
| `preferencias` | Turno, carga máxima (horas), priorizar atraso | Ainda não. |
| `feedback` | Por disciplina e semestre: `recomendada` x `matriculou`, mais `motivo` | Ainda não. |

Apagar um estudante apaga também seu histórico, preferências e feedback.

### Como `disciplinas` é usada

* `tipo` separa obrigatórias de optativas, e é isso que o `app.py` consulta (`disciplina["tipo"] == "optativa"`). Isso evita depender do período.
* Optativas têm `periodo = 0`, como no JSON. Ao agrupar por período ou calcular disciplinas atrasadas, filtre sempre por `tipo = 'obrigatoria'` (ou `periodo > 0`).
* `peso` é a dificuldade definida pelo coordenador e nunca é sobrescrita. O feedback só altera `ajuste_peso`; o peso efetivo é `peso + ajuste_peso`.

## Correspondência entre o app e o banco

O app usa os textos `Concluída` e `Pendente`; o banco usa `aprovado` e `reprovado`. Quando o histórico passar a ser gravado, a conversão é:

| No app (`session_state.historico`) | No banco (`historico.situacao`) |
|---|---|
| `Concluída` | `aprovado` |
| `Pendente` | não grava linha (pendente = qualquer disciplina que não está como `aprovado`) |
| *(não existe na tela)* | `reprovado`: só será gravado se a tela ganhar essa opção |

Para as regras de pré-requisito, `reprovado` e `Pendente` se comportam igual (a disciplina não foi cumprida). A diferença só importa se o sistema quiser mostrar ou usar o fato de o aluno já ter reprovado.

## Pontos de atenção

* **Exigência de 300 h de optativas:** hoje é um número fixo no `app.py`. Vale transformá-lo em constante nomeada, ou em tabela se variar por currículo.
* **Estágio Supervisionado (360 h):** o JSON o coloca com período 0, então ele cai em `optativa`. Marcá-lo como concluído já cumpre as 300 h de optativas sozinho. Confirmem se ele deve ser contado como optativa ou ter tratamento próprio.
* **TCC I e TCC II:** não aparecem na planilha de 2026.2, então não têm turma. O agente não poderá sugeri-los enquanto não houver oferta.

## Regras de uso

* Abra a conexão sempre com `banco.conexao.obter_conexao()`. Ela liga o `PRAGMA foreign_keys`; sem isso o SQLite não valida chaves estrangeiras.
* Rode o app a partir da raiz do projeto (`streamlit run app.py`), para o `from banco.conexao import ...` funcionar.
* Rodar `criar_tabelas` de novo atualiza disciplinas, pré-requisitos e a oferta do semestre da planilha, sem apagar estudantes. `--recriar` apaga tudo.
* Novo semestre: troque a planilha em `dados/` e rode de novo. O semestre é lido do título (ex.: `2026.2`).
* Nome diferente entre planilha e JSON: acrescente em `NOMES_DIFERENTES` (em `criar_tabelas.py`). O script avisa quando algum nome não casa.
* Mudou o `esquema.sql`? Rode com `--recriar`.