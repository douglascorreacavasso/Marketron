# MARKETRON — Especificação funcional e arquitetura revisada

**Marketing automatizado por múltiplos motores**  
Revisão de escopo: 13/12/2026 — proposta para implementação, não homologada.

## 1. Objetivo e limites

Estúdio local de marketing, auxiliar do VA — Vendedor Assistente. Recebe informações de produtos físicos, digitais ou serviços, planeja campanhas, compõe textos, imagens, vídeos e áudio, prepara peças por plataforma e entrega pacotes ao CMP. Não é a base mestre comercial, não controla credenciais externas nem substitui os chats de atendimento. GitHub não é destino padrão de produto; pode ser um link opcional apenas quando pertinente ao produto de software.

O programa deve ser útil isoladamente: catálogo local de apoio, importação de dados, composição por regras e modelos, renderização clássica, exportação e publicação assistida. Não exige instalação dos outros projetos, IA, API externa paga ou anúncios patrocinados. Integrações opcionais ampliam capacidade sem bloquear o núcleo. Modo custo zero e sem IA por padrão; componentes externos sem comprovação de execução sem IA ou sem cobrança ficam bloqueados nesse modo. Custos normais de computador, energia e internet não são eliminados.

## 2. Responsabilidades e contratos propostos

| Programa | Responsabilidade | Interface proposta, não existente por presunção |
|---|---|---|
| VA | Cadastro mestre, informações comerciais, preços, imagens, disponibilidade e links de venda | Exportação JSON/CSV ou API local somente leitura; produto e revisão estáveis |
| Marketron | Estratégia, redação, composição visual, campanhas, variantes, controle de qualidade e pacotes | Manifestos, fila local, mídia versionada e relatórios |
| CMP | Conexão e distribuição multiplataforma, agendamento, confirmação e retorno de métricas | Recebe manifesto e devolve identificador e estado de cada publicação |
| Gerenciador de APIs | Autenticação, permissões, cotas, custo e conexões oficiais | Referência de credencial, nunca segredo no manifesto |
| CCS | Chats de autoatendimento, respostas a clientes via CMP | Recebe FAQ comercial autorizado, retorna métricas agregadas |
| MRC | Pesquisa de padrões em buscas e resultados | Séries agregadas, origem, tamanho de amostra e incerteza |
| OCROTA | Inspeção visual de publicações e concorrentes autorizados | Imagens e relatório de qualidade; modo clássico ou revisão manual |
| VID&A | Produção de vídeo | Roteiro, mídia, proporção e duração; arquivo e relatório |
| IMAGINE | Produção de imagens | Briefing, identidade, tamanho e ativos; imagem e relatório |
| Warflow | Produção de áudio | Roteiro, duração e licença; áudio e relatório |
| ORFEU | Alternativa opcional para composição musical | Trilha autorizada, sem modelos de IA no modo estrito |

Nenhum destes contratos pressupõe que o programa externo já ofereça a função ou endpoint. Verificar versão, capacidades, custo e modo de execução antes de habilitar. Usar arquivos locais ou API loopback autenticada. Nunca executar comandos arbitrários recebidos em manifestos.

## 3. Catálogo de apoio e tela de produto

VA é fonte de verdade. Marketron guarda cópia identificada por origem, ID e revisão; alterações comerciais são encaminhadas ao VA ou realizadas em produto exclusivamente local. Desvincular produto não apaga o original no VA. Conflitos devem ser sinalizados, nunca sobrescritos automaticamente.

Carrossel de produtos: busca e filtros por categoria, origem, disponibilidade e campanha; cartões com foto, nome, preço quando confirmado, categoria, status e botão Criar campanha. Navegação por setas/teclado, galeria, visualização ampliada e layout responsivo. Detalhe com descrição, benefícios verificáveis, variações, imagens, vídeo, identidade, público e link comercial. Em produtos locais, permitir novo cadastro/edição, moeda, unidade, preço opcional, categoria, atributos, marca, disponibilidade, galeria, site/loja, contato autorizado e links opcionais. Não mostrar repositório como campo padrão, nem exigir URL. Serviço pode ter preço sob consulta. O registro de marketing armazena slogan, tom, palavras-chave, público, CTA, restrições e ativos aprovados separadamente.

A tela real do VA não estava disponível no GitHub consultado (apenas .gitattributes). Este desenho é provisório até obter a referência original; não constitui cópia fiel.

## 4. Fluxo de trabalho

1. Selecionar produto do VA, importar arquivo ou cadastrar localmente.
2. Validar dados comerciais, disponibilidade, mídias, licenças e objetivo.
3. Planejar estratégia orgânica, audiência, mensagem, canais e frequência.
4. Gerar briefing e roteiro a partir de fatos confirmados.
5. Produzir texto, imagem, vídeo e áudio localmente ou com adaptador aprovado.
6. Adaptar cada peça ao perfil versionado da plataforma.
7. Revisar legibilidade, cortes, direitos, alegações, CTA e links.
8. Aprovar ou usar regra de aprovação previamente autorizada.
9. Exportar pacote ou entregar ao CMP, conforme capacidades e permissões.
10. CMP retorna confirmação, URL/ID e resultados quando disponíveis.
11. MRC e OCROTA podem retornar análises; Marketron compara resultados e revisa campanhas.

Estados: rascunho → planejado → produzindo → revisão → aprovado → exportado/entregue → agendado → publicado confirmado. Falha, pausado, cancelado e aguardando credencial são estados explícitos. Exportado não é publicado. Dependências inválidas impedem avanço; falhas recuperáveis permitem retomada e chave de idempotência evita duplicação.

## 5. Telas

| Tela | Conteúdo e ações |
|---|---|
| Inicialização | Imagem oficial de abertura, progresso real por etapa, diagnóstico e opção de iniciar sem integrações |
| Central | Campanhas, peças, tarefas, custos, alertas e atalhos |
| Produtos | Carrossel, filtros, importação VA/JSON/CSV, seleção e cadastro local de apoio |
| Detalhe do produto | Galeria, dados comerciais de origem e briefing de marketing editável |
| Campanhas | Objetivos, calendário, estratégia, seleção de canais e variantes |
| Estúdio de texto | Títulos, descrições, legendas, CTAs, hashtags, revisão e modelos |
| Estúdio de imagens | Editor de camadas, ativos, layouts, banner, carrossel, story e exportação |
| Estúdio de vídeo | Storyboard, timeline, cortes, transições, legendas e renderização |
| Estúdio de áudio | Trilha, narração fornecida, volume, efeitos e mixagem |
| Formatos e plataformas | Perfis de proporção, duração, tamanho, zona segura e limites atualizáveis |
| Prévia e qualidade | Simulações de enquadramento, comparação de variantes e revisão |
| Estratégias | Biblioteca orgânica, condições, objetivos, receitas e evidências |
| Calendário | Fila de produção e distribuição; estados reais |
| Pacotes e CMP | Exportar ZIP, transferir, confirmar e revisar falhas |
| Resultados | Métricas por produto, campanha e plataforma; dados insuficientes identificados |
| Biblioteca | Imagens, áudios, vídeos, templates e licenças |
| Integrações | Disponibilidade, versão, capacidades, modo de IA, custo e diagnóstico |
| Configurações | Modo offline, custo zero, sem IA, segurança, backup, identidade |
| Ajuda / modo aula | Tutorial interativo, avançar, voltar, fechar e retomar |

## 6. Perfis de saída iniciais

9:16 (1080×1920) para peças verticais; 1:1 (1080×1080) para quadradas; 4:5 (1080×1350) para retrato; 16:9 (1920×1080) para vídeo horizontal; 2:3 (1000×1500) para pins. São presets de criação, não garantias de aceitação em todas as plataformas. Validar limites oficiais no conector antes de enviar. Exportar PNG/JPEG, MP4 quando renderizador disponível, WAV/MP3 conforme codec, TXT, SRT, HTML e JSON. Sem renderizador, fornecer storyboard e informar que o MP4 não foi criado.

## 7. Estratégias gratuitas

Demonstrações de produto, tutoriais, comparativos fundamentados, conteúdo educativo, FAQ, SEO orgânico, marketing de comunidade permitido, indicações voluntárias, parcerias, calendário sazonal, reaproveitamento de conteúdo, divulgação cruzada relevante, RSS, newsletter consentida e catálogos gratuitos. Não enviar spam, criar avaliações falsas, falsificar resultados, coletar contatos indevidamente ou contornar restrições de plataformas. Sem API: pacote local, instruções e confirmação assistida. Com API: CMP e gerenciador de APIs autorizados, cotas e custo verificados. Sem promessa de alcance ou venda.

## 8. Manifesto de entrega proposto

Versão do contrato; ID da campanha, produto e revisão; destino; perfil de formato; título, legenda, CTA, URL comercial opcional; lista de mídias com caminho relativo, tipo, dimensões, duração, hash SHA-256 e licença; data/hora com fuso; estado de aprovação; chave idempotente; política sem IA e custo zero. Nenhuma credencial ou dado pessoal desnecessário. Retorno CMP: ID de tarefa, status, erro, confirmação, ID remoto e métricas quando permitidas.

## 9. Identidade e inicialização

Utilizar exclusivamente o ícone oficial fornecido pelo autor no executável, janela, barra de tarefas, atalhos e instalador. A segunda imagem fornecida será usada na splash, preservando proporção, com barra de progresso baseada no carregamento real. Não substituir por arte inventada. A pasta identidade_visual atual contém icone.svg, logo.png, logo_256.png e marketron.ico; não foi possível confirmar que correspondem ao novo ícone do usuário. A segunda imagem não foi recebida nesta rodada. Manter os ativos atuais até receber e verificar os oficiais.

## 10. Migração sem regressão

Manter IDs e contratos dos 22 motores existentes. Reorganizar a interface e separar especialidades sem apagar recursos. Campo repositorio legado permanece preservado na migração de dados, mas sai do formulário padrão; M21 GitHub passa a extensão específica de software, desligada para produtos comuns. Adaptar M03 ao catálogo vazio/sem histórico, M05/M06 à identidade e fatos do produto, M09 a pacotes reais contendo mídias, M08/M09 à confirmação distinta, M22 a dependências e retomada. CRM, vendas e APIs centrais passam a integrações ou funções auxiliares locais, sem competir com a base VA.

## 11. Critérios de aceite

Produto físico sem URL/repositório; serviço sob consulta; produto importado do VA sem alteração da base mestre; produto local sem VA; campanha com nenhuma integração instalada; peças visualmente legíveis e sem alegações inventadas; renderização e exportação com ativos reais; ausência de vídeo reportada quando renderizador indisponível; reexecução não duplica publicação; custo e IA bloqueados por padrão; falha do CMP mantém pacote exportável; métricas ausentes não viram zero; ícone oficial e splash conferidos em desktop; preservação de dados e regressões dos motores. Validar instaladores em sistemas efetivamente suportados e registrar evidências.

## 12. Fontes internas consultadas

- marketron/interface/index.html, seção Produtos: campo Repositório com placeholder GitHub e texto que vincula produtos ao GitHub.
- marketron/interface/app.js: cadastro, tabela e exclusão locais.
- documentos/arquitetura.md: arquitetura atual de 22 motores e publicação assistida.
- Repositório VA---Vendedor-Assistente: carrossel não disponível na raiz consultada.
- identidade_visual/: ativos existentes, identidade oficial ainda não confirmada.

Documento de proposta. Não afirma alteração da interface, integração implementada, testes executados ou homologação.
