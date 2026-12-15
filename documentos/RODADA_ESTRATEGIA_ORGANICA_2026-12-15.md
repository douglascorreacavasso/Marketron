# Rodada — estratégia orgânica e otimização com escopo

Base: fb35e8efad32eaf0d09d062749e6716f76ead26c. Execução anterior 49461196134: 110 testes aprovados e autoteste concluído, confirmando a correção das quatro falhas anteriores.

M03 usa métricas dos últimos 30 dias associadas ao produto (ou campanha explícita), distingue amostras suficientes (500 de alcance, 3 dias observados) de testes exploratórios e escolhe formatos compatíveis por canal. Horário sem histórico é sugestão de teste, não horário ideal comprovado. Sem campanha explícita, cria/reutiliza uma campanha planejada por produto; a transação evita repetir horários ativos da mesma campanha. Não muda status de campanha existente. somente_previa=true evita escritas do plano. M17 recomenda por padrão; aplicação exige campanha e aplicar_ajustes=true, altera apenas horários futuros planejados daquela campanha. Não publica nem aumenta orçamento. CTR é cliques/alcance registrado, não probabilidade de conversão, e os limiares são heurísticos, não teste de significância. Não inventa métricas. Não migra horários antigos sem campanha. Formato do plano fica no retorno do motor, não na tabela agenda.

Cinco testes de regressão adicionados, incluindo SQLite temporário para deduplicação e escopo. A execução da nova suíte será verificada no Actions; interface e Windows não homologados. Sem novas dependências.
