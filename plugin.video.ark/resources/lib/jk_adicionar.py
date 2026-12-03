# -*- coding: utf-8 -*-
"""Adicionar uma pasta: um cartão por série/filme, com capa e "Adicionar ao catálogo?".

Fluxo (rota `add_folder` do plugin.py): a pessoa escolhe a pasta → plan_groups → busca do
título e da capa → este cartão, um grupo por vez → um único Confirmar no fim.

As mesmas regras da tela Organizar (ver jk_browser): nunca abrir do service.py, nunca de
dentro de uma listagem de diretório, nada de multiselect.

A decisão em si mora na classe `Fila`, que não depende do Kodi e tem testes próprios.
"""
import os

import xbmc
import xbmcgui

from resources.lib import jk_browser as B
from resources.lib import jk_common as C
from resources.lib import jk_organize as O

ACTION_PREVIOUS_MENU = 10
ACTION_NAV_BACK = 92

LBL_CONTADOR = 500
LBL_TITULO = 510
LBL_SUBTITULO = 511
IMG_CAPA = 530
TXT_INFO = 540
LBL_PERGUNTA = 545
BTN_ADICIONAR = 551
BTN_NAO = 552
BTN_CORRIGIR = 553
BTN_ARQUIVOS = 554
BTN_VOLTAR = 555
LBL_RODAPE = 560

TIPOS = {'serie': 'Série', 'misto': 'Série', 'filme': 'Filme', 'desconhecido': 'Não reconhecido'}


# ---------------------------------------------------------------- lógica pura
class Fila:
    """Os grupos que têm algo a adicionar, um por vez, com Adicionar/Não e Voltar."""

    def __init__(self, grupos):
        self.grupos = [g for g in grupos if g.a_organizar()]
        self.total = len(self.grupos)
        self.pos = 0
        self.escolhas = []             # (grupo, 'sim'|'nao'), na ordem em que foram feitas

    def atual(self):
        return self.grupos[self.pos] if self.pos < self.total else None

    def acabou(self):
        return self.pos >= self.total

    def aceitar(self):
        g = self.atual()
        if g is None or g.tipo == 'desconhecido':
            return False               # sem saber o que é, não há pasta certa para ele
        g.pular = False
        self.escolhas.append((g, 'sim'))
        self.pos += 1
        return True

    def dispensar(self):
        g = self.atual()
        if g is None:
            return False
        g.pular = True
        self.escolhas.append((g, 'nao'))
        self.pos += 1
        return True

    def voltar(self):
        if not self.escolhas:
            return False
        g, _ = self.escolhas.pop()
        g.pular = False
        self.pos -= 1
        return True

    def tirar(self, grupos):
        """Some com grupos que foram juntados a outro (Corrigir título)."""
        for g in grupos:
            if g in self.grupos:
                if self.grupos.index(g) < self.pos:
                    self.pos -= 1
                self.grupos.remove(g)
        self.total = len(self.grupos)

    def aceitos(self):
        return [g for g, e in self.escolhas if e == 'sim']

    def dispensados(self):
        return [g for g, e in self.escolhas if e == 'nao']

    def resumo(self):
        sim, nao = len(self.aceitos()), len(self.dispensados())
        if not sim and not nao:
            return 'nada para adicionar'
        partes = []
        if sim:
            partes.append('%d para adicionar' % sim)
        if nao:
            partes.append('%d não adicionado%s' % (nao, 's' if nao > 1 else ''))
        return ' · '.join(partes)


def texto_continuacao(existe, novos):
    """'Já está no catálogo (39 vídeos). Vou adicionar só os 13 novos.' ou ''."""
    if not existe:
        return ''
    _pasta, tem = existe
    return 'Já está no catálogo (%d vídeo%s). Vou adicionar só %s.' % (
        tem, '' if tem == 1 else 's', 'o 1 novo' if novos == 1 else 'os %d novos' % novos)


def pergunta(existe, tipo, titulo):
    """A pergunta do cartão; deixa claro quando vai entrar numa série que já existe."""
    if tipo == 'desconhecido':
        return 'Não sei o que é. Corrija o título ou deixe de fora.'
    if existe:
        return 'Adicionar à série "%s", que já existe?' % existe[0]
    return 'Adicionar ao catálogo?'


# ---------------------------------------------------------------- a janela
class Cartao(xbmcgui.WindowXMLDialog):

    def __init__(self, *args, **kwargs):
        # sem super().__init__(): o Kodi recebe os argumentos no __new__ (igual jk_browser)
        self.fila = kwargs.get('fila')
        self.series_root = kwargs.get('series_root')
        self.filmes_root = kwargs.get('filmes_root')
        self.cancelado = False

    @classmethod
    def abrir(cls, grupos, series_root, filmes_root):
        """Devolve a Fila já decidida, ou None se a pessoa cancelou."""
        fila = Fila(grupos)
        janela = cls('script-ark-adicionar.xml', C.ADDON.getAddonInfo('path'),
                     'default', '1080i', fila=fila,
                     series_root=series_root, filmes_root=filmes_root)
        janela.doModal()
        cancelado = janela.cancelado
        del janela                     # solta a janela; sem isto o XML fica preso
        return None if cancelado else fila

    def onInit(self):
        for cid, texto in ((BTN_ADICIONAR, 'Adicionar'),
                           (BTN_NAO, 'Não adicionar'),
                           (BTN_CORRIGIR, 'Corrigir título'),
                           (BTN_ARQUIVOS, 'Ver arquivos'),
                           (BTN_VOLTAR, 'Voltar')):
            try:
                self.getControl(cid).setLabel(texto)
            except Exception:
                pass
        self._pintar()

    def _pintar(self):
        g = self.fila.atual()
        if g is None:
            self.close()
            return
        vai = g.a_organizar()
        self._texto(LBL_CONTADOR, 'Adicionar ao catálogo  ·  %d de %d'
                    % (self.fila.pos + 1, self.fila.total))
        titulo = g.titulo if g.tipo != 'desconhecido' else 'Não reconheci: %s' % g.titulo
        self._texto(LBL_TITULO, titulo)
        partes = [TIPOS.get(g.tipo, g.tipo)]
        if g.ano:
            partes.append(str(g.ano))
        partes.append('%d %s' % (len(vai), 'episódio(s)' if g.tipo in ('serie', 'misto')
                                 else 'arquivo(s)'))
        partes.append(B.tamanho_legivel(B._bytes_do_grupo(g)))
        self._texto(LBL_SUBTITULO, '  ·  '.join(partes))

        capa = (g.meta or {}).get('poster') or \
            ((C.art_for(g.itens[0].origem) or {}).get('thumb') if g.itens else '') or ''
        self.setProperty('ark_capa', capa)
        try:
            self.getControl(IMG_CAPA).setImage(capa or 'DefaultFolder.png')
        except Exception:
            pass

        self._texto(TXT_INFO, '\n'.join(self._linhas(g, vai)))
        existe = O.continuacao(self.series_root, g.titulo) if g.tipo in ('serie', 'misto')             else None
        self._texto(LBL_PERGUNTA, pergunta(existe, g.tipo, g.titulo))
        self._texto(LBL_RODAPE, 'Até agora: %s' % self.fila.resumo())
        try:
            self.setFocusId(BTN_CORRIGIR if g.tipo == 'desconhecido' else BTN_ADICIONAR)
        except Exception:
            pass

    def _linhas(self, g, vai):
        linhas = []
        if g.tipo in ('serie', 'misto'):
            continua = texto_continuacao(O.continuacao(self.series_root, g.titulo), len(vai))
            if continua:
                linhas += ['[COLOR FFFFCC66]%s[/COLOR]' % continua, '']
        if vai and vai[0].destino and g.tipo != 'desconhecido':
            linhas.append('Vai para: %s' % os.path.dirname(vai[0].destino))
        linhas.append('Identificado %s' % B.FONTES.get(g.fonte, g.fonte))
        if g.titulo != g.titulo_bruto:
            linhas.append('No arquivo: %s' % g.titulo_bruto)
        sinopse = (g.meta or {}).get('sinopse')
        if sinopse:
            linhas += ['', sinopse[:700]]
        return linhas

    def _texto(self, cid, texto):
        try:
            controle = self.getControl(cid)
            if hasattr(controle, 'setText'):
                controle.setText(texto)
            else:
                controle.setLabel(texto)
        except Exception:
            pass

    # ------------------------------------------------------------------ interação
    def onAction(self, action):
        if action.getId() in (ACTION_PREVIOUS_MENU, ACTION_NAV_BACK):
            # B/Voltar desfaz a última escolha; no primeiro cartão, cancela tudo
            if self.fila.voltar():
                self._pintar()
            else:
                self.cancelado = True
                self.close()

    def onClick(self, cid):
        g = self.fila.atual()
        if g is None:
            return
        if cid == BTN_ADICIONAR:
            if not self.fila.aceitar():
                xbmcgui.Dialog().notification('Ark', 'Corrija o título antes de adicionar',
                                              time=4000, sound=False)
                return
        elif cid == BTN_NAO:
            self.fila.dispensar()
        elif cid == BTN_CORRIGIR:
            self._corrigir(g)
        elif cid == BTN_ARQUIVOS:
            self._ver_arquivos(g)
            return
        elif cid == BTN_VOLTAR:
            if not self.fila.voltar():
                self.cancelado = True
                self.close()
                return
        # sem recalcular aqui: o destino continua o de "adicionar" até o fim, para o
        # Voltar mostrar o cartão certo. O plugin recalcula todos antes de aplicar.
        if self.fila.acabou():
            self.close()
        else:
            self._pintar()

    def _corrigir(self, g):
        novo = xbmcgui.Dialog().input('Qual é o título certo?', g.titulo,
                                      type=xbmcgui.INPUT_ALPHANUM)
        novo = (novo or '').strip()
        if not novo:
            return
        try:
            achado = B.escolher_titulo(novo, g)
            tipo = B.perguntar_tipo(g, achado)
            if tipo is False:
                return
            # só os que ainda não foram decididos podem vir junto
            antes = len(g.itens)
            juntados = O.juntar_mesma_pasta(g, self.fila.grupos[self.fila.pos + 1:],
                                            O.watch_root())
            self.fila.tirar(juntados)
            B.aplicar_titulo(g, novo, achado, self.series_root, self.filmes_root, tipo=tipo)
            if juntados:
                xbmcgui.Dialog().notification(
                    'Ark', '%d vídeo(s) da mesma pasta vieram junto' % (len(g.itens) - antes),
                    time=4000, sound=False)
        except Exception as exc:
            C.log('corrigir título no cartão: %s' % exc, xbmc.LOGWARNING)

    def _ver_arquivos(self, g):
        linhas = []
        for it in g.itens:
            if it.destino:
                linhas.append('%s\n   vira  %s' % (it.nome, os.path.basename(it.destino)))
            elif it.tipo == 'extra':
                linhas.append('%s\n   fica onde está (extra)' % it.nome)
            else:
                linhas.append('%s\n   já está no catálogo' % it.nome)
        xbmcgui.Dialog().textviewer(g.titulo, '\n\n'.join(linhas))
