# Sistema de Gestão e Automação de Pedidos Personalizados

Projeto acadêmico de ADS, alinhado ao ODS 8, meta 8.2. Aplicação complementar aos ERPs, sem integração automática com marketplaces.

## Arquitetura
Python 3.12 e Flask; templates HTML e CSS responsivo; regras em rules.py e orders.py; SQLite em db.py. Autenticação com Werkzeug e scrypt, sessões registradas no servidor, CSRF e consultas parametrizadas.

## Executar localmente
1. Crie um ambiente virtual: `python -m venv .venv` e ative-o.
2. Instale: `python -m pip install -r requirements.txt`.
3. Gere uma chave secreta: `python -c "import secrets; print(secrets.token_hex(32))"`. Defina SECRET_KEY no ambiente com esse valor (no PowerShell: $env:SECRET_KEY; no Linux: export SECRET_KEY). Não publique a chave.
4. Execute `python -m flask --app app init-db`.
5. Execute `python -m flask --app app create-user` e informe dados fictícios e uma senha de pelo menos 12 caracteres.
6. Para teste exclusivamente local, execute `python -m flask --app app run --cert=adhoc` (requer cryptography, instalada separadamente). Acesse https://localhost:5000. O certificado local é autoassinado; não o utilize em produção.
7. Para implantação real, utilize servidor WSGI e HTTPS com certificado confiável, sem debug.

## Testes
`python -m pytest`
`python -m pytest --cov=app --cov=auth --cov=db --cov=orders --cov=rules --cov-report=term-missing`

A CI executa compilação e testes no GitHub Actions. Os resultados devem ser conferidos na aba Actions.

## Fluxo
Autenticar, cadastrar pedido, filtrar, registrar personalização, validar e liberar para produção. Use somente dados fictícios. O arquivo do banco fica em instance/, excluído do Git.

## Limites
A versão inicial registra referência textual da logomarca, não faz upload de arquivos. Não possui integração com ERPs, módulos financeiros ou painel gerencial opcional. Segurança, desempenho, acessibilidade e validação com usuários reais precisam de verificação adicional antes de uso operacional. O ambiente de desenvolvimento não é um servidor de produção.
