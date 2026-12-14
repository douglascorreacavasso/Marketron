# Rodada — início da narração e ducking

Base: 6c99343058e98523262a9686531b86ee4c07b5f5.

O estúdio aceita início da voz em décimos de segundo e redução automática de música de 0 a 80%. O servidor verifica se o WAV cabe no tempo restante, antes de iniciar os motores; prévia e exportação usam o mesmo mixer. Detector de pico em blocos de 10 ms, limiar de 500 unidades PCM após ganho da voz, suavização de ataque (constante de 40 ms) e retorno (250 ms). A voz muda de posição sem alterar a duração do vídeo. Configuração gravada no roteiro; padrão da API anterior continua início 0 e redução 0. Na interface, redução inicial 60%, editável. Proteção global de pico mantida.

Validação: sintaxe JavaScript conferida; três testes Python acrescentados. Execução integrada, áudio real, MP4 e WebView Windows pendentes. Ducking é detecção de amplitude, não reconhecimento de fala; ruídos também podem ativá-lo. Sem importação MP3, edição de forma de onda ou nova dependência.
