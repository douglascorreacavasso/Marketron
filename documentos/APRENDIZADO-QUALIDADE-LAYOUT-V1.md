# Marketron: aprendizado de auditoria técnica de layout

Em Estúdio → comparar prévias, o botão **Medir 3 composições e guardar
auditoria local** renderiza as composições equilibrada, texto e foto em
memória. O Designer M05 existente avalia presença de foto, truncamento
e contraste. Não gera arquivo publicável, não altera o briefing, não
aprova, não envia e não agenda. A prévia normal permanece sem escrita.

O motor usa frequências suavizadas dos resultados técnicos por formato,
faixa de comprimento, presença de foto/paleta e exibição de preço. A
sugestão usa apenas exemplos anteriores de outros produtos no mesmo
contexto e requer pelo menos três exemplos. Se não há suporte ou ganho
estimado suficiente, mantém a composição escolhida. O resultado novo é
gravado só após a previsão. Não existem segmentação de pessoas, dados de
performance publicitária ou inferências sensíveis. A decisão final ainda
requer inspeção da peça e as guardas existentes.

A tabela de aprendizado vive no SQLite do grafo, com 512 linhas recentes
e deduplicação por produto/contexto. Identificadores são HMAC locais:
nenhum texto, imagem, permissão ou credencial entra no modelo. A trilha de
experiência também recebe o evento de auditoria. O botão exige ação
explícita e o POST está restrito a JSON e origem loopback.

## Prova reproduzível

python -m unittest discover -s testes -p test_layout_learning.py

Seis projetos sintéticos de treino e outros seis projetos com texto
inédito no holdout, todos renderizados pelo Designer M05 real com imagem
procedural. Composição originalmente escolhida (foto): 3/6 sem avisos.
Melhor composição fixa do treino: 6/6. Sugestão aprendida: 6/6, mudando
só três escolhas originais. **Empata com o baseline forte**, não alega
melhora de precisão sobre ele. Formato sem suporte manteve a preferência.
Testado também pela rota HTTP local real com banco temporário e zero
rascunhos. Não mede apelo, CTR, sucesso comercial, impressão física ou
qualidade em outros projetos/formatos.
