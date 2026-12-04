---
name: legenda-padrao
description: Legenda um vídeo vertical (UGC, reels, stories) no padrão de legenda delicada - uma linha fina sublinhada em cima e uma linha em negrito embaixo, com cada palavra entrando no tempo da fala - e entrega o MP4 legendado e o arquivo .srt. Corrige a transcrição automática (nome do produto, da marca, ortografia). Use quando a pessoa mandar um vídeo e pedir legenda, legendar, "coloca legenda", "legenda no meu padrão" ou pedir o .srt.
---

# Legenda no padrão (linha fina + negrito)

Criada por Maria Lima (@pormarialima). Quem usa normalmente não é técnica: responda curto, em português, faça o trabalho por ela e nunca peça para ela rodar comandos.

`SCRIPTS` = a pasta `scripts/` ao lado deste SKILL.md (use o caminho absoluto). No Claude do navegador, o vídeo que ela manda fica em `/mnt/user-data/uploads/` e o que você entregar deve ir para `/mnt/user-data/outputs/`.

## 1. Preparar (no começo de cada conversa)
Precisa da execução de código ligada. Os scripts instalam sozinhos o que faltar (ffmpeg via `imageio-ffmpeg`, `faster-whisper`). Se a instalação falhar por falta de internet, avise que é preciso liberar o acesso à internet do código nas configurações.

## 2. Transcrever
`python SCRIPTS/transcrever.py VIDEO palavras.json` (padrão: modelo `small`; use `--modelo medium` se o áudio estiver ruim).
Leia as frases e os tempos de cada palavra. **Corrija o que a transcrição errou**: nome do produto, nome da marca, cupom, gírias. Na dúvida sobre como se escreve uma marca, pergunte uma vez antes de seguir.

## 3. Montar o roteiro.json
Divida a fala em blocos curtos (1 a 3 s cada, sem cortar uma ideia no meio):
- `fina`: o começo da frase (vai em cima, fino e sublinhado).
- `negrito`: as 1 a 5 palavras mais importantes do fim da frase, cada uma com o **tempo de início dela** na transcrição (entram uma a uma).
- A palavra em destaque **não se repete** na linha fina.
- `ini` = um pouco antes da primeira palavra do bloco; `fim` = logo antes do próximo bloco. Blocos não se sobrepõem.
- `legenda_y`: 1400 é o padrão. Se a pessoa segura o produto na altura do peito, teste 1440 a 1480. Não passe de 1500 (o Instagram cobre a parte de baixo).
- `cor`: a cor da marca do vídeo, em hexadecimal (usada só se você colocar outros elementos).

Formato completo e exemplos de outros elementos estão no topo de `SCRIPTS/camadas.py`. Sem emoji nos textos (a fonte não desenha emoji).

## 4. Conferir com os próprios olhos (obrigatório)
`python SCRIPTS/camadas.py VIDEO roteiro.json --previa 2,8,15` gera `*_previa.jpg`. Abra e confira:
- a legenda não cobre a boca nem o rótulo do produto;
- dá para ler no celular (contraste, tamanho);
- nenhuma linha passa da borda.
Corrija e confira de novo se precisar.

## 5. Exportar e entregar
`python SCRIPTS/camadas.py VIDEO roteiro.json SAIDA.mp4` → gera o MP4 legendado (áudio original intacto) e o `SAIDA.srt`.
Leva cerca de 2 segundos por segundo de vídeo. Entregue os dois arquivos e liste, em uma linha, o que você corrigiu na transcrição.

## Regras do padrão
- Legenda pequena e harmônica: nada de legenda gigante ou colorida.
- Sem pop, clique ou whoosh: esta skill não coloca som.
- Em publi, não coloque o @ da criadora no vídeo.
- Sempre que possível, legende o vídeo **bruto** (sem legenda queimada) para não ficar legenda em cima de legenda.
