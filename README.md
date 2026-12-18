# GMJ Recovery Pro — USB Universal

Aplicativo portátil de manutenção de computadores.

[Baixar o executável da versão estável](https://github.com/rikardo1990-a11y/GMJ-Recovery-Pro/releases/latest/download/GMJ-Recovery-Pro.exe) · [Versões publicadas](https://github.com/rikardo1990-a11y/GMJ-Recovery-Pro/releases)

## PC lento

No Windows em execução, abra **PC lento → Analisar e corrigir** e reproduza a lentidão. Revise os sinais, os programas com maior consumo e as correções disponíveis. A comparação e o PDF ficam na mesma janela.

[Guia de uso, limites e cuidados](src/pc-lento/Guia.md)

## Atualização

O aplicativo consulta versões estáveis deste repositório. Mantenha o EXE aberto no Início, com internet e sem tarefa em andamento. Se a atualização automática estiver desativada, clique em **Atualizar aplicativo**. A ISO de recuperação continua separada e só é gerada por solicitação.

O EXE não possui assinatura digital. O SHA-256 permite conferir a integridade do arquivo. Teste em mídia de bancada antes do uso profissional.

## Desenvolvimento

O fluxo de publicação reconstrói o pacote a partir do ZIP de base e das alterações em `release-patches`. O código de desempenho fica em `src/pc-lento`. A validação inclui testes das regras, leituras reais no Windows, interface, exportação PDF, metadados e abertura do executável final. A publicação ocorre somente em `main` após essas etapas.

Mantenha ISOs, drivers de terceiros, credenciais, backups e dados de computadores fora do repositório. O ambiente de boot é gerado localmente com os componentes oficiais da Microsoft.
