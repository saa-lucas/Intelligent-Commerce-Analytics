# Auditoria técnica da V1.0

**Parecer.** O núcleo local passou nos critérios executados para o snapshot fornecido. O relatório Power BI permanece em aceite parcial. Não há evidência de operação contínua em produção. A auditoria foi feita no mesmo ambiente de desenvolvimento.

## Evidência rastreável

| Escopo | Resultado | Caminho dentro de evidence |
|---|---|---|
| Python 3.12.16, PostgreSQL 16.2, Linux x86-64 | Instalação limpa em venv, carga como ica_owner sem superusuário | linux-dependencies.txt, rebuild.txt |
| Integridade | Nove arquivos identificados por SHA-256, 52 colunas perfiladas | profile.csv e ../sources.json |
| SQL | 12 controles com zero violações, além de PKs, FKs e checks | checks.csv |
| Testes | 31 passaram. Vinte deles verificam execução e presença de resultados das perguntas SQL | pytest.txt |
| Reexecução | As quatro fatos ordenadas pela chave e os seis CSVs tiveram hashes idênticos em duas cargas | rebuild.txt, runs.txt |
| Recuperação | Divisão por zero injetada após COPY. OID, contagem e GMV integral permaneceram iguais | rollback.txt |
| Permissões | ica_bi consultou as três views. Sem UPDATE em bi_orders ou USAGE em raw | queries.txt, reader.txt |
| Consultas | Q01 a Q20 com resultados arquivados. Planos reais de Q01, Q08 e Q17 | Q*.csv e Q*.json |
| PBIR | 35 arquivos validados contra 11 esquemas Microsoft, zero erros | pbir.txt |
| TMDL | Microsoft.AnalysisServices 19.120.4, .NET 8, TmdlSerializer.DeserializeDatabaseFromFolder, 3 tabelas, 19 medidas, 2 relações | tmdl.txt |
| Relatório | Verificação das colunas contra as views, das referências dos visuais contra o modelo e das caixas contra o canvas | pytest.txt |
| Windows | Parser PowerShell 7.4.7 no Linux aceitou os dois scripts | powershell.txt |
| HTML | Chromium 131 em 1440 e 390 px, duas telas, todos os meses | browser.txt, overview.png, service.png |

O teste de rollback executa a função de construção dentro de uma transação e substitui temporariamente o diretório SQL por uma falha controlada. O teste não reproduz falta de disco, desconexão ou queda do servidor. Os IDs das execuções no arquivo runs.txt pertencem ao banco limpo da validação final. Tentativas de desenvolvimento anteriores foram descartadas antes desse ensaio. Entre as correções feitas estão o alias SQL de data, a serialização de Decimal no log e a desambiguação do pagamento em Q10.

## Achados e riscos

- Quadro integral. 99.441 pedidos, 112.650 itens, 103.886 pagamentos e 99.224 avaliações. Há 547 pedidos com várias avaliações, 551 respostas excedentes. As respostas originais permanecem na fato. Trocar a seleção para a primeira nota muda 187 notas na janela e desloca a proporção negativa de 13,027% para 13,016%.
- Oito entregues carecem de data de chegada. Atraso fica desconhecido. Há 1.359 aprovações posteriores ao envio e 23 chegadas anteriores ao envio. Não use esses registros para determinar tempos de etapas sem tratamento adicional. O indicador ponta a ponta usa compra e recebimento.
- Há 303 diferenças acima de um centavo entre pagamentos e itens mais frete e um pedido sem pagamento no arquivo completo. Na janela, há 268 diferenças em entregues. Reconciliar a origem prova preservação de valores, não equivalência entre fontes. A causa dessas diferenças permanece aberta.
- Foram identificados 610 produtos sem categoria e 13 produtos com categoria sem tradução. Medidas físicas ausentes permanecem nulas. Coordenadas médias não determinam rotas. O relatório usa a UF do pedido.
- Não foram deduzidas receitas da plataforma, devoluções, ganho incremental, churn, CAC ou lucro. A janela de 19 meses é uma escolha analítica explícita. 6.861 pedidos ficam fora do recorte. O GMV integral de 13.221.498,11 no teste de rollback usa todas as datas.
- A Q01 consulta só 19 linhas e levou 0,012 ms na captura. Q08 e Q17 levaram 47,784 e 62,214 ms. São observações isoladas de EXPLAIN ANALYZE com buffers. Não há benchmark comparativo de índices ou garantia de desempenho. Uma leitura sequencial pequena pode ser a melhor opção.
- Uso local e dedicado. O rebuild adquire um advisory lock na conexão antes de alterar schemas. DROP CASCADE pode atingir dependências externas. Não criar objetos de terceiros ali. O download inicial ocorre antes do lock, então não iniciar simultaneamente duas primeiras instalações no mesmo diretório. Erros de download e de hash precedem o registro SQL. Falhas na exportação local após commit não desfazem o banco. Se um processo for interrompido, audit.runs pode manter status running.
- A ingestão rejeita divergência de versão integralmente. As inconsistências conhecidas ficam sinalizadas ou fora do denominador adequado. Não há reparo automático nem uma fila de rejeições por linha. É uma fotografia histórica com recarga integral.
- O papel ica_bi tem acesso restrito às três views do projeto no banco de teste. Ele vê IDs anonimizados de pedidos. Não usar o arquivo importado em distribuição pública sem revisar termos e exposição de dados. SQL não foi testado com múltiplos usuários concorrentes.
- O pipeline foi validado sobre o PostgreSQL temporário instalado no ambiente de execução, com papéis locais e sem autenticação pessoal. Em validação posterior no Windows, a criação do banco e dos papéis, a carga e os 32 testes funcionaram no PostgreSQL 19. A atualização do relatório conectado também foi confirmada.
- A leitura do TMDL não executa DAX nem Power Query. A validação de esquema não garante que o Desktop aceite toda combinação de funções, tema, seleção, tooltip ou drillthrough. O pacote não contém PBIX. Ver WINDOWS.md. O HTML é independente e não valida o mecanismo do Power BI.
- Sem infraestrutura AWS, CI, dbt, modelos inferenciais ou assistente nesta entrega.  A base e os resultados derivados têm atribuição no README.
