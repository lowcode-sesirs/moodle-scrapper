import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from openpyxl import load_workbook
from selenium.common.exceptions import TimeoutException, WebDriverException

import main
from planilhas import (
    DESTINOS, FINAL, ORIGENS, carregar_mapa, ler_linhas, relacionar, salvar_excel,
)

CONFIG = main.Config("https://teste/login", "aluno", "senha", "https://teste/busca?q=2026", "https://teste/origem")
ENV = dict(MOODLE_URL="https://teste/moodle/", SEMESTRE="2026/2", CATEGORIA_ORIGEM="31",
           MOODLE_USERNAME="aluno", MOODLE_PASSWORD="senha")
PROXIMA = CONFIG.destino + "&page=1"
DESTINO = ["https://teste/course/view.php?id=11", "Matemática - 2027/1 - A", "11"]
ORIGEM = ["F1", "https://teste/course/view.php?id=9", "9"]


def elemento(nome, url):
    item = Mock(text=nome)
    item.get_attribute.return_value = url
    return item


class Coleta(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        arquivos = {nome: self.raiz / getattr(main, nome).name for nome in (
            "CHECKPOINT", "ARQUIVO_DESTINOS", "PARCIAL", "ARQUIVO_ORIGENS", "RELACIONAMENTO"
        )}
        self.iniciar(patch.multiple(main, RAIZ=self.raiz, **arquivos))
        self.iniciar(patch.dict(os.environ, {"USERNAME": "usuario_do_windows"}))
        for key in ("LOGIN_URL", "MOODLE_USERNAME", "MOODLE_PASSWORD", "COLETA_DESTINO_URL",
                    "COLETA_ORIGEM_URL", "ARQUIVO_REFERENCIA", "MOODLE_URL", "SEMESTRE",
                    "CATEGORIA_ORIGEM"):
            os.environ.pop(key, None)
        self.saida = self.iniciar(redirect_stdout(io.StringIO()))
        self.erros = self.iniciar(redirect_stderr(io.StringIO()))

    def iniciar(self, contexto):
        valor = contexto.__enter__()
        self.addCleanup(contexto.__exit__, None, None, None)
        return valor

    def test_urls_automaticas_preservam_subpasta_e_ignoram_urls_antigas(self):
        config = main.configuracao(dict(ENV, LOGIN_URL="https://antigo/login",
                                       COLETA_DESTINO_URL="https://antigo/?q=2020/1",
                                       COLETA_ORIGEM_URL="https://antigo/?categoryid=2"))
        self.assertEqual(config.login, "https://teste/moodle/login/index.php")
        self.assertEqual(config.destino, "https://teste/moodle/search/index.php?q=2026/2")
        self.assertEqual(config.origem, "https://teste/moodle/course/index.php?categoryid=31")

    def test_troca_de_semestre_ou_categoria_inicia_nova_coleta(self):
        config = main.configuracao(ENV)
        main.salvar_checkpoint(config, [DESTINO], config.destino + "&page=1", 1)
        semestre = main.configuracao(dict(ENV, SEMESTRE="2027/1"))
        self.assertEqual(semestre, replace(config, destino="https://teste/moodle/search/index.php?q=2027/1"))
        os.environ["CATEGORIA_ORIGEM"] = "42"
        categoria = main.configuracao(ENV)
        self.assertEqual(categoria, replace(config, origem="https://teste/moodle/course/index.php?categoryid=42"))
        for nova in (semestre, categoria):
            self.assertEqual(main.carregar_estado(nova, False), ([], nova.destino, 0))

    def test_configuracao_invalida_indica_o_campo(self):
        for campo, valores in {
            "MOODLE_URL": ["", "teste", "https://teste/login/index.php", "https://teste/?q=1"],
            "SEMESTRE": ["", "26/1", "2026/3", "2026%2F2", "2026/2&page=1"],
            "CATEGORIA_ORIGEM": ["", "0", "-2", "categoryid=31", "31&x=1"],
        }.items():
            for valor in valores:
                with self.subTest(campo=campo, valor=valor), self.assertRaisesRegex(ValueError, campo):
                    main.configuracao({**ENV, campo: valor})

    def test_usuario_windows_nao_substitui_login(self):
        env = dict(LOGIN_URL=CONFIG.login, USERNAME=CONFIG.usuario, PASSWORD=CONFIG.senha,
                   COLETA_DESTINO_URL=CONFIG.destino, COLETA_ORIGEM_URL=CONFIG.origem)
        self.assertEqual(main.configuracao(env), CONFIG)
        env["MOODLE_USERNAME"] = "outro"
        self.assertEqual(main.configuracao(env).usuario, "outro")
        del env["USERNAME"], env["MOODLE_USERNAME"]
        with self.assertRaisesRegex(ValueError, "MOODLE_USERNAME"):
            main.configuracao(env)

    def test_checkpoint_exige_mesma_coleta_incompleta(self):
        main.salvar_checkpoint(CONFIG, [DESTINO], PROXIMA, 1)
        self.assertEqual(main.carregar_estado(CONFIG, False), ([DESTINO], PROXIMA, 1))
        self.assertEqual(main.carregar_estado(CONFIG, True)[0], [])
        for outro in (replace(CONFIG, destino=CONFIG.destino + "2"), replace(CONFIG, usuario="outra")):
            self.assertEqual(main.carregar_estado(outro, False), ([], outro.destino, 0))
        main.salvar_checkpoint(CONFIG, [DESTINO], None, 2)
        self.assertEqual(main.carregar_estado(CONFIG, False)[0], [])
        main.CHECKPOINT.write_text('{"dados": [[1]]}', encoding="utf-8")
        self.assertEqual(main.carregar_estado(CONFIG, False)[0], [])
        main.CHECKPOINT.write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "--nova-coleta"):
            main.carregar_estado(CONFIG, False)

    def test_timeout_preserva_checkpoint_e_retomada_deduplica(self):
        driver, espera = Mock(), Mock()
        self.iniciar(patch.object(main, "configuracao", return_value=CONFIG))
        sessao = self.iniciar(patch.object(main, "sessao"))
        sessao.return_value.__enter__.return_value = driver, espera
        origens = self.iniciar(patch.object(main, "coletar_origens"))
        driver.current_url = CONFIG.destino
        driver.find_elements.return_value = [elemento("Próxima página", PROXIMA)]
        curso = elemento(DESTINO[1], DESTINO[0])
        espera.until.side_effect = [[curso], TimeoutException()]
        self.assertEqual(main.main([]), 1)
        self.assertNotIn("sucesso", self.saida.getvalue())
        origens.assert_not_called()
        self.assertTrue(main.PARCIAL.exists())
        self.assertFalse(main.ARQUIVO_DESTINOS.exists())
        self.assertEqual(main.carregar_estado(CONFIG, False), ([DESTINO], PROXIMA, 1))
        driver.current_url = PROXIMA
        driver.find_elements.return_value = []
        espera.until.side_effect = [[curso, elemento("Biologia", "https://teste/course/view.php?id=12")]]
        self.assertEqual(main.main([]), 0)
        driver.get.assert_called_with(PROXIMA)
        self.assertFalse(main.PARCIAL.exists())
        self.assertEqual(len(ler_linhas(main.ARQUIVO_DESTINOS, DESTINOS)), 2)
        self.assertTrue(json.loads(main.CHECKPOINT.read_text(encoding="utf-8"))["concluido"])

    def test_login_aguarda_confirmacao_sem_reconsultar_botao(self):
        driver = Mock()
        botao = driver.find_element.return_value
        botao.is_enabled.side_effect = WebDriverException("Documento anterior")
        driver.execute_script.side_effect = [0, 42]
        driver.find_elements.return_value = []
        main.fazer_login(driver, main.WebDriverWait(driver, 1, poll_frequency=0.01), CONFIG)
        botao.click.assert_called_once()
        botao.is_enabled.assert_not_called()
        self.assertEqual(driver.execute_script.call_count, 2)

    def test_login_rejeitado_mostra_mensagem_do_moodle(self):
        driver = Mock()
        driver.execute_script.return_value = "0"
        driver.find_elements.side_effect = [[], [Mock(text="Login inválido")]]
        with self.assertRaisesRegex(RuntimeError, "Login inválido"):
            main.login_confirmado(driver)

    def test_erro_no_login_fecha_chrome(self):
        chrome = self.iniciar(patch.object(main.webdriver, "Chrome"))
        self.iniciar(patch.object(main, "fazer_login", side_effect=WebDriverException("falhou")))
        self.iniciar(patch.object(main, "configuracao", return_value=CONFIG))
        self.assertEqual(main.main([]), 1)
        chrome.return_value.quit.assert_called_once()
        self.assertNotIn("sucesso", self.saida.getvalue())

    def test_paginacao_invalida(self):
        for url in ("", None, CONFIG.destino, CONFIG.destino + "&page=2", "https://outro/?page=1"):
            with self.subTest(url=url), self.assertRaises(RuntimeError):
                main.validar_proxima(CONFIG.destino, url)

    def test_relacionamento_sem_navegador(self):
        modelo = self.raiz / "carga anterior.xlsx"
        salvar_excel(modelo, [("F1", 9, "  MATEMÁTICA   - 2026/2 - B", 4)],
                     ("Desc_origem ", "ID_origem ", *FINAL[2:]))
        salvar_excel(main.ARQUIVO_DESTINOS, [DESTINO], DESTINOS)
        salvar_excel(main.ARQUIVO_ORIGENS, [ORIGEM], ORIGENS)
        navegador = self.iniciar(patch.object(main.webdriver, "Chrome"))
        self.assertEqual(main.main(["--somente-relacionar", "--referencia", modelo.name]), 0)
        navegador.assert_not_called()
        self.assertEqual(ler_linhas(main.RELACIONAMENTO, FINAL), [("F1", 9, DESTINO[1], 11)])
        wb = load_workbook(main.RELACIONAMENTO, read_only=True)
        self.assertEqual(wb.sheetnames, ["final", "auditoria", "mapa"])
        wb.close()

    def test_conflitos_e_correspondencias_ausentes(self):
        arquivo = self.raiz / "referencia.xlsx"
        salvar_excel(arquivo, [("F1", 9, "A"), ("F2", 10, "A")], FINAL[:3])
        with self.assertRaisesRegex(ValueError, "conflitantes"):
            carregar_mapa(arquivo)
        for mapa in ({}, {"MATEMÁTICA": ("F1", 10)}, {"MATEMÁTICA": ("F2", 10)}):
            with self.assertRaises(ValueError):
                relacionar([DESTINO], [ORIGEM], mapa)

    @unittest.skipUnless(os.environ.get("TESTAR_CHROME") == "1", "Requer Chrome")
    def test_chrome_com_paginas_locais(self):
        def html(nome, body):
            caminho = self.raiz / nome
            caminho.write_text('<meta charset="utf-8">' + body, encoding="utf-8")
            return caminho.as_uri()

        login = html("login.html", '<form action="inicio.html"><input id="username">'
                     '<input id="password" type="password"><button id="loginbtn">OK</button></form>')
        html("inicio.html", '<div id="page-wrapper"><div data-region="user-menu"></div></div>')
        curso = ('<div class="result"><h4 class="result-title"><a href="/course/view.php?id=11">'
                 'Matemática - 2027/1 - A</a></h4></div>')
        destino = html("busca.html", curso + '<li class="page-item"><a href="mais.html?page=1">'
                       '<span class="sr-only">Próxima página</span></a></li>')
        html("mais.html", curso + curso.replace("id=11", "id=12"))
        origem = html("origem.html", '<a class="aalink" href="/course/view.php?id=9">F1</a>')
        self.iniciar(patch.object(main, "configuracao", return_value=replace(
            CONFIG, login=login, destino=destino, origem=origem)))
        self.iniciar(patch.object(main, "PAGINAS_POR_SESSAO", 1))
        salvar_excel(self.raiz / "modelo.xlsx", [("F1", 9, "Matemática")], FINAL[:3])
        self.assertEqual(main.main(["--referencia", "modelo.xlsx"]), 0, self.erros.getvalue())
        self.assertEqual(len(ler_linhas(main.RELACIONAMENTO, FINAL)), 2)
