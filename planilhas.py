"""Leitura, validação e gravação das planilhas de cursos."""

import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

DESTINOS = ("ENDERECO_DESTINO", "PARA-DESTINO", "ID_DESTINO")
ORIGENS = ("DE-ORIGEM", "ENDERECO_ORIGEM", "ID_ORIGEM")
FINAL = ("Desc_origem", "ID_origem", "PARA-DESTINO", "ID_DESTINO")


def salvar(wb, arquivo: Path):
    # No Windows o arquivo temporário precisa estar fechado antes do replace.
    with NamedTemporaryFile(dir=arquivo.parent, suffix=".xlsx", delete=False) as temp:
        caminho = Path(temp.name)
    try:
        wb.save(caminho)
        caminho.replace(arquivo)
    finally:
        caminho.unlink(missing_ok=True)


def adicionar_linha(aba, valores):
    aba.append(valores)
    # Nomes de cursos vindos do Moodle devem ser texto, mesmo começando com "=".
    if any(isinstance(v, str) and v.startswith("=") for v in valores):
        for celula in aba[aba.max_row]:
            if celula.data_type == "f":
                celula.data_type = "s"


def salvar_excel(arquivo, dados, colunas):
    wb = Workbook()
    wb.active.append(colunas)
    for linha in dados:
        adicionar_linha(wb.active, linha)
    salvar(wb, arquivo)


def ler_linhas(arquivo, colunas):
    wb = load_workbook(arquivo, read_only=True, data_only=True)
    try:
        aba = wb["final"] if "final" in wb.sheetnames else wb.worksheets[0]
        linhas = aba.values
        cabecalho = [str(c).strip() for c in next(linhas, ())]
        for coluna in colunas:
            if cabecalho.count(coluna) != 1:
                raise ValueError(f"{arquivo}: coluna ausente ou repetida: {coluna}")
        indices = [cabecalho.index(c) for c in colunas]
        dados = []
        for numero, linha in enumerate(linhas, 2):
            if not any(c is not None for c in linha):
                continue
            if any(i >= len(linha) or linha[i] is None or not str(linha[i]).strip()
                   for i in indices):
                raise ValueError(f"{arquivo}: dados incompletos na linha {numero}")
            dados.append(tuple(linha[i] for i in indices))
        if not dados:
            raise ValueError(f"{arquivo}: planilha vazia")
        return dados
    finally:
        wb.close()


def chave(nome):
    texto = " ".join(str(nome).upper().split())
    return re.split(r" - [0-9]{4}/[12] - ", texto, maxsplit=1)[0]


def id_numerico(valor):
    if not re.fullmatch(r"[0-9]+", str(valor)) or int(valor) < 1:
        raise ValueError(f"ID de curso inválido: {valor!r}")
    return int(valor)


def carregar_mapa(referencia):
    linhas = ler_linhas(referencia, FINAL[:3])
    mapa = {}
    for origem, codigo, destino in linhas:
        disciplina = chave(destino)
        par = (str(origem).strip(), id_numerico(codigo))
        if mapa.setdefault(disciplina, par) != par:
            raise ValueError(f"Referência com origens conflitantes para {disciplina}")
    return mapa, len(linhas)


def relacionar(destinos, origens, mapa):
    atuais = {}
    for nome, _, codigo in origens:
        nome = str(nome).strip()
        codigo = id_numerico(codigo)
        if atuais.setdefault(nome, codigo) != codigo:
            raise ValueError(f"Origem com IDs conflitantes: {nome}")

    resultado = []
    ids = set()
    for _, nome, codigo in destinos:
        codigo = id_numerico(codigo)
        if codigo in ids:
            raise ValueError(f"ID de destino repetido: {codigo}")
        ids.add(codigo)
        disciplina = chave(nome)
        if disciplina not in mapa:
            raise ValueError(f"Destino sem correspondência na referência: {disciplina}")
        origem, esperado = mapa[disciplina]
        if atuais.get(origem) != esperado:
            raise ValueError(f"Origem ausente ou com ID divergente: {origem} (esperado {esperado})")
        resultado.append((origem, atuais[origem], nome, codigo))
    if not resultado:
        raise ValueError("Nenhum destino para relacionar")
    return resultado


def formatar_aba(aba, larguras, tabela=None):
    aba.freeze_panes = "A2"
    aba.sheet_view.showGridLines = False
    for i, largura in enumerate(larguras, 1):
        aba.column_dimensions[get_column_letter(i)].width = largura
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="1F4E78")
    if tabela:
        dados = Table(displayName=tabela, ref=aba.dimensions)
        dados.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        aba.add_table(dados)


def salvar_relacionamento(arquivo, destinos, origens, referencia):
    mapa, total_modelo = referencia
    resultado = relacionar(destinos, origens, mapa)
    wb = Workbook()
    final = wb.active
    final.title = "final"
    final.append(FINAL)
    for linha in resultado:
        adicionar_linha(final, linha)
    formatar_aba(final, (22, 15, 105, 15), "RelacoesCursos")

    auditoria = wb.create_sheet("auditoria")
    auditoria.append(("Indicador", "Resultado"))
    auditoria.append(("Linhas na referência", total_modelo))
    auditoria.append(("Chaves únicas na referência", len(mapa)))
    auditoria.append(("Destinos processados", len(destinos)))
    auditoria.append(("Relações confirmadas em ORIGEM.xlsx", len(resultado)))
    auditoria.append(("Origens distintas utilizadas", len({r[1] for r in resultado})))
    auditoria.append(("Regra", "Nome antes de ' - AAAA/S - ', com S igual a 1 ou 2"))
    formatar_aba(auditoria, (44, 60))

    aba = wb.create_sheet("mapa")
    aba.append(("CHAVE_DISCIPLINA_ETAPA", "Desc_origem", "ID_origem"))
    for disciplina, par in sorted(mapa.items()):
        adicionar_linha(aba, (disciplina, *par))
    formatar_aba(aba, (52, 22, 15), "MapaOrigem")
    salvar(wb, arquivo)
    print(f"{len(resultado)} destinos relacionados em {arquivo}")
