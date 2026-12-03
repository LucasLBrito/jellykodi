"""Cartão de "Adicionar uma pasta": a fila de decisões (Adicionar / Não adicionar).

Só a lógica pura; a janela do Kodi em volta dela é testada à mão no Ark.
"""
from resources.lib import jk_adicionar as A


class Grupo:
    def __init__(self, titulo, tipo='serie', novos=1):
        self.titulo, self.tipo, self.pular = titulo, tipo, False
        self._novos = ['x'] * novos

    def a_organizar(self):
        return self._novos


def test_so_entra_na_fila_o_que_tem_algo_para_adicionar():
    fila = A.Fila([Grupo('Korra'), Grupo('Já tudo lá', novos=0), Grupo('Filme', 'filme')])
    assert [g.titulo for g in fila.grupos] == ['Korra', 'Filme']
    assert fila.total == 2


def test_aceitar_e_dispensar_andam_a_fila():
    a, b = Grupo('A'), Grupo('B')
    fila = A.Fila([a, b])
    assert fila.atual() is a
    assert fila.aceitar()
    assert fila.atual() is b
    fila.dispensar()
    assert fila.acabou()
    assert fila.atual() is None
    assert fila.aceitos() == [a]
    assert fila.dispensados() == [b]
    assert (a.pular, b.pular) == (False, True)


def test_desconhecido_nao_pode_ser_aceito_sem_corrigir():
    g = Grupo('???', tipo='desconhecido')
    fila = A.Fila([g])
    assert not fila.aceitar()
    assert fila.atual() is g          # continua no mesmo cartão


def test_voltar_desfaz_a_ultima_escolha():
    a, b = Grupo('A'), Grupo('B')
    fila = A.Fila([a, b])
    fila.dispensar()
    assert fila.voltar()
    assert fila.atual() is a
    assert fila.dispensados() == []
    assert a.pular is False


def test_voltar_no_primeiro_cartao_nao_faz_nada():
    fila = A.Fila([Grupo('A')])
    assert not fila.voltar()


def test_resumo():
    fila = A.Fila([Grupo('A'), Grupo('B'), Grupo('C')])
    fila.aceitar()
    fila.aceitar()
    fila.dispensar()
    assert fila.resumo() == '2 para adicionar · 1 não adicionado'


def test_fila_vazia_ja_acabou():
    fila = A.Fila([])
    assert fila.acabou()
    assert fila.resumo() == 'nada para adicionar'


def test_texto_da_continuacao():
    assert A.texto_continuacao(('A Lenda de Korra', 39), 13) == \
        'Já está no catálogo (39 vídeos). Vou adicionar só os 13 novos.'
    assert A.texto_continuacao(('Korra', 1), 1) == \
        'Já está no catálogo (1 vídeo). Vou adicionar só o 1 novo.'
    assert A.texto_continuacao(None, 12) == ''


def test_tirar_da_fila_o_que_foi_juntado():
    a, b, c = Grupo('A'), Grupo('B'), Grupo('C')
    fila = A.Fila([a, b, c])
    fila.tirar([b])
    assert fila.grupos == [a, c] and fila.total == 2
    assert fila.atual() is a


def test_pergunta_do_cartao():
    assert A.pergunta(None, 'serie', 'Korra') == 'Adicionar ao catálogo?'
    assert A.pergunta(('Bakemonogatari', 12), 'serie', 'Bakemonogatari') == \
        'Adicionar à série "Bakemonogatari", que já existe?'
    assert A.pergunta(None, 'desconhecido', 'x') == \
        'Não sei o que é. Corrija o título ou deixe de fora.'
