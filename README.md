# MCNX — Minecraft: Java Edition sem launcher

**MCNX** é um inicializador leve e alternativo para **Minecraft: Java Edition** no Windows. Ele abre o jogo direto pelo Java (`javaw`), sem passar pelo launcher oficial, e cuida de login Microsoft, mods de otimização (Fabric), modo Vanilla puro, gerenciador visual de mods, busca/instalação no Modrinth e CurseForge, tuning automático de JVM (ZGC/G1GC), download paralelo de bibliotecas e assets, shaders, temas (Claro/Escuro + personalizados), memória, idioma e skin do jogador.

- **Interface:** app moderno em **Edge WebView2 (`pywebview`)** com layout estilo macOS Sequoia (barra lateral fixa, 5 seções — Jogar, Conteúdo, Explorar, Skin e Configurações —, janela 860×560 redimensionável com DWM nativo no Windows 11, temas claro/escuro/personalizados, avatar da skin no rodapé da sidebar, arrastar-e-soltar nativo e suporte PT-BR/EN).
- **Distribuição oficial:** instalador Windows (`MCNX-Setup-1.0.0.exe`) e versão portátil (`MCNX-Portable-1.0.0.zip`), executável único de ~10,7 MB sem precisar de Python instalado (usa o Edge WebView2 nativo do Windows 10/11).
- **Código:** Python 3 (`pywebview` + frontend HTML/CSS/JS em `web/`); pool HTTPS keep-alive com gzip, cache em disco do Modrinth e downloads paralelos de bibliotecas e assets na biblioteca padrão.

---

## O que dá para fazer

- **Escolher a versão** do Minecraft já instalada em `%APPDATA%\.minecraft` (campo com busca/filtro e chips *Todas / Fabric / Vanilla / Não instaladas*).
- **Jogar com um clique (Fabric + Mods ou Vanilla puro):** alternância direta na tela principal (ou em Configurações) entre **Fabric + Mods** e **Vanilla** (jogar sem Fabric e sem nenhum mod, mantendo seus mods arquivados intactos).
- **Conta Microsoft:** login pelo fluxo de **código de dispositivo** (abre o navegador, mostra o código), renovação automática de token e logout. Os dados da conta ficam guardados com **DPAPI** do Windows (criptografados para o usuário). Também existe **modo offline**.
- **Mods de otimização automáticos:** instala/atualiza Fabric + Iris e um conjunto curado (Sodium, Lithium, FerriteCore, Krypton, ImmediatelyFast, EntityCulling, Dynamic FPS, BadOptimizations, Clumps, etc.) verificado no Modrinth.
- **Busca e instalação de mods:** busca no **Modrinth** e no **CurseForge** (seletor *Modrinth / CurseForge / Todas*), resolve dependências obrigatórias, baixa, verifica e ativa na versão escolhida — com **rollback total** em caso de erro.
- **Instalação 1-clique com assets em paralelo:** baixa `client.jar`, bibliotecas e recursos (`assets/objects`) em paralelo sem precisar abrir e fechar o Vanilla antes.
- **Gerenciador visual de Conteúdo ("Meus mods") em 4 abas:**
  - **Mods:** switches individuais in-place (`.jar` ↔ `.jar.disabled`), **Desativar/Ativar todos**, **Atualizar** em lote no Modrinth (1 requisição) e **Exportar `.mrpack`**.
  - **Shaders & Texturas:** listar, ligar/desligar, remover e **arrastar `.zip`** direto para a janela.
  - **Mundos & Quick Play:** listar mundos (`saves/`) e servidores (`servers.dat`), **Entrar direto** via Quick Play (`--quickPlaySingleplayer`/`--quickPlayMultiplayer`) e **Backup em `.zip`** em 1 clique.
- **Auto-download do Java oficial:** se faltar o Java exigido pela versão (Java 8, 17 ou 21), baixa automaticamente o **Eclipse Temurin JRE** oficial verificado por SHA-256.
- **Importar Modpacks `.mrpack`:** arraste um `.mrpack` do Modrinth (ou selecione em *Instalar mod…*) para baixar todos os mods verificados com SHA-512 e scanner local.
- **Multi-conta Microsoft, Tela Cheia, Resolução & Copiar erro:** troca rápida entre contas salvas em DPAPI, opção de iniciar em Tela Cheia / 720p / 1080p / 1440p, atalho de Screenshots e botão **Copiar erro** sanitizado para suporte.
- **Desempenho Java (GC):** seleção de perfil **Auto / ZGC / G1GC / Puro** (Auto ativa Generational ZGC no Java 21+ para reduzir travadinhas e G1GC afinado no Java 17/8).
- **Instalar mod por arquivo:** arraste um `.jar` para a janela ou use **Instalar mod…**.
- **Gerenciar shaders e resource packs:** mantém shaders/resource packs por versão e desativa pacotes incompatíveis quando necessário.
- **Configurações, Temas & Acessibilidade:** idioma (PT-BR/EN), **modo Claro/Escuro**, **3 temas padrão** (*Sakura Anime*, *Armadura Tech*, *Esmeralda Craft*) + **criador de temas personalizados** com prévia ao vivo, toggle **Reduzir animações** (ativar/desativar), memória do Minecraft (slider de 2 GB até a RAM do PC), fechar o app ao abrir o jogo, permitir mods beta/alpha sem release e **skin do jogador**.
- **Skin:** escolher um PNG (64×64, 64×32 ou HD), ver a **prévia 2D de frente e costas** (Clássico ou Slim), salvar localmente e **aplicar na conta Microsoft** pela API oficial do Minecraft.
- **Atalhos e diagnóstico:** `Ctrl+,` (Configurações), `Ctrl+K` (versões), `Ctrl+F` (buscar mods), `Ctrl+L` (Detalhes/log), `Esc` (fechar painéis) + diagnóstico automático de causa quando o jogo fecha com erro ao iniciar.

---

## Como usar (resumo)

1. Instale pelo **`MCNX-Setup-1.0.0.exe`** (ou extraia o **`MCNX-Portable-1.0.0.zip`**) e abra o **`MCNX`**.
2. Selecione a **versão** desejada na lista e clique em **Jogar**.
3. Para conta online: **Microsoft** (canto superior) → **Entrar com Microsoft** → abra o link, digite o código exibido e aguarde. Sem conta, o jogo usa o modo offline.
4. Para mods: **Buscar mods** (Modrinth/CurseForge) ou arraste um `.jar` para a janela.
5. Para skin e ajustes: engrenagem → **Configurações** → seção **SKIN → Alterar skin…** / memória / idioma / toggles.
6. **Detalhes** abre o log técnico na própria janela.

---

## Como funciona por dentro

```
MCNX.exe  (PyInstaller, onefile/windowed)
├── mcnx_app.py       shell nativo Edge WebView2 (pywebview), DWM Windows 11 e Drag & Drop nativo
├── web/              interface moderna estilo macOS (index.html, style.css, app.js)
├── mcnx_api.py       ponte Python↔JS segura (zero tokens no JS, threads + eventos reativos)
└── motor Python
    ├── mcnx.py       HTTP keep-alive/gzip, conta Microsoft/DPAPI, classpath/assets paralelos, plano de launch
    ├── mcnx_v3.py    Auto-Java Temurin, Shaders/Packs, Quick Play, Backups, Batch Update, .mrpack
    ├── mcnx_mods.py  Modrinth: projeto aprovado, SHA-512, Fabric, otimização, shaders
    ├── mcnx_cf.py    CurseForge: busca, arquivos, SHA-1/MD5 e dependências
    ├── mcnx_scan.py  verificação local heurística dos jars (anti-stealer/cookie-grabber)
    ├── mcnx_skin.py  PNG de skin, prévia 2D frente/costas, avatar e upload para a conta
    └── mcnx_core.py  lógica pura de configurações, mods por versão, conflitos, segurança e launch
```

- **Arquivos do jogo:** usa a pasta padrão `%APPDATA%\.minecraft` (versões, bibliotecas, assets, saves). Versões Fabric são perfis próprios em `versions/fabric-loader-...`.
- **Mods por versão:** os jars ficam arquivados em `mods/Mods Ver/<versão>/`; os ativos ficam na raiz `mods/` e são sincronizados conforme a versão escolhida. O conjunto de mods (incluindo os de otimização) é preservado no arquivo da versão.
- **Dados do app:** ficam em `%LOCALAPPDATA%\MCNX`:
  - `gui-settings.json` — idioma, memória, toggles.
  - `gui-mods-state.json` — versão atual, mods ativados e manuais.
  - `account.json` — conta Microsoft (campos sensíveis protegidos por DPAPI).
  - `mods-manifest.json` — manifesto de mods/shaders instalados.
  - `skin.png` / `skin.json` — skin escolhida e modelo (Clássico/Slim), quando houver.
  - `logs/` — logs de execução e selftest.
- **Seleção de monitor:** a janela abre centralizada no monitor primário por padrão; `MCNX_MONITOR=1366` (ou `--monitor 1366`) força o monitor 1366×768, com clamps de arrastar/redimensionar/picker na área útil desse monitor.
- **Rede:** todo acesso é HTTPS para APIs oficiais/espelhos conhecidos: Mojang (manifesto/versões), Microsoft/Xbox Live/Minecraft Services (login e skin), Fabric Meta/Maven, Modrinth e CurseForge (API oficial se `MCNX_CF_API_KEY` estiver definida; senão espelho público `api.curse.tools`, com aviso na tela).

---

## Mods, verificação e segurança

- **Fontes:** Modrinth e CurseForge; nada de sites de reupload/agregadores.
- **Modrinth:** exige projeto aprovado, `source_url`, slug confere, SHA-512 publicado, host de CDN permitido, tamanho e `fabric.mod.json` válido.
- **CurseForge:** exige projeto aprovado (`status=4`), `classId` de mod, `allowModDistribution=True`, arquivo disponível, host exato de CDN (`forgecdn.net`), **SHA-1 + MD5 + tamanho** e `fabric.mod.json`. Dependências obrigatórias são resolvidas e `incompatible` é checado contra a baseline e o próprio plano.
- **Scanner local (`mcnx_scan.py`):** antes de gravar/ativar qualquer jar (inclusive arrastados), procura padrões de alto risco: caminhos de cookies/credenciais de navegador, webhooks de exfiltração, persistência, executáveis/scripts suspeitos, path traversal, e combinações de execução (`ProcessBuilder`/`Runtime.exec`/shell) com indicadores sensíveis, inclusive em jars aninhados. Achado **alto bloqueia** e faz rollback; achado médio só avisa no log.
- **Limite importante:** isso **não é antivírus**. A heurística não pega payload ofuscado/cifrado, código nativo (`.dll`) ou download em tempo de execução; a origem/integridade verificada é a barreira principal. O espelho do CurseForge sem chave oficial é uma dependência externa.
- **Baseline de otimização:** os mods de otimização da versão atual não são removidos/substituídos por engano em instalações de outros mods; conflitos com a baseline protegida geram erro e rollback.

---

## Arquivos do projeto

| Arquivo | Função |
|---|---|
| `MCNX.exe` | Executável oficial com a interface moderna Edge WebView2 (~10,7 MB). |
| `LICENSE` / `NOTICE` | Licença **Apache 2.0** e aviso obrigatório de atribuição de autoria (`istefanexo`). |
| `MCNX.spec` | Receita portátil de build do PyInstaller (`web/`, `mcnx.ico`, `mcnx_header.png`, `LICENSE`, `NOTICE`). |
| `installer/` | Script Inno Setup (`MCNX.iss`), metadados Windows (`version_info.txt`) e automação de release (`build_release.ps1`). |
| `mcnx_app.py` | Shell nativo Edge WebView2 (janela 860×560 redimensionável, DWM Windows 11, drag-and-drop nativo, `--selftest`). |
| `mcnx_api.py` | Ponte Python↔JS segura (`McnxApi`) que expõe todo o motor para a interface web sem vazar tokens. |
| `web/` | Frontend HTML5/CSS3/JS puro (`index.html`, `style.css`, `app.js`) estilo macOS Sequoia. |
| `mcnx_core.py` | Lógica pura (sem Tkinter): configurações, temas, mods por versão (`Mods Ver/`), conflitos, segurança e launch. |
| `mcnx.py` | Motor: HTTP HTTPS com limites, conta Microsoft (device code, refresh, DPAPI), plano de launch, classpath, nativas, utilitários de versão. |
| `mcnx_mods.py` | Modrinth e mods: verificação de projeto/arquivo, Fabric, manifesto, otimização, shaders, resolução de conflitos. |
| `mcnx_cf.py` | Cliente CurseForge (API oficial via `MCNX_CF_API_KEY` ou espelho `api.curse.tools`), validação de projetos/arquivos e normalização de versões. |
| `mcnx_scan.py` | Scanner heurístico local de jars (stealer/cookie-grabber etc.). |
| `mcnx_skin.py` | Decodificação/validação de PNG de skin, prévia 2D frente/costas, armazenamento local e upload para a conta Microsoft. |
| `mcnx_ui_kit.py` | Acabamento nativo Windows 11 (DPI/DWM para HWND) e diagnóstico automático de crash. |
| `mcnx_v3.py` | Motor v3: Auto-Java Adoptium/Temurin, Shaders & Resource Packs, Quick Play (saves + servers.dat NBT), Backups de mundos, atualizador de mods em lote e importar/exportar `.mrpack`. |
| `tests/` | Suíte automatizada de regressão (pool HTTPS/gzip, download paralelo, skin frente/costas, i18n, DWM e diagnóstico de crash). |
| `make_icon.py` | Gera os ícones próprios do MCNX (`mcnx.ico`, `mcnx.png`, `mcnx_header.png`). |
| `_archive_backups/` | Backups arquivados de versões antigas e da interface Tkinter legada (`legacy_tkinter/`). |

---

## Requisitos e build

- **Para usar:** Windows 10/11, Minecraft: Java Edition instalado em `%APPDATA%\.minecraft` (o app baixa arquivos/versões que faltam pelas fontes oficiais quando necessário), Java compatível com a versão (o motor procura o runtime exigido).
- **Para rodar do código:** Python 3.8+ (desenvolvido no 3.12):
  ```powershell
  pip install -r requirements.txt
  python mcnx_app.py
  ```
- **Para gerar a release v1.0 completa (Instalador `MCNX-Setup-1.0.0.exe` + `MCNX-Portable-1.0.0.zip` + `SHA256SUMS.txt`):**
  ```powershell
  .\installer\build_release.ps1
  ```
- **Para gerar apenas o executável:**
  ```powershell
  pip install pyinstaller
  python -m PyInstaller --noconfirm --clean MCNX.spec
  copy dist\MCNX.exe MCNX.exe
  ```
- **Modo Portátil:** basta manter um arquivo `mcnx-portable.flag` (ou uma pasta `MCNX-Data/`) ao lado de `MCNX.exe` — todas as configurações, conta (cifrada por DPAPI), caches e logs passam a ser salvos localmente em `./MCNX-Data/`.
- **Selftest:** `MCNX.exe --selftest` grava `logs/dnd-selftest.json` validando WebView2, assets e versões.

---

## Licença, Projeto Oficial e Direitos Autorais

- **Projeto Oficial:** Este é o repositório oficial do **MCNX**, criado por **[@istefanexo](https://github.com/istefanexo)**.
- **Código Aberto ([Apache License 2.0](LICENSE)):** Você tem total liberdade para usar, estudar, modificar e criar sua própria versão ou fork deste projeto (em código-fonte ou compilado).
- **Atribuição obrigatória (`NOTICE`):** Conforme a **Seção 4 da Apache License 2.0**, toda cópia, fork, obra derivada ou redistribuição (incluindo binários) **deve manter o arquivo `LICENSE`, o arquivo `NOTICE` e os avisos de copyright/autoria creditando `istefanexo` (`https://github.com/istefanexo`)**. Remover, ocultar ou omitir os créditos de autoria viola a licença e os direitos autorais do autor.
- **Marca oficial:** Derivações devem indicar claramente que foram modificadas e não podem se apresentar como a distribuição oficial do **MCNX**.

---

## Limitações e avisos

- Projeto **open-source independente**, sem vínculo com Mojang, Microsoft, Modrinth ou CurseForge; respeite o EULA do Minecraft e os termos de cada serviço.
- O modo offline não acessa skins/contas online; aplicar skin exige conta Microsoft conectada e fora do modo offline.
- O CurseForge sem `MCNX_CF_API_KEY` depende do espelho público `api.curse.tools` (pode mudar/limitar); a API oficial é usada quando a variável é definida.
- O scanner de jars é heurístico e pode ter falsos positivos/negativos; ele bloqueia, nunca "limpa" um jar.
