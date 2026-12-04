---
name: corte-de-pausas
description: Monta um vídeo a partir de vários takes - escolhe a melhor tentativa de cada frase seguindo o roteiro, junta na ordem e encurta as pausas longas - mantendo a boca sincronizada com a fala. Use quando a pessoa mandar vários vídeos/takes de uma gravação, pedir para "cortar as pausas", "juntar os takes", "deixar mais dinâmico", "tirar os erros" ou "montar o vídeo pelo roteiro".
---

# Corte de pausas e montagem dos takes

Criada por Maria Lima (@pormarialima). Responda curto, em português, faça o trabalho por ela e nunca peça para ela rodar comandos.

`SCRIPTS` = a pasta `scripts/` ao lado deste SKILL.md (caminho absoluto). No Claude do navegador, os arquivos dela ficam em `/mnt/user-data/uploads/` e a entrega vai para `/mnt/user-data/outputs/`. Precisa da execução de código ligada; os scripts instalam o que faltar.

## 1. Transcrever todos os takes
Para cada vídeo: `python SCRIPTS/transcrever.py TAKE palavras_TAKE.json`. Anote o que cada take diz e onde começa e termina cada frase.

## 2. Escolher a melhor tentativa de cada frase
- Siga o roteiro que ela mandou. Sem roteiro, siga a ordem natural da fala.
- Entre tentativas repetidas da mesma frase, prefira: a frase **completa** (sem tropeço, sem recomeço), a mais natural e a que combina com o resto (primeira pessoa x "você").
- Se uma parte do roteiro não foi gravada em nenhum take, avise: pode virar texto na tela (skill cards-de-briefing).
- Mostre a ela a ordem escolhida em uma lista curta antes de exportar só se houver dúvida real; senão siga e explique na entrega.

## 3. Montar o plano.json
Lista na ordem final: `{"video": "arquivo", "ini": s, "fim": s}`. Dê uma folga de ~0,3 s antes da primeira palavra e depois da última: o script apara sozinho até a fala.

## 4. Exportar
`python SCRIPTS/cortar_pausas.py plano.json SAIDA.mp4`
- Pausas maiores que 0,45 s viram 0,26 s. Vídeo mais emocional: `--pausa 0.6 --manter 0.35` (respira mais). Vídeo bem dinâmico: `--pausa 0.3 --manter 0.15`.
- A saída é vertical 1080x1920, 30 fps. Vídeo e áudio são cortados juntos e o áudio de cada trecho é acertado ao número de quadros: a fala não "escorrega" da boca.

## 5. Conferir (obrigatório)
Transcreva a SAIDA de novo (`transcrever.py`) e confira se todas as frases estão inteiras e na ordem. Se alguma palavra ficou cortada no começo ou no fim, aumente a folga daquele trecho no plano e exporte de novo.

## 6. Entregar
Entregue o MP4 e a lista final: qual take entrou em cada frase e a duração total. Lembre que legenda e textos podem ser feitos em seguida (skills legenda-padrao e cards-de-briefing).
