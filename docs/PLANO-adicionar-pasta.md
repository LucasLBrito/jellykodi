# Plano: "Adicionar uma pasta"

> Branch `feat/adicionar-pasta` · base `01e0b9d` (retrato "antes" para a conferência).
> Status: **concluído e testado no Ark (03/12/2026).** Além do plano, entraram durante os
> testes: "Corrigir título" que funciona com o não reconhecido (e leva junto a pasta e lembra
> a correção), fansub `[Grupo] Nome 02v2 [BD]`, "Ver de novo" para o que foi deixado de fora,
> aviso de "já organizados" e a tela inicial reduzida a *Adicionar uma pasta* e
> *Não adicionados*. Ver CHANGELOG e `docs/ARQUITETURA.md`.

## O que a pessoa vê

1. Na tela inicial, na fileira **Adicionar e organizar**, há um card novo: **Adicionar uma pasta**.
2. Ela escolhe uma pasta qualquer do PC (outro disco, pendrive, `Downloads\algo`...).
3. O Ark procura os vídeos, descobre se cada coisa é **série ou filme** e busca o título
   certo e a **capa** (AniList → TMDb, igual ao organizador de hoje).
4. Para **cada série/filme achado**, aparece um cartão:

   ```
   ┌───────────┐  Monogatari  ·  Série  ·  2009
   │           │  12 episódios · 4,1 GB
   │   CAPA    │  Vai para: C:\Kodi\Series\Monogatari\Season 01\
   │           │
   └───────────┘  Adicionar ao catálogo?
                  [ Adicionar ]  [ Não adicionar ]  [ Corrigir título ]  [ Ver arquivos ]
   ```

5. **Adicionar** → entra na fila; **Não adicionar** → fica onde está e o Ark não pergunta
   mais sobre esses arquivos. Nada é apagado.
6. No fim, um resumo ("2 para adicionar, 1 dispensado") e um único **Confirmar**.
   O Ark coloca tudo em `C:\Kodi\Series` / `C:\Kodi\Filmes` no **modo do ajuste atual**
   (atalho/hardlink; se for outro disco, copia sozinho), grava capa e sinopse, varre a
   biblioteca e atualiza as fileiras.

## Decisões (respondidas pelo Lucas em 03/12/2026)

| Pergunta | Escolha |
|---|---|
| Quando pedir a pasta | Só pelo botão na tela inicial (não pergunta ao abrir o Ark) |
| "Descartar" | Só não adicionar: arquivo fica onde está, nada é apagado, não pergunta de novo |
| Como levar os arquivos | O ajuste atual (`transfer_mode`: atalho, cópia ou mover) |

## O que já existe e será reaproveitado

| Peça | Onde | Já faz |
|---|---|---|
| Escolher pasta | `plugin.py: _pick()` | Navegador de pastas do Kodi + aviso do OneDrive |
| Planejar | `jk_organize.plan_groups(root, ...)` | Já aceita **qualquer** pasta como raiz |
| Título e capa | `plugin.py: _identificar()` + `jk_lookup.resolver()` | AniList/TMDb/IA local, devolve `poster` |
| Aplicar | `plugin.py: _aplicar_grupos()` | Atalho/cópia/mover, `.nfo` + capa, varredura, fileiras |
| Outro disco | `jk_organize._par_de_volumes()` | Hardlink entre discos vira cópia |
| Corrigir título | `jk_browser._buscar()/_escolher()` | Pesquisa manual com lista de candidatos |

Ou seja: o trabalho novo é **a entrada (botão + rota)**, **o cartão um-por-um** e
**lembrar o que foi dispensado**. O resto é ligar peças prontas.

## Passos (do menos arriscado para o mais arriscado)

### Passo 1 — Rota `add_folder` em `plugin.py` (risco baixo)
- `add_folder()`: `_pick('Escolha a pasta com os vídeos', '')` → valida → `plan_groups(pasta)`
  → `_identificar()` → abre o cartão (passo 3) → `_aplicar_grupos()` só com os aceitos.
- Validações, cada uma com mensagem simples:
  - pasta **dentro de** `C:\Kodi\Series` ou `Filmes` (usar `O._aninhado`) → "Essa pasta já é
    da biblioteca";
  - nenhum vídeo → "Não achei vídeos nessa pasta";
  - tudo já organizado (livro-razão) → "Tudo dessa pasta já está no catálogo".
- **Não** chamar `endOfDirectory` (regra do `jk_browser`: travaria a navegação).
- Registrar em `ROUTES`.
- Testes: funções puras de validação (`pasta_valida(pasta, series, filmes) -> motivo|None`)
  em `tests/test_organize.py`.

### Passo 2 — Card na tela inicial (risco baixo)
- `skin.ark/xml/Home.xml`, fileira "Adicionar e organizar": item **Adicionar uma pasta**,
  `label2` "Escolha uma pasta e veja o que tem", ícone `jk/ic_folder.png`,
  `RunPlugin(plugin://plugin.video.ark/?action=add_folder)`.
- Atualizar o texto de `show_help()` e o README ("Jeito por pasta").
- Teste: `tests/test_xml.py` já valida que o XML continua bem formado.

### Passo 3 — Cartão um-por-um `jk_adicionar.py` (risco baixo, código novo)
- `WindowXMLDialog` novo + `resources/skins/default/1080i/script-ark-adicionar.xml`
  (copiar moldura e cores de `script-ark-organizar.xml`).
- Mostra: capa (`g.meta['poster']`, ou a capa local, ou ícone de pasta), título, tipo,
  ano, nº de episódios, tamanho, destino, e de onde veio o título (`FONTES`).
- Botões: Adicionar · Não adicionar · Corrigir título (reusar `_buscar/_escolher` — mover
  para uma função comum em vez de duplicar) · Ver arquivos · Voltar (desfaz a última escolha).
- **B/Voltar no primeiro cartão = cancelar tudo**, sem mexer em nada.
- Grupo `desconhecido` (sem pista): o cartão mostra "Não reconheci" e só oferece
  Corrigir título ou Não adicionar.
- A lógica de decisão fica numa classe pura (`Fila`: atual, aceitar, dispensar, voltar,
  resumo) testável sem Kodi → `tests/test_adicionar.py`.
- Cuidado já registrado nas notas: **não usar `multiselect`** (a skin não desenha o visto).

### Passo 4 — Lembrar o que foi dispensado (risco médio)
- No livro-razão (`organizados.json`), chave nova `dispensados: {chave_do_arquivo: data}`
  usando a mesma `ledger_chave()` (caminho + tamanho), funções `ledger_dispensar()` e
  `ledger_esquecer_dispensa()`.
- `plan_groups()` passa a ignorar arquivos dispensados, como já ignora os `feitos`.
- **Isso também vale para o organizador automático** (bom: o Madoka repetido e o
  `feature-floors.mp4` param de aparecer como "2 para conferir" depois de dispensados).
- Saída de emergência: na tela **Organizar**, item de menu "Mostrar dispensados" para
  desfazer.
- Testes antes do código: dispensado não volta no plano; arquivo dispensado que **mudou de
  tamanho** (baixou de novo) volta; livro-razão antigo sem a chave continua funcionando.

### Passo 5 — Não brigar com o organizador automático (risco médio)
- Hoje não existe trava: se a pasta escolhida estiver dentro do `Downloads`, o serviço
  pode organizar os mesmos arquivos enquanto o cartão está aberto.
- Trava simples: `C.HOME.setProperty('ark_ocupado', '1')` ao abrir `add_folder` (e na tela
  Organizar), limpa no `finally`; `service.auto_organize()` sai cedo se ela estiver ligada.
- Teste: função pura `deve_organizar_sozinho(tocando, varrendo, ocupado)` no serviço.

## Impacto

| Item que muda | Quem depende dele | Risco | Teste que protege |
|---|---|---|---|
| `plugin.py`: rota nova `add_folder` | Só o card novo | Baixo | `pasta_valida()` + XML |
| `Home.xml`: card novo | Fileira "Adicionar e organizar" | Baixo | `test_xml.py` |
| `jk_adicionar.py` + XML do cartão (novos) | Só a rota nova | Baixo | `test_adicionar.py` (classe `Fila`) + `test_xml.py` |
| Corrigir título sai do `jk_browser` para função comum | Tela Organizar **e** o cartão | Médio | Teste da função comum; abrir a tela Organizar no Kodi |
| `jk_organize`: `dispensados` no livro-razão + filtro em `plan_groups` | Serviço automático, tela Organizar, rota nova | **Médio** (núcleo do organizador) | Testes novos em `test_organize.py` + os 265 atuais |
| `service.py`: respeitar `ark_ocupado` | Organizador automático | Médio | `deve_organizar_sozinho()` |

Nenhum item é "alto": o planejador e a aplicação (`apply_moves`) **não mudam**, só ganham
um filtro. Os passos 4 e 5 terminam com checkpoint com o Lucas antes de seguir.

## Conferência no fim
- `uv run pytest` + `ruff` (lembrete: no PC do Lucas o `.venv` é bloqueado pelo Controle de
  Aplicativo do Windows; usar `uv run --no-project --python <Python312> --with pytest`).
- Teste no Ark de verdade: pasta com série, pasta com filme, pasta mista, pasta em outro
  disco, pasta vazia, pasta dentro de `C:\Kodi\Series`, dispensar e escolher de novo,
  B no primeiro cartão.
- `graph-evolution` entre `01e0b9d` e o fim: não deve aparecer ligação nova do serviço com o
  cartão (o cartão **nunca** abre pelo `service.py`).
- Atualizar `CHANGELOG.md`, `README.md` e `docs/ARQUITETURA.md` (módulo `jk_adicionar`).

## Fora deste plano (para depois, se quiser)
- Perguntar "Quer adicionar uma pasta?" ao abrir o Ark.
- Arrastar e soltar pasta na janela do Kodi.
- Apagar/mandar para a Lixeira ao dispensar.
