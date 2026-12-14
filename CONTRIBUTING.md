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
| `github` | `dono/repo pacote`: instala o `.deb` da última release, conferindo o `SHA256SUMS.txt` |
| `verificar` | Comando que retorna 0 se o item está instalado |
| `confirmar` | Aviso mostrado antes de instalar |
| `reiniciar: sim` | Avisa que é preciso reiniciar |
| `acao: sim` | Ação avulsa, como limpeza; nunca fica "instalada" |
| `destaque: sim` | Coloca o item no topo da categoria, com fundo colorido |
| `remover: nao` | Esconde o botão Remover |
| `icone` | Nome de um ícone do tema. Para ajustes sem marca, use um terminado em `-symbolic` |
| `palavras` | Termos extras para a busca |

Se precisar de mais, defina `instalar()` e `remover()` no arquivo, usando as funções de [lib/linix.lib.sh](lib/linix.lib.sh). Uma categoria nova é uma pasta com `categoria.conf`. Um perfil é um `.txt` em `perfis/` com um id por linha, como `jogos/steam`.

### Ícone

Todo item precisa de um ícone, e os testes cobram isso. Para itens com `flatpak:`, basta rodar:

```bash
dev/baixar-icones.py
```

Para os demais, acrescente antes a origem em `ORIGENS`, no próprio script. Os arquivos ficam em `dados/icones/` e vão junto no pacote.

## Estrutura

```
linix.sh        ponto de entrada
app/            interface gráfica, linha de comando e leitura do catálogo
lib/            funções de shell e fila de execução
scripts/        catálogo, uma pasta por categoria
perfis/         listas prontas de itens
legado/         scripts da versão 1, só para consulta
empacotar.sh    gera o .deb
instalar.sh     instala a última release
dados/          logo, ícones dos programas e atalho do menu
dev/            cálculo da versão das releases e download de ícones
```

## Releases automáticas

Cada push na `main` que muda o aplicativo roda os testes e, se passarem, publica uma release com o `.deb`. O número sai das mensagens de commit desde a última release:

| Mensagem | Exemplo | Versão |
|---|---|---|
| `feat: ...` | `feat: adicionar Kdenlive` | 2.0.0 → 2.1.0 |
| `feat!: ...` (ou outro tipo com `!`) | `feat!: novo formato de perfil` | 2.0.0 → 3.0.0 |
| qualquer outra | `corrigir busca` | 2.0.0 → 2.0.1 |

Para forçar um número, escreva-o em `VERSAO`. Para publicar na hora, use **Actions > Release > Run workflow**.
