# MoodleScrapper

O MoodleScrapper busca os cursos de um semestre no Moodle, lista os cursos de origem de uma categoria e salva duas planilhas Excel. Se você fornecer uma carga anterior, o programa também gera a planilha de relacionamento para o ASD.

| O que você quer fazer? | Por onde começar |
| --- | --- |
| Rodar pela primeira vez | [1. Preparar o ambiente](#1-preparar-o-ambiente) |
| Trocar o semestre ou a categoria | [Trocar o semestre ou a categoria](#trocar-o-semestre-ou-a-categoria) |
| Preencher o arquivo de configuração | [3. Configurar o arquivo .env](#3-configurar-o-arquivo-env) |
| Usar uma carga anterior | [4. Preparar a referência](#4-preparar-a-referência-opcional) |
| Executar e validar a coleta | [5. Executar](#5-executar) e [6. Conferir as planilhas](#6-conferir-as-planilhas) |
| Continuar depois de uma falha | [Retomar ou recomeçar](#retomar-ou-recomeçar) |
| Cruzar planilhas já coletadas | [Refazer apenas o relacionamento](#refazer-apenas-o-relacionamento) |
| Entender um erro | [Solução de problemas](#solução-de-problemas) |

## Trocar o semestre ou a categoria

Depois da primeira configuração, basta editar os dois primeiros campos do `.env`, na pasta de `main.py`.

```dotenv
SEMESTRE=2026/2
CATEGORIA_ORIGEM=31
```

1. Se precisar manter o histórico, copie as planilhas anteriores para outra pasta. Os nomes dos arquivos de saída são fixos.
2. Para pesquisar o primeiro semestre de 2027, altere somente a primeira linha para `SEMESTRE=2027/1`. Use a barra `/` e o número do semestre, 1 ou 2.
3. Se os cursos de origem mudaram de categoria, informe o [número da nova categoria](#c-identificar-a-categoria-de-origem), por exemplo `CATEGORIA_ORIGEM=42`. Se continuarem na mesma, mantenha o valor anterior.
4. Salve o `.env`, feche as planilhas de saída no Excel e execute `.\run.bat` no Windows ou `venv/bin/python main.py` no macOS/Linux.
5. [Confira os arquivos gerados](#6-conferir-as-planilhas) antes de usar a carga.

O programa monta as URLs automaticamente e começa uma nova busca quando o semestre ou a categoria muda. Você pode manter o checkpoint na pasta.

Se o seu arquivo ainda contém três URLs completas, veja [como migrar a configuração antiga](#migrar-a-configuração-antiga).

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

## 2. Identificar o Moodle, o semestre e a categoria

### A. Descobrir a base do Moodle

1. Abra a página de login em uma janela privativa do navegador.
2. Na barra de endereços, identifique o trecho que vem antes de `/login/index.php`. Esse é o valor de `MOODLE_URL`. Preserve o `https://` e a subpasta da instalação, se houver.

   | Página de login | Valor de `MOODLE_URL` |
   | --- | --- |
   | `https://moodle.example.org/login/index.php` | `https://moodle.example.org` |
   | `https://escola.example.org/moodle/login/index.php` | `https://escola.example.org/moodle` |

3. Substitua o domínio fictício pelo da sua instituição. Deixe de fora os parâmetros de busca, identificadores de sessão e credenciais.
4. Entre com a conta que fará a coleta. O scraper usa o formulário padrão do Moodle. Etapas interativas externas, como confirmação no celular, não são automatizadas.

### B. Confirmar o semestre de destino

1. Abra a busca global do Moodle e digite o semestre desejado, por exemplo `2026/2`.
2. Confira se os resultados incluem os cursos de **destino** que receberão o conteúdo. O scraper coleta os links de curso retornados pelo Moodle sem aplicar um segundo filtro de semestre ao nome.
3. Informe o texto da pesquisa em `SEMESTRE`, no formato `AAAA/1` ou `AAAA/2`. Mesmo se a URL mostrar `q=2026%2F2`, escreva `SEMESTRE=2026/2`. O navegador pode representar a barra como `%2F`.

### C. Identificar a categoria de origem

1. Abra no Moodle a categoria que reúne os cursos de **origem** usados como modelo.
2. Procure `categoryid` na barra de endereços. Se ela mostrar `/course/index.php?categoryid=31`, use `CATEGORIA_ORIGEM=31`. O `id` de um curso individual em `/course/view.php?id=...` identifica outro objeto.
3. Confira se a categoria lista as origens esperadas. O scraper aceita nomes iniciados por `F` seguido de dígitos, como `F1` e `F12`, ou por `ED-`. O filtro diferencia maiúsculas de minúsculas.

> **A coleta de origens lê apenas a primeira página da categoria.** Se a lista ocupar várias páginas, confira se existe uma URL que exiba todas as origens. Para preservar filtros adicionais nessa URL, use o [formato com URLs completas](#migrar-a-configuração-antiga).

## 3. Configurar o arquivo .env

Abra o `.env` na raiz do projeto. Na primeira execução, preencha o endereço da instituição e as credenciais, além dos dados da coleta. O arquivo [`.env.example`](.env.example) serve como modelo.

```dotenv
SEMESTRE=2026/2
CATEGORIA_ORIGEM=31

MOODLE_URL=https://moodle.example.org
MOODLE_USERNAME=seu_usuario_moodle
MOODLE_PASSWORD="sua senha do Moodle"

ARQUIVO_REFERENCIA=
```

| Variável | O que preencher |
| --- | --- |
| `SEMESTRE` | Ano com quatro dígitos, barra e semestre 1 ou 2. |
| `CATEGORIA_ORIGEM` | Número inteiro positivo da categoria, sem o prefixo `categoryid=`. |
| `MOODLE_URL` | Endereço base da instalação, incluindo uma eventual subpasta. |
| `MOODLE_USERNAME` | Usuário que você digita no Moodle. |
| `MOODLE_PASSWORD` | Senha da conta. Use aspas se houver espaços ou `#`. |
| `ARQUIVO_REFERENCIA` | Opcional. Deixe vazio para gerar somente as duas planilhas de coleta ou informe a carga anterior conforme a etapa 4. |

Salve o arquivo em UTF-8. Não compartilhe o `.env` nem inclua credenciais em capturas de tela. Valores não vazios de variáveis com os mesmos nomes definidos no sistema ou no terminal têm prioridade sobre o arquivo.

### Como o programa monta as URLs

Com esse exemplo, o programa abre os endereços abaixo. A pesquisa começa na primeira página e segue os links de paginação automaticamente.

| Página | URL gerada |
| --- | --- |
| Login | `https://moodle.example.org/login/index.php` |
| Destinos | `https://moodle.example.org/search/index.php?q=2026/2` |
| Origens | `https://moodle.example.org/course/index.php?categoryid=31` |

### Migrar a configuração antiga

1. Em `LOGIN_URL`, copie o trecho anterior a `/login/index.php` para `MOODLE_URL`.
2. Em `COLETA_DESTINO_URL`, leia o valor de `q` e preencha `SEMESTRE`. Substitua `%2F` por `/`.
3. Em `COLETA_ORIGEM_URL`, copie o número de `categoryid` para `CATEGORIA_ORIGEM`.
4. Remova as três linhas antigas de URL. Preserve as credenciais e a referência, se houver. Os nomes antigos `USERNAME` e `PASSWORD` continuam aceitos dentro do arquivo. O programa ignora o `USERNAME` do sistema operacional.

O formato antigo permanece disponível para instalações com caminhos ou filtros personalizados. Para usá-lo, mantenha as três URLs completas e deixe `MOODLE_URL`, `SEMESTRE` e `CATEGORIA_ORIGEM` sem valor no arquivo e no ambiente. Preencher qualquer um desses três campos ativa o formato simplificado, que exige os outros dois e ignora as URLs antigas.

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
| O navegador caiu ou a busca foi interrompida | Corrija a causa e execute o mesmo comando. Com o mesmo usuário e as mesmas URLs geradas, o programa retoma da próxima página registrada. |
| Você mudou de semestre, categoria, endereço do Moodle ou usuário | Execute normalmente. A nova configuração inicia outra busca. |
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
| `O Moodle não confirmou o login` | Confira `MOODLE_URL` e teste as credenciais em uma janela privativa. Confira se o formulário é o padrão do Moodle e se há uma etapa extra de autenticação. |
| `Nenhum curso encontrado` ou semestre incorreto | Pesquise o valor de `SEMESTRE` na busca global com a mesma conta. Confira os links de cursos nos resultados. Revise também variáveis definidas no terminal. |
| `Paginação inválida` | Verifique no navegador se o próximo link mantém o domínio e avança o parâmetro `page` em uma unidade. |
| Faltam origens | Compare `CATEGORIA_ORIGEM` com o `categoryid` da categoria. Confira os prefixos `F1`, `F2`, `ED-` e se todos os cursos aparecem na página informada. |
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
