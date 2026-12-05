# Identidade visual: Trilha

<img src="../assets/logo.svg" width="96" alt="Símbolo do Trilha">

## Nome

**Trilha**, de *trilha sonora*. É curto, em português e fala de música e de estrada (o caminho da partida).
Na marca escrito sempre em minúsculas: **trilha**.

## Símbolo

Um equalizador de cinco barras num quadrado arredondado grafite. As barras sobem e descem como o perfil de uma trilha.

- Até 24 px, o ícone usa a versão de **3 barras**, que fica legível no tamanho da bandeja.
- Não aplique sombra, degradê ou contorno. Não mude a cor das barras.
- Margem livre ao redor: pelo menos ¼ da largura do símbolo.

| Arquivo | Uso |
|---|---|
| `assets/logo.svg` | símbolo (vetor) |
| `assets/logo-horizontal.svg` | símbolo + nome, para fundo escuro |
| `assets/logo-horizontal-escuro.svg` | símbolo + nome, para fundo claro |
| `assets/trilha.ico` | ícone do Windows (16 a 256 px) |
| `assets/icon-*.png`, `logo-512.png` | PNG em vários tamanhos |
| `assets/installer/*.bmp` | imagens do instalador (1x e 2x) |

Todos são gerados por `python tools/gerar_identidade.py`.

## Cores

| Nome | Hex | Uso |
|---|---|---|
| Noite | `#0A0D12` | fundo |
| Grafite | `#14171D` | janelas e cartões, fundo do símbolo |
| Linha | `#262B34` | bordas e separadores |
| Branco | `#F2F4F7` | texto principal |
| Cinza | `#9AA3B2` | texto secundário |
| **Laranja** | `#FF8A3D` | **única cor de destaque**: play, progresso, símbolo |
| Laranja claro | `#FFB27F` | texto em destaque sobre fundo laranja-escuro `#2B1D12` |

Regra: um único destaque laranja por área, para não chamar atenção durante o jogo.

## Tipografia

- **Marca:** Inter Display Bold (o logotipo é convertido em curvas e não depende da fonte instalada).
- **App:** Segoe UI, a fonte nativa do Windows. Tempos e atalhos em Consolas.

## Tom

Direto e curto, em português do Brasil, com "você". Exemplos: "Tocando agora", "Salva em Curtidas", "Nova versão disponível".
