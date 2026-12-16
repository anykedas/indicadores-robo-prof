# NTSL Studio

Aplicação pessoal em português para criar, revisar, simular e versionar robôs e indicadores do Profit Pro. A compilação oficial acontece no Profit. O Studio não opera na corretora.

## Instalação

No Windows, instale o Docker Desktop com contêineres Linux, [baixe o ZIP](https://github.com/anykedas/indicadores-robo-prof/archive/refs/heads/main.zip) e extraia-o. Na pasta que contém compose.yaml, abra o PowerShell e execute `powershell -NoProfile -ExecutionPolicy Bypass -File .\Iniciar.ps1` após conferir o script. O comando vale só para esse processo. Também é possível usar os comandos Docker abaixo, sem executar o script. Não é preciso instalar Node nem Python no Windows.

Para levar seus projetos a outro computador, use Projetos → Backup no antigo e Projetos → Importar no novo. O JSON contém código, versões, confirmações, logs, conversas e resultados. A importação cria cópias, portanto importe uma única vez. Transfira-o em privado. Reconfigure os provedores e reenvie eventuais documentos pessoais. Os exemplos e o manual são baixados no primeiro uso. As séries são baixadas sob demanda. Não compartilhe o banco, as chaves ou os backups pelo GitHub.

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

## Otimizador automático

Em um projeto de robô, abra **Backtest**, escolha a série ou CSV e confira datas, custos e slippage. Clique em **Detectar parâmetros**. Revise a grade sugerida antes de clicar em **Otimizar robô**. Separe alternativas por vírgulas, com ponto decimal. Um valor único mantém o campo fixo. Mantenha quantidades fixas para comparar com a mesma exposição.

- O reconhecimento cobre inputs numéricos usados, comparações simples com constantes à direita e argumentos numéricos de Media, MediaExp, Highest, Lowest e BollingerBands. Janelas literais iguais são alteradas juntas. Para controlar períodos iguais separadamente, use inputs com nomes distintos. O interpretador aceita apenas o subconjunto local. No PhiCube PreçoTempo, um sinal contrário fecha a posição e sinais repetidos são ignorados.
- A grade aceita 2 a 64 combinações, com até 12 milhões de combinações × candles × etapas e orçamento de 260 segundos. Para séries longas reduza os intervalos. O primeiro treino usa a primeira metade dos pregões. Cada uma das 2 a 5 etapas seguintes testa em pregões distintos, ampliando o treino com todos os pregões já observados. O teste começa sem posição, com indicadores aquecidos, e liquida no fechamento final da etapa.
- Após o mínimo de operações, a seleção prioriza lucro positivo, depois melhora simultânea de lucro e drawdown realizado frente ao original, depois lucro dividido pelo drawdown com piso de R$ 1. Sem lucro positivo, mostra a alternativa de menor prejuízo. A validação compara os resultados líquidos concatenados com o original nos mesmos intervalos. Revisar grades repetidamente com base nesses testes reduz sua independência.
- Monte Carlo gera 1.000 sequências do mesmo tamanho por sorteio com reposição das operações líquidas de teste, com semente 42. P5 é o percentil 5 do resultado e P95 o percentil 95 do drawdown realizado. O sorteio não preserva dependência temporal nem estima perdas intrabar.
- Copie ou baixe o NTSL da última etapa ou use **Salvar como nova versão** para guardar o estudo no projeto e abrir o código ajustado preservando o original. O resultado agregado usa parâmetros diferentes ao longo do tempo. Execute um novo backtest para avaliar a versão fixa e confira a compilação no Profit.

## Backtest local

Em **Analisar com IA**, a análise aparece no próprio relatório, com opção de nova tentativa. O Studio envia ao provedor as métricas, horários agrupados, dias e parâmetros, sem código, arquivo bruto ou histórico do chat. Os resultados de IA são salvos separadamente no relatório importado e na simulação local.

### Ranking da biblioteca

Abra [o ranking local](http://localhost:3080/ranking.html) ou o arquivo web/public/ranking.html. O estudo é fixo e reúne quatro cenários por arquivo. A página tem filtros e exportação em CSV. Em [benchmarks](benchmarks/README.md) estão resultados, metodologia e instruções de reprodução. As adaptações experimentais do lote não fazem parte do interpretador interativo.

Abra um robô e selecione Backtest. Escolha uma série ou importe um CSV de candles com Data, Hora, Abertura, Máxima, Mínima e Fechamento. Selecione o intervalo, valor por ponto, custo por contrato para ida e volta e slippage em pontos por lado. Clique em Executar backtest. O último resultado da simulação e o último relatório importado são mantidos separadamente. O CSV de candles não é salvo.

Os históricos de terceiros são amostras fixas baixadas na primeira consulta e mantidas no volume cache. Veja [WIN 5 min](https://github.com/Bielhpp/MarketPrediction_WinfutBr-CandlestickChart), primeira planilha, [WDO 5 min](https://github.com/cpjost/MME9-WDOFUT) e [WIN/WDO 15 min](https://github.com/geansm2/win-arbitrage-research). As séries podem ter ajustes, lacunas e preços diferentes dos contratos efetivos.

O interpretador local é restrito a entradas numéricas, variáveis, condições, OHLC, Media, MediaExp, Highest, Lowest e BollingerBands de preços, índices históricos constantes e ordens a mercado. A média exponencial é iniciada com a média simples. A posição pode atravessar pregões. O sinal no fechamento é executado na próxima abertura. A última posição é encerrada no último fechamento. Os preços na tabela são brutos e o resultado líquido desconta custos e deslizamento. O drawdown considera operações encerradas. Não há simulação de book, margem, impostos, ordens pendentes, stops, parciais, múltiplas ordens por candle ou rolagem de contratos. O motor não reproduz todas as semânticas de NTSL. Use esses resultados como estimativas.

Para o teste de interface, execute `node tests/backtest.mjs` com Chrome e playwright-core instalados.

## Provedores e servidor local

Em Configurações, selecione Gemini, LM Studio, OpenRouter ou OpenAI compatível. Salve a conexão para carregar os modelos e teste um modelo para ativá-lo. Cada perfil mantém sua própria configuração. Não há troca automática para outro provedor em caso de falha.

- [LM Studio](https://lmstudio.ai/docs/developer/openai-compat) — carregue o modelo no PC com GPU, inicie o servidor e habilite o acesso pela rede local. Informe a URL real, por exemplo `http://192.168.1.50:1234/v1`. Permita a porta apenas na rede confiável. Se o servidor exigir autenticação, informe o token. Para o próprio host Docker, use `host.docker.internal`. Ajuste o contexto conforme a memória disponível e o tamanho do histórico e dos documentos.
- [OpenRouter](https://openrouter.ai/docs/api/reference/overview) — use uma chave própria. O catálogo pode listar modelos com saldo ou permissões adicionais.
- Outros serviços devem oferecer uma URL base HTTPS, listagem em GET /models e POST /chat/completions. O modelo precisa devolver JSON de texto com os campos message e code.

## Biblioteca e aprendizado

A Central NTSL mostra referências externas e memória pessoal separadamente. O worker carrega revisões fixas dos projetos MIT [automations-ntsl](https://github.com/ivo-junior/automations-ntsl), [trading-indicators](https://github.com/Itisfilipe/trading-indicators) e [profit-ntsl-risco](https://github.com/RMandarino/profit-ntsl-risco). Os exemplos são lidos como texto, filtrados e deduplicados. Cada exemplo apresenta a fonte e a licença. A seleção automática não comprova compilação ou desempenho.

Use Corrigir erro do Profit na versão que falhou. O log fica associado ao código. Ao confirmar a compilação da correção, o Studio passa a consultar a diferença e o código confirmado em solicitações relacionadas do mesmo tipo. A recuperação de referências não altera os pesos do modelo. Logs antigos sem vínculo explícito não são associados por aproximação.

Em Versões, retire registros da memória ou reinclua-os. Em Central NTSL, pause a recuperação entre projetos. A pausa não remove o histórico do projeto aberto. Exportações e duplicações incluem informações das versões. Antes de usar a memória, confira a procedência dos backups importados.

## Dados e privacidade

A interface não tem login. Use somente em máquina confiável. Mantenha o endereço de publicação em 127.0.0.1 e não exponha os serviços à rede. O banco confia na rede interna isolada do Compose. Outros processos com acesso local podem usar o serviço.

A API armazena a chave do Gemini com AES-256-GCM no banco. O segredo de criptografia reside no volume keys. O volume db guarda projetos, configurações e o índice. O volume cache guarda o modelo local de embeddings. Pessoas com acesso administrativo ao Docker podem ler esses volumes. Não execute docker compose down -v se quiser preservar os dados.

O provedor ativo recebe instruções, histórico recente, código, logs fornecidos e trechos relevantes da base, inclusive de documentos pessoais e da memória habilitada. Evite dados sensíveis. O contador considera o consumo informado nas gerações do chat e revisões automáticas. Verifique custos e cotas com o provedor.

## Manutenção e testes

```powershell
docker compose logs --tail 40 api worker
docker compose exec -T api python -m unittest -v
docker compose stop
docker compose start
```

Para testar a interface em uma instalação de teste com Chrome e Node, instale playwright-core via npm e execute `node tests/smoke.mjs`. O teste cria um indicador temporário, confere versões e CSV e apaga apenas esse projeto.

O frontend Next.js encaminha /api para FastAPI. O worker atualiza o [manual NTSL](https://www.nelogica.com.br/manual-ntsl/index.html?lang=pt-br) em transação e calcula vetores locais com FastEmbed. PostgreSQL com pgvector combina busca lexical e semântica. O chat usa a [Gemini API](https://ai.google.dev/api/models). Projeto independente, sem vínculo oficial com a Nelogica ou o Google.
