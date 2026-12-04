---
name: video-estetico
description: Edita um vídeo de uso de produto (skincare, cabelo, banho, perfume, casa) com pegada estética e relaxante - cor quente e suave, zoom lento em cada cena, fusão nos cortes, poucos textos discretos com fonte serifada elegante - e gera uma trilha ORIGINAL sem direitos autorais (música ambiente suave, água caindo, pássaros). Use quando pedirem "vibe relaxante", "estético", "aesthetic", "spa", "ritual", "banho premium", "mostrando o uso do produto com poucas legendas" ou som de água/pássaros/música relax.
---

# Vídeo estético e relaxante

Criada por Maria Lima (@pormarialima). Responda curto, em português, faça o trabalho por ela e nunca peça para ela rodar comandos.

`SCRIPTS` = a pasta `scripts/` ao lado deste SKILL.md (caminho absoluto). No Claude do navegador: arquivos em `/mnt/user-data/uploads/`, entrega em `/mnt/user-data/outputs/`. Precisa da execução de código ligada (os scripts instalam scipy e ffmpeg se faltar).

## 1. Entender o vídeo
- `python SCRIPTS/estetico.py VIDEO --cortes` lista os tempos dos cortes.
- Extraia um quadro do meio de cada cena (com o ffmpeg de `SCRIPTS/ff.py`) e **leia os rótulos**: anote o nome exato de cada produto e em que cena ele aparece. Nunca chute o nome de um produto: se não der para ler, pergunte.
- Veja se algum produto é de outra marca (concorrente) e avise.

## 2. Textos (o básico, pouco texto)
Monte `textos.json` (formato no topo de `SCRIPTS/estetico.py`):
- `abertura`: o que ela pediu para o início (ex.: "banho premium" + "com [marca] · linha [linha]").
- `rotulos`: só o nome do produto (+ linha) quando cada um aparece pela primeira vez, por ~2 s.
- `final`: marca/linha + uma frase curta. Se inventar um slogan, avise que é sugestão e que, se a marca tiver o dela, troca.
- Sem emoji. Sem promessas ("cura", "elimina") que o briefing não permite.

## 3. Trilha original (sem direitos autorais)
`python SCRIPTS/trilha.py DURACAO trilha.wav --agua INICIO-FIM` (água só durante as cenas de banho; `--sem-agua`, `--sem-passaros` se ela não quiser). A música é sintetizada na hora: nunca use música ou som baixado sem licença.
Se o vídeo tiver fala importante, não troque o áudio: avise e entregue a trilha separada para ela mixar no editor.
Você não consegue ouvir: diga isso na entrega e ofereça versões (só música, sem pássaros) caso ela não goste.

## 4. Conferir (obrigatório)
`python SCRIPTS/estetico.py VIDEO textos.json --previa t1,t2,t3,t4` (um momento da abertura, dois rótulos e o final). Abra e confira legibilidade, se o texto não cobre o produto e se a cor ficou natural (pele sem ficar laranja).

## 5. Exportar e entregar
`python SCRIPTS/estetico.py VIDEO textos.json SAIDA.mp4 --trilha trilha.wav` (sem `--trilha` mantém o áudio original). Leva cerca de 7 a 8 s por segundo de vídeo: avise se o vídeo for longo.
Ajustes: em `textos.json`, `"zoom": 0` tira o zoom e `"fusao": 0` deixa os cortes secos.
Na entrega, liste os textos que entraram e os nomes dos produtos identificados.
