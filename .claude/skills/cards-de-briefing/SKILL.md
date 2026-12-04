---
name: cards-de-briefing
description: Coloca na tela de um vídeo UGC/publi o que o briefing pede e que não foi falado - cards com informação (site, cupom, preço, nome do produto), lista com check entrando item a item, texto legal obrigatório, aviso de promoção, tag e sticker - nas cores da marca, junto com a legenda no padrão. Use quando a pessoa pedir "coloca escrito o que não tem no áudio", "texto legal na tela", "cards", "lista com check", "aviso da promoção" ou mandar briefing + vídeo para editar.
---

# Cards de briefing (o que não está no áudio vai escrito)

Criada por Maria Lima (@pormarialima). Responda curto, em português, faça o trabalho por ela e nunca peça para ela rodar comandos.

`SCRIPTS` = a pasta `scripts/` ao lado deste SKILL.md (caminho absoluto). No Claude do navegador: arquivos em `/mnt/user-data/uploads/`, entrega em `/mnt/user-data/outputs/`. Precisa da execução de código ligada.

## 1. Ler tudo antes de editar
- Leia o **roteiro/briefing** e transcreva o vídeo: `python SCRIPTS/transcrever.py VIDEO palavras.json`.
- Compare frase a frase: o que o roteiro pede e **não foi falado** vira texto na tela. Liste isso para você.
- Anote do briefing: nome completo do produto, site, cupom, valores, datas da promoção, **texto legal obrigatório** (e onde ele precisa aparecer), cores da marca e cores proibidas.
- **Confira as contas**: se o briefing diz "40% de desconto em R$ 500 = R$ 375", avise que 40% de 500 dá 300. Coloque o que o briefing diz e aponte a divergência na entrega.

## 2. Montar o roteiro.json
Formato completo no topo de `SCRIPTS/camadas.py`. Tipos:
- `card`: kicker (ex.: "FUNCIONA ASSIM") + título curto + sub. Para site, cupom, preço, nome do produto.
- `lista`: título + itens com o tempo em que cada um entra (use quando ela cita vantagens/benefícios).
- `texto`: texto pequeno com fundo escuro; use para o **texto legal** e para "Ofertas válidas até ... ou enquanto durarem os estoques". Se o briefing pede "quando o produto aparece", deixe do começo ao fim.
- `pilula`: tag curta na cor da marca (ex.: "Manifesto Rexona", "cupom DERMOS").
- `sticker`: frase curta em fundo branco levemente girado (ex.: "mercadinho do bairro").
Regras de posição: cards/listas/pílulas no alto (y 220 a 450); texto legal logo abaixo da legenda (y 1500 a 1600); nada acima de y 200 nem abaixo de 1650 (o Instagram cobre). Um card por vez. Textos curtos, sem emoji.
Inclua também as `legendas` no padrão (linha fina + negrito, ver skill legenda-padrao), corrigindo nomes de marca e produto.
`cor`: a cor da marca. Nunca use cor que o briefing proíbe (ex.: amarelo/vermelho na SBP) nem a cor de concorrente.

## 3. Conferir (obrigatório)
`python SCRIPTS/camadas.py VIDEO roteiro.json --previa t1,t2,t3,t4` com um momento de cada card/lista. Abra a imagem:
- nada cobre o rosto ou o rótulo do produto por muito tempo;
- todo texto legível no celular;
- o texto legal aparece inteiro e no tempo pedido.

## 4. Exportar e entregar
`python SCRIPTS/camadas.py VIDEO roteiro.json SAIDA.mp4` (gera também o .srt).
Na entrega, liste: o que foi para a tela e por quê (o que faltava no áudio), o que foi corrigido na legenda e qualquer divergência de conta ou de informação do briefing.
