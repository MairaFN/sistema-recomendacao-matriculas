-- Se mudar algo aqui, rode: python -m banco.criar_tabelas --recriar

CREATE TABLE IF NOT EXISTS disciplinas (
    codigo         TEXT PRIMARY KEY,
    nome           TEXT NOT NULL,
    tipo           TEXT NOT NULL CHECK (tipo IN ('obrigatoria', 'optativa')),
    periodo        INTEGER NOT NULL,
    carga_horaria  INTEGER NOT NULL,
    peso           INTEGER NOT NULL,
    ajuste_peso    REAL NOT NULL DEFAULT 0,
    CHECK ((tipo = 'obrigatoria' AND periodo BETWEEN 1 AND 10) OR (tipo = 'optativa' AND periodo = 0))
);

CREATE TABLE IF NOT EXISTS pre_requisitos (
    disciplina_codigo TEXT NOT NULL REFERENCES disciplinas(codigo),
    requisito_codigo  TEXT NOT NULL REFERENCES disciplinas(codigo),
    PRIMARY KEY (disciplina_codigo, requisito_codigo)
);

CREATE TABLE IF NOT EXISTS professores (
    id    INTEGER PRIMARY KEY,
    nome  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS turmas (
    id                 INTEGER PRIMARY KEY,
    disciplina_codigo  TEXT NOT NULL REFERENCES disciplinas(codigo),
    semestre           TEXT NOT NULL,
    periodo_oferta     INTEGER NOT NULL,
    professor_id       INTEGER REFERENCES professores(id),
    turno              TEXT NOT NULL CHECK (turno IN ('manha', 'tarde', 'noite')),
    UNIQUE (disciplina_codigo, semestre, periodo_oferta, turno)
);

CREATE TABLE IF NOT EXISTS horarios (
    id          INTEGER PRIMARY KEY,
    turma_id    INTEGER NOT NULL REFERENCES turmas(id),
    dia_semana  INTEGER NOT NULL CHECK (dia_semana BETWEEN 1 AND 5),
    inicio      TEXT NOT NULL,
    fim         TEXT NOT NULL,
    turno       TEXT NOT NULL CHECK (turno IN ('manha', 'tarde', 'noite')),
    sala        TEXT,
    UNIQUE (turma_id, dia_semana, inicio)
);

CREATE TABLE IF NOT EXISTS estudantes (
    id             INTEGER PRIMARY KEY,
    nome           TEXT NOT NULL,
    periodo_atual  INTEGER
);

CREATE TABLE IF NOT EXISTS historico (
    estudante_id  INTEGER NOT NULL REFERENCES estudantes(id) ON DELETE CASCADE,
    codigo        TEXT NOT NULL REFERENCES disciplinas(codigo),
    situacao      TEXT NOT NULL CHECK (situacao IN ('concluida', 'pendente')),
    semestre      TEXT,
    PRIMARY KEY (estudante_id, codigo)
);

CREATE TABLE IF NOT EXISTS preferencias (
    estudante_id      INTEGER PRIMARY KEY REFERENCES estudantes(id) ON DELETE CASCADE,
    turno             TEXT NOT NULL CHECK (turno IN ('manha', 'tarde', 'noite', 'indiferente')),
    carga_maxima      INTEGER NOT NULL,
    priorizar_atraso  INTEGER NOT NULL CHECK (priorizar_atraso IN (0, 1))
);

CREATE TABLE IF NOT EXISTS feedback (
    id            INTEGER PRIMARY KEY,
    estudante_id  INTEGER NOT NULL REFERENCES estudantes(id) ON DELETE CASCADE,
    codigo        TEXT NOT NULL REFERENCES disciplinas(codigo),
    semestre      TEXT NOT NULL,
    recomendada   INTEGER NOT NULL CHECK (recomendada IN (0, 1)),   -- o agente sugeriu?
    matriculou    INTEGER NOT NULL CHECK (matriculou IN (0, 1)),    -- o aluno se matriculou?
    motivo        TEXT,                                             -- ex.: 'carga horária pesada'
    UNIQUE (estudante_id, codigo, semestre)
);