"""
    python -m banco.criar_tabelas             # cria as tabelas e carrega os dados
    python -m banco.criar_tabelas --recriar   # apaga o banco e recria do zero
"""
import argparse
import json
import os
import openpyxl
from banco.conexao import obter_conexao, DB_PATH

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESQUEMA_PATH = os.path.join(BASE_DIR, 'banco', 'esquema.sql')
JSON_PATH = os.path.join(BASE_DIR, 'dados', 'disciplinas.json')
EXCEL_PATH = os.path.join(BASE_DIR, 'dados', 'Horário.xlsx')

NOMES_DIFERENTES = {
    "ALGEBRA LINEAR": "ÁLGEBRA LINEAR",
    "LABORATÓRIO DE PROGRAMAÇÃO II": "LABORATÓRIO DE PROGRAMAÇÃO II",
    "LABORATÓRIO DE PROGRAMAÇÃO": "LABORATÓRIO DE PROGRAMAÇÃO II",
    "ÁLGBRA VETORIAL E GEOMETRIA ANALÍTICA": "ÁLGEBRA VETORIAL E GEOMETRIA ANALÍTICA",
    "ALGEBRA VETORIAL E GEOMETRIA ANALÍTICA": "ÁLGEBRA VETORIAL E GEOMETRIA ANALÍTICA",
    "FÍSICA PARA COMPUTAÇÃO": "FÍSICA PARA COMPUTAÇÃO",
    "SISTEMAS DISTRIBUÍDOS": "SISTEMAS DISTRIBUÍDOS",
    "CÁLCULO NUMÉRICO": "CÁLCULO NUMERICO",
    "Projeto Interface Homem Computador": "PROJETO DE INTERFACE HOMEM-COMPUTADOR",
    "PROJETO INTERFACE HOMEM - COMPUTADOR": "PROJETO DE INTERFACE HOMEM-COMPUTADOR",
    "Leitura e Produção de Textos II": "LEITURA E PRODUÇÃO DE TEXTO II",
    "Leitura e Produção de Textos": "LEITURA E PRODUÇÃO DE TEXTO",
    "INTRODUÇÃO À COMPUTAÇÃO": "INTRODUÇÃO A COMPUTAÇÃO",
    "Banco de Dados": "BANCO DE DADOS I",
    "Engenharia de Software": "ENGENHARIA DE SOFTWARE I",
    "LABORATÓRIO DE ENGENHARIA DE SOFTWARE": "LABORATÓRIO DE ENGENHARIA DE SOFTWARE I",
    "Tópicos Especiais em Engenharia de Software": "TÓPICOS ESPECIAIS EM ENGENHARIA DE SOFTWARE I",
    "Tópicos Especiais em Banco de Dados": "TÓPICOS ESPECIAIS EM BANCO DE DADOS I",
    "LEITURA E PRODUÇÃO DE TEXTOS I": "LEITURA E PRODUÇÃO DE TEXTO",
    "MÉTODOS AVANÇADOS EM PROGRAMAÇÃO": "MÉTODOS AVANÇADOS DE PROGRAMAÇÃO",
}


def carregar_disciplinas(conn):
    with open(JSON_PATH, encoding='utf-8') as f:
        lista = json.load(f)['disciplinas']

    for d in lista:
        periodo = d['periodo'] or None
        tipo = 'obrigatoria' if periodo else 'optativa'
        conn.execute("""
            INSERT INTO disciplinas (codigo, nome, tipo, periodo, carga_horaria, peso)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(codigo) DO UPDATE SET
                nome = excluded.nome, tipo = excluded.tipo, periodo = excluded.periodo,
                carga_horaria = excluded.carga_horaria, peso = excluded.peso
        """, (d['codigo'], d['nome'], tipo, periodo, d['carga_horaria'], d['peso']))

    conn.execute("DELETE FROM pre_requisitos")
    for d in lista:
        for requisito in d['pre_requisitos']:
            conn.execute("INSERT INTO pre_requisitos (disciplina_codigo, requisito_codigo) VALUES (?, ?)",
                         (d['codigo'], requisito))

    print(f"JSON processado: {len(lista)} disciplinas carregadas.")
    return {d['nome'].upper(): d['codigo'] for d in lista}


def ler_celula(texto):
    """'Lógica para Computação | Geovanne [A02]' -> ('Lógica para Computação', 'Geovanne', 'A02')."""
    if '|' not in texto or '[' not in texto:
        return None
    nome, resto = texto.split('|')
    professor, sala = resto.split('[')
    return nome.strip(), professor.strip(), sala.replace(']', '').strip()


def turno_do_horario(inicio):
    if inicio < '12:00':
        return 'manha'
    if inicio < '18:00':
        return 'tarde'
    return 'noite'


def carregar_horarios(conn, caminho, codigos):
    if not os.path.exists(caminho):
        print(f"[AVISO] Planilha não encontrada: {caminho}")
        return

    sheet = openpyxl.load_workbook(caminho, data_only=True).active
    semestre = sheet['A1'].value.split()[-1]
    conn.execute("DELETE FROM horarios WHERE turma_id IN (SELECT id FROM turmas WHERE semestre = ?)", (semestre,))
    conn.execute("DELETE FROM turmas WHERE semestre = ?", (semestre,))

    turmas = {}
    inicio = fim = None
    for linha in range(3, sheet.max_row + 1):
        janela = str(sheet.cell(linha, 2).value)
        if ':' in janela:
            inicio, fim = janela.split(' às ')

        periodo_texto = sheet.cell(linha, 3).value
        if not periodo_texto or not periodo_texto.endswith('CC'):
            continue
        periodo = int(periodo_texto.split('º')[0])

        for coluna in range(4, 9):
            texto = sheet.cell(linha, coluna).value
            if not texto or texto == '-':
                continue
            celula = ler_celula(texto)
            if celula is None:
                print(f"[AVISO] Célula fora do padrão (linha {linha}): {texto}")
                continue
            nome, professor, sala = celula
            nome = nome.upper()
            nome = NOMES_DIFERENTES.get(nome, nome)
            codigo = codigos.get(nome)
            if codigo is None:
                print(f"[AVISO] Disciplina da planilha não encontrada no JSON: {nome}")
                continue

            if (codigo, periodo) not in turmas:
                conn.execute("INSERT OR IGNORE INTO professores (nome) VALUES (?)", (professor,))
                professor_id = conn.execute("SELECT id FROM professores WHERE nome = ?", (professor,)).fetchone()[0]
                cursor = conn.execute(
                    "INSERT INTO turmas (disciplina_codigo, semestre, periodo_oferta, professor_id) VALUES (?, ?, ?, ?)",
                    (codigo, semestre, periodo, professor_id))
                turmas[(codigo, periodo)] = cursor.lastrowid

            conn.execute(
                "INSERT INTO horarios (turma_id, dia_semana, inicio, fim, turno, sala) VALUES (?, ?, ?, ?, ?, ?)",
                (turmas[(codigo, periodo)], coluna - 3, inicio, fim, turno_do_horario(inicio), sala))

    print(f"Planilha processada (semestre {semestre}): {len(turmas)} turmas carregadas.")


def main():
    parser = argparse.ArgumentParser(description="Cria o banco de dados do projeto.")
    parser.add_argument('--recriar', action='store_true', help="apaga o banco e recria do zero")
    parser.add_argument('--planilha', default=EXCEL_PATH, help="caminho da planilha de horários")
    args = parser.parse_args()

    if args.recriar and os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = obter_conexao()
    try:
        print("Iniciando a criação do banco de dados...")
        with open(ESQUEMA_PATH, encoding='utf-8') as f:
            conn.executescript(f.read())                  #cria as tabelas

        with conn:                                        #grava tudo
            codigos = carregar_disciplinas(conn)
            carregar_horarios(conn, args.planilha, codigos)
        print("Banco configurado com sucesso e pronto para uso!")
    except Exception as e:
        print(f"Erro ao configurar banco: {e}")
        print("Se o banco foi criado por uma versão antiga do esquema, rode com --recriar.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()