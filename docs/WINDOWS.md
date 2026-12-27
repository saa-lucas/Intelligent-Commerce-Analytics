# Execução no Windows

Para ver os resultados imediatamente, extraia o ZIP e abra Commerce-Brief.html em um navegador. Não há conexão externa nesse arquivo. A demonstração demo\ICA.pbip funciona sem banco. Clique em Atualizar para carregar os dados incorporados. O relatório powerbi\ICA.pbip usa o PostgreSQL conforme o procedimento abaixo.

## Instalação inicial

1. Extraia para uma pasta curta, como C:\Projetos\ICA. O pipeline baixa a base automaticamente. Para usar uma cópia local, coloque o arquivo original em data\olist.zip. Evite executar de dentro do ZIP.
2. Instale [Python 3.12 x64](https://www.python.org/downloads/windows/) com o launcher, [PostgreSQL 16 ou 19](https://www.postgresql.org/download/windows/) com ferramentas de linha de comando e [Power BI Desktop](https://powerbi.microsoft.com/desktop/). Git é opcional para rodar. Docker, AWS e Node não são necessários.
3. Use um servidor de desenvolvimento local com porta 5432 e autenticação por senha. O script SQL cria um banco e dois papéis novos. Se já existirem objetos com esses nomes, pare e confira a propriedade. Não reutilize um banco compartilhado.
4. Abra o PowerShell na pasta que contém pyproject.toml. Ajuste a versão no caminho do psql conforme sua instalação. Execute uma vez como usuário administrador apenas do PostgreSQL. A conta Windows pode ser comum.

```powershell
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -h localhost -U postgres -d postgres -f .\scripts\create_database.sql
.\scripts\Setup.ps1
```

O psql pode solicitar a senha do administrador e a criação das senhas de ica_owner e ica_bi. Escolha senhas locais diferentes e guarde-as fora do projeto. A instalação Python requer internet. O script preserva .env existente. Se o Windows bloquear scripts baixados, revise os arquivos e use a opção Desbloquear nas propriedades dos dois PS1, caso permitida. Não é necessário desabilitar a política global.

## Carga

Confira .env. O padrão é localhost, porta 5432, banco intelligent_commerce, usuário ica_owner. Variáveis PG já definidas no processo têm precedência. Nunca coloque senha na linha de comando ou no Git.

```powershell
.\scripts\Run.ps1 -Rebuild
```

A senha pedida é do ica_owner. O script restaura a variável de senha da sessão ao terminar. Para pgpass configurado, acrescente -UsePgpass. Sem -Rebuild, executa apenas os testes sobre o banco existente. A reconstrução elimina e recria raw, staging, dw e analytics com CASCADE. Objetos dependentes externos também podem ser removidos. Use exclusivamente o banco dedicado. audit é preservado.

Espere 32 testes aprovados e seis arquivos novos em out. Abra summary.csv em um editor e confira 92580 pedidos e 12342450.49 de GMV. O separador é vírgula e o decimal é ponto. Para reexecutar as 20 consultas e salvar os resultados em out, use o comando abaixo com pgpass configurado para o proprietário.

```powershell
.\.venv\Scripts\python.exe scripts\audit.py
```

## Power BI Desktop

Abra powerbi\ICA.pbip. Se o Desktop solicitar suporte a projetos, PBIR ou TMDL, habilite os recursos correspondentes disponíveis na sua versão e reinicie. Clique em Atualizar. Use o conector PostgreSQL e as credenciais de banco de ica_bi. Não há dados importados nem senhas no projeto. Para outra porta, atualize .env e os três PostgreSQL.Database nos arquivos de powerbi\ICA.SemanticModel\definition\tables com o Desktop fechado. Para falhas de certificado, configure a confiança do servidor local conforme a política do seu ambiente.

### Roteiro de aceitação externo

| Operação | Resultado esperado |
|---|---|
| Abrir o projeto e atualizar | 92.580 linhas em Orders, 577 em Calendar e 27 em Geography |
| Limpar filtros | GMV 12.342.450,49, entregues 89.860, ticket 137,35, atraso 6,83% |
| Selecionar 2018-07 | GMV 867.953,46, 6.159 entregues, crescimento de 1,39% na tabela mensal |
| Limpar mês e selecionar RJ | 11.587 entregues, 1.453 atrasados, 12,54% de atraso |
| Passar o mouse sobre uma barra de estado | Página de tooltip com indicadores filtrados |
| Clicar com o botão direito na barra de RJ | Drillthrough para State detail, somente RJ |
| Conferir a página Delivery sem filtros | Timed 89.852, negativas 13,03% e 63,69% no grupo Late |
| Conferir a medida pós-entrega para Late | 20,09%. A medida filtra respostas com early_review falso |
| Revisar visualmente | Sem campos quebrados, rótulos ilegíveis ou cartões cortados |

As páginas usam as abas nativas. Os seletores são locais a cada página. O layout ainda precisa dessa inspeção no Desktop. Se houver erro de abertura, registre versão, mensagem e arquivo citado antes de editar. Uma rota de diagnóstico é abrir a definição pelo arquivo ICA.Report\definition.pbir. Não apresente o HTML como captura do Desktop.

## Problemas comuns

- Porta recusada. Verifique o serviço PostgreSQL e o número da porta. O servidor deve estar iniciado.
- Arquivo diferente. Confira a versão da base original da Olist indicada no README. O pipeline compara os nove hashes internos. Não altere os hashes para forçar a carga de uma versão desconhecida.
- Conexão recusada ao executar scripts opcionais. O Run.ps1 usa senha somente durante seu processo. Configure pgpass em %APPDATA%\postgresql\pgpass.conf para execuções diretas.
- Acesso negado no Power BI. Confirme que ica_bi existia antes do rebuild e que está usando credenciais do tipo banco de dados.
- Testes encontram dados divergentes. Verifique out/checks.csv, audit.runs e qual servidor está selecionado antes de reconstruir.
