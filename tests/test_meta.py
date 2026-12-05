"""Capa e ficha na pasta da série, como a Bakemonogatari (poster.jpg, fanart.jpg, tvshow.nfo)."""
import os

from resources.lib import jk_meta as M
from resources.lib import jk_net as N
from resources.lib import jk_organize as O


def _grupo_owl(biblioteca, criar, meta):
    criar(biblioteca['Downloads'], 'The.Owl.House.S01E06.1080p.mkv')
    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']))
    g.meta = meta
    return g


def _baixar_de_mentira(monkeypatch):
    baixados = []

    def baixar(url, alvo):
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        open(alvo, 'wb').write(b'img')
        baixados.append((url, os.path.basename(alvo)))
        return True
    monkeypatch.setattr(N, 'baixar', baixar)
    return baixados


def test_serie_do_tmdb_tambem_ganha_capa_e_fundo(biblioteca, criar, monkeypatch):
    baixados = _baixar_de_mentira(monkeypatch)
    g = _grupo_owl(biblioteca, criar, {'titulo': 'The Owl House', 'ids': {'tmdb': '91239'},
                                       'poster': 'http://p', 'fanart': 'http://f'})
    assert M.semear_metadados([g]) == 1
    pasta = os.path.join(str(biblioteca['Series']), 'The Owl House')
    assert sorted(baixados) == [('http://f', 'fanart.jpg'), ('http://p', 'poster.jpg')]
    assert os.path.exists(os.path.join(pasta, 'tvshow.nfo'))


def test_nao_sobrescreve_capa_que_ja_existe(biblioteca, criar, monkeypatch):
    baixados = _baixar_de_mentira(monkeypatch)
    criar(biblioteca['Series'], 'The Owl House/poster.jpg')
    g = _grupo_owl(biblioteca, criar, {'titulo': 'The Owl House', 'ids': {'tmdb': '91239'},
                                       'poster': 'http://p', 'fanart': 'http://f'})
    M.semear_metadados([g])
    assert baixados == [('http://f', 'fanart.jpg')]
