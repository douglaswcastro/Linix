<p align="center"><img src="dados/io.github.douglaswcastro.linix.svg" width="160" alt="Logo do Linix: um pinguim piscando, com os olhos em forma de prompt de terminal"></p>

<h1 align="center">Linix</h1>

Pós-instalação para Ubuntu e derivados, com interface gráfica: programas, drivers, jogos, temas e ajustes do sistema em um catálogo só. A organização é inspirada no [LinuxToys](https://github.com/psygreg/linuxtoys).

## Recursos

- Catálogo por categorias, com busca e indicação do que já está instalado
- Instalação de vários itens de uma vez; se um falhar, os outros continuam
- Terminal embutido: você vê tudo o que está sendo feito
- Remoção dos itens que permitem voltar atrás
- Perfis prontos (Essencial, Jogos, Desenvolvimento, Criação) e perfis seus, para repetir a configuração em outra máquina
- Uso completo também pelo terminal

## Como usar

Requisitos: Ubuntu 22.04 ou superior (ou derivado), usuário com sudo e internet. Alguns itens dependem de versões mais novas do Ubuntu.

Instale a última versão (o mesmo comando atualiza):

```bash
curl -fsSL https://raw.githubusercontent.com/douglaswcastro/Linix/main/instalar.sh | bash
```

Ou baixe o `linix.deb` em [Releases](https://github.com/douglaswcastro/Linix/releases/latest).

Para rodar direto do código:

```bash
git clone https://github.com/douglaswcastro/Linix.git
cd Linix
./linix.sh
```

### Pelo terminal

```bash
./linix.sh listar                # catálogo; ● = instalado
./linix.sh buscar navegador
./linix.sh instalar vlc steam    # -s responde "sim" às confirmações
./linix.sh remover vlc
./linix.sh aplicar jogos         # perfil pronto ou arquivo
./linix.sh exportar meu-pc.txt   # salva o que está instalado
./linix.sh menu                  # menu de texto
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
| `icone` | Ícone do tema; sem ela, usa o do programa ou a inicial |
| `palavras` | Termos extras para a busca |

Se precisar de mais, defina `instalar()` e `remover()` no arquivo, usando as funções de [lib/linix.lib.sh](lib/linix.lib.sh). Uma categoria nova é uma pasta com `categoria.conf`. Um perfil é um `.txt` em `perfis/` com um id por linha.

Depois rode os testes, que não instalam nada:

```bash
python3 -m unittest discover tests
```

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
dev/            cálculo da versão das releases
```

## Releases automáticas

Cada push na `main` que muda o aplicativo roda os testes e, se passarem, publica uma release com o `.deb`. O número sai das mensagens de commit desde a última release:

| Mensagem | Exemplo | Versão |
|---|---|---|
| `feat: ...` | `feat: adicionar Kdenlive` | 2.0.0 → 2.1.0 |
| `feat!: ...` (ou outro tipo com `!`) | `feat!: novo formato de perfil` | 2.0.0 → 3.0.0 |
| qualquer outra | `corrigir busca` | 2.0.0 → 2.0.1 |

Para forçar um número, escreva-o em `VERSAO`. Para publicar na hora, use **Actions > Release > Run workflow**.

## Observações

- **DaVinci Resolve:** a Blackmagic exige cadastro para baixar. Baixe o `.zip` para Linux na pasta Downloads e depois rode o item.
- **AMD:** o driver já vem no kernel; o item instala Vulkan, OpenCL e aceleração de vídeo do próprio Ubuntu.

## Licença

MIT. Sugestões e Pull Requests são bem-vindos.
