# MoodleScrapper

O scraper coleta os cursos de destino na busca do Moodle e as origens na categoria configurada. Com uma carga anterior em Excel, também gera o relacionamento entre os dois conjuntos para o ASD.

## Windows

Instale o **Python 3.10 ou superior** (com o launcher `py` ou `python` no PATH) e o **Google Chrome**. Use uma pasta em que você possa gravar arquivos. A instalação de dependências e o primeiro download do driver precisam de acesso à internet.

1. Clone ou extraia o projeto e abra a pasta.
2. Execute `setup.bat`. Ele prepara o ambiente virtual `venv`, instala as dependências e copia `.env.example` para `.env` se o arquivo ainda não existir.
3. Edite o arquivo `.env` com os dados do Moodle. Confira se o editor não acrescentou a extensão `.txt`.
4. Feche as planilhas de saída no Excel e execute `run.bat`. Aguarde a mensagem de conclusão.

Também é possível usar o PowerShell na pasta do projeto.

```powershell
.\setup.bat
notepad .env
.\run.bat
```

O Selenium Manager seleciona e baixa o ChromeDriver. Nenhum dos scripts exige um `chromedriver.exe` na pasta, ativação manual do ambiente ou execução como administrador. Se houver um driver antigo no PATH, verifique a compatibilidade com o Chrome.

## macOS e Linux

Com Python 3.10 ou superior e Google Chrome instalados, execute na raiz do projeto.

```sh
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
# Edite o arquivo .env antes de continuar.
venv/bin/python main.py
```

## Configuração

Substitua os exemplos pelas URLs completas da sua instância. Use a primeira página da busca de destinos e uma categoria com as origens visíveis em uma página.

```dotenv
LOGIN_URL=https://moodle.example.org/login/index.php
MOODLE_USERNAME=seu_usuario
MOODLE_PASSWORD="sua senha"
COLETA_DESTINO_URL=https://moodle.example.org/search/index.php?q=2026%2F2
COLETA_ORIGEM_URL=https://moodle.example.org/course/index.php?categoryid=31
ARQUIVO_REFERENCIA=
```

- As variáveis de ambiente com esses nomes têm prioridade. Os nomes antigos `USERNAME` e `PASSWORD` continuam válidos dentro do arquivo `.env`. O scraper ignora o `USERNAME` do sistema operacional.
- A autenticação usa o formulário padrão do Moodle. A busca espera links de curso em `div.result h4.result-title` e paginação pelo parâmetro `page`. Na página de origens, o filtro seleciona links `a.aalink` com nome iniciado por F seguido de dígitos ou por ED-.
- Deixe `ARQUIVO_REFERENCIA` vazio para coletar apenas as duas planilhas. Para gerar o relacionamento automaticamente, indique uma carga anterior, por exemplo `ARQUIVO_REFERENCIA="C:/Dados/carga anterior.xlsx"`. Caminhos relativos partem da raiz do projeto.

## Arquivos e retomada

| Arquivo na raiz | Conteúdo |
| --- | --- |
| `cursos_e_links.xlsx` | Destinos únicos por ID ou, na ausência do ID, por link. Colunas `ENDERECO_DESTINO`, `PARA-DESTINO` e `ID_DESTINO`. |
| `ORIGEM.xlsx` | Origens filtradas. Colunas `DE-ORIGEM`, `ENDERECO_ORIGEM` e `ID_ORIGEM`. |
| `cursos_e_links.parcial.xlsx` | Progresso da busca. Ao chegar à última página, substitui o Excel de destinos. |
| `checkpoint_destinos.json` | Dados, identificação da coleta e próxima página para retomada. |
| `relacionamento_origem_destino.xlsx` | Resultado opcional com as abas `final`, `auditoria` e `mapa`. |

O scraper salva cada página e renova a sessão a cada 50 páginas. As origens usam outra sessão. Após uma interrupção na busca, execute novamente o mesmo comando. Só há retomada de um checkpoint incompleto com o mesmo usuário e as mesmas URLs. Uma coleta concluída, um checkpoint antigo sem identificação ou uma mudança de semestre na URL iniciam uma nova busca. Não se infere a página pelo número de linhas de um Excel anterior.

Para descartar a retomada, use `.\run.bat --nova-coleta` ou `venv/bin/python main.py --nova-coleta`. A nova busca substitui o checkpoint ao salvar a primeira página. Arquive as saídas antes de mudar de semestre se precisar manter um histórico.

Falhas de login, navegação, gravação ou relacionamento interrompem a execução com código diferente de zero. Os arquivos finais de etapas anteriores podem permanecer na pasta. Confira o resultado da execução antes de usar as planilhas. Não execute duas coletas simultâneas na mesma pasta.

## Relacionamento de cursos

A carga de referência deve conter `Desc_origem`, `ID_origem` e `PARA-DESTINO` na aba `final` ou, se ausente, na primeira aba. Para usar uma saída anterior como referência, salve uma cópia com outro nome.

O scraper normaliza espaços e maiúsculas e usa o trecho antes de ` - AAAA/1 - ` ou ` - AAAA/2 - ` como chave. Assim, `Matemática - 2026/1 - A` e `Matemática - 2027/2 - B` compartilham a chave `MATEMÁTICA`. A origem indicada pela referência deve existir em `ORIGEM.xlsx` com o mesmo ID. Conflitos, destinos sem correspondência e IDs divergentes interrompem a geração antes de substituir o resultado.

A aba `final` contém `Desc_origem`, `ID_origem`, `PARA-DESTINO` e `ID_DESTINO`, nessa ordem. A aba `auditoria` resume as contagens e `mapa` mostra as associações da referência.

Para refazer apenas o relacionamento, confira se os dois arquivos finais de coleta pertencem ao mesmo período. Esse modo dispensa login e navegador. O argumento `--referencia` tem prioridade sobre `ARQUIVO_REFERENCIA`.

```powershell
.\run.bat --somente-relacionar --referencia "carga anterior.xlsx"
```

```sh
venv/bin/python main.py --somente-relacionar --referencia "carga anterior.xlsx"
```

## Testes

No Windows, use `.\venv\Scripts\python.exe -m unittest discover -s tests -v`. No macOS ou Linux, use `venv/bin/python -m unittest discover -s tests -v`. Para incluir o teste com Chrome e páginas locais fictícias, defina `$env:TESTAR_CHROME="1"` no PowerShell ou `export TESTAR_CHROME=1` no shell.

## Uso interno

O uso segue as diretrizes do SESI RS. Mantenha credenciais, checkpoints e planilhas fora do Git.

Projeto original de [Franco F. Wolff](https://github.com/ffwolff) ([LinkedIn](https://www.linkedin.com/in/ffwolff/)).
