"""Corrigir título de um grupo "Não reconhecido" (tela Organizar e cartão de Adicionar).

O bug: a busca dizia "série", o grupo ficava com itens do tipo 'serie' (que não existe
para item) e continuava "Não reconhecido", sem destino nenhum.
"""
import os

from resources.lib import jk_browser as B
from resources.lib import jk_organize as O


def _grupo_desconhecido(biblioteca, criar, *nomes):
    """Um grupo "Não reconhecido" como o plan_groups cria (itens 'desconhecido')."""
    caminhos = criar(biblioteca['Downloads'], *nomes)
    g = O.Grupo(chr(0) + 'coisa', 'Coisa')
    for c in caminhos:
        g.itens.append(O.Item(str(c), 'desconhecido', os.path.splitext(str(c))[1],
                              motivo='sem pista'))
    return g


def _aplicar(g, biblioteca, digitado, achado, tipo=None):
    B.aplicar_titulo(g, digitado, achado, str(biblioteca['Series']),
                     str(biblioteca['Filmes']), tipo=tipo)


def test_busca_diz_serie_vira_serie_com_episodios(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/abertura legal 02.mkv',
                            'Coisa/abertura legal 01.mkv')
    _aplicar(g, biblioteca, 'Monogatari', {'titulo': 'Monogatari', 'tipo': 'serie',
                                           'fonte': 'anilist'})
    assert g.tipo == 'serie'
    destinos = sorted(os.path.basename(i.destino) for i in g.a_organizar())
    assert destinos == ['Monogatari S01E01.mkv', 'Monogatari S01E02.mkv']
    assert all(os.path.join('Series', 'Monogatari') in i.destino for i in g.a_organizar())


def test_sem_numero_no_nome_numera_na_ordem(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/parte b.mkv', 'Coisa/parte a.mkv')
    _aplicar(g, biblioteca, 'Show', {'titulo': 'Show', 'tipo': 'serie'})
    por_origem = {i.nome: os.path.basename(i.destino) for i in g.itens}
    assert por_origem == {'parte a.mkv': 'Show S01E01.mkv', 'parte b.mkv': 'Show S01E02.mkv'}


def test_busca_diz_filme_vira_filme(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/arquivo qualquer.mkv')
    _aplicar(g, biblioteca, 'Akira', {'titulo': 'Akira', 'ano': '1988', 'tipo': 'filme'})
    assert g.tipo == 'filme'
    (it,) = g.a_organizar()
    assert os.path.join('Filmes', 'Akira (1988)') in it.destino


def test_usar_o_que_digitei_com_tipo_escolhido(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/episodio 5.mkv')
    _aplicar(g, biblioteca, 'Minha Serie', None, tipo='serie')
    assert g.tipo == 'serie' and g.titulo == 'Minha Serie'
    (it,) = g.a_organizar()
    assert it.destino.endswith('Minha Serie S01E05.mkv')


def test_corrigido_fica_com_confianca_total(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/x.mkv')
    _aplicar(g, biblioteca, 'Akira', {'titulo': 'Akira', 'tipo': 'filme'})
    assert g.confianca == 1.0


def test_serie_conhecida_so_troca_o_titulo(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Shw S01E03.mkv')
    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']))
    _aplicar(g, biblioteca, 'Show Certo', None)
    assert g.itens[0].destino.endswith('Show Certo S01E03.mkv')


def test_pergunta_o_tipo_so_quando_ninguem_disse(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/x.mkv')
    assert B.precisa_perguntar_tipo(g, None)                       # usou o que digitou
    assert B.precisa_perguntar_tipo(g, {'titulo': 'X', 'tipo': 'extra'})
    assert not B.precisa_perguntar_tipo(g, {'titulo': 'X', 'tipo': 'serie'})
    g.tipo = 'serie'                                               # já se sabe o que é
    assert not B.precisa_perguntar_tipo(g, None)


def test_titulo_digitado_tira_a_capa_do_palpite_errado(biblioteca, criar):
    g = _grupo_desconhecido(biblioteca, criar, 'Coisa/x.mkv')
    g.meta = {'titulo': 'Palpite Errado', 'poster': 'http://capa-errada'}
    _aplicar(g, biblioteca, 'Akira', None, tipo='filme')
    assert g.meta == {}


# --- o resto vai junto: os outros "não reconhecidos" da mesma pasta entram no grupo corrigido
def _outro(biblioteca, criar, nome, rotulo):
    (c,) = criar(biblioteca['Downloads'], nome)
    g = O.Grupo(chr(0) + rotulo, rotulo)
    g.pastas.add(os.path.dirname(str(c)))
    g.itens.append(O.Item(str(c), 'desconhecido', '.mkv', motivo='sem pista'))
    return g


def test_corrigir_junta_os_outros_da_mesma_pasta(biblioteca, criar):
    a = _outro(biblioteca, criar, 'Coisa/parte a.mkv', 'parte a')
    b = _outro(biblioteca, criar, 'Coisa/parte b.mkv', 'parte b')
    longe = _outro(biblioteca, criar, 'Outra/parte c.mkv', 'parte c')
    juntados = O.juntar_mesma_pasta(a, [a, b, longe])
    assert juntados == [b]
    assert sorted(i.nome for i in a.itens) == ['parte a.mkv', 'parte b.mkv']
    assert b.itens == []
    _aplicar(a, biblioteca, 'Show', {'titulo': 'Show', 'tipo': 'serie'})
    assert len(a.a_organizar()) == 2


def test_nao_junta_o_downloads_solto(biblioteca, criar):
    a = _outro(biblioteca, criar, 'solto a.mkv', 'solto a')
    b = _outro(biblioteca, criar, 'solto b.mkv', 'solto b')
    assert O.juntar_mesma_pasta(a, [a, b], raiz_geral=str(biblioteca['Downloads'])) == []


def test_nao_junta_grupo_ja_reconhecido(biblioteca, criar):
    a = _outro(biblioteca, criar, 'Coisa/parte a.mkv', 'parte a')
    b = _outro(biblioteca, criar, 'Coisa/Show S01E01.mkv', 'Show')
    b.tipo = 'serie'
    assert O.juntar_mesma_pasta(a, [a, b]) == []


# --- e o Ark lembra: o próximo download com o mesmo nome já vai para a série certa
def test_titulo_corrigido_vale_para_os_proximos(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Bakemonogatari S01E01.mkv')
    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']))
    _aplicar(g, biblioteca, 'Monogatari', None)
    criar(biblioteca['Downloads'], 'Bakemonogatari S01E02.mkv')
    grupos = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                           str(biblioteca['Filmes']))
    (g2,) = [x for x in grupos if x.a_organizar()]
    assert g2.titulo == 'Monogatari' and g2.confianca == 1.0 and g2.fonte == 'manual'
    assert any(i.destino.endswith(os.path.join('Monogatari', 'Season 01',
                                               'Monogatari S01E02.mkv'))
               for i in g2.a_organizar())
