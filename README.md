<p align="center">
  <img src="dados/io.github.douglaswcastro.linix.svg" width="160" alt="Logo do Linix: um pinguim piscando, com os olhos em forma de prompt de terminal">
</p>

<h1 align="center">Linix</h1>

<p align="center"><b>Seu Ubuntu pronto em poucos cliques.</b><br>
Programas, drivers, jogos, temas e ajustes do sistema em um aplicativo só.</p>

<p align="center">
  <a href="https://github.com/douglaswcastro/Linix/releases/latest"><img src="https://img.shields.io/github/v/release/douglaswcastro/Linix?label=vers%C3%A3o&color=8b45e6" alt="Última versão"></a>
  <a href="https://github.com/douglaswcastro/Linix/actions/workflows/release.yml"><img src="https://github.com/douglaswcastro/Linix/actions/workflows/release.yml/badge.svg?branch=main" alt="Situação da última publicação"></a>
</p>

<p align="center"><img src="dados/captura.png" width="820" alt="Tela inicial do Linix, com as categorias na lateral, os cartões de manutenção e os perfis prontos"></p>

## Instalar

Abra o terminal e cole:

```bash
curl -fsSL https://raw.githubusercontent.com/douglaswcastro/Linix/main/instalar.sh | bash
```

Depois, procure por **Linix** no menu de aplicativos.

Se preferir, baixe o `linix.deb` na página de [Releases](https://github.com/douglaswcastro/Linix/releases/latest) e instale com `sudo apt install ./linix.deb`.

**Requisitos:** Ubuntu 22.04 ou superior (ou um derivado), internet e um usuário com permissão de administrador. Alguns itens só existem para versões mais novas do Ubuntu; nesse caso o Linix avisa e segue com os outros.

## O que dá para instalar

| Categoria | Alguns exemplos |
|---|---|
| **Sistema** | idioma do sistema, atualização geral, touchpad com mouse, impressoras, limpeza, zram, firewall, economia de bateria |
| **Internet** | Chrome, Firefox, Edge, ChatGPT, Telegram, Signal, Discord, ZapZap, AnyDesk, RustDesk |
| **Multimídia e criação** | codecs, VLC, Spotify, GIMP, Blender, OBS, DaVinci Resolve |
| **Craft Apps** | FilmCraft, PhotoCraft, WordCraft, MailCraft e o resto da suíte do ArtCraft |
| **Escritório** | LibreOffice, ONLYOFFICE, Thunderbird, Obsidian, Joplin, Okular |
| **Jogos** | Steam, Heroic, Epic Games Launcher, EA app, Ubisoft Connect, Battle.net, Lutris, RetroArch, Sunshine, Moonlight, Wine, MangoHud, controles |
| **Desenvolvimento** | VS Code, Cursor, Claude Code e Claude Desktop, Python, Node.js, Bun, Rust, Docker, Ollama |
| **Drivers** | NVIDIA, AMD, firmware |
| **Aparência** | WhiteSur, Catppuccin, Tokyo Night, Nordic, ícones Papirus e Colloid, ponteiro Bibata |
| **Extensões e widgets** | relógio e clima na área de trabalho, Vitals, Blur my Shell, Dash to Panel, GSConnect |
| **Utilitários** | GParted, btop, compactadores, instalador de `.deb` |

## Como funciona

- **Escolha vários de uma vez.** Marque o que quiser e instale tudo junto. Se um item falhar, os outros continuam.
- **Veja cada passo.** Um terminal dentro da janela mostra os comandos enquanto rodam. É nele que você digita a senha, que não aparece enquanto é digitada.
- **Saiba o que já tem.** O Linix reconhece os programas instalados, mesmo os que não vieram por ele.
- **Volte atrás.** A maioria dos itens tem o botão Remover.
- **Mude a cara do sistema.** A tela Temas troca modo claro ou escuro, cor, janelas, ícones, ponteiro e letras, com efeito na hora e botão para desfazer.
- **Saiba antes.** Cada item mostra o espaço que ocupa, e o que não serve para o seu computador aparece como indisponível, com o motivo.
- **Peça ajuda com facilidade.** Cada execução fica registrada; um botão copia o texto para você colar onde precisar.
- **Use no seu idioma.** O Linix segue o idioma do sistema: português, inglês ou espanhol.
- **Comece por um perfil.** Essencial, Escritório, Estudos, Comunicação, Jogos, Desenvolvimento e Criação já vêm prontos.
- **Leve para outra máquina.** Pelo menu, faça um backup dos programas, da aparência e dos ajustes do GNOME e restaure no outro computador.

## Pelo terminal

Tudo também funciona sem a janela:

```bash
linix listar                # catálogo completo; ● = instalado
linix buscar navegador
linix instalar vlc steam    # acrescente -s para responder "sim" às confirmações
linix remover vlc
linix aplicar jogos         # um perfil pronto
linix exportar meu-pc.txt   # backup: programas, aparência e ajustes do GNOME
linix aplicar meu-pc.txt    # restaura o backup, perguntando antes de mudar os ajustes
linix menu                  # menu de texto
```

## Backup e restauração

No menu, **Fazer backup…** salva em um arquivo os programas do catálogo que estão instalados e, no GNOME, os ajustes abaixo. **Restaurar backup ou perfil…** abre esse arquivo: marca os programas para você instalar e, se você confirmar, restaura os ajustes. "Salvar seleção como perfil" guarda só os programas.

| Entra no backup | O que é |
|---|---|
| Aparência | modo claro ou escuro, cor, temas de janelas, ícones, ponteiro e barra superior, letras e tamanho do texto e do ponteiro |
| Área de trabalho | relógio, porcentagem da bateria, canto ativo, animações, botões das janelas, áreas de trabalho e janelas, Dock, favoritos e visão padrão dos Arquivos |
| Touchpad e mouse | toque para clicar, rolagem natural, velocidade, aceleração e desligar o touchpad com mouse |
| Luz noturna | ligada ou não, temperatura e horários |

Ficam de fora o teclado, o bloqueio de tela, os atalhos, as extensões ligadas e o papel de parede. Um ajuste que estava no padrão volta ao padrão.

Os ajustes valem na hora. Como itens de tema trocam o tema em uso, o que a instalação dos programas do backup mudar neles é desfeito no final; o que você mudar por conta própria depois de restaurar fica.

Antes de restaurar, o Linix guarda os ajustes atuais num arquivo novo, com data e hora, em `~/.local/state/linix/ajustes-anteriores/`: para voltar, restaure esse arquivo. Ficam os mais recentes e o primeiro de todos, que é o seu estado original.

O que o outro computador não tiver é ignorado, com aviso.

O arquivo é texto: os programas vêm um por linha e os ajustes, em linhas que começam com `#@`. Versões antigas do Linix abrem o backup e leem só os programas.

## Dúvidas comuns

**Como atualizo o Linix?**
O aplicativo avisa quando sai uma versão nova. Clique em Atualizar, use Sistema > "Atualizar o Linix", ou rode de novo o comando de instalação.

**"Atualizar tudo" atualiza mesmo tudo?**
Ele cobre APT, Flatpak, Snap e os Craft Apps instalados, que são baixados do GitHub. Para atualizar só os Craft Apps, use "Atualizar os Craft Apps".

**Uma instalação parou no meio. E agora?**
Use Sistema > "Reparar pacotes" e tente de novo.

**O que a "Otimização completa" faz?**
Ajusta a memória, desliga serviços em segundo plano e muda o visual do GNOME. Ela pergunta antes quais serviços manter. Para mudar uma coisa por vez, prefira os outros itens de Sistema.

**Dá para desfazer a "Otimização completa"?**
Sim, com Sistema > "Desfazer otimização". O Linix guarda o estado anterior antes de otimizar e volta a ele. Se você otimizou em uma versão antiga, que não guardava, ele oferece voltar aos padrões do Ubuntu.

**Por que o DaVinci Resolve não baixa sozinho?**
A Blackmagic exige cadastro. Baixe o `.zip` para Linux no site dela, deixe na pasta Downloads e rode o item.

**EA app, Ubisoft Connect e Battle.net funcionam no Linux?**
Nenhum tem versão para Linux: o Linix roda a de Windows com o Proton, pelo Bottles. Podem parar depois de uma atualização da loja, e jogos com anticheat podem não abrir. No fim da instalação do Battle.net aparece a janela de login, que o Linix fecha sozinho; entre depois, pelo menu. Ao remover, os jogos ficam, a menos que você responda que quer apagá-los.

O Ubisoft Connect não está disponível do Ubuntu 24.04 ao 25.10 (nem em derivados deles, como o Linux Mint 22). Nessas versões o sistema não consegue conferir se o instalador é mesmo da Ubisoft, e o Linix não roda um programa sem essa conferência.

**Como desinstalo o Linix?**
Com `sudo apt remove linix`. Os programas que você instalou por ele continuam no sistema.

## Contribuir

Adicionar um programa comum leva um arquivo de 4 linhas. Veja como no [guia de contribuição](CONTRIBUTING.md), ou sugira programas em uma [issue](https://github.com/douglaswcastro/Linix/issues).

## Créditos e licença

Criado por Douglas Castro e inspirado no [LinuxToys](https://github.com/psygreg/linuxtoys). Licença [MIT](LICENSE).

Os ícones e nomes dos programas pertencem aos seus donos e aparecem só para identificá-los. Eles vêm do [Flathub](https://flathub.org), do [Simple Icons](https://simpleicons.org), do Ubuntu e dos próprios projetos, e não são cobertos pela licença do Linix.
