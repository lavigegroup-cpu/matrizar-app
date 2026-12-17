# Matrizar — código do aplicativo
Cópia preparada para desenvolvimento, derivada da revisão 948b93e4109d (6 de setembro de 2026). Contém a interface Next.js em `web/` e o motor de conversão para bordado em `engine/`. Não é um backup de produção.
## Desenvolvimento
* Web: use uma versão de Node compatível com o projeto, rode `npm ci` em `web/` e depois `npm run dev`. Copie `web/.env.example` para `web/.env.local` e configure somente valores de um ambiente de testes.
* Motor local: a partir de `engine/`, crie um ambiente Python usando a versão em `.python-version`, instale `requirements.txt` e execute `uvicorn app.main:app --host 127.0.0.1 --port 8000`. Não exponha o motor na Internet apenas para testar.
* Login e DB: configure um projeto Supabase separado, com redirecionamentos locais e dados fictícios. As migrações incluídas são incrementais de comércio; confira o esquema-base antes de aplicá-las. Não há dump nem dados de produção.
* Pagamento: use somente ambiente de testes e credenciais próprias de teste. O webhook não precisa ser exposto nem ligado ao Wiven real para trabalhar na interface. Deixe a opção de aceitar eventos em dev desligada por padrão.
## Limites desta cópia
Não inclui landing, histórico Git, mídia de divulgação/depoimentos, arquivos de configuração pessoal, envs reais ou fixtures web. URLs antigas de suporte/produção foram substituídas por exemplos. Se alguma tela referenciar mídia original, use um arquivo demonstrativo autorizado ou ajuste a referência. Sintaxe dos arquivos Python e JSON conferida; build, acesso ao Supabase e fluxos integrados não foram homologados neste pacote.
