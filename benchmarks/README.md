# Comparativo histórico de estratégias

O relatório estático em web/public/ranking.html contém os 240 cenários e seus links originais. Não contém credenciais, projetos particulares ou arquivos brutos do mercado. Os exemplos sob licença MIT vêm de [automations-ntsl](https://github.com/ivo-junior/automations-ntsl/tree/b38945c821cc3ed22468577459c7a3836e5527c9) e [profit-ntsl-risco](https://github.com/RMandarino/profit-ntsl-risco/tree/2fdb2d2fa2ad7b2cf8c64339ae49111cb299200c). As licenças estão disponíveis com cada arquivo em Central NTSL.

O lote usa um tradutor de pesquisa separado do editor e identificado pelo hash dos códigos. Os arquivos não são executados como Python. O tradutor substitui aliases em português, remove elementos visuais e pré-calcula indicadores com janelas causais. Entradas a mercado são executadas na abertura seguinte. Na classificação principal são considerados sistemas simples de um contrato a mercado, com ao menos 30 saídas, sem duplicar as regras de entrada e saída. Somente resultados positivos são exibidos no filtro inicial. Para comparar lucros e perdas consulte Todos os testes.

As hipóteses de execução estão no relatório. Os resultados experimentais servem ao diagnóstico, não à escolha de estratégias. As aproximações incluem pivôs com confirmação atrasada, limites em grades, ordens parciais, volumes de fontes diferentes, substituição de stops no lado de lucro por alvos, stops tratados por toque sem fila e ausência de execução tick a tick. Entradas repetidas na mesma direção são limitadas quando a estratégia não requer grade. Alguns arquivos têm regras contraditórias ou não encerram as operações. Um código sem entradas não é considerado lucrativo. A margem e o capital comprometido não foram modelados.

O índice é lucro líquido dividido pelo máximo drawdown do saldo realizado, desde um pico anterior. O campo mtm mede a queda máxima incluindo posições abertas no fechamento dos candles. Não há validação fora da amostra. A seleção entre vários testes pode favorecer o acaso.

## Reprodução

Com a aplicação iniciada e os 60 robôs carregados, rode na raiz em PowerShell:

```powershell
docker compose run --rm --no-deps -e PYTHONPATH=/app -v "${PWD}/benchmarks:/study" api python /study/run.py
```

O processo usa quatro processos locais e gera benchmarks/replay.json. São necessárias as fontes originais para recuperar os volumes. O resultado publicado fica em results.json. Para renderizar novamente o HTML publicado a partir dele, rode `node benchmarks/render.mjs` com Node instalado.

Campos auxiliares em results.json: idx identifica o arquivo no lote, n conta saídas, maxqty é a maior posição absoluta, forced registra liquidação final, amb conta candles de conflito e invalid conta conversões de stops em alvos por avaliação. Esses dois últimos contadores não são quantidades de operações.
