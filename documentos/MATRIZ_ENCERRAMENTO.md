# Matriz de encerramento — Marketron

Referência: ESPECIFICACAO_MARKETRON_VA.md, seções 3–11, e pendências acumuladas. Esta matriz é de engenharia, não certificação. Não atribuir 100% enquanto houver requisitos parciais, não verificados ou testes de instalação ausentes.

| Área | Estado | Evidência / pendência |
|---|---|---|
| Catálogo local e VA | Parcial | Cadastro, carrossel, importação local; revisar conflitos, revisões, CSV/JSON e isolamento do VA |
| Estratégia orgânica | Implementado nesta rodada, validação pendente | Modelos persistentes, público, mensagem, canais, frequência, cópia por campanha, prévia M03; segmentação analítica e edição de modelos ainda faltam |
| Texto | Parcial | M04 e revisão; editor de texto e biblioteca de modelos por canal a completar |
| Imagens | Parcial | M05, paletas e auditoria; logos, camadas, edição livre, PNG e biblioteca de ativos |
| Vídeo | Parcial | M06, cenas, transições, prévia, MP4 condicional; legendas, SRT e edição avançada |
| Áudio | Parcial | WAV, mixagem, recorte, ducking, auditoria; MP3, filtros, normalização, redução de ruídos |
| Concorrência / Radar | Parcial | Comparação local, histórico, janelas; coleta externa autorizada e oportunidades |
| A/B / aprendizado | Parcial | Testes de proporções, aprovação e preferências; validação de dados e ciclo de aprendizado |
| Agenda / publicação | Parcial | Aprovação, pacote local, fila; perfis versionados, ZIP/CMP, confirmação remota e retomada |
| Orquestração | Parcial | Validação, ordem e interrupção; dependências configuráveis e retomada segura |
| Integrações | Parcial | VA local e detecção de programas; contratos reais, capacidade, custo, retorno e validação |
| Identidade / modo aula | Não homologado | Conferir telas reais, ícone, splash e tutorial de todos os fluxos |
| Distribuição Windows | Não homologado | Instalador único atualizado, instalação limpa, atualização, rollback, CI Windows e release comprovada |
| Segurança / regressão | Parcial | CI Linux anterior 136 testes + autoteste; executar nova suíte, revisar proteção de uploads, dados legados e testes completos |
 
## Aceite de encerramento

- Cada requisito deve apontar para código, teste executado e evidência funcional; não confundir documentação com implementação.
- Homologar fluxo completo com produto local sem integrações e produto VA somente leitura; validar exportação, aprovação e ausência de falsa publicação.
- Validar Windows e instalador, atualização e preservação de dados; publicar evidências e release apenas quando aprovadas.
- Não prometer desempenho de marketing; diferenciar métricas observadas de estimativas e dados demonstrativos.

## Arquitetura dos quatro especialistas — revisão de 16/12/2026

O desenho histórico foi recuperado no documento 49, seção 45, da Documentação Base. O gerente Marketron e os quatro especialistas independentes (Pesquisador de Marketing, Criador de Conteúdo, Publicador, Analista de Marketing) têm especificações V1 individuais em [planejamento/Marketron](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/tree/30b9b80a873b18910a884ecfac7e63495214b4ff/planejamento/Marketron). Estado: desenho publicado; implementação autônoma e homologação pendentes. O Pesquisador deve investigar técnicas e padrões de marketing externos e adaptá-los aos produtos próprios; o Analista mede os resultados internos. Publicador usa CMP como transporte, sem duplicar contas/APIs. Nenhuma retirada dos motores atuais antes de equivalência comprovada. Wordflow/Warflow não é programa aprovado, conforme catálogo corrigido; a referência legada na configuração precisa ser corrigida em rodada de implementação. O aceite de 100% inclui os quatro especialistas e seus contratos, além dos requisitos existentes.
