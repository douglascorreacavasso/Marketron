# Rodada — aprovação e fila de anúncios

14/12/2026. Base: a574789f6f78f0b878d4b3e66e9d3268f6e6edf6.

A aprovação repetida podia gerar publicações duplicadas e devoluções para ajuste deixavam tarefas prontas. A decisão agora é transacional, valida canais, elimina repetição de histórico idêntico e não cria outra tarefa ativa para a mesma peça/canal. Ajuste cancela filas locais pendentes e horários planejados, sem alterar publicações confirmadas. M09 filtra peças aprovadas/agendadas e revalida antes de concluir o pacote. Nenhum envio externo é efetuado.

Limites: pacotes já entregues externamente não são revogados; a UI comunica o descarte necessário. A fila antiga pode conter duplicatas anteriores; não foram apagadas automaticamente. A concorrência de outros produtores de fila (ex. agenda) ainda exige auditoria específica.

Testes de regressão adicionados para repetição, ajuste, reaprovação e canal inválido. Não executados nesta sessão; validar com python -m unittest discover -s testes -v. Nenhuma alteração visual ou no ícone.
