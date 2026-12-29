# Como contribuir

Ideias e problemas: abra uma [issue](https://github.com/douglaswcastro/Linix/issues). Para mandar código, faça um fork, crie uma branch e abra um pull request.

## Preparar o ambiente

```bash
git clone https://github.com/douglaswcastro/Linix.git
cd Linix
./linix.sh                             # roda direto do código
python3 -m unittest discover tests     # testes; não instalam nada
./empacotar.sh                         # gera o .deb em dist/
```

## Como adicionar um item

Crie `scripts/<categoria>/<id>.sh`. Ele aparece sozinho no app. Para um programa comum, basta o cabeçalho:

```bash
#!/usr/bin/env bash
# nome: VLC
# descricao: Toca praticamente qualquer vídeo
# apt: vlc
```

| Chave | Para que serve |
|---|---|
| `nome`, `descricao` | Obrigatórias |
| `apt`, `flatpak`, `snap` | Pacotes; geram instalar, remover e detectar automaticamente |
| `extensao` | UUID em [extensions.gnome.org](https://extensions.gnome.org): instala a versão certa para o GNOME da máquina. Pacotes de que ela precisa vão em `apt` |
| `github` | `dono/repo pacote`: instala o `.deb` da última release, conferindo o `SHA256SUMS.txt` |
| `verificar` | Comando que retorna 0 se o item está instalado |
| `parcial` | Comando que retorna 0 se um item incompleto deixou algo removível: aparece "Incompleto", com Completar e Remover. O `remover()` precisa aceitar cada metade sozinha |
| `confirmar` | Aviso mostrado antes de instalar |
| `reiniciar: sim` | Avisa que é preciso reiniciar. Com `sessao`, avisa para sair da sessão e entrar de novo |
| `requer` | Comando que retorna 0 se o item serve para o computador, como `test -d /sys/...`. Pacotes `apt` que não existem na versão do Ubuntu já são percebidos sem isso |
| `requer_aviso` | Motivo mostrado quando `requer` falha |
| `acao: sim` | Ação avulsa, como limpeza; nunca fica "instalada" |
| `destaque: sim` | Coloca o item no topo da categoria, com fundo colorido |
| `remover: nao` | Esconde o botão Remover |
| `icone` | Nome de um ícone do tema. Para ajustes sem marca, use um terminado em `-symbolic` |
| `palavras` | Termos extras para a busca |

Se precisar de mais, defina `instalar()` e `remover()` no arquivo, usando as funções de [lib/linix.lib.sh](lib/linix.lib.sh). Para lojas de Windows que rodam com o Proton, há funções prontas em [lib/proton.sh](lib/proton.sh). Uma categoria nova é uma pasta com `categoria.conf`. Um perfil é um `.txt` em `perfis/` com um id por linha, como `jogos/steam`.

### Ícone

Todo item precisa de um ícone, e os testes cobram isso. Para itens com `flatpak:`, basta rodar:

```bash
dev/baixar-icones.py
```

Para os demais, acrescente antes a origem em `ORIGENS`, no próprio script. Os arquivos ficam em `dados/icones/` e vão junto no pacote.

### Tamanho

O espaço que cada item ocupa fica em `dados/tamanhos.json`. Para atualizar, rode `dev/medir-tamanhos.py`; ele só consulta, não instala nada. Sem medida, o item aparece sem tamanho.

## Traduções

O português é a origem e também a chave: sem tradução, o texto aparece em português. O `linix.sh` escolhe o idioma pelo sistema e exporta `LINIX_IDIOMA` (`pt`, `en` ou `es`); para testar, rode `LINIX_IDIOMA=en ./linix.sh`.

| Arquivo em `dados/idiomas/<en ou es>/` | O que traduz |
|---|---|
| `catalogo.tsv` | `nome`, `descricao`, `confirmar` e `requer_aviso` dos scripts; `categoria.conf`; perfis. Não precisa mudar os scripts |
| `interface.tsv` | textos marcados com `t()` em `app/` |
| `terminal.tsv` | mensagens de `linix.sh`, `otimizar-ubuntu-geral.sh`, `lib/` e `scripts/` |

Cada linha é `português<TAB>tradução`, com um único TAB; `#` no começo é comentário. `\n` é quebra de linha e `\\` é uma barra invertida; não há outros escapes. A chave é o texto exato. Um texto que já está em `catalogo.tsv` não se repete em `interface.tsv`.

Em Python, o primeiro argumento de `t()` é um texto fixo, nunca uma f-string nem uma variável, e os valores vão em campos:

```python
from idioma import t
t("Instalados")
t("{n} itens salvos em {arquivo}", n=3, arquivo=caminho)
```

Em listas e constantes, marque o texto onde ele é escrito: `("todos", t("Todos"))`.

No shell, `info`, `ok`, `aviso`, `erro`, `falhar` e `perguntar` já traduzem. Com um argumento, o texto é literal; com valores, ele vira formato do `printf`: use `%s` para cada valor, na mesma ordem em todos os idiomas, e `%%` para um `%`. Para os demais textos, use `t`:

```bash
info "Baixando %s" "$url"
perguntar "Apagar os modelos em %s?" "$pasta"
echo "$(t "Resumo")"
```

Não ponha variável dentro do texto (`info "Baixando $url"`): ele não tem como ser traduzido.

`python3 tests/test_traducao.py --faltam en` lista o que falta. Os testes recusam chave repetida ou que o código não usa e marcadores diferentes. Todo texto novo precisa das duas traduções.

## Backup e restauração

O backup é um perfil seguido de linhas `#@ esquema chave valor`, com o valor no formato GVariant (sem valor, volta ao padrão). Para incluir um ajuste, acrescente a chave em `PERMITIDOS`, em [app/ajustes.py](app/ajustes.py), e atualize a tabela do README. O arquivo restaurado não é confiável: confira se a validação de tipo, faixa e texto serve para a chave nova, e não inclua ajustes que possam deixar a pessoa sem usar o computador.

## O que roda no GitHub

| Workflow | Quando | O que faz |
|---|---|---|
| **Testes** | todo pull request | testes, ShellCheck, instalação do `.deb` e um passeio pela interface. As imagens das telas ficam no artefato `telas` |
| **Instalações** | pull requests que mudam `scripts/` ou `lib/`, e todo sábado | instala e remove de verdade os itens no Ubuntu 22.04 e 24.04. O resultado de cada um fica no resumo da execução |
| **Catálogo** | pull requests que mudam `scripts/`, e toda segunda | confere se pacotes e links ainda existem. Na execução semanal, abre a issue "Catálogo: itens com problema" e a fecha quando tudo volta |

Só **Testes** é obrigatório para o merge. Os outros dependem de sites de terceiros, que às vezes caem.

`dev/testar-itens.py` instala e remove programas de verdade. Não rode no seu computador.

## Estrutura

```
linix.sh        ponto de entrada
app/            interface gráfica, linha de comando e leitura do catálogo
lib/            funções de shell e fila de execução
scripts/        catálogo, uma pasta por categoria
perfis/         listas prontas de itens
empacotar.sh    gera o .deb
instalar.sh     instala a última release
dados/          logo, ícones dos programas, atalho do menu e traduções
dev/            versão das releases, ícones, tamanhos e verificação do catálogo
```

## Releases automáticas

Cada push na `main` que muda o aplicativo roda os testes e, se passarem, publica uma release com o `.deb`. O número sai das mensagens de commit desde a última release:

| Mensagem | Exemplo | Versão |
|---|---|---|
| `feat: ...` | `feat: adicionar Kdenlive` | 2.0.0 → 2.1.0 |
| `feat!: ...` (ou outro tipo com `!`) | `feat!: novo formato de perfil` | 2.0.0 → 3.0.0 |
| qualquer outra | `corrigir busca` | 2.0.0 → 2.0.1 |

Para forçar um número, escreva-o em `VERSAO`. Para publicar na hora, use **Actions > Release > Run workflow**.
