<p align="center">
  <img src="assets/logo-horizontal.svg" alt="Trilha" height="72">
</p>

<p align="center"><b>Música do YouTube enquanto você joga.</b> Leve, no cantinho da tela, controlado pelas teclas de mídia.</p>

<p align="center">
  <a href="https://github.com/figueiredocn/trilha/releases/latest"><b>⬇ Baixar a versão mais nova (Windows 10/11)</b></a>
</p>

---

O Trilha toca só o **áudio** do YouTube, sem abrir navegador, e gasta bem menos RAM que uma aba do YouTube.
Ele fica numa mini janela no canto, logo acima da barra de tarefas, e some quando você não precisa.

## Instalar

1. Baixe **`Trilha-X.Y.Z-Setup.exe`** em [Releases](https://github.com/figueiredocn/trilha/releases/latest).
2. Execute o instalador e escolha a pasta, o atalho na área de trabalho e se quer iniciar com o Windows.
3. Pronto. O instalador já traz tudo (Python, Qt, FFmpeg, yt-dlp e Deno). Não precisa de administrador.

> O Windows SmartScreen pode avisar "editor desconhecido" porque o instalador não tem assinatura digital paga.
> Clique em **Mais informações › Executar assim mesmo**.

## Usar

| O que | Como |
|---|---|
| Tocar / pausar | Tecla de mídia ⏯ ou **Ctrl+Alt+Espaço** |
| Próxima / anterior | Teclas de mídia ⏭ ⏮ ou **Ctrl+Alt+→ / ←** |
| Parar | Tecla de mídia ⏹ |
| Volume do player | **Ctrl+Alt+↑ / ↓** |
| Mostrar / esconder | **Ctrl+Alt+M** ou clique no ícone da bandeja |
| Curtir | **Ctrl+Alt+L** ou o coração (vai para a playlist Curtidas) |
| Buscar ou colar link | Botão de fila › digite e aperte Enter (links de vídeo **e** de playlist) |
| Adicionar à playlist | Botão direito numa música |
| Modo mínimo | Botão "–" (passe o mouse em cima para abrir) |
| Fundo transparente | Botão direito no ícone da bandeja |

**Modo rádio:** quando a fila acaba, ele continua com músicas parecidas.
**Troca rápida:** a próxima música já fica preparada enquanto a atual toca. Internet ou PC fracos? Desligue em ⋯ › *Troca rápida de música*.
**Jogos em tela cheia exclusiva** escondem janelas por cima. Use o modo *janela sem bordas*. As teclas de mídia funcionam nos dois modos.

## Atualizações

O Trilha confere uma vez por dia se saiu versão nova aqui no GitHub e avisa pela bandeja.
Clique em **Atualizar agora**: ele baixa o instalador, atualiza e reabre sozinho, sem perder playlists.
Para conferir na hora, use o botão direito no ícone da bandeja › **Verificar atualizações**.

## Seus dados

Playlists, fila, histórico e configurações ficam em `%APPDATA%\Trilha\dados.json`, com backup automático.
Atualizar ou reinstalar não apaga nada. Ao desinstalar, o Trilha pergunta se você quer apagar os dados.

---

## Para desenvolvedores

### Rodar pelo código

```
dev\instalar.bat      cria .venv e instala dependências (e o Deno via winget)
dev\iniciar.bat       abre o app
dev\diagnostico.bat   abre com console mostrando erros
```

### Publicar uma versão nova

1. Mude a versão em `trilha/__init__.py` (ex.: `0.2.1`).
2. Escreva as novidades no topo do `CHANGELOG.md` (`## 0.2.1`).
3. Faça commit e push no `main`:
   ```
   git commit -am "Versão 0.2.1"
   git push
   ```
4. O GitHub Actions compila o `.exe`, roda o autoteste, gera o instalador e publica a release `v0.2.1`
   (a tag é criada sozinha; push sem mudar a versão só compila e testa).
   Os apps instalados recebem o aviso de atualização.

### Estrutura

```
main.py                    entrada (+ --selftest, --minimized)
trilha/app.py              controlador: fila, playlists, bandeja, atalhos, atualizações
trilha/ui.py               interface (mini player, painel, pílula, aviso)
trilha/engine.py           motor de áudio (QMediaPlayer + plano B por download)
trilha/youtube.py          busca, links, rádio e stream via yt-dlp
trilha/hotkeys.py          teclas de mídia e atalhos globais do Windows
trilha/updater.py          verificação/instalação de versões pelo GitHub Releases
trilha/storage.py          dados salvos em JSON
installer/Trilha.iss       instalador (Inno Setup)
tools/gerar_identidade.py  gera logo, ícones e imagens do instalador
docs/IDENTIDADE.md         guia da identidade visual
.github/workflows/         build + release automáticos
```

Uso pessoal. Os termos do YouTube não permitem acessar o conteúdo fora do player oficial.
