"""Tela "Temas": troca a aparência do sistema, com efeito na hora."""
from gi.repository import GLib, Gtk

from componentes import grade, rolavel, rotulo
from idioma import t
from temas import CONJUNTOS, CORES, MINIATURAS, NOMES, Aparencia, disponivel, familias, variante

AMOSTRAS = ("folder", "user-trash", "utilities-terminal", "text-x-generic")
TAMANHOS = ((0.9, t("Pequeno")), (1.0, t("Normal")), (1.15, t("Grande")), (1.3, t("Muito grande")))


def _pintar(widget, cor):
    css = Gtk.CssProvider()
    css.load_from_data(f"* {{ background-color: {cor}; }}".encode())
    widget.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)


class TelaTemas(Gtk.Box):
    def __init__(self, instalar, abrir_aparencia):
        """instalar(id): roda um item do catálogo. abrir_aparencia(): vai para a categoria."""
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.instalar, self.abrir_aparencia = instalar, abrir_aparencia
        self.aparencia = None
        self._atualizando = False
        self._agendado = 0
        self._shell_ligado = False

    def abrir(self):
        """Monta a tela na primeira visita e relê os temas nas seguintes."""
        if not disponivel():
            if not self.get_children():
                caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=24)
                caixa.add(rotulo(t("Temas"), "titulo"))
                caixa.add(rotulo(t("Esta tela só funciona no GNOME, o ambiente padrão do Ubuntu."), esmaecido=True))
                self.add(caixa)
                self.show_all()
            return
        if not self.aparencia:
            self.aparencia = Aparencia()
            self.aparencia.interface.connect("changed", self._ao_mudar)
        self.aparencia.recarregar_temas()
        if self.aparencia.shell and not self._shell_ligado:
            self.aparencia.shell.connect("changed", self._ao_mudar)
            self._shell_ligado = True
        for filho in self.get_children():
            filho.destroy()
        self._montar()
        self._sincronizar()

    # ---------- montagem ----------
    def _montar(self):
        a = self.aparencia
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24)
        topo = Gtk.Box(spacing=8)
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        textos.add(rotulo(t("Temas"), "titulo"))
        textos.add(rotulo(t("As mudanças valem na hora, para o sistema todo."), esmaecido=True))
        topo.pack_start(textos, True, True, 0)
        for texto, funcao in ((t("Desfazer mudanças"), a.desfazer), (t("Padrão do Ubuntu"), a.restaurar_padrao)):
            botao = Gtk.Button(label=texto, valign=Gtk.Align.CENTER)
            botao.connect("clicked", lambda *_, f=funcao: f())
            topo.pack_start(botao, False, False, 0)
        caixa.add(topo)

        self._titulo(caixa, t("Conjuntos prontos"))
        conjuntos = grade(4)
        conjuntos.set_min_children_per_line(3)
        for c in CONJUNTOS:
            conjuntos.add(self._cartao_conjunto(c))
        caixa.add(conjuntos)

        self._titulo(caixa, t("Modo e cor"))
        linha = Gtk.Box(spacing=24)
        modos = Gtk.Box()
        modos.get_style_context().add_class("linked")
        self.claro = Gtk.RadioButton.new_with_label_from_widget(None, t("Claro"))
        self.escuro = Gtk.RadioButton.new_with_label_from_widget(self.claro, t("Escuro"))
        for botao in (self.claro, self.escuro):
            botao.set_mode(False)
            modos.add(botao)
        self.escuro.connect("toggled", lambda b: self._mudar(lambda: a.aplicar(escuro=b.get_active())))
        linha.add(modos)
        cores = Gtk.Box(spacing=8)
        self.cores, primeiro = {}, None
        for cor in a.cores():
            nome, hexadecimal, _ = CORES[cor]
            botao = Gtk.RadioButton.new_from_widget(primeiro)
            botao.set_mode(False)
            botao.set_tooltip_text(nome)
            botao.get_accessible().set_name(t("Cor de destaque: {nome}", nome=nome))
            botao.get_style_context().add_class("bolinha")
            _pintar(botao, hexadecimal)
            botao.connect("toggled", lambda b, c=cor: b.get_active() and self._mudar(lambda: a.aplicar(cor=c)))
            primeiro = primeiro or botao
            self.cores[cor] = botao
            cores.add(botao)
        linha.add(cores)
        caixa.add(linha)

        self._titulo(caixa, t("Ícones"))
        icones = grade(4)
        icones.set_min_children_per_line(3)
        self.icones, primeiro = {}, None
        for nome in familias(a.icones):
            botao = Gtk.RadioButton.new_from_widget(primeiro)
            botao.set_mode(False)
            botao.get_style_context().add_class("cartao")
            botao.add(self._amostra(nome))
            botao.connect("toggled", lambda b, n=nome: b.get_active() and self._mudar(lambda: a.aplicar(icones=n)))
            primeiro = primeiro or botao
            self.icones[nome] = botao
            filho = Gtk.FlowBoxChild(can_focus=False)
            filho.add(botao)
            icones.add(filho)
        caixa.add(icones)

        self._titulo(caixa, t("Janelas, ponteiro e letras"))
        tabela = Gtk.Grid(row_spacing=10, column_spacing=16)
        self.janelas = self._lista(familias(a.janelas), lambda n: a.aplicar(janelas=n))
        self.cursor = self._lista(sorted(a.cursores), lambda n: a.interface.set_string("cursor-theme", n))
        campos = [(t("Janelas"), self.janelas), (t("Ponteiro do mouse"), self.cursor)]
        self.painel = None
        if a.shell and a.shells:
            self.painel = self._lista(["", *sorted(a.shells)], lambda n: a.shell.set_string("name", n), vazio=t("Padrão"))
            campos.append((t("Barra superior e menus"), self.painel))
        elif not a.shell:
            ativar = Gtk.Button(label=t("Instalar a extensão que permite mudar"))
            ativar.connect("clicked", lambda *_: self.instalar("extensoes/temas-do-painel"))
            campos.append((t("Barra superior e menus"), ativar))
        self.fonte = self._fonte("font-name")
        self.fonte_mono = self._fonte("monospace-font-name")
        self.tamanho = Gtk.ComboBoxText()
        self._sem_rolagem(self.tamanho)
        for valor, nome in TAMANHOS:
            self.tamanho.append(str(valor), nome)
        self.tamanho.connect("changed", lambda c: c.get_active_id() and self._mudar(
            lambda: a.interface.set_double("text-scaling-factor", float(c.get_active_id()))))
        campos += [(t("Letra da interface"), self.fonte), (t("Letra do terminal"), self.fonte_mono),
                   (t("Tamanho do texto"), self.tamanho)]
        for n, (nome, campo) in enumerate(campos):
            etiqueta = rotulo(nome)
            etiqueta.set_mnemonic_widget(campo)
            campo.set_size_request(280, -1)
            tabela.attach(etiqueta, 0, n, 1, 1)
            tabela.attach(campo, 1, n, 1, 1)
        caixa.add(tabela)
        nota = rotulo(t("Os aplicativos mais novos do GNOME não usam o tema de janelas: "
                        "eles seguem só o modo e a cor de destaque."), esmaecido=True)
        nota.set_line_wrap(True)
        caixa.add(nota)

        mais = Gtk.Button(label=t("Baixar mais temas e ícones"), halign=Gtk.Align.START, margin_top=8)
        mais.connect("clicked", lambda *_: self.abrir_aparencia())
        caixa.add(mais)
        self.pack_start(rolavel(caixa), True, True, 0)
        self.show_all()

    @staticmethod
    def _titulo(caixa, texto):
        r = rotulo(texto, "secao")
        r.set_margin_top(10)
        caixa.add(r)

    def _cartao_conjunto(self, conjunto):
        nome, descricao, escuro, cor, *_, item = conjunto
        falta = self.aparencia.falta(conjunto)
        miniatura = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        miniatura.get_style_context().add_class("miniatura")
        faixa = Gtk.Box()
        faixa.get_style_context().add_class("faixa")
        fundo, destaque = MINIATURAS.get(nome, ("#242428" if escuro else "#f6f5f4", CORES[cor][1]))
        for widget, tom in ((miniatura, fundo), (faixa, destaque)):
            _pintar(widget, tom)
        miniatura.pack_start(faixa, False, False, 0)
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        textos.add(rotulo(NOMES.get(nome, nome), "nome"))
        textos.add(rotulo(t("Clique para instalar") if falta else descricao, "miudo", esmaecido=True))
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        caixa.pack_start(miniatura, False, False, 0)
        caixa.add(textos)
        botao = Gtk.Button()
        botao.add(caixa)
        botao.get_style_context().add_class("cartao")
        if falta and not item:
            botao.set_sensitive(False)
        botao.connect("clicked", lambda *_: self.instalar(item) if falta
                      else self._mudar(lambda: self.aparencia.aplicar_conjunto(conjunto)))
        filho = Gtk.FlowBoxChild(can_focus=False)
        filho.add(botao)
        return filho

    def _amostra(self, nome):
        """Alguns ícones do tema, para escolher vendo."""
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        linha = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        tema = Gtk.IconTheme()
        tema.set_custom_theme(variante(nome, self.aparencia.escuro, self.aparencia.cor, self.aparencia.icones))
        for icone in AMOSTRAS:
            achado = tema.lookup_icon(icone, 32, Gtk.IconLookupFlags.FORCE_SIZE)
            try:
                if achado:
                    linha.add(Gtk.Image.new_from_pixbuf(achado.load_icon()))
            except GLib.Error:
                continue  # ícone com defeito no tema: mostra os outros
        caixa.add(linha)
        etiqueta = rotulo(nome, "nome")
        etiqueta.set_xalign(0.5)
        caixa.add(etiqueta)
        return caixa

    def _lista(self, nomes, ao_escolher, vazio=""):
        lista = Gtk.ComboBoxText()
        self._sem_rolagem(lista)
        for nome in nomes:
            lista.append(nome, nome or vazio)
        lista.connect("changed", lambda c: c.get_active_id() is not None and
                      self._mudar(lambda: ao_escolher(c.get_active_id())))
        return lista

    def _fonte(self, chave):
        botao = Gtk.FontButton(use_font=True)
        if chave.startswith("monospace"):
            botao.set_filter_func(lambda familia, _face: familia.is_monospace())
        botao.connect("font-set", lambda b: self._mudar(
            lambda: self.aparencia.interface.set_string(chave, b.get_font())))
        return botao

    @staticmethod
    def _sem_rolagem(lista):
        """Rolar a tela com o mouse sobre uma lista não pode trocar o tema sem querer."""
        def rolar(widget, _evento):
            widget.stop_emission_by_name("scroll-event")
            return False
        lista.connect("scroll-event", rolar)

    # ---------- sincronia com o sistema ----------
    def _mudar(self, funcao):
        if not self._atualizando:
            funcao()

    def _ao_mudar(self, *_):
        """Vários ajustes mudam juntos; espera assentar e relê uma vez só."""
        if not self._agendado:
            self._agendado = GLib.timeout_add(150, self._sincronizar)

    def _sincronizar(self):
        self._agendado = 0
        a = self.aparencia
        self._atualizando = True  # mexer nos controles aqui não pode aplicar de novo
        (self.escuro if a.escuro else self.claro).set_active(True)
        if a.cor in self.cores:
            self.cores[a.cor].set_active(True)
        if a.familia_de("icon-theme") in self.icones:
            self.icones[a.familia_de("icon-theme")].set_active(True)
        self.janelas.set_active_id(a.familia_de("gtk-theme"))
        self.cursor.set_active_id(a.interface.get_string("cursor-theme"))
        if self.painel:
            self.painel.set_active_id(a.shell.get_string("name"))
        self.fonte.set_font(a.interface.get_string("font-name"))
        self.fonte_mono.set_font(a.interface.get_string("monospace-font-name"))
        escala = a.interface.get_double("text-scaling-factor")
        self.tamanho.set_active_id(next((str(v) for v, _ in TAMANHOS if abs(v - escala) < 0.01), None))
        self._atualizando = False
        return False
