---
name: produto-por-tras
description: Recorta a pessoa do fundo do vídeo e coloca atrás dela outra coisa - gravação de tela (site, loja online, app, oferta), imagem do produto, print ou cenário - como se ela estivesse na frente de um telão, com contorno branco fino e sombra suave. Use quando pedirem "coloca a gravação de tela atrás de mim", "eu na frente do site", "fundo trocado", "green screen", "tela atrás", "recorta meu fundo".
---

# Pessoa na frente da tela (fundo atrás)

Criada por Maria Lima (@pormarialima). Responda curto, em português, faça o trabalho por ela e nunca peça para ela rodar comandos.

`SCRIPTS` = a pasta `scripts/` ao lado deste SKILL.md (caminho absoluto). No Claude do navegador: arquivos em `/mnt/user-data/uploads/`, entrega em `/mnt/user-data/outputs/`. Precisa da execução de código ligada **e** do acesso à internet do código (instala o MediaPipe; o modo preciso baixa um modelo de ~220 MB).

## 1. Separar o trecho
Se o fundo é só para uma parte do vídeo, corte esse trecho do vídeo da pessoa primeiro (ffmpeg via `SCRIPTS/ff.py`, mesmo corte para vídeo e áudio) e depois junte de volta. Dois takes seguidos podem ser unidos antes (skill corte-de-pausas).

## 2. Escolher o modo
- **Rápido (padrão)**: bom para pessoa falando sem objeto na mão. ~11 s por segundo de vídeo.
- **`--preciso`**: use quando ela **segura o produto** (o modo rápido apaga parte do produto). Bem mais lento: um vídeo de 15 s pode levar uns 20 minutos. Avise antes de começar.
Se o ambiente tiver pouca memória e o processo for interrompido, rode de novo em trechos menores.

## 3. Conferir antes (obrigatório)
`python SCRIPTS/por_tras.py PESSOA FUNDO --previa 1,5,9 [--preciso]`. Abra a imagem:
- a pessoa e o produto inteiros, sem buracos no cabelo/mãos;
- o que importa do fundo (preço, nome do produto, botão) aparece acima ou ao lado da pessoa;
- se a legenda vai ficar embaixo, use `--subir 120`; se o fundo some demais, diminua `--escala` (ex.: 0.68).

## 4. Exportar e entregar
`python SCRIPTS/por_tras.py PESSOA FUNDO SAIDA.mp4 [--escala 0.74] [--subir 0] [--preciso]`
- O fundo de vídeo é esticado/encolhido no tempo para durar o mesmo que a fala (rolagem mais lenta ou mais rápida).
- O áudio é o do vídeo da pessoa.
Depois, se ela quiser, aplique legenda e cards por cima (skills legenda-padrao / cards-de-briefing).
Na entrega, diga qual modo usou e, se a gravação de tela mostra outras marcas ou preços que podem mudar, avise.
