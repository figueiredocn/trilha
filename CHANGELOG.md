# Novidades do Trilha

## 0.3.0

- Troca rápida de música: a próxima da fila, da playlist ou do rádio já fica preparada enquanto a atual toca. A espera entre músicas cai para menos de 1 segundo.
- Músicas de até 15 minutos são baixadas antes nos últimos 45 segundos da anterior, para tocar na hora mesmo se a internet oscilar.
- Rádio sem pausa: as músicas parecidas são buscadas antes da fila acabar.
- Tudo vem ligado e pode ser desligado em ⋯ › Troca rápida de música (indicado para internet ou PC mais fracos). Cada opção explica o que muda ao ligar ou desligar.

## 0.2.2

- Botão "⋯" no player abre o menu de configurações (o mesmo do ícone da bandeja).
- Botão "Fila e busca" em destaque no player (fica laranja enquanto o painel está aberto).
- Correção: "Atualizar agora" dava "caminho de rede não encontrado". O instalador agora é aberto direto pelo Windows e baixado para %LOCALAPPDATA%\Trilha\updates.
- Erros de atualização ficam registrados em %APPDATA%\Trilha\erro.log.

## 0.2.1

- Correção: "Verificar atualizações" dava erro "403 rate limit exceeded" em algumas internets. A verificação agora não usa mais a API limitada do GitHub.

## 0.2.0

- Instalador para Windows: escolha da pasta, atalhos na área de trabalho e no menu Iniciar, opção de iniciar com o Windows e desinstalador.
- Tudo incluso no instalador: não precisa instalar Python nem o Deno.
- Atualização automática: o app avisa quando sai versão nova e se atualiza sozinho (menu da bandeja › Verificar atualizações).
- Nova identidade visual: logo, ícone e imagens do instalador.
- Correção: o áudio não abria por falta do módulo QtMultimedia.
- Se algo der errado ao abrir, o erro aparece numa janela e fica salvo em %APPDATA%\Trilha\erro.log.

## 0.1.0

- Primeira versão: mini player acima da barra de tarefas, busca e links do YouTube, fila, playlists salvas, histórico, modo rádio, teclas de mídia e atalhos Ctrl+Alt.
