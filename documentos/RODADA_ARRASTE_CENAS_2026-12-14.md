# Rodada — organização de cenas por arraste

14/12/2026. Base: 80ba06750a862beac0030afc8526d5071feca97f.

Alça de arraste nas cenas, indicadores de inserção antes/depois, reordenação por movimento estável e manutenção dos botões de teclado. Duplicar cena copia chamada e foto, redistribuindo os tempos dentro do limite de seis. Reordenar conserva a duração e as referências explícitas; o modo de foto automático continua posicional. Atualização da validação ao trocar a foto. O motor e o player permanecem os mesmos.

Validação: parser JavaScript aceitou app.js; 274 verificações isoladas da lógica de movimento, posição de inserção e rejeição de índices inválidos executadas. Não houve execução do WebView, drag-and-drop real ou renderização FFmpeg nesta sessão. Arraste nativo HTML5 voltado a desktop; em tela sensível ao toque, usar os botões. Não altera o VA nem cria publicação. Não foram adicionadas dependências, IA ou serviços pagos.
