# Verificação final no PC real — MCNX v1.0.0 (Bedrock Vanilla, aba própria, tema e modais)

> **Status geral:** **aprovado** — itens 1–6 executados em **20/12/2026** contra o `MCNX.exe` real em
> **desktop virtual oculto** e com `HOME`/`.minecraft` em **sandbox temporário** (o estado real não foi
> alterado). Rodada inicial 19:26–19:28 (SHA-256 `aa3d2a3f2cd532d090934267064e13622cf8bb43dd16bfb78c67daec6d9d3cfc`);
> revalidação 19:46 após Novidades/Modo leve/carregamento (27/27 checks); revalidação 19:57–19:58
> após limpeza/modernização (28/28 checks); revalidação 21:24–21:25 após mover **Novidades** para
> botão com selo “!” na barra lateral + catálogo em modal (32/32 checks); **validação final da v1.0.1
> em 21:31–21:32** (SHA-256 `89b75922286d622304969c4d7105fea4b538a4ff1bb8ac69c70a63c437bd8040`,
> 11.275.162 bytes, 20/12/2026 21:31, ProductVersion 1.0.1 / FileVersion 1.0.1.0): **32/32 checks OK** —
> janelas reais do teste (Bedrock e Java) sempre movidas para o **monitor secundário** (1366×768 em
> `-1366,383`), **nunca usadas na tela principal Full HD** (`0,0,1920×1080`).
>
> Evidências: `verificacao/evidencias/` (screenshots, `real_verify_report.json`).
> Script reproduzível: `python verificacao\run_hidden_desktop.py verificacao\real_verify.py`
> (driver `verificacao/real_verify.py`; controla o WebView2 real via CDP em porta loopback e encerra
> somente processos criados pelo teste).

**Contexto:** `mcnx_bedrock.py` detecta o Minecraft Bedrock (`Microsoft.MinecraftUWP`) pelo
`appxmanifest.xml` em `C:\XboxGames\Minecraft for Windows\Content\appxmanifest.xml` ou, como fallback,
por `Get-AppxPackage`; expõe a **aba Bedrock** própria na barra lateral (`Bedrock <versão>`, ex.:
`Bedrock 1.26.71`, `kind: "Bedrock"`, `edition: "bedrock"`, separada do seletor Java) e inicia pelo shell
`shell:AppsFolder\Microsoft.MinecraftUWP_8wekyb3d8bbwe!Game` (fallback `Minecraft.Windows.exe`).
A edição roda **somente Vanilla**; mods/addons do Bedrock não são gerenciados.

**Ambiente do teste (sandbox):**
- `MCNX_HOME` = cópia temporária de `%LOCALAPPDATA%\MCNX` (settings com `lang=pt`,
  `close_on_launch=false`, `theme_preset=sakura`, `theme_mode=dark`, `vanilla_mode=false`,
  `last_version=26.3`); `MCNX_MC_DIR` = sandbox com cópia de `versions/26.3` +
  `versions/fabric-loader-0.20.1-26.3`, `mods` e `config`; junções somente-leitura para
  `libraries`/`assets`/`runtime` reais; `saves`/`logs` locais do sandbox.
- Bedrock real do sistema (`Microsoft.MinecraftUWP 1.26.7101.0`, `C:\XboxGames\...` + pacote Store).
- Antes/depois: `gui-settings.json`, `gui-mods-state.json` e `account.json` reais com hashes idênticos;
  `logs` e `mods` reais do `.minecraft` inalterados; 0 processos MCNX/javaw/Minecraft.Windows ao final.

**Status possíveis:** `pendente` | `aprovado` | `falhou`

---

## 1. Aba "Bedrock" dedicada na barra lateral

- **Objetivo:** confirmar que o app detecta o Bedrock instalado e exibe a aba **Bedrock** própria (separada
  das versões Java), com versão detectada, botão **Jogar Bedrock** habilitado e aviso de modo Vanilla.
- **Por que não dá para validar em headless:** depende do app desktop real (WebView2) e do estado de UI
  renderizado contra o pacote Bedrock instalado no PC.
- **Pré-requisitos:** build atualizado + Bedrock instalado; nenhuma conta Microsoft logada no MCNX (para
  validar também que Bedrock não exige login).
- **Passos:**
  1. Abrir `MCNX.exe` (ou `MCNX-Mini.exe`).
  2. Clicar na aba **Bedrock** na barra lateral.
  3. Conferir título **Bedrock 1.26.71** (versão pode variar conforme o pacote instalado), subtítulo
     **Bedrock · Vanilla (sem mods)**, versão detectada/pacote e o botão **Jogar Bedrock** habilitado.
  4. Abrir o seletor de versões (`Ctrl+K`) e conferir que ele lista só versões Java (sem duplicar Bedrock).
  5. Observar a aba **Jogar**: o fluxo Java (segmento Fabric + Mods / Vanilla, jogar, excluir) segue normal.
- **Resultado esperado:**
  - Aba **Bedrock** presente na barra lateral com `Bedrock <versão>` e ponto verde (instalado).
  - Botão **Jogar Bedrock** habilitado; aviso de que roda somente Vanilla.
  - Seletor de versões Java sem entrada Bedrock duplicada; aba Jogar continua no Java selecionado.
- **Evidência (20/12/2026):**
  - `verificacao/evidencias/01_aba_bedrock.png`: aba Bedrock com título **Bedrock 1.26.71**,
    subtítulo **Bedrock · Vanilla (sem mods)**, ponto verde, botão **Jogar Bedrock** habilitado,
    detalhes `Versão detectada: 1.26.71 (1.26.7101.0)` / `Pacote: Microsoft.MinecraftUWP` e aviso Vanilla.
  - Seletor de versões: 54 linhas, **nenhuma com "Bedrock"**, selecionada `26.3 · Fabric · 16 mods`
    (`verificacao/evidencias/02_seletor_versoes.png`).
  - **Bônus (pedido do usuário):** na janela WebView2 real, **clicar fora (backdrop) fechou o seletor** e
    **Escape também fechou** (`modal_close_outside_real=true`; report JSON).
- **Risco / reversão:** baixo — apenas leitura de UI. Reversão: fechar o app (`Stop-Process` do PID
  iniciado pelo teste). Nenhum arquivo é alterado.
- **Status:** `aprovado`

## 2. Lançamento real do Bedrock ("Jogar Bedrock")

- **Objetivo:** confirmar que clicar em **Jogar Bedrock** inicia o jogo Bedrock real pelo shell do Windows.
- **Por que não dá para validar em headless:** abrir um jogo UWP/Store real exige sessão gráfica e
  interação com o shell; não há como provar o launch sem abrir o jogo.
- **Pré-requisitos:** item 1 concluído; Bedrock instalado; sessão Windows com Xbox app funcional (conta
  Xbox do próprio jogo, não do MCNX).
- **Passos:**
  1. Na aba **Bedrock**, clicar em **Jogar Bedrock**.
  2. Aguardar o jogo abrir (janela Minecraft for Windows / tela inicial).
  3. Conferir no log do MCNX (se houver) o método registrado (`shell:AppsFolder` ou `exe`).
  4. Alternativa manual do alvo, se necessário diagnosticar:
     `explorer.exe "shell:AppsFolder\Microsoft.MinecraftUWP_8wekyb3d8bbwe!Game"`.
  5. Fechar o jogo aberto pelo teste.
- **Resultado esperado:** Minecraft Bedrock abre em até ~60 s, sem exigir login Microsoft dentro do MCNX;
  método `shell:AppsFolder` com alvo `shell:AppsFolder\Microsoft.MinecraftUWP_8wekyb3d8bbwe!Game`
  (fallback `exe` para `Minecraft.Windows.exe`).
- **Evidência (20/12/2026):**
  - Clique real em **Jogar Bedrock** no WebView2: log do MCNX
    `Bedrock 1.26.71 iniciado (shell:AppsFolder).` e progresso **`Bedrock 1.26.71 aberto!`**, sem banner
    de erro (`verificacao/evidencias/04_bedrock_launch.png`).
  - Processo real **`Minecraft.Windows.exe`** (PID 22740, caminho
    `C:\Program Files\WindowsApps\Microsoft.MinecraftUWP_1.26.7101.0_x64__8wekyb3d8bbwe\Minecraft.Windows.exe`)
    iniciado pelo shell em **3,65 s**.
  - Janela real do jogo criada **0,71 s** após o processo: `hwnd=591504`, título **`Minecraft`**,
    tamanho **1936×1056**.
  - Jogo encerrado pelo teste com `taskkill /PID 22740 /T /F` (PID principal + filho PID 316); 0
    processos `Minecraft.Windows` restantes. Detalhes em `verificacao/evidencias/real_verify_report.json`.
  - **Revalidação 19:57 (monitor secundário):** janela do Bedrock (`hwnd 1442704`, título `Minecraft`)
    movida de `(-8,-8,1936×1056)` para **`(-1366,383,1366×768)`** pelo helper no desktop Default
    (`ok=true`); `secondary_monitor_used=true`; nunca permaneceu na tela principal.
- **Risco / reversão:** médio — abre processo/jogo real na sessão do usuário. Fechar somente o
  `Minecraft.Windows.exe` iniciado pelo teste (confirmar PID antes) e o MCNX de teste. Não alterar
  configurações globais, Xbox ou Store.
- **Status:** `aprovado`

## 3. Jogar com Java selecionado não mistura com Bedrock

- **Objetivo:** confirmar que a aba **Bedrock** é independente do fluxo Java: a aba Jogar continua na versão
  Java selecionada (ex.: 26.3), o seletor de versões lista só Java e o botão de jogar da aba Java não vira
  "Jogar Bedrock".
- **Por que não dá para validar em headless:** validação visual/E2E da UI WebView2 real com estado Bedrock.
- **Pré-requisitos:** build atualizado + Bedrock instalado; itens 1 e 2 não são obrigatórios para este item.
- **Passos:**
  1. Abrir o MCNX e conferir a aba **Jogar** com a versão Java selecionada.
  2. Abrir a aba **Bedrock** e ver o aviso de modo Vanilla (sem ações de mods/addons).
  3. Voltar para **Jogar** e abrir **Conteúdo**; conferir que Mods/Shaders/Texturas/Mundos seguem normais.
  4. Com uma versão Java ativa, tentar instalar um arquivo/drag & drop `.jar` ou `.zip` (opcional).
- **Resultado esperado:**
  - A aba Bedrock mostra apenas o aviso **somente Vanilla** e o botão Jogar Bedrock; nenhum arquivo é
    gravado por ela.
  - A aba Jogar/Conteúdo do Java permanece inalterada; nenhum mod/addon do Bedrock é gerenciado.
- **Evidência (20/12/2026):**
  - Aba Jogar após visitar Bedrock: título **`26.3`**, meta **`Fabric · 16 mods`**, botão **`Jogar`**,
    segmento **Fabric + Mods / Vanilla habilitado** (`segDisabled=[false,false]`, ativo `fabric`),
    botão excluir habilitado.
  - Aba Conteúdo: resumo **`26.3 · 18 ativo(s), 0 desativado(s)`**, 18 linhas de mods, abas
    `Mods / Shaders / Texturas / Mundos` normais (`verificacao/evidencias/03_conteudo_java.png`).
  - `mods` e `logs` reais do `.minecraft` com snapshot idêntico antes/depois (`real_mc_mods_unchanged=true`,
    `real_mc_logs_unchanged=true`).
- **Risco / reversão:** baixo — apenas UI; nenhum arquivo de jogo deve ser criado. Reversão: fechar o app
  de teste.
- **Status:** `aprovado`

## 4. Regressão — Java 26.3 de volta

- **Objetivo:** confirmar que o fluxo Java continua funcionando normalmente após selecionar Bedrock.
- **Por que não dá para validar em headless:** launch real do Java Edition (`javaw`) e UI real; apenas a
  lógica unitária pode ser verificada headless.
- **Pré-requisitos:** build atualizado; versão **Java 26.3** instalada/configurada no MCNX (conforme ambiente
  do usuário); conta Microsoft ou modo Offline funcional.
- **Passos:**
  1. Abrir o MCNX e selecionar a versão **Java 26.3** no seletor.
  2. Conferir que o botão e o segmento **Fabric + Mods / Vanilla** voltam ao normal (não fica "Jogar Bedrock").
  3. Abrir a aba **Conteúdo** e conferir que Mods/Shaders/Texturas/Mundos/Explorar voltam a funcionar.
  4. Clicar em jogar (Fabric + Mods ou Vanilla, conforme o perfil salvo) e confirmar que o Java Edition abre.
  5. Fechar o jogo e o MCNX de teste.
- **Resultado esperado:** Java 26.3 seleciona e inicia normalmente; controles Java reabilitados; a aba
  Bedrock continua separada sem interferir na versão Java.
- **Evidência (20/12/2026):**
  - Controles Java normais (item 3) e modo **Offline** ativado pela UI (`Offline` / jogador `Player`).
  - Lançamento real: **javaw.exe** (PID 21456, runtime `java-runtime-epsilon` do sandbox) iniciado em
    **1,28 s**; janela **`Minecraft 26.3`**; `latest.log` do jogo com
    `Setting user: Player`, `Backend library: LWJGL version 3.4.3+4`, `App version: 26.3`.
  - Processo encerrado pelo teste (`taskkill /PID 21456 /T /F`, rc=0); 0 `javaw` restantes.
  - **Observação:** foi lançado **26.3 Vanilla** (offline, no sandbox) — o perfil salvo é Fabric + Mods,
    mas o caminho Fabric não foi relançado nesta rodada para não baixar/revalidar os 16 mods nem tocar no
    `.minecraft` real; a detecção do perfil Fabric e os 18 mods ativos foram conferidos na UI (item 3).
- **Risco / reversão:** baixo/médio — inicia o jogo real. Fechar apenas os processos iniciados pelo teste.
- **Status:** `aprovado` *(Java 26.3 Vanilla/offline; Fabric+Mods não relançado)*

## 5. Tema aplicado já no primeiro frame (sem piscar o tema padrão)

- **Objetivo:** confirmar no WebView2 real que um tema não padrão (ex.: Sakura Anime ou um tema claro)
  aparece imediatamente ao abrir o app, sem mostrar o tema azul/escuro padrão antes.
- **Por que não dá para validar em headless:** o boot síncrono (`web/theme.js` + `theme-boot.js`) já foi
  validado em headless (Playwright/Edge); falta conferir o primeiro frame na janela real do WebView2.
- **Pré-requisitos:** build atualizado; escolher um tema não padrão nas Configurações; fechar o app.
- **Passos:**
  1. Abrir o `MCNX.exe`/`MCNX-Mini.exe` e observar a primeira pintura da janela.
  2. Confirmar que o tema salvo (fundo, destaque, modo claro/escuro) já está aplicado de imediato.
  3. Trocar o tema, fechar e reabrir para repetir; testar também "Reduzir animações" ligado.
- **Resultado esperado:** janela abre diretamente no tema salvo; sem flash do tema padrão.
- **Evidência (20/12/2026, tema salvo `sakura`/`dark`):**
  - Captura passiva da janela real (`PrintWindow`, 380 frames): primeiro frame com conteúdo em
    **t=2,00 s** já com **1627 pixels rosa e 0 azul**; screenshot
    `verificacao/evidencias/05_primeiro_frame_acento.png` mostra o tema Sakura aplicado ainda com o
    título **"Carregando…"** (antes do bootstrap) — sem flash do tema azul padrão.
  - WebView2 real via CDP: `data-mode=dark`, `--bg=#151018`, `--accent=#ff5c93`,
    `bodyBg=rgb(21, 16, 24)`; `theme-boot.js` e `theme.js` carregados no `<head>`; `theme-boot.js`
    gerado no pacote com `{"theme_mode":"dark","theme_preset":"sakura",...}`
    (`verificacao/evidencias/05_tema_sakura.png`).
  - **Observação:** a troca de tema em si já é coberta pelos testes headless (`theme.js` + Playwright);
    nesta rodada foi validado o primeiro frame real com tema não padrão.
- **Risco / reversão:** baixo — apenas UI; nenhum arquivo é alterado.
- **Status:** `aprovado`

## 6. Novidades (botão “!” + catálogo em modal), Modo leve e carregamento inicial

- **Objetivo:** confirmar que **Configurações tem só ajustes** (sem card Novidades), que o botão
  **Novidades** com selo **“!”** na barra lateral abre um **catálogo em modal**, que o selo some ao abrir,
  além do switch **Modo leve** (`low_end_mode`) e do carregamento inicial (`app-loading`).
- **Por que não dá para validar só em headless:** o visual/tema e o WebView2 real (script `theme-boot.js`
  + `theme.js` no `<head>`) precisam ser conferidos dentro do app empacotado.
- **Evidência (revalidação 20/12/2026 21:24–21:25, WebView2 real + testes headless):**
  - Configurações no WebView2 real **sem `#news-list`** (só ajustes) — `verificacao/evidencias/07_config_settings.png`.
  - Barra lateral com botão **Novidades** + selo **“!”** visível no primeiro uso; ao clicar abre o modal
    `#modal-news` com **2 entradas** (20/12/2026 e v1.0.0), 9 itens com tags `new`/`fix`, título
    "Novidades" e texto com Bedrock/tema clicar-fora/modo leve — `verificacao/evidencias/08_novidades_catalogo.png`.
  - O selo **“!”** some depois de abrir (lido em `localStorage`) e Escape fecha o catálogo.
  - `#sw-lite` presente e coerente com `html.lite-mode` (`on=false`/`aria-checked=false` — auto
    desligado neste PC high-end; o auto liga em RAM ≤ 4 GB ou ≤ 2 CPUs, validado em teste unitário).
  - Carregamento: `body.app-loading` removido e botão Jogar com label normal após o bootstrap; em
    Playwright/Edge o botão nasce desabilitado e o pulso do título fica ativo antes do bootstrap.
  - Bootstrap em 2 fases: `get_bootstrap()` rápido + `get_bootstrap_extra()` aplicando conta/avatar/Quick
    Play depois (com proteção contra corrida por sequência).
  - Testes headless: `test_theme_lite_node` **5/5**, `test_backend_news` **8/8**,
    `test_ui_news_lite` **25/25** (botão “!”, modal catálogo, selo, modo leve, loading, init 2 fases, EN).
- **Risco / reversão:** baixo — alterações de UI/settings e otimizações; reversão = backup
  `C:\Users\mathe\MCNX-backup-pre-cleanup-20261220.zip` / git.
- **Status:** `aprovado`

---

## Checklist de fechamento

- [x] Item 1 — aprovado com evidência anexada
- [x] Item 2 — aprovado com evidência anexada
- [x] Item 3 — aprovado com evidência anexada
- [x] Item 4 — aprovado com evidência anexada (Java 26.3 Vanilla/offline)
- [x] Item 5 — aprovado com evidência anexada
- [x] Item 6 — aprovado com evidência anexada (Novidades, Modo leve, carregamento)
- [x] Revalidação 20/12/2026 19:46 — 27/27 checks OK após Novidades/Modo leve/carregamento
- [x] Revalidação 20/12/2026 19:57 — 28/28 checks OK após limpeza/modernização; janelas do teste no
      **monitor secundário** (`-1366,383,1366×768`), nunca na tela principal Full HD
- [x] Revalidação 20/12/2026 21:24 — **32/32 checks OK** após mover Novidades para o botão “!” +
      catálogo em modal (Configurações só com ajustes; janelas do teste no monitor secundário)
- [x] Validação final v1.0.1 (20/12/2026 21:31–21:32) — **32/32 checks OK**; exe com
      FileVersion 1.0.1.0 / ProductVersion 1.0.1; janelas do teste no monitor secundário
- [x] Processos abertos pelo teste encerrados; nenhum estado global do usuário alterado
      (`processes_after`: MCNX 0, Minecraft.Windows 0, javaw 0; `real_home_unchanged=true`)

> Observação: as verificações headless de rotina (`python -m unittest discover -s tests -v` e os
> testes em `verificacao/` / `swarm_qa`) não substituem os itens acima; a rodada real foi executada
> em 20/12/2026 com sandbox e desktop virtual oculto. Para repetir:
> `python verificacao\run_hidden_desktop.py verificacao\real_verify.py`
> (o Bedrock real abre por alguns segundos via shell e é encerrado pelo PID iniciado no teste).
