# NTSL Studio

Aplicação pessoal em português para criar, revisar e versionar robôs e indicadores do Profit Pro. A compilação e a simulação acontecem no Profit. O Studio não opera na corretora.

## Instalação

Com o Docker Desktop em modo Linux e o Docker Compose disponíveis, execute na raiz do projeto

```powershell
docker compose build api web
docker compose up -d
docker compose ps
```

Abra [localhost:3080](http://localhost:3080). Aguarde a primeira sincronização em Central NTSL. O download do manual e do modelo multilíngue requer internet. O worker confere atualizações semanalmente. Se a busca semântica estiver indisponível, a pesquisa por texto continua funcionando.

## Configuração e uso

1. Crie uma chave no [Google AI Studio](https://aistudio.google.com/apikey). Em Configurações, cole a chave e clique em **Salvar e conectar**.
2. Escolha o modelo e use **Salvar e testar modelo**. O teste consome uma pequena requisição. Se seu modelo não aceitar o formato estruturado ou estiver sem cota, escolha outro.
3. Crie um robô ou indicador e descreva as regras. Use Shift+Enter para novas linhas. O botão Copiar leva o código inteiro ao Editor de Estratégias do Profit.
4. Após compilar, confirme a compilação ou use **Corrigir erro do Profit** e cole o log referente à versão aberta. A verificação local é parcial e pode emitir falsos positivos. Confira as regras e teste no simulador antes de qualquer uso real.
5. Em Backtest, envie o CSV da aba Operações com Abertura e Res. Operação em reais. Confira as linhas ignoradas. O saldo e o drawdown usam resultados ordenados por abertura. Horários sem informação de hora aparecem às 00h. A opção de análise envia as métricas e o código ao Gemini.
6. Projetos permite exportar JSON com o histórico e importar cópias. Esse arquivo inclui conversas, código e relatórios. Guarde-o fora do Git.

## Dados e privacidade

A interface não tem login. Use somente em máquina confiável. Mantenha o endereço de publicação em 127.0.0.1 e não exponha os serviços à rede. O banco confia na rede interna isolada do Compose. Outros processos com acesso local podem usar o serviço.

A API armazena a chave do Gemini com AES-256-GCM no banco. O segredo de criptografia reside no volume keys. O volume db guarda projetos, configurações e o índice. O volume cache guarda o modelo local de embeddings. Pessoas com acesso administrativo ao Docker podem ler esses volumes. Não execute docker compose down -v se quiser preservar os dados.

O Gemini recebe instruções, histórico recente, código, logs fornecidos e trechos relevantes da base, inclusive de documentos pessoais. Evite dados sensíveis. O contador considera gerações do chat e revisões automáticas. Verifique custos e cotas no Google.

## Manutenção e testes

```powershell
docker compose logs --tail 40 api worker
docker compose exec -T api python -m unittest -v
docker compose stop
docker compose start
```

Para testar a interface em uma instalação de teste com Chrome e Node, instale playwright-core via npm e execute `node tests/smoke.mjs`. O teste cria um indicador temporário, confere versões e CSV e apaga apenas esse projeto.

O frontend Next.js encaminha /api para FastAPI. O worker atualiza o [manual NTSL](https://www.nelogica.com.br/manual-ntsl/index.html?lang=pt-br) em transação e calcula vetores locais com FastEmbed. PostgreSQL com pgvector combina busca lexical e semântica. O chat usa a [Gemini API](https://ai.google.dev/api/models). Projeto independente, sem vínculo oficial com a Nelogica ou o Google.
