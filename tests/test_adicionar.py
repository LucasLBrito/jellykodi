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


# --- série que já existe: capa da pasta e contagem por temporada (caso The Owl House)
import os  # noqa: E402

from resources.lib import jk_common as C  # noqa: E402
from resources.lib import jk_organize as O  # noqa: E402


def _owl(biblioteca, criar, baixados, ja_tem):
    criar(biblioteca['Series'], *['The Owl House/Season 01/The Owl House S01E%02d.mkv' % i
                                  for i in ja_tem])
    criar(biblioteca['Downloads'], *['The.Owl.House.S01E%02d.1080p.mkv' % i for i in baixados])
    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']))
    return g


def test_faixas_de_episodios():
    assert A.faixas([6, 7, 8, 9, 10, 11, 13, 14, 15]) == '6 a 11, 13 a 15'
    assert A.faixas([5]) == '5'
    assert A.faixas([3, 4]) == '3 e 4'


def test_temporadas_mostra_quantos_vao_entrar_e_quantos_ja_tem(biblioteca, criar):
    g = _owl(biblioteca, criar, list(range(1, 12)) + list(range(13, 19)), range(1, 6))
    linhas = A.temporadas(g, str(biblioteca['Series']))
    assert linhas == ['Temporada 1: vai adicionar 12 episódios (6 a 11, 13 a 18). '
                      'Já tem 5.']


def test_temporada_que_ja_esta_inteira(biblioteca, criar):
    criar(biblioteca['Series'], *['Korra/Season 04/Korra S04E%02d.mkv' % i for i in range(1, 4)])
    criar(biblioteca['Downloads'], *['Korra.S04E%02d.mkv' % i for i in range(1, 4)],
          *['Korra.S05E%02d.mkv' % i for i in range(1, 3)])
    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']))
    assert A.temporadas(g, str(biblioteca['Series'])) == [
        'Temporada 4: já está inteira no catálogo.',
        'Temporada 5: vai adicionar 2 episódios (1 e 2).']


def test_capa_da_serie_que_ja_existe_vem_da_pasta(biblioteca, criar):
    g = _owl(biblioteca, criar, [6], range(1, 6))
    criar(biblioteca['Series'], 'The Owl House/poster.jpg')
    C._FOLDER_ART.clear()
    g.meta = {'poster': 'http://capa-da-busca'}
    assert A.capa(g, str(biblioteca['Series'])) == \
        os.path.join(str(biblioteca['Series']), 'The Owl House', 'poster.jpg')


def test_capa_sem_pasta_usa_a_da_busca(biblioteca, criar):
    g = _owl(biblioteca, criar, [6], [])
    g.meta = {'poster': 'http://capa-da-busca'}
    assert A.capa(g, str(biblioteca['Series'])) == 'http://capa-da-busca'


def test_capa_vem_da_biblioteca_do_kodi_quando_a_pasta_nao_tem(biblioteca, criar, monkeypatch):
    """Caso real: o organizador automático pôs a série sem poster.jpg, mas o Kodi já achou a capa."""
    from resources.lib import jk_meta as M
    g = _owl(biblioteca, criar, [6], range(1, 6))
    g.meta = {'poster': 'http://capa-da-busca'}
    pasta = os.path.join(str(biblioteca['Series']), 'The Owl House')

    def rpc(metodo, **_):
        assert metodo == 'VideoLibrary.GetTVShows'
        return {'result': {'tvshows': [
            {'file': pasta + os.sep, 'art': {'poster': 'image://capa-do-kodi/'}}]}}
    monkeypatch.setattr(M, 'rpc', rpc)
    assert A.capa(g, str(biblioteca['Series'])) == 'image://capa-do-kodi/'


# --- outra versão de episódios que já existem: fica a que já estava, entram só os faltantes
def test_outra_versao_explica_quais_episodios_ja_existem(biblioteca, criar):
    g = _owl(biblioteca, criar, range(2, 6), range(1, 6))
    assert not O.planos([g])
    assert A.ja_existem([g], str(biblioteca['Series'])) == [
        'The Owl House: episódios 2 a 5 já estão no catálogo (fica a versão que já tinha).']


def test_outra_versao_com_temporada_nova_so_adiciona_o_que_falta(biblioteca, criar):
    g = _owl(biblioteca, criar, range(4, 9), range(1, 6))
    assert sorted(it.episodio for it in g.itens if it.destino) == [6, 7, 8]
    assert A.ja_existem([g], str(biblioteca['Series'])) == [
        'The Owl House: episódios 4 e 5 já estão no catálogo (fica a versão que já tinha).']
