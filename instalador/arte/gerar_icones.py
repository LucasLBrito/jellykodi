"""Gera os ícones da skin.ark a partir dos UIcons (Flaticon, estilo rounded).

Uso: python gerar_icones.py <package/css do @flaticon/flaticon-uicons> <skin.ark/media> <prefixo>
O prefixo escolhe quais gerar ("" = todos, "osd/" = só o player). Ícones de até 96 px
saem com o dobro do tamanho: rode cada prefixo uma vez só a partir dos arquivos originais.
"""
import re, sys, os
from PIL import Image, ImageDraw, ImageFont
css, media = sys.argv[1], sys.argv[2]
def fonte(estilo):
    pasta = css
    f = [x for x in os.listdir(pasta) if x.startswith('uicons-%s-rounded' % estilo) and x.endswith('.woff')][0]
    txt = open(os.path.join(css, estilo, 'rounded.css'), encoding='utf-8').read()
    pref = {'regular': 'rr', 'solid': 'sr'}[estilo]
    mapa = {m.group(1): chr(int(m.group(2), 16)) for m in re.finditer(r'\.fi-%s-([a-z0-9-]+):before\{content:"\x5c([0-9a-f]+)"' % pref, txt)}
    return os.path.join(pasta, f), mapa
F = {e: fonte(e) for e in ('regular', 'solid')}
R, Sd = 'regular', 'solid'
OSD = 'osd/fullscreen/buttons/'
IC = 'icons/'
INF = 'icons/infodialogs/'
# arquivo: (glifo, estilo, fração do maior lado)
TROCAS = {
  OSD+'play.png': ('play', Sd, .52), OSD+'pause.png': ('pause', Sd, .52), OSD+'stop.png': ('stop', Sd, .46),
  OSD+'next.png': ('step-forward', Sd, .52), OSD+'previous.png': ('step-backward', Sd, .52),
  OSD+'forward.png': ('forward', Sd, .52), OSD+'rewind.png': ('rewind', Sd, .52),
  OSD+'bookmarks.png': ('bookmark', R, .52), OSD+'settings.png': ('settings', R, .52),
  OSD+'settings-subtitle.png': ('subtitles', R, .54), OSD+'playlist.png': ('list', R, .52),
  OSD+'repeat-all.png': ('arrows-repeat', R, .52), OSD+'repeat-one.png': ('arrows-repeat-1', R, .52),
  OSD+'repeat-off.png': ('arrows-repeat', R, .52), OSD+'random-on.png': ('shuffle', R, .52),
  OSD+'random-off.png': ('shuffle', R, .52), OSD+'information.png': ('info', R, .52),
  OSD+'home.png': ('home', R, .52),
  IC+'settings.png': ('settings', R, .92), IC+'power.png': ('power', R, .86), IC+'search.png': ('search', R, .92),
  IC+'favourites.png': ('heart', R, .92), IC+'back.png': ('angle-left', R, .80), IC+'menu.png': ('menu-burger', R, .92),
  INF+'play.png': ('play', Sd, .70), INF+'trailer.png': ('clapperboard-play', R, .84), INF+'info.png': ('info', R, .84),
  INF+'extras.png': ('films', R, .84), INF+'rating.png': ('star', R, .84), INF+'set.png': ('layers', R, .84),
  INF+'versions.png': ('copy', R, .84), INF+'update.png': ('refresh', R, .84), INF+'director.png': ('camera-movie', R, .84),
  INF+'cinema.png': ('popcorn', R, .84), INF+'image.png': ('picture', R, .84), INF+'choose_image.png': ('images', R, .84),
  INF+'similar.png': ('apps', R, .80), INF+'bell.png': ('bell', R, .84), INF+'configure.png': ('settings-sliders', R, .84),
  INF+'disable.png': ('ban', R, .84), INF+'install.png': ('download', R, .84), INF+'uninstall.png': ('trash', R, .84),
  INF+'launch.png': ('play-circle', R, .84),
  'jk/ic_folder.png': ('add-folder', R, .66), 'jk/ic_dispensados.png': ('eye-crossed', R, .66),
  'jk/ic_series.png': ('tv-retro', R, .66), 'jk/ic_filmes.png': ('film', R, .66),
  'jk/ic_organize.png': ('folder-tree', R, .66), 'jk/ic_refresh.png': ('refresh', R, .66),
  'jk/ic_help.png': ('interrogation', R, .66),
}
def desenhar(glifo, estilo, frac, w, h):
    arq, mapa = F[estilo]
    ch = mapa[glifo]
    alvo = frac * max(w, h)
    big = 1024
    fnt = ImageFont.truetype(arq, big)
    im = Image.new('L', (big * 2, big * 2), 0)
    ImageDraw.Draw(im).text((big // 2, big // 2), ch, font=fnt, fill=255)
    im = im.crop(im.getbbox())
    esc = alvo / max(im.size)
    im = im.resize((max(1, round(im.width * esc)), max(1, round(im.height * esc))), Image.LANCZOS)
    a = Image.new('L', (w, h), 0)
    a.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return Image.merge('LA', (Image.new('L', (w, h), 255), a))
for rel, (g, e, fr) in [t for t in TROCAS.items() if t[0].startswith(sys.argv[3])]:
    p = os.path.join(media, rel)
    if os.path.exists(p):
        w, h = Image.open(p).size
    else:
        w, h = 256, 256
    if max(w, h) <= 96:
        w, h = w * 2, h * 2
    modo = 'RGBA' if rel.startswith('jk/') else 'LA'
    img = desenhar(g, e, fr, w, h).convert(modo)
    img.save(p, optimize=True)
    print(rel, (w, h), g, e)
if sys.argv[3] in ('', 'osd/', OSD):          # botão desligado = o mesmo ícone, mais apagado
    for n in ('random-off.png', 'repeat-off.png'):
        p = os.path.join(media, OSD, n)
        l, a = Image.open(p).convert('LA').split()
        Image.merge('LA', (l, a.point(lambda v: int(v * .4)))).save(p, optimize=True)
