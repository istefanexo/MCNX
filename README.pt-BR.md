# MCNX — Minecraft: Java Edition direto, rápido e sem poluição

[English](README.md) | **Português (BR)**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-0A84FF.svg)](LICENSE)
[![CI](https://github.com/istefanexo/MCNX/actions/workflows/ci.yml/badge.svg)](https://github.com/istefanexo/MCNX/actions/workflows/ci.yml)
[![Release](https://img.shields.io/badge/Version-1.1.0-30D158.svg)](https://github.com/istefanexo/MCNX/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows_10%2F11-1d1d22.svg)](#requisitos-e-build)
[![Open Source](https://img.shields.io/badge/Open_Source-100%25-FF5C93.svg)](#código-aberto-licença-e-créditos)

> **Projeto oficial open-source criado por [@istefanexo](https://github.com/istefanexo).**  
> Um launcher moderno, leve e 100% código aberto para **Minecraft: Java Edition** no Windows — abre direto pelo Java (`javaw`), com otimização automática de FPS e interface limpa e direta ao ponto.

---

## Por que o MCNX existe?

O launcher oficial do Minecraft ficou **lento e poluído**:
- Toda vez que você abre, tem uma **introdução/carregamento demorado** que não dá para tirar.
- A interface é cheia de distrações, banners e **jogos que você não pediu** (Bedrock, Dungeons, Legends, novidades e abas amontoadas) quando tudo o que você quer é jogar **Minecraft: Java Edition**.

O **MCNX** foi feito para resolver exatamente isso:
- **Zero introdução, zero poluição:** abre na hora, direto ao ponto.
- **Jogar em 1 clique:** escolheu a versão, clicou em **Jogar**, entrou.
- **Otimização automática:** baixa e mantém os melhores mods de desempenho do Modrinth (Fabric + Sodium, Lithium, FerriteCore, Iris e companhia) compatíveis com a versão escolhida, com resolução automática de conflitos — e você ainda tem liberdade total para **escolher, ligar, desligar ou instalar os mods que quiser** (ou jogar **Vanilla puro** sem nenhum mod).

---

## Visão geral — O que o MCNX faz

### Jogar rápido e sem dor de cabeça
- **1 clique para jogar (`Fabric`, `NeoForge` ou `Vanilla`):** instala versões, loaders, bibliotecas e recursos em paralelo sem precisar abrir e fechar o Vanilla antes.
- **Todas as versões (1.12.2 até a mais recente):** seletor rápido com busca (`Ctrl+K`) e filtros (*Todas / Instaladas / Fabric / NeoForge / Vanilla*).
- **Perfis isolados por versão & Tempo jogado:** crie conjuntos separados de mods na mesma versão (*Survival*, *PvP*, *Técnico*) e acompanhe o tempo jogado sem pesar nada durante o jogo.
- **Crash-Fix em 1 clique:** quando um mod Fabric ou NeoForge quebrar a abertura do jogo, o MCNX aponta o `.jar` culpado e oferece o botão **"Desativar e abrir"**.
- **Quick Play direto na tela inicial:** entre em 1 clique nos seus mundos recentes (`saves/`) ou servidores salvos (`servers.dat`) e faça **backup em `.zip`** de qualquer mundo com um clique.
- **Auto-Java oficial:** se faltar o Java exigido pela versão (Java 8, 17 ou 21), baixa automaticamente o **Eclipse Temurin JRE** oficial verificado por SHA-256.
- **Tuning automático de desempenho (GC):** perfil **Auto / ZGC / G1GC / Puro** (ativa Generational ZGC no Java 21+ para reduzir travadinhas e G1GC afinado no Java 17/8) + slider suave de memória RAM com indicador inteligente.

### Mods, Shaders, Texturas e Modpacks sob seu controle
- **Otimização automática & Suporte a NeoForge:** instala **Fabric** (com mods de FPS verificados no Modrinth e resolução automática de conflitos) ou **NeoForge** (1.20.2+, instalador oficial verificado por SHA-256) com pastas isoladas para nunca misturar loaders.
- **Modpacks do Modrinth em 1 clique (`.mrpack`):** busque e instale pacotes completos (como *Fabulously Optimized*) direto em **Explorar → Modpacks** dentro de um perfil isolado.
- **Mods organizados por versão:** cada versão guarda seu conjunto separado em `.minecraft/mods/Mods Ver/<versão>/` (e `_neoforge/` / `_profiles/`) — trocar de versão nunca apaga nem mistura mods.
- **Gerenciador visual de Conteúdo (4 abas):**
  - **Mods:** ligue/desligue cada mod individualmente (sem resetar a rolagem), **Ativar/Desativar todos**, **Atualizar tudo** em lote no Modrinth (1 requisição) e **Exportar `.mrpack`**.
  - **Shaders & Texturas:** liste, ative/desative, remova ou **arraste arquivos `.zip`** direto para a janela.
  - **Mundos & Servidores:** Quick Play e backups em `.zip`.
- **Explorar (Modrinth + CurseForge):** busque e instale mods, shaders e resource packs em 1 clique, com chips rápidos (*Otimização FPS*, *Shaders Populares*, *Minimapa*, *Zoom & QoL*) e resolução automática de dependências.
- **Arrastar e Soltar nativo:** jogue `.jar` (mod), `.zip` (shader/textura) ou `.mrpack` (modpack) em qualquer lugar da janela para instalar com verificação automática.

### Interface moderna, personalizável e acessível
- **Visual nativo e limpo (Edge WebView2):** janela moderna (`860×560`, redimensionável, DWM nativo do Windows 11 com cantos arredondados e sombra real), sem ruído visual.
- **Temas completos:** alternância **Claro / Escuro** com sincronização de borda DWM, **3 temas padrão estilizados** (*Sakura Anime*, *Armadura Tech* e *Esmeralda Craft*) além do *MCNX Padrão*, e **criador de temas personalizados** com prévia ao vivo.
- **Acessibilidade & Idiomas:** botão direto de **Reduzir animações** (ativar/desativar), atalhos de teclado (`Ctrl+K`, `Ctrl+F`, `Ctrl+L`, `Ctrl+,`) e suporte completo a **Português (BR)** e **English**.
- **Novidades & Modo leve:** um botão **Novidades** na barra lateral (com selo `!` quando há novidade) que abre um changelog simples, além do botão de **Modo leve** nas Configurações (sugerido automaticamente em PCs com 4 GB / 2 núcleos) que desliga desfoques, sombras e animações para computadores mais fracos.
- **Skin 3D interativa & Capas da conta Microsoft:** prévia 3D leve em `<canvas>` puro (arraste para girar, Clássico ou Slim, sem bibliotecas pesadas), envio direto de skin e troca das suas capas oficiais Microsoft dentro do MCNX.
- **Auto-Update in-app com SHA-256:** avisa quando sai versão nova no GitHub, baixa com barra de progresso e verificação SHA-256 obrigatória e aplica ao reiniciar (com chave liga/desliga nas Configurações).
- **Conta Microsoft (multi-conta) ou Offline:** login oficial por código de dispositivo, troca rápida entre múltiplas contas salvas e modo Offline para singleplayer.

### Minecraft: Bedrock Edition (Vanilla)
- **Detecção automática (Microsoft Store / Xbox app):** se o Minecraft for Windows (Bedrock, `Microsoft.MinecraftUWP`) estiver instalado no PC, o MCNX detecta sozinho e mostra uma **aba Bedrock** própria na barra lateral (ex.: **"Bedrock 1.26.71"**), separada das versões Java.
- **Jogar em 1 clique:** na **aba Bedrock**, o botão **Jogar Bedrock** abre o jogo instalado direto pelo shell do Windows (`shell:AppsFolder`).
- **Somente Vanilla:** o Bedrock roda **somente Vanilla** — mods/addons do Bedrock não são gerenciados pelo MCNX, e os recursos do conteúdo Java (Mods, Shaders, Texturas, Mundos e Explorar instalação) ficam no lado Java. A instalação Bedrock é gerenciada pelo Windows/Xbox e nunca é alterada nem excluída pelo MCNX.
- **Sem login Microsoft no MCNX:** para abrir o Bedrock não é preciso entrar com conta no MCNX — o jogo usa a sua própria conta Xbox.
- **Requisito:** ter o Minecraft: Bedrock Edition instalado no PC.

---

## Segurança e privacidade

- **Tokens 100% protegidos:** credenciais da conta Microsoft ficam fora do projeto (`%LOCALAPPDATA%\MCNX` ou `./MCNX-Data/` no modo portátil), **cifradas com Windows DPAPI** (*fail-closed*: nunca grava token em texto puro).
- **Zero exposição na interface ou logs:** tokens nunca são enviados para a camada web (JavaScript), nunca são gravados em logs nem copiados pelo botão *Copiar erro* (tudo passa por mascaramento central).
- **Fontes oficiais e integridade:** apenas HTTPS para Mojang, Microsoft/Xbox Live, Adoptium, Fabric, Modrinth e CurseForge; verificação de hash (**SHA-512**, **SHA-256**, **SHA-1/MD5**) antes de gravar qualquer arquivo.
- **Scanner heurístico local (`mcnx_scan.py`):** inspeciona `.jar` (incluindo arrastados manualmente e jars aninhados) procurando padrões de alto risco (stealers, cookie-grabbers, webhooks de exfiltração, path traversal) e bloqueia com rollback automático. *(Camada extra de proteção — não substitui um antivírus.)*

---

## Download e instalação

Baixe na aba **[Releases do GitHub](https://github.com/istefanexo/MCNX/releases/latest)**:

| Pacote | Para quem é | Como usar |
|---|---|---|
| **`MCNX-Setup-1.1.0.exe`** | Uso padrão no Windows | Assistente clássico (*Avançar → Licença → Pasta de destino → Atalhos → Instalar*), com desinstalador oficial no Windows (não exige administrador). |
| **`MCNX-Portable-1.1.0.zip`** | Pendrive ou pasta solta | Extraia onde quiser e abra `MCNX.exe`. Com o arquivo `mcnx-portable.flag` ao lado do executável, todos os dados ficam salvos em `./MCNX-Data/`. |
| **`SHA256SUMS.txt`** | Verificação de integridade | Confira o hash SHA-256 oficial dos arquivos baixados. |
| **`winget` / `Scoop`** | Gerenciadores de pacotes Windows | Manifestos prontos em [`packaging/`](packaging/README.md). |

---

## Arquitetura do projeto

```text
MCNX.exe  (PyInstaller, onefile/windowed, ~10,7 MB)
├── mcnx_app.py       shell nativo Edge WebView2 (pywebview), DWM Windows 11 e Drag & Drop nativo
├── web/              interface moderna em HTML5/CSS3/JS (index.html, style.css, app.js)
├── mcnx_api.py       ponte Python↔JS segura (zero tokens no JS, threads + eventos reativos)
├── installer/        script Inno Setup (MCNX.iss), metadados Windows e build_release.ps1
└── motor Python
    ├── mcnx.py       HTTP keep-alive/gzip, conta Microsoft/DPAPI, modo portátil, classpath/assets paralelos
    ├── mcnx_core.py  configurações, temas, mods por versão (Mods Ver/), conflitos, segurança e launch
    ├── mcnx_v3.py    Auto-Java Temurin, Shaders/Packs, Quick Play, Backups, Batch Update e .mrpack
    ├── mcnx_mods.py  Modrinth: projeto aprovado, SHA-512, Fabric, otimização e shaders
    ├── mcnx_cf.py    CurseForge: busca, arquivos, SHA-1/MD5 e dependências
    ├── mcnx_scan.py  scanner heurístico local de jars
    ├── mcnx_skin.py  PNG de skin, prévia 2D frente/costas, avatar e upload oficial
    ├── mcnx_bedrock.py detecção do Bedrock Edition (Microsoft Store/Xbox) e launch em 1 clique pelo shell
    └── mcnx_ui_kit.py acabamento DWM Windows 11 (HWND) e diagnóstico automático de crash
```

---

## Requisitos e build

- **Para usar:** Windows 10/11 (Edge WebView2 já vem no sistema) e uma conta Microsoft com Minecraft: Java Edition (ou modo Offline).
- **Para usar Minecraft: Bedrock Edition (Vanilla):** tenha o Minecraft: Bedrock Edition instalado no PC (Microsoft Store / Xbox app). Não exige login Microsoft no MCNX — o jogo usa a sua conta Xbox.
- **Para rodar direto do código (Python 3.10+):**
  ```powershell
  pip install -r requirements.txt
  python mcnx_app.py
  ```
- **Para rodar os testes automatizados:**
  ```powershell
  python -m unittest discover -s tests -v
  ```
- **Para gerar a release completa (`MCNX-Setup-1.1.0.exe` + `MCNX-Portable-1.1.0.zip` + `SHA256SUMS.txt`):**
  ```powershell
  .\installer\build_release.ps1
  ```

---

## Código aberto, licença e créditos

- **100% Código Aberto ([Apache License 2.0](LICENSE)):** qualquer pessoa pode estudar, auditar, modificar e criar sua própria versão ou fork do **MCNX**.
- **Projeto Oficial:** este é o repositório oficial do **MCNX**, criado por **[@istefanexo](https://github.com/istefanexo)**.
- **Atribuição obrigatória (`NOTICE`):** conforme a **Seção 4 da Apache License 2.0**, toda cópia, fork, derivação ou redistribuição (em código-fonte ou compilado) **deve manter os arquivos `LICENSE` e `NOTICE` e os avisos de copyright/autoria creditando `istefanexo` (`https://github.com/istefanexo`)**. Remover, ocultar ou omitir os créditos de autoria viola a licença e os direitos autorais do autor.
- **Aviso de terceiros:** projeto open-source independente, sem vínculo com Mojang AB, Microsoft Corporation, FabricMC, Modrinth ou CurseForge. Respeite o EULA do Minecraft.
