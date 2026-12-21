# Política de Segurança — MCNX

[English](SECURITY.md) | **Português (BR)**

A segurança das credenciais do jogador e da integridade dos arquivos baixados é prioridade no **MCNX**.

## Garantias implementadas

- **Proteção de tokens (Windows DPAPI fail-closed):** os tokens de autenticação Microsoft/Minecraft ficam armazenados fora do repositório (`%LOCALAPPDATA%\MCNX` ou `./MCNX-Data/` no modo portátil) e são cifrados com **Windows DPAPI** amarrado à conta do usuário. Se o DPAPI falhar no Windows, o MCNX recusa gravar em texto puro.
- **Isolamento da interface web:** nenhum `access_token` ou `refresh_token` é enviado para o WebView2 (HTML/JS).
- **Logs e suporte sanitizados:** a linha de comando do Java com `--accessToken` nunca é gravada em disco, e qualquer saída de log/erro passa por mascaramento central (`_redact_text`).
- **Verificação criptográfica de downloads:** todos os downloads usam HTTPS estrito para fontes oficiais (Mojang, Microsoft/Xbox Live, Eclipse Adoptium, Fabric, Modrinth e CurseForge) com validação de hash (**SHA-512**, **SHA-256**, **SHA-1/MD5**) e tamanho.
- **Scanner heurístico local (`mcnx_scan.py`):** inspeciona `.jar` baixados e arrastados (inclusive jars aninhados) antes de gravar ou ativar, bloqueando padrões de alto risco com rollback automático.

## Como reportar uma vulnerabilidade

Se você encontrar qualquer falha de segurança no **MCNX**:

1. **Não publique** detalhes exploráveis em uma issue pública antes da correção.
2. Use a aba **Security → Report a vulnerability** deste repositório (`https://github.com/istefanexo/MCNX/security`) ou abra um contato direto pelo perfil **[@istefanexo](https://github.com/istefanexo)**.
3. Inclua passos claros para reproduzir e a versão afetada (ex.: `v1.0.2`).
