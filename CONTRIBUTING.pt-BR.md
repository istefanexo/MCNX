# Contribuindo com o MCNX

[English](CONTRIBUTING.md) | **Português (BR)**

Contribuições, sugestões, correções de bugs e melhorias são muito bem-vindas!

## Como rodar localmente

```powershell
git clone https://github.com/istefanexo/MCNX.git
cd MCNX
pip install -r requirements.txt
python mcnx_app.py
```

## Rodando os testes

Antes de abrir um Pull Request, garanta que toda a suíte passa:

```powershell
python -m unittest discover -s tests -v
```

## Padrões do projeto

- **Zero vazamento de segredos:** nunca envie tokens, senhas, chaves de API ou caminhos pessoais no código ou em testes.
- **Interface segura:** no frontend (`web/`), evite interpolar dados externos em `innerHTML` — use `textContent` / criação via DOM.
- **Licença e atribuição (`Apache-2.0` + `NOTICE`):** todas as contribuições seguem a **Apache License 2.0** (Seção 5) e devem preservar os cabeçalhos de copyright e os arquivos `LICENSE` e `NOTICE` creditando **[@istefanexo](https://github.com/istefanexo)**.
