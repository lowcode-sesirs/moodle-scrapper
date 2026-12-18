# MoodleScrapper

O MoodleScrapper busca os cursos de um semestre no Moodle, lista os cursos de origem de uma categoria e salva duas planilhas Excel. Se você fornecer uma carga anterior, o programa também gera a planilha de relacionamento para o ASD.

| O que você quer fazer? | Por onde começar |
| --- | --- |
| Rodar pela primeira vez | [1. Preparar o ambiente](#1-preparar-o-ambiente) |
| Trocar o semestre ou a categoria | [2. Obter as URLs no Moodle](#2-obter-as-urls-no-moodle) |
| Preencher o arquivo de configuração | [3. Configurar o arquivo .env](#3-configurar-o-arquivo-env) |
| Usar uma carga anterior | [4. Preparar a referência](#4-preparar-a-referência-opcional) |
| Executar e validar a coleta | [5. Executar](#5-executar) e [6. Conferir as planilhas](#6-conferir-as-planilhas) |
| Continuar depois de uma falha | [Retomar ou recomeçar](#retomar-ou-recomeçar) |
| Cruzar planilhas já coletadas | [Refazer apenas o relacionamento](#refazer-apenas-o-relacionamento) |
| Entender um erro | [Solução de problemas](#solução-de-problemas) |

## Troca rápida de semestre

Se a última coleta funcionou e a categoria de origem continua a mesma, **altere apenas o valor de `q` em `COLETA_DESTINO_URL`**. O programa lê a URL completa do `.env`. Ele não calcula o semestre pela data do computador.

1. Guarde uma cópia das planilhas anteriores em outra pasta. Os nomes de saída são fixos.
2. Abra o `.env` na mesma pasta de `main.py`. Localize a linha que contém `COLETA_DESTINO_URL`.
3. Por exemplo, para passar de **2026/2** para **2027/1**, troque `q=2026/2` por `q=2027/1`. Se a barra estiver codificada, troque `q=2026%2F2` por `q=2027%2F1`. Preserve o domínio e os demais filtros necessários. Remova `&page=...`, se houver.
4. Com o Moodle aberto e autenticado, cole a URL nova no navegador. Confira se aparecem cursos do período esperado desde a primeira página.
5. Se usar `ARQUIVO_REFERENCIA`, confira se o caminho ainda aponta para a carga correta. Salve o `.env` e feche os arquivos de saída no Excel.
6. Execute `.\run.bat` no Windows ou `venv/bin/python main.py` no macOS/Linux. [Confira as planilhas](#6-conferir-as-planilhas) antes de usar a carga.

A mudança da URL inicia uma busca nova automaticamente. Não é preciso apagar o checkpoint ou editar o código Python.

## 1. Preparar o ambiente

Para coletar, use Python 3.10 ou superior, Google Chrome e uma conta com acesso à busca e à categoria de origem. Tenha acesso à internet para instalar as dependências e baixar o driver na primeira execução. O Selenium Manager cuida do ChromeDriver.

Clone o repositório ou extraia o ZIP em uma pasta com permissão de escrita. Abra a pasta que contém [main.py](main.py), [setup.bat](setup.bat) e [requirements.txt](requirements.txt). Essa é a **raiz do projeto**. Execute os comandos deste guia nessa pasta.

### Windows

1. Instale o Python com o launcher `py` ou com `python` no PATH. No PowerShell, confira a versão com `python --version` ou `py -3 --version`.
2. No Explorador de Arquivos, dê dois cliques em `setup.bat` e aguarde a mensagem **Ambiente pronto**. Outra opção é executar o comando abaixo no PowerShell.

   ```powershell
   .\setup.bat
   ```

3. O script cria ou reutiliza a pasta `venv`, instala as dependências e copia [`.env.example`](.env.example) para `.env` se ele ainda não existir. Uma configuração existente é preservada.
4. Abra o arquivo com `notepad .env`. Se usar outro editor, confira se o nome ficou exatamente `.env`, sem a extensão `.txt`. Prossiga para a etapa 2.

Os scripts usam o Python do ambiente virtual diretamente. Você pode executá-los sem ativar o ambiente, sem privilégios de administrador e sem colocar `chromedriver.exe` na pasta.

### macOS e Linux

1. Confira a versão com `python3 --version`.
2. Crie o ambiente virtual, instale as dependências e copie o modelo de configuração.

   ```sh
   python3 -m venv venv
   venv/bin/python -m pip install -r requirements.txt
   cp -n .env.example .env
   ```

3. Abra o `.env` em um editor de texto, por exemplo com `nano .env`. A opção `-n` do comando de cópia preserva um arquivo existente.

## 2. Obter as URLs no Moodle

Use a mesma conta que fará a coleta. Nos exemplos deste guia, **`moodle.example.org` é fictício**. Copie do navegador o endereço da sua instalação, incluindo qualquer caminho antes de `/login`, `/search` ou `/course`.

### A. Página de login

1. Abra uma janela privativa do navegador e acesse o Moodle.
2. Vá até a página em que aparecem os campos de usuário e senha. Copie a URL da barra de endereços antes de entrar. O caminho típico é `/login/index.php`.
3. Guarde o endereço para `LOGIN_URL`. Use o endereço estável do formulário, sem tokens temporários de sessão.
4. Entre no Moodle para localizar as próximas duas URLs. Se a conta exigir uma etapa interativa externa, como confirmação no celular, o scraper não automatiza essa etapa.

### B. Pesquisa de destinos e parâmetro `q`

O **destino** é o curso do período que receberá o conteúdo. O parâmetro `q` é o texto que o Moodle vai pesquisar.

1. Abra a busca global do Moodle e digite o período desejado, por exemplo `2026/2`.
2. Execute a pesquisa. Verifique se os resultados incluem links para cursos e abra um deles em outra aba para conferir o nome e o semestre.
3. Volte à **primeira página dos resultados**. Copie a URL da busca, com o caminho `/search/index.php` e o parâmetro `q`. Uma URL como `/course/view.php?id=123` abre um único curso e não serve para a busca.
4. Cole a URL completa em `COLETA_DESTINO_URL`. Preserve os filtros necessários. Se copiou uma página intermediária, volte à primeira e copie novamente.

| Pesquisa digitada | Trecho da URL com barra | Forma codificada equivalente |
| --- | --- | --- |
| `2026/1` | `?q=2026/1` | `?q=2026%2F1` |
| `2026/2` | `?q=2026/2` | `?q=2026%2F2` |
| `2027/1` | `?q=2027/1` | `?q=2027%2F1` |

Para buscar o primeiro semestre de 2027, use a linha abaixo com o domínio do seu Moodle.

```dotenv
COLETA_DESTINO_URL=https://moodle.example.org/search/index.php?q=2027%2F1
```

O caractere `?` inicia os parâmetros da URL. O `&` separa parâmetros e `%2F` representa a barra `/`. Se a barra já estiver codificada, preserve `%2F` como está.

**Por que remover `page`?** Na busca do Moodle, a primeira página corresponde a `page=0` ou à ausência de `page`. Uma URL com `?q=2026%2F2&page=1` começa na segunda página e deixa os primeiros cursos de fora. O scraper segue os links das próximas páginas automaticamente.

O Moodle decide quais resultados correspondem a `q`. O scraper coleta os links de cursos encontrados sem aplicar outro filtro de semestre ao nome. Por isso, confira uma amostra dos resultados no navegador.

### C. Categoria de origens e parâmetro `categoryid`

A **origem** identifica o curso usado como modelo. O parâmetro `categoryid` identifica a categoria que reúne esses cursos.

1. Navegue pela lista de categorias do Moodle e abra a categoria dos cursos de origem. Para as origens EJA do exemplo, a categoria é `31`.
2. Confira se a barra de endereços contém `/course/index.php?categoryid=31` ou o número da categoria desejada. O `id` de um curso individual é diferente do `categoryid` da categoria.
3. Confira se a página lista os cursos esperados. O scraper aceita nomes que começam com `F` seguido de dígitos, como `F1` e `F12`, ou com `ED-`. O filtro diferencia maiúsculas de minúsculas.
4. Copie a URL da categoria para `COLETA_ORIGEM_URL`. Para usar outra categoria, abra-a e copie o endereço correspondente. Se a categoria continuar a mesma, mantenha o valor ao mudar de semestre.

Por exemplo, se o Moodle mostrar `categoryid=42` na categoria desejada, atualize a linha de origens e mantenha a pesquisa de destinos como está.

```dotenv
COLETA_ORIGEM_URL=https://moodle.example.org/course/index.php?categoryid=42
```

> **A coleta de origens lê somente a página informada.** Se a categoria tiver várias páginas, use uma opção de exibir todos os cursos, quando disponível, e confirme que a URL copiada reabre a lista completa. Caso contrário, a coleta pode omitir origens.

## 3. Configurar o arquivo .env

Edite o arquivo **`.env`** na raiz do projeto. Use o modelo abaixo para conferir os nomes dos campos. Substitua as URLs, o usuário e a senha pelos seus dados.

```dotenv
LOGIN_URL=https://moodle.example.org/login/index.php
MOODLE_USERNAME=seu_usuario_moodle
MOODLE_PASSWORD="sua senha do Moodle"

COLETA_DESTINO_URL=https://moodle.example.org/search/index.php?q=2026%2F2
COLETA_ORIGEM_URL=https://moodle.example.org/course/index.php?categoryid=31

ARQUIVO_REFERENCIA=
```

| Variável | O que preencher |
| --- | --- |
| `LOGIN_URL` | URL completa do formulário de login da etapa 2A. |
| `MOODLE_USERNAME` | Usuário que você digita no Moodle. |
| `MOODLE_PASSWORD` | Senha da conta. Use aspas se houver espaços ou `#`. |
| `COLETA_DESTINO_URL` | URL da primeira página da busca da etapa 2B, incluindo `q`. |
| `COLETA_ORIGEM_URL` | URL da categoria da etapa 2C, incluindo `categoryid`. |
| `ARQUIVO_REFERENCIA` | Opcional. Deixe vazio para gerar apenas as planilhas de coleta ou informe a carga anterior conforme a etapa 4. |

Salve o arquivo em UTF-8. Não compartilhe o `.env` nem inclua credenciais em capturas de tela. O arquivo [`.env.example`](.env.example) serve de modelo para novas instalações.

**Se uma alteração parecer ignorada**, confira se há variáveis de ambiente com os mesmos nomes. Valores não vazios definidos no sistema ou terminal têm prioridade sobre o `.env`. Em arquivos antigos, `USERNAME` e `PASSWORD` ainda funcionam como alternativas dentro do `.env`. O programa ignora o `USERNAME` do sistema operacional, que no Windows pode identificar o usuário do computador.

## 4. Preparar a referência (opcional)

Se você quer apenas coletar os cursos, deixe `ARQUIVO_REFERENCIA=` vazio e [vá para a etapa 5](#5-executar).

Para gerar também o relacionamento, use uma carga anterior que já associe os cursos de destino às origens corretas.

1. Faça uma cópia da carga anterior com um nome próprio, por exemplo `carga 2026_1.xlsx`. Se for usar a saída da última execução, copie-a antes de iniciar a nova coleta.
2. Confira a aba `final`. Se ela não existir, o programa lerá a primeira aba. A primeira linha deve conter os três cabeçalhos abaixo. Colunas adicionais, como `ID_DESTINO`, são permitidas.

   | Desc_origem | ID_origem | PARA-DESTINO |
   | --- | --- | --- |
   | F1 | 9 | Matemática - 2026/1 - Turma A |

3. Salve a cópia em uma pasta conhecida. Se estiver na raiz do projeto, basta informar o nome no `.env`.

   ```dotenv
   ARQUIVO_REFERENCIA="carga 2026_1.xlsx"
   ```

   Também é possível usar um caminho absoluto como `"C:/Dados/carga 2026_1.xlsx"` ou `"/Users/usuario/Dados/carga 2026_1.xlsx"`. Caminhos relativos partem da pasta de `main.py`.
4. Confira se a referência cobre todas as disciplinas e etapas que serão coletadas. O programa valida o arquivo de referência antes de abrir o Chrome.

### Como o cruzamento funciona

O programa normaliza espaços e maiúsculas e usa o trecho do nome anterior a ` - AAAA/1 - ` ou ` - AAAA/2 - ` como chave. No exemplo, `Matemática - 2026/1 - Turma A` e `Matemática - 2027/1 - Turma B` geram a chave `MATEMÁTICA`. Se o separador não existir, a chave será o nome inteiro normalizado.

A referência associa essa chave a `F1`, ID `9`. Para confirmar a relação, `ORIGEM.xlsx` precisa conter a mesma descrição com o mesmo ID. Cada chave deve apontar para um único par de origem e ID. Um conflito ou uma correspondência ausente impede a substituição do arquivo de relacionamento.

## 5. Executar

Feche as planilhas de saída no Excel. Use apenas uma execução por pasta. Se precisar guardar arquivos de outro semestre, copie-os antes de continuar.

### Windows pelo Explorador ou PowerShell

Dê dois cliques em `run.bat` ou execute o comando abaixo na raiz do projeto.

```powershell
.\run.bat
```

### macOS e Linux no terminal

```sh
venv/bin/python main.py
```

### Acompanhar a execução

1. O terminal mostra `Autenticando no Moodle...`. O Chrome roda em segundo plano, sem abrir uma janela visível.
2. A cada página, confira a mensagem com o total de destinos únicos. O scraper renova a sessão a cada 50 páginas e usa outra sessão para as origens. Novas mensagens de autenticação são esperadas.
3. Após a busca, o terminal informa quantas origens foram salvas. Se houver uma referência, também informa o número de destinos relacionados.
4. Aguarde `Execução concluída com sucesso!`. Se aparecer `[ERRO]`, leia a mensagem e consulte a [solução de problemas](#solução-de-problemas). Uma execução interrompida retorna um código diferente de zero.

## 6. Conferir as planilhas

Abra os arquivos na pasta de `main.py` e confira a data de modificação. Uma falha pode deixar arquivos finais de uma execução anterior na pasta.

| Arquivo | O que conferir |
| --- | --- |
| `cursos_e_links.xlsx` | As colunas `ENDERECO_DESTINO`, `PARA-DESTINO` e `ID_DESTINO` identificam cada destino. A coleta remove duplicatas por ID ou, se faltar o ID, pelo link. |
| `ORIGEM.xlsx` | As colunas `DE-ORIGEM`, `ENDERECO_ORIGEM` e `ID_ORIGEM` devem conter as origens da categoria selecionada. |
| `relacionamento_origem_destino.xlsx` | Gerado quando há referência. Contém as abas `final`, `auditoria` e `mapa`. |

Antes de usar os dados no ASD, confira os seguintes pontos.

- [ ] O primeiro e o último curso de destino da planilha pertencem ao semestre esperado.
- [ ] O total de linhas de destinos, sem o cabeçalho, corresponde ao total de destinos únicos mostrado no terminal.
- [ ] Os cursos de origem esperados estão presentes, inclusive os últimos da categoria.
- [ ] Se houve relacionamento, os totais de **Destinos processados** e **Relações confirmadas em ORIGEM.xlsx** coincidem na aba `auditoria`.
- [ ] A aba `mapa` associa cada chave à origem esperada. A aba `final` contém, nessa ordem, `Desc_origem`, `ID_origem`, `PARA-DESTINO` e `ID_DESTINO`.

## Retomar ou recomeçar

A cada página de destinos, o programa grava `cursos_e_links.parcial.xlsx` e salva o progresso em `checkpoint_destinos.json`. Na última página, a planilha parcial substitui `cursos_e_links.xlsx`. O arquivo JSON registra a conclusão da busca de destinos.

| Situação | Como proceder |
| --- | --- |
| O navegador caiu ou a busca foi interrompida | Corrija a causa e execute o mesmo comando. Com o mesmo usuário e as mesmas três URLs, o programa retoma da próxima página registrada. |
| Você mudou de semestre, categoria, URL de login ou usuário | Execute normalmente. A nova configuração inicia outra busca. Até trocar `/` por `%2F` altera o texto da URL usado para identificar a coleta. |
| A busca de destinos já terminou ou o checkpoint antigo não identifica a coleta | Uma execução normal começa outra busca. O programa não deduz a página pelo tamanho da planilha. |
| O checkpoint está inválido ou você quer ignorar o progresso | Use `--nova-coleta`. A primeira página salva substitui o checkpoint anterior. |
| Apenas o relacionamento falhou e as duas planilhas da coleta estão completas | Corrija a referência ou os dados e use `--somente-relacionar`. |

Para recomeçar com a mesma configuração, escolha o comando do seu sistema.

```powershell
.\run.bat --nova-coleta
```

```sh
venv/bin/python main.py --nova-coleta
```

## Refazer apenas o relacionamento

1. Confirme que `cursos_e_links.xlsx` e `ORIGEM.xlsx` estão na raiz, completos e referentes à mesma coleta. Mantenha os nomes e cabeçalhos originais.
2. Prepare a [carga de referência](#4-preparar-a-referência-opcional) e feche o arquivo de saída no Excel.
3. Execute um dos comandos abaixo. Esse modo usa os arquivos locais e dispensa login e navegador.

```powershell
.\run.bat --somente-relacionar --referencia "carga 2026_1.xlsx"
```

```sh
venv/bin/python main.py --somente-relacionar --referencia "carga 2026_1.xlsx"
```

Se `ARQUIVO_REFERENCIA` já estiver preenchido, você pode omitir `--referencia "carga 2026_1.xlsx"`. Quando presente, `--referencia` tem prioridade e também pode ser usado na coleta completa. Use `--nova-coleta` e `--somente-relacionar` em execuções separadas.

Para consultar as opções sem iniciar a coleta, use `.\run.bat --help` ou `venv/bin/python main.py --help`.

## Solução de problemas

| Sintoma ou mensagem | O que verificar |
| --- | --- |
| `Execute setup.bat primeiro` ou Python não encontrado | Confirme a versão do Python, abra um novo terminal após a instalação e rode `setup.bat` na pasta do projeto. |
| O Chrome não inicia ou o driver não é encontrado | Verifique a instalação do Chrome, o acesso da rede ao download do driver e a presença de versões antigas do ChromeDriver no PATH. |
| `Preencha ... no .env` | Confirme que editou `.env` na pasta de `main.py`, que o arquivo não termina em `.txt` e que os campos obrigatórios têm valor. |
| `O Moodle não confirmou o login` | Teste o endereço e as credenciais em uma janela privativa. Confira se o formulário é o padrão do Moodle e se há uma etapa extra de autenticação. |
| `Nenhum curso encontrado` ou semestre incorreto | Abra a URL de destino com a mesma conta. Confira `q`, a ausência de `page` e os links de curso nos resultados. Revise também variáveis definidas no terminal. |
| `Paginação inválida` | Verifique no navegador se o próximo link mantém o domínio e avança o parâmetro `page` em uma unidade. |
| Faltam origens | Confira `categoryid`, os prefixos `F1`, `F2`, `ED-` e se todos os cursos aparecem na página informada. |
| `PermissionError` ou acesso negado | Feche os arquivos Excel, inclusive a planilha parcial. Confirme a permissão de escrita na pasta e execute novamente. |
| Referência ausente ou coluna inválida | Confira o caminho, a aba e os cabeçalhos da etapa 4. Para coletar sem cruzar, deixe `ARQUIVO_REFERENCIA` vazio e remova `--referencia` do comando. |
| `Destino sem correspondência` ou `origens conflitantes` | Localize a chave mencionada na mensagem. Confira a grafia e a etapa da disciplina e corrija a associação na referência. |
| `Origem ausente ou com ID divergente` | Compare o nome e o ID informados com `ORIGEM.xlsx` e com a categoria no Moodle. Confirme a origem correta antes de alterar a referência. |

## Para quem mantém o projeto

Os seletores estão em [main.py](main.py). Se o tema do Moodle mudar, confira os campos de login `username`, `password` e `loginbtn`, os links de destino em `div.result h4.result-title a[href*="/course/view.php"]` e os de origem em `a.aalink`. As regras de validação e relacionamento estão em [planilhas.py](planilhas.py).

Os [testes automatizados](tests/test_scraper.py) usam dados fictícios. Por padrão, o teste com navegador é ignorado. Para incluí-lo, defina `$env:TESTAR_CHROME="1"` no PowerShell ou `export TESTAR_CHROME=1` no macOS/Linux antes do comando correspondente.

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

```sh
venv/bin/python -m unittest discover -s tests -v
```

O [fluxo de testes no Windows](.github/workflows/windows.yml) também verifica os scripts de instalação e execução.

## Uso interno

O uso segue as diretrizes do SESI RS. Mantenha credenciais, checkpoints e planilhas fora do Git.

Projeto original de [Franco F. Wolff](https://github.com/ffwolff) ([LinkedIn](https://www.linkedin.com/in/ffwolff/)).
