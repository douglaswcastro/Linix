"""Interface gráfica do Linix (GTK 3 + terminal VTE embutido)."""
import os
import shutil
import signal
import tempfile
import threading
from pathlib import Path

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, Vte  # noqa: E402

from catalogo import Catalogo, comando_fila, pendentes  # noqa: E402

APP_ID = "io.github.douglaswcastro.linix"
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
VERSAO = (RAIZ / "VERSAO").read_text().strip()
PASTAS_ICONES = (RAIZ / "dados", RAIZ / "dados" / "icones")
ACOES_RAPIDAS = ("sistema/atualizar", "sistema/limpar", "sistema/reparar-apt", "sistema/otimizar-notebook")
FILTROS = (("todos", "Todos"), ("faltam", "Não instalados"), ("instalados", "Instalados"))


def rotulo(texto, classe=None, quebra=False, esmaecido=False):
    r = Gtk.Label(label=texto, xalign=0)
    if classe:
        r.get_style_context().add_class(classe)
    if esmaecido:
        r.get_style_context().add_class("dim-label")
    if quebra:
        r.set_line_wrap(True)
        r.set_lines(2)
        r.set_ellipsize(Pango.EllipsizeMode.END)
        r.set_max_width_chars(30)
    return r


def emblema(categoria, letra=None, lado=44, icone=None):
    """Quadrado colorido com o ícone da categoria ou a inicial do item."""
    caixa = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    caixa.set_size_request(lado, lado)
    caixa.get_style_context().add_class("emblema")
    css = Gtk.CssProvider()
    css.load_from_data(f"* {{ background-color: {categoria.cor}; border-radius: {lado // 4}px; }}".encode())
    caixa.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    if letra:
        filho = Gtk.Label(label=letra)
    else:
        filho = Gtk.Image.new_from_icon_name(icone or categoria.icone, Gtk.IconSize.BUTTON)
        filho.set_pixel_size(lado // 2)
    caixa.set_center_widget(filho)
    return caixa


def nome_do_icone(item, tema):
    """Ícone do programa instalado; senão, o que vem com o Linix; None se não houver.

    Usa lookup_icon porque has_icon ignora arquivos que não pertencem a um tema."""
    if item.icone_simbolico:
        candidatos = [item.icone_simbolico]
    else:
        candidatos = [item.meta.get("icone"), item.meta.get("flatpak"), item.nome_icone]
    return next((n for n in candidatos if n and tema.lookup_icon(n, 44, 0)), None)


def icone_item(item):
    nome = nome_do_icone(item, Gtk.IconTheme.get_default())
    if item.icone_simbolico:
        return emblema(item.categoria, icone=nome)  # sem o símbolo, usa o da categoria
    if not nome:
        return emblema(item.categoria, item.nome[0].upper())
    imagem = Gtk.Image.new_from_icon_name(nome, Gtk.IconSize.DIALOG)
    imagem.set_pixel_size(44)
    return imagem


def logo(lado):
    imagem = Gtk.Image.new_from_icon_name(APP_ID, Gtk.IconSize.DIALOG)
    imagem.set_pixel_size(lado)
    return imagem


def gigas(valor):
    valor /= 1024 ** 3
    return f"{valor:.{1 if valor < 10 else 0}f} GB".replace(".", ",")


def resumo_do_sistema():
    """[(rótulo, valor, fração usada ou None)] para o painel inicial."""
    resumo = [("Sistema", GLib.get_os_info("PRETTY_NAME") or "Linux", None)]
    try:
        memoria = {l.split(":")[0]: int(l.split()[1]) * 1024
                   for l in Path("/proc/meminfo").read_text().splitlines()}
        total, livre = memoria["MemTotal"], memoria["MemAvailable"]
        resumo.append(("Memória em uso", f"{gigas(total - livre)} de {gigas(total)}", 1 - livre / total))
    except (OSError, KeyError, ValueError, IndexError):
        pass
    disco = shutil.disk_usage(Path.home())
    resumo.append(("Disco em uso", f"{gigas(disco.total - disco.free)} de {gigas(disco.total)}", 1 - disco.free / disco.total))
    return resumo


def rolavel(filho):
    rolagem = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
    rolagem.add(filho)
    return rolagem


def grade(colunas):
    return Gtk.FlowBox(homogeneous=True, selection_mode=Gtk.SelectionMode.NONE,
                       min_children_per_line=1, max_children_per_line=colunas,
                       row_spacing=12, column_spacing=12, valign=Gtk.Align.START)


class Janela(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Linix")
        self.set_default_size(1180, 760)
        self.catalogo = Catalogo()
        self.selecao = {}          # id -> Item, na ordem em que foi marcado
        self.categoria = None      # categoria aberta, ou None na busca
        self.pid = None            # processo da fila em execução
        self.progresso = None      # arquivo onde a fila registra o andamento
        self.detectado = False
        self.filtro = "todos"
        self.visiveis = []

        self._montar_cabecalho()
        self.paginas = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.paginas.add_named(self._pagina_inicio(), "inicio")
        self.paginas.add_named(self._pagina_lista(), "lista")
        self.paginas.add_named(self._pagina_execucao(), "execucao")
        self.paginas.set_hexpand(True)
        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        corpo.pack_start(self.paginas, True, True, 0)
        corpo.pack_end(self._barra_selecao(), False, False, 0)
        tudo = Gtk.Box()
        tudo.pack_start(self._lateral(), False, False, 0)
        tudo.pack_start(corpo, True, True, 0)
        self.add(tudo)
        self.connect("delete-event", self._ao_fechar)
        self.connect("key-press-event", self._ao_teclar)
        self.show_all()
        self.ir("inicio")
        self.atualizar_estado()

    # ---------- estrutura ----------
    def _montar_cabecalho(self):
        topo = Gtk.HeaderBar(show_close_button=True, title="Linix")
        self.topo = topo
        self.busca = Gtk.SearchEntry(placeholder_text="Buscar no catálogo", width_chars=28)
        self.busca.connect("search-changed", self._ao_buscar)
        topo.set_custom_title(self.busca)

        menu = Gio.Menu()
        perfil = Gio.Menu()
        perfil.append("Abrir perfil…", "win.abrir")
        perfil.append("Salvar seleção como perfil…", "win.salvar")
        perfil.append("Exportar o que está instalado…", "win.exportar")
        menu.append_section(None, perfil)
        outros = Gio.Menu()
        outros.append("Verificar instalados de novo", "win.recarregar")
        outros.append("Sobre o Linix", "win.sobre")
        menu.append_section(None, outros)
        for nome, funcao in (("abrir", self._abrir_perfil), ("salvar", self._salvar_selecao),
                             ("exportar", self._exportar), ("recarregar", self.atualizar_estado),
                             ("sobre", self._sobre)):
            acao = Gio.SimpleAction.new(nome, None)
            acao.connect("activate", lambda *_, f=funcao: f())
            self.add_action(acao)
        self.menu = Gtk.MenuButton(menu_model=menu, tooltip_text="Menu")
        self.menu.add(Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.BUTTON))
        topo.pack_end(self.menu)
        self.set_titlebar(topo)

    def _lateral(self):
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        caixa.get_style_context().add_class("lateral")
        marca = Gtk.Box(spacing=12, margin=16)
        marca.pack_start(logo(44), False, False, 0)
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        textos.add(rotulo("Linix", "marca"))
        textos.add(rotulo(f"versão {VERSAO}", "miudo", esmaecido=True))
        marca.pack_start(textos, False, False, 0)
        caixa.pack_start(marca, False, False, 0)

        self.nav = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.contadores = {}
        casa = Gtk.Image.new_from_icon_name("go-home-symbolic", Gtk.IconSize.BUTTON)
        casa.set_size_request(28, 28)
        self._linha_nav(casa, "Início", None)
        for c in self.catalogo.categorias:
            self.contadores[c.id] = self._linha_nav(emblema(c, lado=28), c.nome, c)
        self.nav.connect("row-activated", self._ao_navegar)
        caixa.pack_start(rolavel(self.nav), True, True, 0)
        return caixa

    def _linha_nav(self, icone, nome, categoria):
        linha = Gtk.ListBoxRow()
        linha.categoria = categoria
        caixa = Gtk.Box(spacing=12)
        caixa.pack_start(icone, False, False, 0)
        texto = rotulo(nome)
        texto.set_ellipsize(Pango.EllipsizeMode.END)
        caixa.pack_start(texto, True, True, 0)
        contador = rotulo("", "miudo", esmaecido=True)
        caixa.pack_end(contador, False, False, 0)
        linha.add(caixa)
        self.nav.add(linha)
        return contador

    def _ao_navegar(self, _lista, linha):
        if linha.categoria:
            self.abrir_categoria(linha.categoria)
        else:
            self._voltar_inicio()

    def _marcar_nav(self):
        """Destaca na lateral a seção que está aberta."""
        inicio = self.paginas.get_visible_child_name() == "inicio"
        for linha in self.nav.get_children():
            if (linha.categoria and linha.categoria is self.categoria) or (inicio and not linha.categoria):
                self.nav.select_row(linha)
                return
        self.nav.unselect_all()

    def _pagina_inicio(self):
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24)

        painel = Gtk.Box(spacing=24)
        painel.get_style_context().add_class("painel")
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
        textos.add(rotulo("Seu Linux pronto em poucos cliques", "chamada"))
        sub = rotulo("Escolha programas, drivers e ajustes. O Linix instala tudo e mostra cada passo.")
        sub.set_line_wrap(True)
        textos.add(sub)
        painel.pack_start(textos, True, True, 0)
        painel.pack_end(logo(112), False, False, 0)
        caixa.pack_start(painel, False, False, 0)

        medidores = grade(4)
        for nome, valor, fracao in resumo_do_sistema():
            medidores.add(self._medidor(nome, valor, fracao)[0])
        filho, self.total_instalado, self.barra_instalado = self._medidor("Do catálogo", "Verificando…", 0)
        medidores.add(filho)
        caixa.pack_start(medidores, False, False, 0)

        self._secao(caixa, "Manutenção")
        rapidas = grade(2)
        for ident in ACOES_RAPIDAS:
            item = self.catalogo.itens[ident]
            rapidas.add(self._cartao(item.nome, item.descricao, icone_item(item),
                                     lambda *_, i=item: self.executar("instalar", [i])))
        caixa.pack_start(rapidas, False, False, 0)

        self._secao(caixa, "Perfis prontos", "Marcam vários itens de uma vez. Você revisa antes de instalar.")
        perfis = grade(2)
        for p in self.catalogo.perfis:
            perfis.add(self._cartao(p.nome, f"{p.descricao} · {len(p.itens)} itens", None,
                                    lambda *_, p=p: self.usar_perfil(p.nome, p.itens)))
        caixa.pack_start(perfis, False, False, 0)
        return rolavel(caixa)

    @staticmethod
    def _secao(caixa, titulo, texto=None):
        r = rotulo(titulo, "secao")
        r.set_margin_top(12)
        caixa.pack_start(r, False, False, 0)
        if texto:
            caixa.pack_start(rotulo(texto, esmaecido=True), False, False, 0)

    @staticmethod
    def _medidor(nome, valor, fracao):
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        caixa.get_style_context().add_class("cartao")
        texto = rotulo(valor, "nome")
        texto.set_ellipsize(Pango.EllipsizeMode.END)
        caixa.add(rotulo(nome, "miudo", esmaecido=True))
        caixa.add(texto)
        barra = None
        if fracao is not None:
            barra = Gtk.ProgressBar(fraction=fracao, margin_top=4)
            caixa.add(barra)
        filho = Gtk.FlowBoxChild(can_focus=False)
        filho.add(caixa)
        return filho, texto, barra

    def _cartao(self, nome, descricao, icone, ao_clicar):
        linha = Gtk.Box(spacing=14)
        if icone:
            linha.pack_start(icone, False, False, 0)
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        textos.pack_start(rotulo(nome, "nome"), False, False, 0)
        textos.pack_start(rotulo(descricao, quebra=True, esmaecido=True), False, False, 0)
        linha.pack_start(textos, True, True, 0)
        botao = Gtk.Button()
        botao.add(linha)
        botao.get_style_context().add_class("cartao")
        botao.connect("clicked", ao_clicar)
        filho = Gtk.FlowBoxChild(can_focus=False)
        filho.add(botao)
        return filho

    def _pagina_lista(self):
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin=24)
        self.lista_titulo = rotulo("", "titulo")
        self.lista_sub = rotulo("", esmaecido=True)
        filtros = Gtk.Box(margin_top=8, margin_bottom=12)
        filtros.get_style_context().add_class("linked")
        self.filtros = {}
        primeiro = None
        for chave, texto in FILTROS:
            botao = Gtk.RadioButton.new_with_label_from_widget(primeiro, texto)
            botao.set_mode(False)
            botao.connect("toggled", self._ao_filtrar, chave)
            primeiro = primeiro or botao
            self.filtros[chave] = botao
            filtros.add(botao)
        self.vazio = rotulo("Nenhum item neste filtro.", esmaecido=True)
        self.vazio.set_no_show_all(True)
        self.lista = grade(2)
        self.lista.set_min_children_per_line(2)
        for w in (self.lista_titulo, self.lista_sub, filtros, self.vazio, self.lista):
            caixa.pack_start(w, False, False, 0)
        self.lista_rolagem = rolavel(caixa)
        return self.lista_rolagem

    def _pagina_execucao(self):
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=20)
        self.exec_titulo = rotulo("", "titulo")
        self.exec_sub = rotulo("", esmaecido=True)
        self.exec_sub.set_line_wrap(True)
        self.barra = Gtk.ProgressBar()
        self.terminal = Vte.Terminal(scrollback_lines=20000)
        self.terminal.set_colors(_cor("#f2f2f2"), _cor("#1b1b1f"), [])
        self.terminal.connect("child-exited", self._ao_terminar)
        self.terminal.connect("key-press-event", self._tecla_terminal)
        rolagem = Gtk.ScrolledWindow()
        rolagem.add(self.terminal)
        botoes = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        self.b_cancelar = Gtk.Button(label="Cancelar")
        self.b_cancelar.connect("clicked", lambda *_: self._cancelar())
        self.b_concluir = Gtk.Button(label="Concluir")
        self.b_concluir.get_style_context().add_class("suggested-action")
        self.b_concluir.connect("clicked", lambda *_: self._voltar_inicio())
        botoes.add(self.b_cancelar)
        botoes.add(self.b_concluir)
        for w in (self.exec_titulo, self.exec_sub, self.barra):
            caixa.pack_start(w, False, False, 0)
        caixa.pack_start(rolagem, True, True, 0)
        caixa.pack_start(botoes, False, False, 0)
        return caixa

    def _barra_selecao(self):
        self.revelador = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        linha = Gtk.Box(spacing=8)
        linha.get_style_context().add_class("barra")
        self.sel_texto = rotulo("", "nome")
        self.sel_texto.set_ellipsize(Pango.EllipsizeMode.END)
        linha.pack_start(self.sel_texto, True, True, 0)
        instalar = Gtk.Button(label="Instalar selecionados")
        instalar.get_style_context().add_class("suggested-action")
        instalar.connect("clicked", lambda *_: self.executar("instalar", list(self.selecao.values())))
        limpar = Gtk.Button(label="Limpar seleção")
        limpar.connect("clicked", lambda *_: self._limpar_selecao())
        linha.pack_end(instalar, False, False, 0)
        linha.pack_end(limpar, False, False, 0)
        self.revelador.add(linha)
        return self.revelador

    # ---------- navegação ----------
    def ir(self, pagina):
        self.paginas.set_visible_child_name(pagina)
        executando = pagina == "execucao"
        self.nav.set_sensitive(not executando)
        self._marcar_nav()
        self.busca.set_sensitive(not executando)
        self.menu.set_sensitive(not executando)
        self._mostrar_selecao()

    def _voltar_inicio(self):
        self.categoria = None
        self.ir("inicio")
        self.busca.set_text("")

    def abrir_categoria(self, categoria):
        self.categoria = categoria
        self.busca.set_text("")
        self._preencher(categoria.nome, categoria.descricao, categoria.itens)

    def _ao_buscar(self, entrada):
        if self.paginas.get_visible_child_name() == "execucao":
            return
        texto = entrada.get_text().strip()
        if texto:
            self.categoria = None
            achados = self.catalogo.buscar(texto)
            resumo = f"{len(achados)} resultado{'s' * (len(achados) != 1)}" if achados else \
                "Nada encontrado. Tente outro termo, como “navegador” ou “vídeo”."
            self._preencher(f"Busca: {texto}", resumo, achados)
        elif self.categoria is None:
            self.ir("inicio")

    def _preencher(self, titulo, subtitulo, itens):
        self.lista_titulo.set_text(titulo)
        self.lista_sub.set_text(subtitulo)
        self.visiveis = itens
        self.filtros["todos"].set_active(True)
        self._redesenhar()
        self.lista_rolagem.get_vadjustment().set_value(0)
        self.ir("lista")

    def _redesenhar(self):
        for filho in self.lista.get_children():
            filho.destroy()
        itens = [i for i in self.visiveis if self.filtro == "todos" or
                 (i.instalado if self.filtro == "instalados" else not i.instalado and not i.acao)]
        for item in itens:
            self.lista.add(self._cartao_item(item))
        self.lista.show_all()
        self.vazio.set_visible(bool(self.visiveis) and not itens)

    def _ao_filtrar(self, botao, chave):
        if botao.get_active():
            self.filtro = chave
            self._redesenhar()

    def _cartao_item(self, item):
        linha = Gtk.Box(spacing=12)
        linha.get_style_context().add_class("cartao")
        if item.destaque:
            linha.get_style_context().add_class("destaque")
        marca = Gtk.CheckButton(valign=Gtk.Align.CENTER, active=item.id in self.selecao,
                                sensitive=not item.instalado, tooltip_text=f"Selecionar {item.nome}")
        marca.get_accessible().set_name(f"Selecionar {item.nome}")
        marca.connect("toggled", self._ao_marcar, item, linha)
        if item.id in self.selecao:
            linha.get_style_context().add_class("marcado")
        linha.pack_start(marca, False, False, 0)
        linha.pack_start(icone_item(item), False, False, 0)

        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, valign=Gtk.Align.CENTER)
        cabeca = Gtk.Box(spacing=8)
        nome = rotulo(item.nome, "nome")
        nome.set_ellipsize(Pango.EllipsizeMode.END)
        cabeca.pack_start(nome, False, True, 0)
        selo = "Instalado" if item.instalado else item.origem
        if selo:
            etiqueta = rotulo(selo, "selo")
            etiqueta.set_valign(Gtk.Align.CENTER)
            if item.instalado:
                etiqueta.get_style_context().add_class("instalado")
            cabeca.pack_start(etiqueta, False, False, 0)
        textos.pack_start(cabeca, False, False, 0)
        descricao = rotulo(item.descricao, quebra=True, esmaecido=True)
        descricao.set_tooltip_text(item.descricao)
        textos.pack_start(descricao, False, False, 0)
        linha.pack_start(textos, True, True, 0)

        if not item.instalado or item.removivel:
            acao = "remover" if item.instalado else "instalar"
            texto = "Remover" if item.instalado else "Executar" if item.acao else "Instalar"
            botao = Gtk.Button(label=texto, valign=Gtk.Align.CENTER, sensitive=self.detectado)
            botao.connect("clicked", lambda *_: self.executar(acao, [item]))
            if item.destaque:
                botao.get_style_context().add_class("claro")
            linha.pack_end(botao, False, False, 0)
        filho = Gtk.FlowBoxChild(can_focus=False)
        filho.add(linha)
        return filho

    # ---------- seleção e perfis ----------
    def _ao_marcar(self, marca, item, linha):
        estilo = linha.get_style_context()
        if marca.get_active():
            self.selecao[item.id] = item
            estilo.add_class("marcado")
        else:
            self.selecao.pop(item.id, None)
            estilo.remove_class("marcado")
        self._mostrar_selecao()

    def _mostrar_selecao(self):
        n = len(self.selecao)
        nomes = ", ".join(i.nome for i in self.selecao.values())
        if n:
            self.sel_texto.set_text(f"{n} selecionado{'s' * (n > 1)}: {nomes}")
        self.revelador.set_reveal_child(n > 0 and self.paginas.get_visible_child_name() != "execucao")

    def _limpar_selecao(self):
        self.selecao.clear()
        self._redesenhar()
        self._mostrar_selecao()

    def usar_perfil(self, nome, itens):
        for item in pendentes(itens, "instalar"):
            self.selecao[item.id] = item
        self.categoria = None
        self.busca.set_text("")
        self._preencher(f"Perfil: {nome}", "Desmarque o que não quiser e clique em “Instalar selecionados”.", itens)

    def _escolher_arquivo(self, titulo, acao, sugestao=None):
        dialogo = Gtk.FileChooserNative.new(titulo, self, acao, None, None)
        if sugestao:
            dialogo.set_current_name(sugestao)
            dialogo.set_do_overwrite_confirmation(True)
        resposta = dialogo.run()
        caminho = dialogo.get_filename() if resposta == Gtk.ResponseType.ACCEPT else None
        dialogo.destroy()
        return caminho

    def _abrir_perfil(self):
        caminho = self._escolher_arquivo("Abrir perfil", Gtk.FileChooserAction.OPEN)
        if not caminho:
            return
        try:
            itens, desconhecidos = self.catalogo.ler_lista(caminho)
        except (OSError, UnicodeDecodeError) as e:
            self._avisar("Não foi possível abrir o perfil", str(e))
            return
        if desconhecidos:
            self._avisar("Alguns itens não estão no catálogo", "Serão ignorados: " + ", ".join(desconhecidos[:10]))
        if itens:
            self.usar_perfil(Path(caminho).stem, itens)

    def _salvar_itens(self, itens, vazio):
        if not itens:
            self._avisar("Nada para salvar", vazio)
            return
        caminho = self._escolher_arquivo("Salvar perfil", Gtk.FileChooserAction.SAVE, "meu-linix.txt")
        if caminho:
            try:
                self.catalogo.salvar_lista(caminho, itens)
            except OSError as e:
                self._avisar("Não foi possível salvar o perfil", str(e))

    def _salvar_selecao(self):
        self._salvar_itens(list(self.selecao.values()), "Marque pelo menos um item antes de salvar.")

    def _exportar(self):
        self._salvar_itens([i for i in self.catalogo.itens.values() if i.instalado],
                           "Nenhum item do catálogo está instalado.")

    # ---------- estado instalado ----------
    def atualizar_estado(self):
        def trabalhar():
            estado = self.catalogo.detectar_estado()
            GLib.idle_add(self._estado_pronto, estado)
        threading.Thread(target=trabalhar, daemon=True).start()

    def _estado_pronto(self, estado):
        self.catalogo.aplicar_estado(estado)
        self.detectado = True
        for ident in [i for i, item in self.selecao.items() if item.instalado]:
            del self.selecao[ident]
        self._redesenhar()
        self._mostrar_selecao()
        possiveis = [i for i in self.catalogo.itens.values() if not i.acao]
        instalados = sum(i.instalado for i in possiveis)
        self.total_instalado.set_text(f"{instalados} de {len(possiveis)} instalados")
        self.barra_instalado.set_fraction(instalados / len(possiveis))
        for c in self.catalogo.categorias:
            n = sum(i.instalado for i in c.itens)
            self.contadores[c.id].set_text(str(n) if n else "")
            self.contadores[c.id].set_tooltip_text(f"{n} instalado{'s' * (n != 1)}")
        return False

    # ---------- execução ----------
    def executar(self, acao, itens):
        fila = pendentes(itens, acao)
        if not fila or self.pid or not self.detectado:
            return
        avisos = [f"{i.nome}: {i.confirmar}" for i in fila if i.confirmar] if acao == "instalar" else []
        if len(fila) > 1 or avisos or acao == "remover":
            titulo = (f"{'Executar' if fila[0].acao else acao.capitalize()} {fila[0].nome}?" if len(fila) == 1
                      else f"Instalar {len(fila)} itens?")
            partes = []
            if len(fila) > 1:
                partes.append(", ".join(i.nome for i in fila))
            if not self._perguntar(titulo, "\n\n".join(partes + avisos),
                                   "Remover" if acao == "remover" else "Continuar"):
                return
        self.fila, self.acao_atual = fila, acao
        descritor, self.progresso = tempfile.mkstemp(prefix="linix-")
        os.close(descritor)
        self.exec_titulo.set_text("Preparando…")
        self.exec_sub.set_text("Se o terminal pedir, digite sua senha e tecle Enter. Ela não aparece enquanto você digita.")
        self.barra.set_fraction(0)
        self.b_cancelar.set_sensitive(True)
        self.b_cancelar.show()
        self.b_concluir.hide()
        self.terminal.reset(True, True)
        self.ir("execucao")
        self.terminal.grab_focus()
        ambiente = [f"{k}={v}" for k, v in os.environ.items() if k not in ("LINIX_PROGRESSO", "TERM")]
        ambiente += [f"LINIX_PROGRESSO={self.progresso}", "TERM=xterm-256color"]
        self.pid = -1  # ocupa a vaga até o processo nascer
        self.terminal.spawn_async(Vte.PtyFlags.DEFAULT, str(Path.home()), comando_fila(acao, fila), ambiente,
                                  GLib.SpawnFlags.DEFAULT, None, None, -1, None, self._ao_iniciar)
        GLib.timeout_add(300, self._acompanhar)

    def _ao_iniciar(self, _terminal, pid, erro, *_):
        if erro:
            self.exec_sub.set_text(erro.message)
            self._ao_terminar(None, 256)  # status de espera equivalente a exit 1
        else:
            self.pid = pid

    def _registros(self):
        try:
            return [l.split(" ", 1) for l in Path(self.progresso).read_text().splitlines()]
        except (OSError, TypeError):
            return []

    def _acompanhar(self):
        if not self.pid:
            return False
        registros = self._registros()
        if registros:
            feitos = sum(r[0] != "inicio" for r in registros)
            atual = self.catalogo.itens[registros[-1][1]]
            self.exec_titulo.set_text(atual.nome)
            self.exec_sub.set_text(f"{min(feitos + 1, len(self.fila))} de {len(self.fila)} · {atual.descricao}")
            self.barra.set_fraction(feitos / len(self.fila))
        return True

    def _ao_terminar(self, _terminal, codigo):
        registros = self._registros()
        certos = [r[1] for r in registros if r[0] == "ok"]
        falhas = [self.catalogo.itens[r[1]].nome for r in registros if r[0] == "erro"]
        self.pid = None
        if self.progresso:
            Path(self.progresso).unlink(missing_ok=True)
            self.progresso = None
        for ident in certos:
            self.selecao.pop(ident, None)
        if len(certos) == len(self.fila):
            titulo, texto = "Tudo pronto", f"{len(certos)} de {len(self.fila)} concluídos."
            self.barra.set_fraction(1)
        elif os.waitstatus_to_exitcode(codigo) == 130:
            titulo, texto = "Cancelado", f"{len(certos)} de {len(self.fila)} concluídos antes de parar."
        elif falhas:
            titulo = "Terminou com falhas"
            texto = f"{len(certos)} de {len(self.fila)} concluídos. Falhou: {', '.join(falhas)}. O motivo está no terminal abaixo."
        else:
            titulo, texto = "Não foi concluído", f"{len(certos)} de {len(self.fila)} concluídos."
        if self.acao_atual == "instalar" and any(self.catalogo.itens[i].reiniciar for i in certos):
            texto += " Reinicie o computador para aplicar as mudanças."
        self.exec_titulo.set_text(titulo)
        self.exec_sub.set_text(texto)
        self.b_cancelar.hide()
        self.b_concluir.show()
        self.b_concluir.grab_focus()
        if not self.is_active():
            aviso = Gio.Notification.new(f"Linix: {titulo}")
            aviso.set_body(texto)
            self.get_application().send_notification("fim", aviso)
        self.atualizar_estado()

    def _cancelar(self):
        if self._perguntar("Cancelar a execução?",
                           "Interromper no meio pode deixar pacotes pela metade. "
                           "Se acontecer, use Sistema > Reparar pacotes.", "Interromper", "Continuar executando"):
            if self.pid:
                self.terminal.feed_child(b"\x03")  # Ctrl+C: alcança também o que roda com sudo
            return True
        return False

    # ---------- janela ----------
    def _ao_fechar(self, *_):
        if not self.pid:
            return False
        if self._cancelar():
            self.exec_sub.set_text("Interrompendo… feche a janela quando terminar.")
        return True

    def _ao_teclar(self, _janela, evento):
        ctrl = evento.state & Gdk.ModifierType.CONTROL_MASK
        pagina = self.paginas.get_visible_child_name()
        if pagina == "execucao":
            return False
        if ctrl and evento.keyval == Gdk.KEY_f:
            self.busca.grab_focus()
            return True
        if evento.keyval == Gdk.KEY_Escape and pagina == "lista":
            self._voltar_inicio()
            return True
        return False

    def _tecla_terminal(self, terminal, evento):
        ambos = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
        if evento.state & ambos == ambos:
            if evento.keyval in (Gdk.KEY_C, Gdk.KEY_c):
                terminal.copy_clipboard_format(Vte.Format.TEXT)
                return True
            if evento.keyval in (Gdk.KEY_V, Gdk.KEY_v):
                terminal.paste_clipboard()
                return True
        return False

    def _perguntar(self, titulo, texto, confirmar, recusar="Cancelar"):
        dialogo = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                    text=titulo, secondary_text=texto)
        dialogo.add_button(recusar, Gtk.ResponseType.CANCEL)
        dialogo.add_button(confirmar, Gtk.ResponseType.OK)
        dialogo.set_default_response(Gtk.ResponseType.OK)
        resposta = dialogo.run()
        dialogo.destroy()
        return resposta == Gtk.ResponseType.OK

    def _avisar(self, titulo, texto):
        dialogo = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.INFO,
                                    buttons=Gtk.ButtonsType.CLOSE, text=titulo, secondary_text=texto)
        dialogo.run()
        dialogo.destroy()

    def _sobre(self):
        dialogo = Gtk.AboutDialog(transient_for=self, modal=True, program_name="Linix",
                                  version=VERSAO, logo_icon_name=APP_ID,
                                  comments="Pós-instalação para Ubuntu e derivados",
                                  website="https://github.com/douglaswcastro/linix",
                                  license_type=Gtk.License.MIT_X11, authors=["Douglas Castro"])
        dialogo.run()
        dialogo.destroy()


def _cor(hexadecimal):
    cor = Gdk.RGBA()
    cor.parse(hexadecimal)
    return cor


def seguir_tema_do_sistema():
    """O GTK 3 não acompanha sozinho o modo escuro do GNOME."""
    fonte = Gio.SettingsSchemaSource.get_default()
    esquema = fonte and fonte.lookup("org.gnome.desktop.interface", True)
    if not esquema or not esquema.has_key("color-scheme"):
        return None
    ajustes = Gio.Settings.new("org.gnome.desktop.interface")

    def aplicar(*_):
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",
                                                ajustes.get_string("color-scheme") == "prefer-dark")
    ajustes.connect("changed::color-scheme", aplicar)
    aplicar()
    return ajustes


class Aplicativo(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.ajustes = seguir_tema_do_sistema()
        css = Gtk.CssProvider()
        css.load_from_path(str(AQUI / "estilo.css"))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        for pasta in PASTAS_ICONES:
            Gtk.IconTheme.get_default().append_search_path(str(pasta))
        Gtk.Window.set_default_icon_name(APP_ID)

    def do_activate(self):
        janela = self.get_active_window() or Janela(self)
        janela.present()


def main():
    GLib.set_prgname(APP_ID)
    GLib.set_application_name("Linix")
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    return Aplicativo().run(None)
