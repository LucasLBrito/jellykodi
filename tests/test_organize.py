"""Planejador do organizador (jk_organize): para onde cada arquivo do Downloads vai.

Nada aqui move arquivo: os testes so chamam o planejamento, que le nomes de pastas e
arquivos de verdade dentro de uma pasta temporaria.
"""
import os

import pytest
import xbmcaddon

from resources.lib import jk_common as C
from resources.lib import jk_organize as O


def destinos(biblioteca):
    """{nome do arquivo de origem: destino relativo a C:\\Kodi (ou None)}."""
    raiz = str(biblioteca['Downloads'].parent)
    grupos = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                           str(biblioteca['Filmes']))
    saida = {}
    for g in grupos:
        for it in g.itens:
            rel = os.path.relpath(it.destino, raiz).replace(os.sep, '/') if it.destino else None
            saida[it.nome] = rel
    return saida


def itens(biblioteca):
    grupos = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                           str(biblioteca['Filmes']))
    return {it.nome: it for g in grupos for it in g.itens}


# ---------------------------------------------------------------- leitura do nome
@pytest.mark.parametrize('base, esperado', [
    ('Show.Name.S01E02.1080p.WEB-DL', ('Show Name', 1, 2)),
    ('show_name_s02e10', ('show name', 2, 10)),
    ('A Lenda de Korra S03E13', ('A Lenda de Korra', 3, 13)),
    ('Show Name 1x02', ('Show Name', 1, 2)),
    ('Show Name - 2x105', ('Show Name', 2, 105)),
    ('[SubsPlease] Frieren - 07 [1080p]', ('Frieren', None, 7)),
    ('Frieren - 07', ('Frieren', None, 7)),
    ('Frieren - 07v2', ('Frieren', None, 7)),
    # padrao antigo de fansub: tudo separado por sublinhado
    ('Bakemonogatari_01_v3_[1280x720][MP4_x264_ACC][347E0647]', ('Bakemonogatari', None, 1)),
    ('Bakemonogatari_06_v2[1280x720][MP4_x264_ACC][DEE5B44D]', ('Bakemonogatari', None, 6)),
    ('Bakemonogatari_12_Final_[1280x720][MP4_x264_ACC][0109E9F8]', ('Bakemonogatari', None, 12)),
    ('[Grupo]_Mahou_Shoujo_Madoka_Magica_05_[720p]', ('Mahou Shoujo Madoka Magica', None, 5)),
    ('Show_Name_108', ('Show Name', None, 108)),
])
def test_parse_filename_reconhece_episodio(base, esperado):
    assert O.parse_filename(base) == esperado


@pytest.mark.parametrize('base', [
    'Filme Qualquer 2019', '01', 'extras', 'Ep 03',
    # sublinhado sem cara de episodio: numero de 1 digito, ano, ou numero no meio do titulo
    'Toy_Story_3', 'Blade_Runner_2049_[1080p]', 'Filme_Legal_2019',
    'Oceans_11_2001_[1080p]', 'Mob_Psycho_100_Especial',
])
def test_parse_filename_sem_episodio_no_nome(base):
    assert O.parse_filename(base) is None


@pytest.mark.parametrize('base, numero', [
    ('01', 1), ('Ep 03', 3), ('Episodio 12', 12), ('Episódio 5', 5), ('ep_07', 7),
    ('Capitulo 2', 2), ('05 - O Nome do Episodio', 5),
])
def test_parse_only_number(base, numero):
    assert O.parse_only_number(base) == numero


@pytest.mark.parametrize('base', ['extras', 'Filme Legal 2019', 'making of'])
def test_parse_only_number_sem_numero(base):
    assert O.parse_only_number(base) is None


@pytest.mark.parametrize('nome, temporada', [
    ('Season 2', 2), ('season02', 2), ('S03', 3), ('Temporada 1', 1), ('Livro 2', 2),
    ('Book 3', 3), ('Season_04', 4), ('Naruto', None), ('Specials', None),
])
def test_season_from_dir(nome, temporada):
    assert O.season_from_dir(nome) == temporada


@pytest.mark.parametrize('base, esperado', [
    ('Filme.Legal.2019.1080p.BluRay', ('Filme Legal', '2019')),
    ('Puella Magi Madoka Magica (2013)', ('Puella Magi Madoka Magica', '2013')),
    ('Outro Filme [2001]', ('Outro Filme', '2001')),
])
def test_movie_title(base, esperado):
    assert O.movie_title(base) == esperado


def test_norm_ignora_acento_maiuscula_e_simbolo():
    assert O.norm('Séries: A Lenda!') == O.norm('series a lenda') == 'series a lenda'


# ---------------------------------------------------------------- o plano completo
def test_sxxeyy_vai_para_a_temporada(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Show.Name.S01E02.1080p.WEB-DL.mkv')
    assert destinos(biblioteca) == {
        'Show.Name.S01E02.1080p.WEB-DL.mkv': 'Series/Show Name/Season 01/Show Name S01E02.mkv'}


def test_formato_1x02(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Show Name 2x05.mp4')
    assert destinos(biblioteca) == {
        'Show Name 2x05.mp4': 'Series/Show Name/Season 02/Show Name S02E05.mp4'}


def test_anime_nome_traco_numero_vira_temporada_1(biblioteca, criar):
    criar(biblioteca['Downloads'], '[SubsPlease] Frieren - 07 [1080p].mkv')
    it = itens(biblioteca)['[SubsPlease] Frieren - 07 [1080p].mkv']
    assert it.motivo == 'nome do arquivo (anime)'
    assert destinos(biblioteca)[it.nome] == 'Series/Frieren/Season 01/Frieren S01E07.mkv'


def test_anime_pega_temporada_da_pasta(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Frieren/Season 2/Frieren - 03.mkv')
    assert destinos(biblioteca) == {
        'Frieren - 03.mkv': 'Series/Frieren/Season 02/Frieren S02E03.mkv'}


def test_nome_vem_da_pasta(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Naruto/01.mkv', 'Naruto/Ep 02.mkv')
    assert destinos(biblioteca) == {
        '01.mkv': 'Series/Naruto/Season 01/Naruto S01E01.mkv',
        'Ep 02.mkv': 'Series/Naruto/Season 01/Naruto S01E02.mkv',
    }
    assert itens(biblioteca)['01.mkv'].motivo == 'nome da pasta'


def test_temporada_vem_da_pasta(biblioteca, criar):
    criar(biblioteca['Downloads'], 'One Piece/Season 2/05.mkv')
    assert destinos(biblioteca) == {
        '05.mkv': 'Series/One Piece/Season 02/One Piece S02E05.mkv'}


def test_numero_solto_na_raiz_nao_vira_serie(biblioteca, criar):
    # a pasta vigiada nao e nome de serie: '01.mkv' solto no Downloads nao tem dono
    criar(biblioteca['Downloads'], '01.mkv')
    it = itens(biblioteca)['01.mkv']
    assert it.tipo == 'desconhecido'
    assert '_Nao_Identificado' in destinos(biblioteca)['01.mkv']


def test_maioria_da_pasta_puxa_os_ambiguos(biblioteca, criar):
    criar(biblioteca['Downloads'],
          'baixados/Frieren - 01.mkv', 'baixados/Frieren - 02.mkv', 'baixados/03.mkv')
    it = itens(biblioteca)['03.mkv']
    assert it.motivo == 'maioria da pasta'
    assert destinos(biblioteca)['03.mkv'] == 'Series/Frieren/Season 01/Frieren S01E03.mkv'


def test_um_so_arquivo_nao_e_maioria(biblioteca, criar):
    criar(biblioteca['Downloads'], 'baixados/Frieren - 01.mkv', 'baixados/03.mkv')
    assert itens(biblioteca)['03.mkv'].motivo == 'nome da pasta'


def test_filme_pelo_ano_ganha_pasta_propria(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Filme.Legal.2019.1080p.mkv')
    assert destinos(biblioteca) == {
        'Filme.Legal.2019.1080p.mkv': 'Filmes/Filme Legal (2019)/Filme Legal (2019).mkv'}


def test_filme_sem_pasta_propria(biblioteca, criar):
    xbmcaddon.SETTINGS['movie_folders'] = False
    criar(biblioteca['Downloads'], 'Filme.Legal.2019.mkv')
    assert destinos(biblioteca) == {'Filme.Legal.2019.mkv': 'Filmes/Filme Legal (2019).mkv'}


def test_extra_na_pasta_de_serie_nao_vira_filme(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Naruto/01.mkv', 'Naruto/02.mkv', 'Naruto/extras.mkv')
    it = itens(biblioteca)['extras.mkv']
    assert it.tipo == 'extra'
    assert it.destino is None            # fica no Downloads de proposito


def test_filme_da_franquia_na_pasta_da_serie_segue_adiante(biblioteca, criar):
    # com ano no nome, e o filme da franquia: nao e tratado como extra
    criar(biblioteca['Downloads'], 'Naruto/01.mkv', 'Naruto/Naruto The Movie 2004.mkv')
    assert itens(biblioteca)['Naruto The Movie 2004.mkv'].tipo == 'filme'


def test_sem_pista_nao_e_renomeado(biblioteca, criar):
    # com as pastas escolhidas no app, os nao identificados ficam ao lado de Series/Filmes
    C.save_state({'folders': {'series': str(biblioteca['Series'])}})
    criar(biblioteca['Downloads'], 'coisa/bagunca total.mkv')
    rel = destinos(biblioteca)['bagunca total.mkv']
    assert rel == '_Nao_Identificado/coisa/bagunca total.mkv'


def test_sem_pista_e_sem_balde_fica_onde_esta(biblioteca, criar):
    xbmcaddon.SETTINGS['unknown_bucket'] = False
    criar(biblioteca['Downloads'], 'coisa/bagunca total.mkv')
    assert destinos(biblioteca) == {'bagunca total.mkv': None}


def test_legendas_vao_junto(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Show.S01E01.mkv', 'Show.S01E01.srt',
          'Show.S01E01.pt-BR.srt', 'Show.S01E01.nfo', 'Outro.S01E01.srt')
    it = itens(biblioteca)['Show.S01E01.mkv']
    assert sorted(sufixo for _origem, sufixo in it.legendas) == ['.pt-BR.srt', '.srt']


@pytest.mark.parametrize('nome', ['Show.S01E01.mkv.crdownload', 'Show.S01E01.mkv.part',
                                  'Show.S01E01.sample.mkv', 'Show.S01E01.txt'])
def test_ignora_download_pela_metade_sample_e_nao_video(biblioteca, criar, nome):
    criar(biblioteca['Downloads'], nome)
    assert O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes'])) == []


def test_profundidade_maxima(biblioteca, criar):
    criar(biblioteca['Downloads'], 'a/b/c/d/Show S01E01.mkv', 'a/b/c/d/e/f/Show S01E02.mkv')
    assert list(destinos(biblioteca)) == ['Show S01E01.mkv']


def test_reaproveita_pasta_existente_da_serie(biblioteca, criar):
    (biblioteca['Series'] / 'A Lenda de Korra').mkdir()
    criar(biblioteca['Downloads'], 'a lenda de korra S02E01.mkv')
    assert destinos(biblioteca) == {
        'a lenda de korra S02E01.mkv':
            'Series/A Lenda de Korra/Season 02/A Lenda de Korra S02E01.mkv'}


def test_nunca_sobrescreve_o_que_ja_existe(biblioteca, criar):
    criar(biblioteca['Series'], 'Show/Season 01/Show S01E01.mkv')
    criar(biblioteca['Downloads'], 'Show S01E01.mkv')
    assert destinos(biblioteca) == {'Show S01E01.mkv': None}


def test_dois_arquivos_para_o_mesmo_destino(biblioteca, criar):
    criar(biblioteca['Downloads'], 'a/Show S01E01.mkv', 'b/Show S01E01.mkv')
    grupos = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                           str(biblioteca['Filmes']))
    destinos_validos = [it.destino for g in grupos for it in g.itens if it.destino]
    assert len(destinos_validos) == 1


def test_livro_razao_nao_reorganiza(biblioteca, criar):
    (video,) = criar(biblioteca['Downloads'], 'Show S01E01.mkv')
    O.ledger_add([(str(video), str(biblioteca['Series'] / 'x.mkv'))], 'link')
    assert destinos(biblioteca) == {'Show S01E01.mkv': None}


def test_downloads_dentro_da_biblioteca_e_recusado(biblioteca, criar):
    dentro = biblioteca['Series'] / 'Downloads'
    criar(dentro, 'Show S01E01.mkv')
    assert O.plan_groups(str(dentro), str(biblioteca['Series']), str(biblioteca['Filmes'])) == []


def test_grupos_e_confianca(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Show S01E01.mkv', 'Show/02.mkv', 'Filme 2019.mkv')
    grupos = {g.titulo: g for g in O.plan_groups(
        str(biblioteca['Downloads']), str(biblioteca['Series']), str(biblioteca['Filmes']))}
    assert grupos['Show'].tipo == 'serie'
    # vale a pista mais fraca: 'nome da pasta' (0.6) derruba 'nome do arquivo' (1.0)
    assert grupos['Show'].confianca == 0.6
    assert grupos['Filme'].tipo == 'filme'
    assert grupos['Show'].rotulo() == '2 ep'


def test_plan_folder_formato_antigo(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Show S01E01.mkv')
    ((origem, destino),) = O.plan_folder(str(biblioteca['Downloads']),
                                         str(biblioteca['Series']), str(biblioteca['Filmes']))
    assert origem.endswith('Show S01E01.mkv')
    assert destino.endswith(os.path.join('Show', 'Season 01', 'Show S01E01.mkv'))


def test_recalcular_apos_corrigir_titulo(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Shw S01E01.mkv')
    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']))
    g.titulo = 'Show Certo'
    O.recalcular(g, str(biblioteca['Series']), str(biblioteca['Filmes']))
    assert g.itens[0].destino.endswith(
        os.path.join('Show Certo', 'Season 01', 'Show Certo S01E01.mkv'))


def test_pesquisa_melhora_o_titulo(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Shingeki no Kyojin S01E01.mkv')
    grupos = O.plan_groups(
        str(biblioteca['Downloads']), str(biblioteca['Series']), str(biblioteca['Filmes']),
        resolver=lambda g: {'titulo': 'Attack on Titan', 'ano': '2013', 'fonte': 'anilist',
                            'confianca': 0.95})
    (g,) = grupos
    assert g.fonte == 'anilist' and g.confianca == 1.0
    assert 'Attack on Titan S01E01.mkv' in g.itens[0].destino


def test_pesquisa_que_falha_nao_derruba_o_plano(biblioteca, criar):
    criar(biblioteca['Downloads'], 'Show S01E01.mkv')

    def quebra(_g):
        raise RuntimeError('sem rede')

    (g,) = O.plan_groups(str(biblioteca['Downloads']), str(biblioteca['Series']),
                         str(biblioteca['Filmes']), resolver=quebra)
    assert g.titulo == 'Show' and g.itens[0].destino


# ---------------------------------------------------------------- arrumar a biblioteca
def test_plan_tidy_poe_episodio_solto_na_temporada(biblioteca, criar):
    serie = biblioteca['Series']
    criar(serie, 'Madoka/Madoka S01E01.mkv', 'Madoka/Season 01/Madoka S01E02.mkv',
          'Madoka/bagunca ep x.mkv')
    planos = O.plan_tidy(str(serie))
    rel = [(os.path.relpath(a, serie), os.path.relpath(b, serie)) for a, b in planos]
    assert rel == [(os.path.join('Madoka', 'Madoka S01E01.mkv'),
                    os.path.join('Madoka', 'Season 01', 'Madoka S01E01.mkv'))]


def test_plan_tidy_numero_dentro_da_temporada(biblioteca, criar):
    serie = biblioteca['Series']
    criar(serie, 'Korra/Season 02/03.mkv')
    ((_, dst),) = O.plan_tidy(str(serie))
    assert dst.endswith(os.path.join('Korra', 'Season 02', 'Korra S02E03.mkv'))


# ---------------------------------------------------------------- vigia e resumo
def test_folder_signature_muda_quando_o_download_cresce(biblioteca, criar):
    (arq,) = criar(biblioteca['Downloads'], 'Show S01E01.mkv', conteudo=b'a')
    antes = O.folder_signature(str(biblioteca['Downloads']))
    arq.write_bytes(b'a' * 10)
    depois = O.folder_signature(str(biblioteca['Downloads']))
    assert antes[0] == depois[0] == 1
    assert depois[1] > antes[1]


def test_folder_signature_pasta_inexistente():
    assert O.folder_signature(os.path.join('nao', 'existe', 'mesmo')) is None


def test_resumo_agrupa_por_serie_e_temporada(biblioteca):
    s, f = str(biblioteca['Series']), str(biblioteca['Filmes'])
    planos = [('a', os.path.join(s, 'Korra', 'Season 01', 'x.mkv')),
              ('b', os.path.join(s, 'Korra', 'Season 01', 'y.mkv')),
              ('c', os.path.join(s, 'Korra', 'Season 02', 'z.mkv')),
              ('d', os.path.join(f, 'Filme (2019)', 'Filme (2019).mkv'))]
    assert O.resumo(planos, s, f) == [
        '[B]Filme (2019)[/B]:  1 vídeo(s)',
        '[B]Korra  ›  Temporada 1[/B]:  2 vídeo(s)',
        '[B]Korra  ›  Temporada 2[/B]:  1 vídeo(s)',
    ]


def test_solto_no_downloads_nao_vira_extra_da_serie_vizinha(biblioteca, criar):
    # Episódios de uma série soltos na raiz do Downloads não fazem do Downloads a
    # "pasta da série": um vídeo qualquer ao lado deles não pode sumir como extra.
    criar(biblioteca['Downloads'], 'Korra.S04E01.mkv', 'Korra.S04E02.mkv',
          'Desenho Antigo sem numero.mp4')
    it = itens(biblioteca)['Desenho Antigo sem numero.mp4']
    assert it.tipo != 'extra'
    assert it.destino is not None


@pytest.mark.parametrize('base, ano', [
    ("Max Fleischer's Superman (1941; HD)", '1941'),
    ('Filme Antigo (1942, restaurado)', '1942'),
])
def test_ano_seguido_de_pontuacao(base, ano):
    assert O.movie_title(base)[1] == ano


# ---------------------------------------------------------------- adicionar uma pasta
def test_pasta_valida_aceita_pasta_qualquer(biblioteca, tmp_path):
    outra = tmp_path / 'Pendrive' / 'Animes'
    outra.mkdir(parents=True)
    assert O.pasta_valida(str(outra), str(biblioteca['Series']), str(biblioteca['Filmes'])) is None


def test_pasta_valida_aceita_o_downloads(biblioteca):
    assert O.pasta_valida(str(biblioteca['Downloads']), str(biblioteca['Series']),
                          str(biblioteca['Filmes'])) is None


@pytest.mark.parametrize('rel', ['Series', 'Series/Korra', 'Filmes/Algum Filme (2020)'])
def test_pasta_valida_recusa_pasta_da_biblioteca(biblioteca, rel):
    raiz = biblioteca['Series'].parent
    pasta = raiz.joinpath(*rel.split('/'))
    pasta.mkdir(parents=True, exist_ok=True)
    motivo = O.pasta_valida(str(pasta), str(biblioteca['Series']), str(biblioteca['Filmes']))
    assert motivo and 'já é da biblioteca' in motivo


def test_pasta_valida_recusa_pasta_que_contem_a_biblioteca(biblioteca):
    # escolher C:\Kodi (ou o disco inteiro) organizaria a própria biblioteca
    raiz = biblioteca['Series'].parent
    motivo = O.pasta_valida(str(raiz), str(biblioteca['Series']), str(biblioteca['Filmes']))
    assert motivo and 'dentro dela' in motivo


def test_pasta_valida_recusa_pasta_que_sumiu(biblioteca, tmp_path):
    motivo = O.pasta_valida(str(tmp_path / 'nao-existe'), str(biblioteca['Series']),
                            str(biblioteca['Filmes']))
    assert motivo and 'não existe' in motivo


def test_pasta_valida_recusa_vazio(biblioteca):
    assert O.pasta_valida('', str(biblioteca['Series']), str(biblioteca['Filmes']))


def test_plano_de_pasta_escolhida_fora_do_downloads(biblioteca, criar, tmp_path):
    # a pasta escolhida vira a raiz: o nome dela diz a série quando o arquivo não diz
    pendrive = tmp_path / 'Pendrive'
    criar(pendrive, 'Naruto/01.mkv', 'Naruto/02.mkv')
    grupos = O.plan_groups(str(pendrive), str(biblioteca['Series']), str(biblioteca['Filmes']))
    destinos = sorted(os.path.basename(it.destino) for g in grupos for it in g.itens)
    assert destinos == ['Naruto S01E01.mkv', 'Naruto S01E02.mkv']


def test_serie_que_ja_existe_recebe_so_a_continuacao(biblioteca, criar, tmp_path):
    # Korra já tem o episódio 1 no catálogo; a pasta nova traz o 1 e o 2: só o 2 entra,
    # e na mesma pasta da série (mesmo com maiúscula/acento diferentes no nome)
    criar(biblioteca['Series'], 'A Lenda de Korra/Season 01/A Lenda de Korra S01E01.mkv')
    pendrive = tmp_path / 'Pendrive'
    criar(pendrive, 'a.lenda.de.korra.S01E01.mkv', 'a.lenda.de.korra.S01E02.mkv')
    grupos = O.plan_groups(str(pendrive), str(biblioteca['Series']), str(biblioteca['Filmes']))
    vai = [it.destino for g in grupos for it in g.itens if it.destino]
    assert len(vai) == 1
    assert vai[0].endswith(os.path.join('A Lenda de Korra', 'Season 01',
                                        'A Lenda de Korra S01E02.mkv'))
    assert O.continuacao(str(biblioteca['Series']), 'a lenda de korra') == ('A Lenda de Korra', 1)


def test_continuacao_de_serie_nova_e_none(biblioteca):
    assert O.continuacao(str(biblioteca['Series']), 'Frieren') is None


# ---------------------------------------------------------------- não adicionar (dispensados)
def _plano_nomes(pasta, biblioteca):
    grupos = O.plan_groups(str(pasta), str(biblioteca['Series']), str(biblioteca['Filmes']))
    return sorted(it.nome for g in grupos for it in g.itens)


def test_dispensado_nao_volta_no_plano(biblioteca, criar):
    a, b = criar(biblioteca['Downloads'], 'Korra.S01E01.mkv', 'feature-floors.mp4')
    O.ledger_dispensar([str(b)])
    assert _plano_nomes(biblioteca['Downloads'], biblioteca) == ['Korra.S01E01.mkv']


def test_dispensado_que_mudou_de_tamanho_volta(biblioteca, criar):
    (v,) = criar(biblioteca['Downloads'], 'feature-floors.mp4')
    O.ledger_dispensar([str(v)])
    v.write_bytes(b'baixado de novo, outro arquivo')
    assert _plano_nomes(biblioteca['Downloads'], biblioteca) == ['feature-floors.mp4']


def test_trazer_dispensado_de_volta(biblioteca, criar):
    (v,) = criar(biblioteca['Downloads'], 'feature-floors.mp4')
    O.ledger_dispensar([str(v)])
    lista = O.ledger_dispensados()
    assert [d['src'] for d in lista.values()] == [str(v)]
    O.ledger_esquecer_dispensa(list(lista))
    assert O.ledger_dispensados() == {}
    assert _plano_nomes(biblioteca['Downloads'], biblioteca) == ['feature-floors.mp4']


def test_livro_razao_antigo_sem_dispensados_continua_funcionando(biblioteca, criar):
    (v,) = criar(biblioteca['Downloads'], 'Korra.S01E01.mkv')
    with open(O.LEDGER_FILE, 'w', encoding='utf-8') as fh:
        fh.write('{"feitos": {}}')
    assert O.ledger_dispensados() == {}
    assert _plano_nomes(biblioteca['Downloads'], biblioteca) == ['Korra.S01E01.mkv']
    O.ledger_dispensar([str(v)])
    assert 'feitos' in O.ledger_load()


def test_podar_tira_dispensado_que_sumiu(biblioteca, criar):
    (v,) = criar(biblioteca['Downloads'], 'feature-floors.mp4')
    O.ledger_dispensar([str(v)])
    v.unlink()
    O.ledger_podar()
    assert O.ledger_dispensados() == {}


def test_quantos_dispensados_na_pasta(biblioteca, criar, tmp_path):
    a, b = criar(biblioteca['Downloads'], 'x/feature-floors.mp4', 'y/outro.mp4')
    O.ledger_dispensar([str(a)])
    assert O.dispensados_em(str(biblioteca['Downloads'])) == 1
    assert O.dispensados_em(str(biblioteca['Downloads'] / 'y')) == 0


# --- trava: o organizador automático espera enquanto a pessoa está numa tela de organizar
def test_organiza_sozinho_so_quando_ninguem_esta_mexendo():
    assert O.deve_organizar_sozinho(tocando=False, varrendo=False, ocupado=False)


def test_nao_organiza_sozinho_tocando_varrendo_ou_com_tela_aberta():
    assert not O.deve_organizar_sozinho(tocando=True, varrendo=False, ocupado=False)
    assert not O.deve_organizar_sozinho(tocando=False, varrendo=True, ocupado=False)
    assert not O.deve_organizar_sozinho(tocando=False, varrendo=False, ocupado=True)


# --- fansub com espaço: '[ AWH ] Bakemonogatari 02v2 [BD][35F0CABD]'
@pytest.mark.parametrize('nome, esperado', [
    ('[ AWH ] Bakemonogatari 02v2 [BD][35F0CABD]', ('Bakemonogatari', None, 2)),
    ('[ AWH ] Bakemonogatari 15 [BD][E14E60A3]', ('Bakemonogatari', None, 15)),
    ('[Grupo] Mob Psycho 100 12 [1080p]', ('Mob Psycho 100', None, 12)),
    ('[SubsPlease] Frieren 101', ('Frieren', None, 101)),
])
def test_fansub_com_espaco_antes_do_numero(nome, esperado):
    assert O.parse_filename(nome) == esperado


@pytest.mark.parametrize('nome', [
    'Oceans 11 [1080p]',                       # sem [grupo] no começo: não é fansub
    '[YTS] Oceans 11 (2001) [1080p]',          # tem ano: é filme
    '[Grupo] Blade Runner 2049 [1080p]',       # 4 dígitos
    '[Grupo] Toy Story 3 [1080p]',             # 1 dígito
])
def test_fansub_com_espaco_nao_confunde_filme(nome):
    r = O.parse_filename(nome)
    assert r is None or r[2] not in (11, 2049, 3)


def test_dispensados_chaves_em_traz_de_volta_so_os_da_pasta(biblioteca, criar):
    a, b = criar(biblioteca['Downloads'], 'Serie A/A S01E01.mkv', 'Outra/B S01E01.mkv')
    O.ledger_dispensar([str(a), str(b)])
    chaves = O.dispensados_chaves_em(str(biblioteca['Downloads'] / 'Serie A'))
    assert chaves == [O.ledger_chave(str(a))]
    O.ledger_esquecer_dispensa(chaves)
    assert O.dispensados_em(str(biblioteca['Downloads'] / 'Serie A')) == 0
    assert O.dispensados_em(str(biblioteca['Downloads'] / 'Outra')) == 1


def test_dispensado_continua_reconhecido_depois_de_mover_a_pasta(biblioteca, criar):
    (a,) = criar(biblioteca['Downloads'], 'velha/A S01E01.mkv')
    O.ledger_dispensar([str(a)])
    nova = biblioteca['Downloads'] / 'series' / 'velha'
    nova.parent.mkdir()
    os.rename(str(a.parent), str(nova))
    assert O.dispensados_em(str(biblioteca['Downloads'] / 'series')) == 1
    assert O.dispensados_chaves_em(str(nova)) == [O.ledger_chave(str(nova / 'A S01E01.mkv'))]


def test_situacao_da_pasta(biblioteca, criar):
    a, b, c = criar(biblioteca['Downloads'], 'P/A S01E01.mkv', 'P/A S01E02.mkv',
                    'P/A S01E03.mkv')
    dados = O.ledger_load()
    dados.setdefault('feitos', {})[O.ledger_chave(str(a))] = {'src': str(a), 'dst': 'x'}
    O.ledger_save(dados)
    O.ledger_dispensar([str(b)])
    s = O.situacao_da_pasta(str(biblioteca['Downloads'] / 'P'))
    assert s == {'videos': 3, 'organizados': 1, 'dispensados': 1}


def test_sem_ajuste_o_padrao_e_copiar():
    """O Lucas preferiu cópia de verdade: a biblioteca fica independente do Downloads."""
    assert O.modo_atual() == 'copia'
