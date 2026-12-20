## PC lento no Windows

Abra o GMJ Recovery Pro pelo pendrive com o Windows já iniciado. Escolha **PC lento** na tela inicial ou **SOS Windows → Windows lento**. Repita a tarefa que costuma demorar. A análise inicial usa 12 amostras, com intervalo de pelo menos um segundo. Para um problema intermitente, selecione **Análise longa** para colher 45 amostras. A consulta de histórico pode levar mais alguns segundos.

- **Diagnóstico** mostra as causas prováveis em ordem de atenção. O aviso de armazenamento vem primeiro. Se aparecer, salve os dados importantes antes de testar o disco. Um evento pode pertencer a outra unidade.
- **Programas** lista os processos com maior uso de CPU, memória residente e entrada e saída. A entrada e saída também inclui rede e dispositivos. A memória compartilhada pode aparecer em vários processos.
- **Corrigir automaticamente** mostra as ações aplicáveis para revisar uma única vez. O botão fica desativado sem ação indicada ou quando a leitura tem mais de dois minutos. Em caso de pouca RAM, salve o trabalho e use o Gerenciador de Tarefas para identificar aplicativos a fechar. Em caso de inicialização demorada, revise os aplicativos que iniciam com o Windows.
- **Antes e depois** compara os números e mostra o que foi aplicado ou ignorado. Repita a tarefa sob a mesma carga. Use **Salvar PDF** para guardar o resultado local, incluindo o nome da máquina e dos programas.

A análise trata como persistente um sinal em pelo menos dois terços das amostras, com cobertura mínima de 75% do indicador principal. Os limites são critérios de triagem. CPU a partir de 85%, pressão de RAM, disco ocupado com fila ou atraso e pouco espaço são verificados separadamente. A ausência de dados aparece como n/d.

Com CPU alta, o programa pode reduzir temporariamente a prioridade de até três processos elegíveis da mesma conta e sessão, como navegadores e aplicativos de sincronização. Confere a carga novamente antes de agir. Também pode oferecer o plano Equilibrado se o computador estiver na tomada e em Economia. **Desfazer ajustes** restaura os ajustes temporários. O aplicativo tenta restaurá-los em até dez minutos ou ao fechar a janela normalmente. Se o aplicativo for encerrado à força, confira o plano de energia e as prioridades no Windows.

A limpeza opcional exclui de forma permanente apenas arquivos .tmp diretamente em AppData\Local\Temp do perfil atual, com criação e alteração de pelo menos 14 dias. Exige pouco espaço no disco do Windows, estado confirmado, ausência de alertas e seleção expressa. Arquivos alterados, vinculados, protegidos ou em uso são ignorados. A exclusão não pode ser desfeita. A variação do espaço livre pode incluir outras atividades.

O aplicativo não encerra programas, altera a inicialização, desativa serviços ou antivírus, formata o pendrive nem reinicia o Windows com essa função. No WinPE, a análise de processos do Windows instalado não está disponível. Use a verificação de disco.
