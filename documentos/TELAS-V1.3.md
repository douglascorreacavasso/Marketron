# Marketron — especificação das telas V1.3

**Estado:** 11 seções existentes no HTML; 21 motores; os controles adicionais e a rede especializada comum não estão homologados.

Repositório: https://github.com/douglascorreacavasso/Marketron. Paleta: identidade oficial existente. [Padrão visual e ícones](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/23c0d7af034d31a1449f980b07d9dcd030b40118/planejamento/Marketron/PADRAO-VISUAL-E-ICONES-V1.3.md) · [Rede interna e Nerael](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/23c0d7af034d31a1449f980b07d9dcd030b40118/planejamento/Marketron/REDE-ESPECIALIZADA-NERAEL-V1.3.md).

## Mapa de telas e controles
| Tela | Posicionamento | Botões e ações | Critério de comportamento |
|---|---|---|---|
| Painel | Cards metas, campanhas, tarefas e alertas; centro fila por especialista; direita decisões pendentes | Nova campanha; Acompanhar; Pausar fluxo; Ver evidência | Estado e origem reais, nunca confundir tarefa com publicação |
| Catálogo | Busca/filtros à esquerda; carrossel central; ficha e revisão à direita | Importar VA; Novo local; Selecionar; Revisar dados | VA somente leitura; URL comercial, sem link GitHub |
| Anúncios | Briefing e formatos; prévias comparadas; materiais e auditorias | Criar variantes; Editar; Abrir Criador; Solicitar FOTON; Aprovar | Invalida aprovação se revisão muda |
| Campanhas | Biblioteca, objetivo, público, orçamento e lista | Novo; Usar modelo; Revisar agenda; Pausar; Arquivar | Orçamento zero padrão, confirmação de alterações |
| Integrações | Cartões por programa com versão, capacidade, política e último teste | Detectar; Testar contrato; Importar/Exportar; Desconectar | Detectado não equivale a conectado |
| Estratégias | Receitas e regras, evidências, histórico | Importar ResearchPack; Comparar; Revisar; Restaurar versão | Hipótese separada de receita validada |
| Motores | Lista de motores e execução por etapa | Revisar pipeline; Executar; Pausar; Detalhes | Parar diante de erro; manter fallback |
| Calendário | Semana/mês, campanhas e canais | Gerar agenda; Mover; Cancelar; Aprovar | Sem postagem automática não autorizada |
| Relatórios | Filtros, métricas, relatórios e feedback | Importar; Comparar; Exportar; Revisar recomendação | Denominadores e cobertura |
| Modo Aula | Missão guiada com catálogo fictício | Começar; Próxima etapa; Repetir; Sair | Sem rede externa ou memória real |
| Configurações | Política de custo/IA, dados, diagnóstico e acessibilidade | Salvar; Backup; Restaurar; Reset explícito | Sem tela de grafo; preservar experiências na atualização |

## Navegação e aceite
Menu lateral por bancada, barra superior com nome/ícone e ação contextual, área central flexível, painel de propriedades quando necessário, rodapé com estado real. Abrir cada bancada com estado vazio, exemplo e operação real; validar pré-requisitos, ações, cancelamento, erro, retorno, persistência, foco e DPI. Cada botão terá teste e captura real quando implementado. Não exibir rede neural, nós ou arestas na interface. Aprendizado técnico em background, com histórico funcional e diagnóstico sem visualizar a topologia. Nenhuma captura ou botão planejado é evidência de implementação.
