import argparse
import hashlib
import json
import os
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zipfile import BadZipFile

from dotenv import dotenv_values
from openpyxl.utils.exceptions import InvalidFileException
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from planilhas import (
    DESTINOS, ORIGENS, carregar_mapa, ler_linhas, salvar_excel, salvar_relacionamento,
)

RAIZ = Path(__file__).resolve().parent
CHECKPOINT = RAIZ / "checkpoint_destinos.json"
ARQUIVO_DESTINOS = RAIZ / "cursos_e_links.xlsx"
PARCIAL = RAIZ / "cursos_e_links.parcial.xlsx"
ARQUIVO_ORIGENS = RAIZ / "ORIGEM.xlsx"
RELACIONAMENTO = RAIZ / "relacionamento_origem_destino.xlsx"
PAGINAS_POR_SESSAO = 50


@dataclass(frozen=True)
class Config:
    login: str
    usuario: str
    senha: str = field(repr=False)
    destino: str
    origem: str

    def identificador(self):
        escopo = [self.login, self.usuario, self.destino, self.origem]
        return hashlib.sha256(json.dumps(escopo).encode()).hexdigest()


def configuracao(env):
    def valor_de(nome):
        return os.getenv(nome) or env.get(nome)

    def obrigatoria(nome, legado=None):
        valor = valor_de(nome)
        if not valor and legado:
            # USERNAME do Windows é o usuário do computador.
            valor = env.get(legado)
        if not valor or not valor.strip():
            raise ValueError(f"Preencha {nome} no .env (veja .env.example)")
        return valor

    def url(nome):
        valor = obrigatoria(nome).strip()
        partes = urlsplit(valor)
        if partes.scheme not in ("http", "https") or not partes.hostname:
            raise ValueError(f"URL inválida em {nome}")
        return valor

    # O formato antigo continua disponível para buscas com filtros personalizados.
    novos = ("MOODLE_URL", "SEMESTRE", "CATEGORIA_ORIGEM")
    antigos = ("LOGIN_URL", "COLETA_DESTINO_URL", "COLETA_ORIGEM_URL")
    if any(valor_de(k) for k in antigos) and not any(valor_de(k) for k in novos):
        login, destino, origem = (url(k) for k in antigos)
    else:
        base = url("MOODLE_URL").rstrip("/")
        partes = urlsplit(base)
        if (partes.username is not None or re.search(r"[?#\s\\]", base)
                or partes.path.lower().endswith(".php")):
            raise ValueError("Use apenas o endereço base do Moodle em MOODLE_URL")
        semestre = obrigatoria("SEMESTRE").strip()
        categoria = obrigatoria("CATEGORIA_ORIGEM").strip()
        if not re.fullmatch(r"[0-9]{4}/[12]", semestre):
            raise ValueError("SEMESTRE deve ter o formato AAAA/1 ou AAAA/2, por exemplo 2026/2")
        if not re.fullmatch(r"[1-9][0-9]*", categoria):
            raise ValueError("CATEGORIA_ORIGEM deve ser um número inteiro positivo, por exemplo 31")

        login = f"{base}/login/index.php"
        destino = f"{base}/search/index.php?q={semestre}"
        origem = f"{base}/course/index.php?categoryid={categoria}"

    return Config(
        login, obrigatoria("MOODLE_USERNAME", "USERNAME"),
        obrigatoria("MOODLE_PASSWORD", "PASSWORD"), destino, origem,
    )


def extrair_id(link):
    codigo = parse_qs(urlsplit(link).query).get("id", [""])[0]
    return codigo if codigo.isdecimal() else ""


def pagina(url):
    return int(parse_qs(urlsplit(url).query).get("page", ["0"])[0])


def validar_proxima(atual, proxima):
    if (not proxima or urlsplit(proxima).netloc != urlsplit(atual).netloc
            or pagina(proxima) != pagina(atual) + 1):
        raise RuntimeError("Paginação inválida, repetida ou fora de sequência no Moodle")


def salvar_checkpoint(config, dados, proxima, paginas):
    estado = {
        "coleta": config.identificador(),
        "paginas_processadas": paginas,
        "proxima_url": proxima,
        "concluido": proxima is None,
        "dados": dados,
    }
    temporario = CHECKPOINT.with_suffix(".json.tmp")
    temporario.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    temporario.replace(CHECKPOINT)


def carregar_estado(config, nova_coleta):
    inicial = ([], config.destino, 0)
    if nova_coleta or not CHECKPOINT.exists():
        return inicial
    try:
        estado = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        if not isinstance(estado, dict):
            raise ValueError
        if estado.get("coleta") != config.identificador() or estado.get("concluido"):
            print("Checkpoint de outra coleta, antigo ou concluído. Iniciando nova busca.")
            return inicial
        dados = estado["dados"]
        url = estado["proxima_url"]
        paginas = estado["paginas_processadas"]
        if not isinstance(dados, list) or not dados:
            raise ValueError
        for linha in dados:
            if not isinstance(linha, list) or len(linha) != 3 or not all(isinstance(c, str) for c in linha):
                raise ValueError
        if not isinstance(paginas, int) or paginas < 1 or not isinstance(url, str):
            raise ValueError
        if (urlsplit(url).netloc != urlsplit(config.destino).netloc
                or pagina(url) != pagina(config.destino) + paginas):
            raise ValueError
    except (ValueError, KeyError) as erro:
        raise ValueError("Checkpoint inválido. Use --nova-coleta para recomeçar.") from erro
    print(f"Retomando após {paginas} páginas e {len(dados)} destinos.")
    return dados, url, paginas


def fazer_login(driver, espera, config):
    print("Autenticando no Moodle...")
    driver.get(config.login)
    driver.find_element(By.ID, "username").send_keys(config.usuario)
    driver.find_element(By.ID, "password").send_keys(config.senha)
    driver.find_element(By.ID, "loginbtn").click()
    # O ChromeDriver pode recusar consultas ao botão do documento anterior.
    espera.until(login_confirmado, "O Moodle não confirmou o login.")


def login_confirmado(driver):
    usuario = driver.execute_script(
        "return (window.M && M.cfg && M.cfg.userId) ? M.cfg.userId : 0;"
    )
    menu = driver.find_elements(By.CSS_SELECTOR, ".usermenu .userbutton, [data-region='user-menu']")
    if (usuario and str(usuario) != "0") or menu:
        return True
    erros = driver.find_elements(
        By.CSS_SELECTOR, ".loginerrors, .loginerror, .alert-danger, #loginerrormessage"
    )
    detalhe = " | ".join(e.text.strip() for e in erros if e.text.strip())
    if detalhe:
        raise RuntimeError(f"O Moodle não confirmou o login. {detalhe}")
    return False


@contextmanager
def sessao(config):
    opcoes = Options()
    opcoes.add_argument("--headless")
    opcoes.add_argument("--log-level=3")
    # Sem caminho fixo para o executável, o Selenium Manager resolve o driver.
    driver = webdriver.Chrome(options=opcoes)
    try:
        espera = WebDriverWait(driver, 20)
        fazer_login(driver, espera, config)
        yield driver, espera
    finally:
        try:
            driver.quit()
        except WebDriverException:
            print("[AVISO] A sessão do Chrome já estava indisponível.", file=sys.stderr)


def proxima_pagina(driver):
    links = driver.find_elements(
        By.XPATH,
        '//li[contains(@class,"page-item") and not(contains(@class,"disabled"))]/a['
        '@rel="next" or @aria-label="Próxima página" or '
        'contains(normalize-space(.),"Próxima página") or contains(.,"»")]',
    )
    if not links:
        # Um tema diferente pode apresentar só os números da paginação.
        atual = pagina(driver.current_url)
        urls = [a.get_attribute("href") for a in driver.find_elements(By.CSS_SELECTOR, ".pagination a[href]")]
        url = min((u for u in urls if pagina(u) > atual), key=pagina, default=None)
        if url is None:
            return None
    else:
        url = links[0].get_attribute("href")
    validar_proxima(driver.current_url, url)
    return url


def coletar_cursos_destino(config, nova_coleta=False):
    dados, url, paginas = carregar_estado(config, nova_coleta)
    ids = {linha[2] or linha[0] for linha in dados}
    seletor = 'div.result h4.result-title a[href*="/course/view.php"]'
    while url:
        with sessao(config) as (driver, espera):
            for _ in range(PAGINAS_POR_SESSAO):
                print(f"Coletando página {paginas + 1} de destinos...")
                driver.get(url)
                cursos = espera.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, seletor)),
                    f"Nenhum curso encontrado na página {paginas + 1}. Confira a busca e a sessão.",
                )
                if pagina(driver.current_url) != pagina(url):
                    raise RuntimeError("O Moodle redirecionou para uma página inesperada")
                for curso in cursos:
                    link = curso.get_attribute("href")
                    nome = curso.text.strip()
                    codigo = extrair_id(link)
                    if not nome:
                        raise RuntimeError("Destino sem nome na busca")
                    chave = codigo or link
                    if chave not in ids:
                        ids.add(chave)
                        dados.append([link, nome, codigo])

                url = proxima_pagina(driver)
                paginas += 1
                salvar_excel(PARCIAL, dados, DESTINOS)
                if not url:
                    PARCIAL.replace(ARQUIVO_DESTINOS)
                salvar_checkpoint(config, dados, url, paginas)
                print(f"Página {paginas} salva. Total de destinos únicos: {len(dados)}")
                if not url:
                    break
    return dados


def coletar_origens(config):
    dados = []
    with sessao(config) as (driver, espera):
        print("Coletando origens...")
        driver.get(config.origem)
        cursos = espera.until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a.aalink")),
            "Nenhum link de origem encontrado. Confira a categoria e a sessão.",
        )
        for curso in cursos:
            nome = curso.text.strip()
            if re.match(r"^(F\d+|ED-)", nome):
                link = curso.get_attribute("href")
                dados.append([nome, link, extrair_id(link)])
    if not dados:
        raise RuntimeError("Nenhuma origem corresponde ao filtro F seguido de dígitos ou ED-")
    salvar_excel(ARQUIVO_ORIGENS, dados, ORIGENS)
    print(f"{len(dados)} origens salvas.")
    return dados


def executar(args):
    env = dotenv_values(RAIZ / ".env", encoding="utf-8-sig", interpolate=False)
    modelo = args.referencia or os.getenv("ARQUIVO_REFERENCIA") or env.get("ARQUIVO_REFERENCIA")
    referencia = None
    if modelo:
        caminho = (RAIZ / modelo).resolve()
        if caminho in (RELACIONAMENTO, PARCIAL, ARQUIVO_DESTINOS, ARQUIVO_ORIGENS):
            raise ValueError("Use uma cópia da referência com nome diferente das saídas")
        referencia = carregar_mapa(caminho)

    if args.somente_relacionar:
        if not referencia:
            raise ValueError("Informe --referencia ou ARQUIVO_REFERENCIA para relacionar")
        destinos = ler_linhas(ARQUIVO_DESTINOS, DESTINOS)
        origens = ler_linhas(ARQUIVO_ORIGENS, ORIGENS)
    else:
        config = configuracao(env)
        destinos = coletar_cursos_destino(config, args.nova_coleta)
        origens = coletar_origens(config)

    if referencia:
        salvar_relacionamento(RELACIONAMENTO, destinos, origens, referencia)
    else:
        print("Sem arquivo de referência. Apenas as duas planilhas de coleta foram geradas.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Coleta e relacionamento de cursos do Moodle")
    parser.add_argument("--referencia", help="Arquivo .xlsx de uma carga anterior")
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--nova-coleta", action="store_true", help="Ignora a retomada em andamento")
    modo.add_argument("--somente-relacionar", action="store_true", help="Usa as planilhas sem acessar o Moodle")
    args = parser.parse_args(argv)
    try:
        executar(args)
    except (OSError, ValueError, RuntimeError, WebDriverException, BadZipFile, InvalidFileException) as erro:
        print(f"[ERRO] Execução interrompida ({type(erro).__name__}): {erro}", file=sys.stderr)
        return 1
    print("Execução concluída com sucesso!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
