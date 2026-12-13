"use strict";

const estado = { produtos: [], campanhas: [], conteudos: [], motores: [], regras: [], config: {} };

const TITULOS = {
  painel: ["Painel", "Visão geral dos produtos, campanhas e motores."],
  produtos: ["Produtos do VA", "Os produtos vêm do Vendedor Assistente; aqui entra só o marketing."],
  campanhas: ["Campanhas", "Objetivo, orçamento e nível de automação de cada frente."],
  estudio: ["Estúdio", "Textos, artes e vídeos gerados por composição, sem IA."],
  estrategias: ["Estratégias", "Biblioteca de abordagens e regras editáveis."],
  motores: ["Motores", "Os 22 motores autônomos do Marketron."],
  agenda: ["Calendário", "Agendamento por desempenho histórico."],
  relatorios: ["Relatórios", "Resultados dos motores, com números do banco local."],
  aula: ["Modo aula", "Aprenda o programa em sete passos."],
  config: ["Configurações", "Custos, automação e privacidade."],
};

const AULAO = [
  ["Cadastre um produto", "Tudo no Marketron nasce do cadastro: nome, público, descrição e palavras-chave. Sem isso, nenhum motor tem o que divulgar."],
  ["Peça materiais ao Estúdio", "O Redator combina frases e modelos; o Designer monta banner, carrossel e story; o Videomaker entrega storyboard e vídeo."],
  ["Aprove e agende", "No Estúdio, aprovados viram rascunhos prontos. O motor Agenda escolhe a melhor hora de cada canal pelo histórico."],
  ["Publique com apoio", "O Publicador monta pacotes por plataforma com texto e instruções. Nada sai sem a sua autorização."],
  ["Meça e ajuste", "Estatístico, Funil e A/B mostram o que funciona. O Otimizador corrige a agenda automaticamente."],
  ["Cuide da reputação", "O Vigilante lê menções e aponta o que exige resposta; o Fiscal mostra custo por conversão."],
  ["Automatize com regras", "No editor visual, condição vira ação. Comece com poucas regras e amplie conforme os dados aparecem."],
];

async function api(rota, opcoes = {}) {
  const resposta = await fetch(rota, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) throw new Error(dados.erro || "Falha na operação");
  return dados;
}

function texto(valor) {
  return String(valor === null || valor === undefined ? "" : valor)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function numero(valor) {
  return Number(valor || 0).toLocaleString("pt-BR");
}

function dataCurta(valor) {
  if (!valor) return "—";
  const data = new Date(valor);
  if (Number.isNaN(data.getTime())) return String(valor);
  return data.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function urlSaida(caminho) {
  const normalizado = String(caminho || "").replace(/\\/g, "/");
  const marcador = normalizado.lastIndexOf("/saidas/");
  if (marcador < 0) return null;
  return "/saida/" + normalizado.slice(marcador + 8);
}

function aviso(mensagem, tipo = "") {
  const caixa = document.createElement("div");
  caixa.className = "toast " + tipo;
  caixa.textContent = mensagem;
  document.getElementById("toasts").appendChild(caixa);
  setTimeout(() => caixa.remove(), 5200);
}

function modal(titulo, html) {
  document.getElementById("titulo-modal").textContent = titulo;
  document.getElementById("corpo-modal").innerHTML = html;
  document.getElementById("modal").hidden = false;
}

document.getElementById("fechar-modal").addEventListener("click", () => {
  document.getElementById("modal").hidden = true;
});

function vazio(mensagem) {
  return `<div class="vazio">${texto(mensagem)}</div>`;
}

async function carregarPainel() {
  const dados = await api("/api/inicio");
  document.getElementById("tiles-painel").innerHTML = [
    ["Produtos", numero(dados.produtos)],
    ["Campanhas ativas", numero(dados.campanhas_ativas)],
    ["Alcance 30 dias", numero(dados.alcance_30d)],
    ["Cliques 30 dias", numero(dados.cliques_30d)],
    ["Publicidade", "R$ 0"],
  ].map(([rotulo, valor]) => `<div class="tile"><span>${rotulo}</span><strong>${valor}</strong></div>`).join("");

  const maior = Math.max(...dados.canais.map(c => Number(c.alcance || 0)), 1);
  document.getElementById("barras-canais").innerHTML = dados.canais.length
    ? dados.canais.map(canal => `
      <div class="barra">
        <span class="valor">${numero(canal.alcance)}</span>
        <div class="coluna" style="height:${Math.max(6, (Number(canal.alcance) / maior) * 100)}%"></div>
        <small>${texto(canal.canal)}</small>
      </div>`).join("")
    : vazio("Sem métricas ainda. Rode o motor Estatístico.");

  document.getElementById("fila-painel").innerHTML = dados.fila.length
    ? dados.fila.map(item => `
      <div class="item-lista">
        <div><div class="titulo">${texto(item.titulo || "Conteúdo")}</div>
          <div class="meta">${texto(item.canal)} · ${dataCurta(item.quando)}</div></div>
        <span class="etiqueta ${item.status === "planejado" ? "ok" : "alerta"}">${texto(item.status)}</span>
      </div>`).join("")
    : vazio("Agenda livre. Peça ao motor Agenda para distribuir os pendentes.");

  document.getElementById("execucoes-painel").innerHTML = dados.execucoes.length
    ? dados.execucoes.map(item => `
      <div class="item-lista">
        <div><div class="titulo">${texto(item.motor)} — ${texto(item.resumo).slice(0, 90)}</div>
          <div class="meta">${dataCurta(item.fim)}</div></div>
        <span class="etiqueta ${item.status === "ok" ? "ok" : "erro"}">${texto(item.status)}</span>
      </div>`).join("")
    : vazio("Nenhum motor executado ainda.");

  document.getElementById("eventos-painel").innerHTML = dados.eventos.length
    ? dados.eventos.map(item => `
      <div class="item-lista">
        <div><div class="titulo">${texto(item.mensagem)}</div>
          <div class="meta">${texto(item.origem)} · ${dataCurta(item.criado_em)}</div></div>
        <span class="etiqueta ${item.nivel === "erro" ? "erro" : item.nivel === "alerta" ? "alerta" : ""}">${texto(item.nivel)}</span>
      </div>`).join("")
    : vazio("Sem eventos registrados.");

  const estadoGeral = document.getElementById("estado-geral");
  estadoGeral.classList.toggle("pausado", !!dados.pausado);
  document.getElementById("texto-estado").textContent = dados.pausado ? "Pausado" : "Operacional";
  document.getElementById("botao-parar").disabled = !!dados.pausado;
  document.getElementById("botao-retomar").disabled = !dados.pausado;
}

function fotoDoProduto(produto) {
  try {
    const fotos = JSON.parse(produto.fotos || "[]");
    const remota = (Array.isArray(fotos) ? fotos : []).find(f => typeof f === "string" && f.startsWith("http"));
    return remota || null;
  } catch (erro) { return null; }
}

function iniciaisDe(nome) {
  return String(nome || "?").split(/\s+/).slice(0, 2).map(p => p[0] || "").join("").toUpperCase();
}

function selecionarProduto(identificador) {
  const produto = estado.produtos.find(p => String(p.id) === String(identificador));
  if (!produto) return;
  estado.produtoSelecionado = produto.id;
  document.querySelectorAll(".produto-cartao").forEach(cartao =>
    cartao.classList.toggle("selecionado", cartao.dataset.produto === String(produto.id)));
  const formulario = document.getElementById("form-marketing");
  formulario.id.value = produto.id;
  formulario.produto.value = produto.nome;
  formulario.slogan.value = produto.slogan || "";
  formulario.cta.value = produto.cta || "";
  formulario.publico.value = produto.publico || "";
  formulario.objetivo.value = produto.objetivo || "alcance";
  formulario.beneficios.value = produto.beneficios || "";
  let plataformas = [], formatos = [];
  try { plataformas = JSON.parse(produto.plataformas || "[]"); } catch (erro) { plataformas = []; }
  try { formatos = JSON.parse(produto.formatos || "[]"); } catch (erro) { formatos = []; }
  [...formulario.plataformas.options].forEach(opcao => { opcao.selected = plataformas.includes(opcao.value); });
  [...formulario.formatos.options].forEach(opcao => { opcao.selected = formatos.includes(opcao.value); });
}

async function carregarProdutos() {
  const dados = await api("/api/produtos");
  estado.produtos = dados.produtos;
  const info = dados.va || {};

  document.getElementById("faixa-va").innerHTML = `
    <div class="texto">
      <strong>Produtos vêm do VA — Vendedor Assistente</strong>
      <span>${info.disponivel
        ? `Conectado ao VA · ${info.total} produto(s) · ${texto(info.caminho)}`
        : "VA não encontrado neste computador. O cadastro oficial de produtos é feito nele."}</span>
    </div>
    <div class="acoes">
      <span class="etiqueta ${info.disponivel ? "ok" : "alerta"}">${info.disponivel ? "VA conectado" : "sem VA"}</span>
      <button class="botao ciano pequeno" id="botao-sincronizar-va">Sincronizar com o VA</button>
    </div>`;

  const carrossel = document.getElementById("carrossel-produtos");
  if (!estado.produtos.length) {
    carrossel.innerHTML = `<div class="vazio-carrossel">Nenhum produto para divulgar ainda. ${
      info.disponivel ? "Cadastre no VA e clique em Sincronizar." : "Abra o VA, cadastre seus produtos e volte aqui."
    }</div>`;
  } else {
    carrossel.innerHTML = estado.produtos.map(produto => {
      const foto = fotoDoProduto(produto);
      const capa = foto
        ? `<img src="${foto}" alt="" style="width:100%;height:100%;object-fit:cover">`
        : iniciaisDe(produto.nome);
      const preco = Number(produto.preco) > 0
        ? "R$ " + Number(produto.preco).toFixed(2).replace(".", ",") : "gratuito";
      return `<article class="produto-cartao" data-produto="${produto.id}">
        <div class="capa">${capa}</div>
        <div class="corpo">
          <span class="categoria">${texto(produto.categoria || produto.tipo || "produto")}</span>
          <h4>${texto(produto.nome)}</h4>
          <span class="preco">${preco}</span>
          <div class="rodape">
            <span class="etiqueta ${produto.origem === "va" ? "ok" : ""}">${produto.origem === "va" ? "VA" : "local"}</span>
            <span>${texto(produto.slogan || "").slice(0, 22)}</span>
          </div>
        </div>
      </article>`;
    }).join("");
  }

  const opcoes = estado.produtos.map(produto => `<option value="${produto.id}">${texto(produto.nome)}</option>`).join("");
  document.getElementById("select-produto-campanha").innerHTML = `<option value="">Sem produto</option>` + opcoes;
  document.getElementById("select-produto-estudio").innerHTML = opcoes || `<option value="">Nenhum produto</option>`;

  const plataformas = ["Instagram", "Facebook", "TikTok", "YouTube", "LinkedIn", "Pinterest",
    "Telegram", "WhatsApp Business", "GitHub", "E-mail", "Site próprio"];
  const campoPlataformas = document.querySelector('#form-marketing [name="plataformas"]');
  if (campoPlataformas) {
    campoPlataformas.innerHTML = plataformas.map(nome => `<option>${nome}</option>`).join("");
  }

  const selecionado = estado.produtoSelecionado || (estado.produtos[0] && estado.produtos[0].id);
  if (selecionado) selecionarProduto(selecionado);
}

async function carregarCampanhas() {
  const dados = await api("/api/campanhas");
  estado.campanhas = dados.campanhas;
  document.getElementById("tabela-campanhas").innerHTML = estado.campanhas.length ? `
    <table><thead><tr><th>Campanha</th><th>Produto</th><th>Objetivo</th><th>Automação</th><th>Status</th></tr></thead>
    <tbody>${estado.campanhas.map(c => `
      <tr><td>${texto(c.nome)}</td><td>${texto(c.produto || "—")}</td><td>${texto(c.objetivo)}</td>
        <td>nível ${texto(c.nivel_automacao)}</td>
        <td><span class="etiqueta ${c.status === "ativa" ? "ok" : ""}">${texto(c.status)}</span></td></tr>`).join("")}</tbody></table>`
    : vazio("Nenhuma campanha criada.");
}

async function carregarConteudos() {
  const dados = await api("/api/conteudos");
  estado.conteudos = dados.conteudos;
  document.getElementById("lista-conteudos").innerHTML = estado.conteudos.length
    ? estado.conteudos.slice(0, 12).map(c => `
      <div class="item-lista">
        <div><div class="titulo">${texto(c.titulo || "Sem título")}</div>
          <div class="meta">${texto(c.tipo)} · ${texto(c.produto || "")} · ${texto(c.status)}</div></div>
        <div style="display:flex;gap:6px">
          <button class="botao pequeno" data-ver-conteudo="${c.id}">Ver</button>
          ${c.status !== "aprovado" ? `<button class="botao pequeno ciano" data-aprovar-conteudo="${c.id}">Aprovar</button>` : ""}
        </div>
      </div>`).join("")
    : vazio("Nada produzido ainda. Use o Estúdio.");
}

async function carregarEstrategias() {
  const estrategias = await api("/api/estrategias").catch(() => ({ estrategias: [] }));
  const lista = estrategias.estrategias || [];
  document.getElementById("tabela-estrategias").innerHTML = lista.length ? `
    <table><thead><tr><th>Estratégia</th><th>Canais</th><th>Pontuação</th></tr></thead>
    <tbody>${lista.map(e => `<tr><td><strong>${texto(e.nome)}</strong><div class="meta">${texto(e.descricao)}</div></td>
      <td>${texto(e.canais)}</td><td><span class="etiqueta ok">${Number(e.pontuacao).toFixed(1)}</span></td></tr>`).join("")}</tbody></table>`
    : vazio("Sem estratégias cadastradas.");
}

async function carregarRegras() {
  const dados = await api("/api/regras");
  estado.regras = dados.regras;
  document.getElementById("tabela-regras").innerHTML = estado.regras.length ? `
    <table><thead><tr><th>Regra</th><th>Condição</th><th>Ação</th><th></th></tr></thead>
    <tbody>${estado.regras.map(r => `
      <tr><td>${texto(r.nome)}</td><td><code>${texto(r.condicao)}</code></td><td>${texto(r.acao)}</td>
      <td><button class="botao pequeno" data-alternar-regra="${r.id}">${r.ativa ? "Desativar" : "Ativar"}</button></td></tr>`).join("")}
    </tbody></table>` : vazio("Nenhuma regra cadastrada.");
}

async function carregarMotores() {
  const dados = await api("/api/motores");
  estado.motores = dados.motores;
  document.getElementById("grade-motores").innerHTML = dados.motores.map(motor => `
    <article class="motor">
      <header><span class="id">${texto(motor.id)}</span>
        <span class="etiqueta ${motor.ultima && motor.ultima.status === "ok" ? "ok" : ""}">${motor.automatico ? "auto" : "manual"}</span></header>
      <h4>${texto(motor.nome)}</h4>
      <p>${texto(motor.responsabilidade)}</p>
      <div class="estado">${motor.ultima ? "Última: " + texto(motor.ultima.status) + " · " + dataCurta(motor.ultima.fim) : "Nunca executado"}</div>
      <div class="acoes">
        <button class="botao pequeno primario" data-rodar-motor="${motor.id}">Executar</button>
      </div>
    </article>`).join("");
}

async function carregarAgenda() {
  const dados = await api("/api/agenda");
  const dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];
  const inicio = new Date();
  inicio.setHours(0, 0, 0, 0);
  inicio.setDate(inicio.getDate() - ((inicio.getDay() + 6) % 7));
  const colunas = dias.map((rotulo, indice) => {
    const dia = new Date(inicio);
    dia.setDate(inicio.getDate() + indice);
    const eventos = dados.agenda.filter(item => {
      const quando = new Date(item.quando);
      return quando.toDateString() === dia.toDateString();
    });
    return `<div class="dia"><h5>${rotulo} ${dia.getDate()}/${dia.getMonth() + 1}</h5>
      ${eventos.map(e => `<div class="evento"><b>${texto(String(e.quando).slice(11, 16))} · ${texto(e.canal)}</b>${texto(e.titulo || "Conteúdo")}</div>`).join("")}
    </div>`;
  });
  document.getElementById("calendario").innerHTML = colunas.join("");
}

function renderRelatorio(chave, bruto) {
  const alvo = document.getElementById("conteudo-relatorio");
  const titulos = { estatistico: "Estatístico", radar: "Radar", funil: "Funil", fiscal: "Fiscal",
    crm: "CRM", ab: "Teste A/B", seo: "SEO" };
  document.getElementById("titulo-relatorio").textContent = titulos[chave] || chave;
  if (!bruto || !bruto.saida) {
    alvo.innerHTML = vazio("Este relatório ainda não foi gerado. Execute o motor correspondente.");
    return;
  }
  let dados;
  try { dados = JSON.parse(bruto.saida); } catch (erro) { dados = { bruto: bruto.saida }; }
  let html = "";
  const grafico = dados.relatorio && dados.relatorio.grafico;
  if (grafico) {
    const url = urlSaida(grafico);
    if (url) html += `<img src="${url}" alt="Gráfico de desempenho" style="max-width:100%;border-radius:14px;border:1px solid var(--borda);margin-bottom:16px">`;
  }
  const resumo = (dados.resumo || (dados.relatorio && dados.relatorio.leitura) || "").toString();
  if (resumo) html += `<p style="color:var(--ciano);font-weight:600">${texto(resumo)}</p>`;
  html += `<pre>${texto(JSON.stringify(dados, null, 2))}</pre>`;
  const arquivos = [];
  const coletar = (objeto) => {
    if (!objeto) return;
    if (typeof objeto === "string") { if (urlSaida(objeto)) arquivos.push(objeto); return; }
    if (Array.isArray(objeto)) { objeto.forEach(coletar); return; }
    if (typeof objeto === "object") Object.values(objeto).forEach(coletar);
  };
  coletar(dados);
  const links = [...new Set(arquivos.map(urlSaida).filter(Boolean))];
  if (links.length) {
    html += `<p class="sub" style="margin-top:12px">Arquivos gerados:</p><div style="display:flex;gap:8px;flex-wrap:wrap">` +
      links.map(url => `<a class="botao pequeno" href="${url}" target="_blank">Abrir arquivo</a>`).join("") + `</div>`;
  }
  alvo.innerHTML = html;
}

async function abrirRelatorio(chave) {
  const dados = await api("/api/relatorios");
  renderRelatorio(chave, dados[chave]);
}

function trocarSecao(nome) {
  document.querySelectorAll(".nav-botao").forEach(botao => botao.classList.toggle("ativo", botao.dataset.secao === nome));
  document.querySelectorAll(".secao").forEach(secao => secao.classList.toggle("ativa", secao.id === "secao-" + nome));
  const [titulo, subtitulo] = TITULOS[nome] || ["Marketron", ""];
  document.getElementById("titulo-secao").textContent = titulo;
  document.getElementById("subtitulo-secao").textContent = subtitulo;
  if (nome === "agenda") carregarAgenda().catch(erro => aviso(erro.message, "erro"));
  if (nome === "relatorios") abrirRelatorio("estatistico").catch(() => {});
  if (nome === "motores") carregarMotores().catch(erro => aviso(erro.message, "erro"));
}

async function rodarMotor(identificador, contexto = {}) {
  try {
    aviso(`Executando ${identificador}…`);
    const resultado = await api(`/api/motores/${identificador}/executar`, {
      method: "POST", body: JSON.stringify(contexto),
    });
    aviso(`${identificador}: ${resultado.resumo || resultado.status}`);
    modal(`${identificador} — ${resultado.status}`, `<p>${texto(resultado.resumo || "")}</p><pre>${texto(JSON.stringify(resultado.saida, null, 2))}</pre>`);
    await carregarPainel();
    if (document.getElementById("secao-motores").classList.contains("ativa")) await carregarMotores();
  } catch (erro) {
    aviso(erro.message, "erro");
  }
}

document.querySelectorAll(".nav-botao").forEach(botao => {
  botao.addEventListener("click", () => trocarSecao(botao.dataset.secao));
});

document.getElementById("botao-parar").addEventListener("click", async () => {
  await api("/api/parar", { method: "POST", body: "{}" });
  aviso("Todas as automações foram interrompidas.");
  carregarPainel();
});

document.getElementById("botao-retomar").addEventListener("click", async () => {
  await api("/api/retomar", { method: "POST", body: "{}" });
  aviso("Operações retomadas.");
  carregarPainel();
});

document.getElementById("form-marketing").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const formulario = evento.target;
  const consulta = new FormData(formulario);
  const identificador = formulario.id.value;
  if (!identificador) { aviso("Escolha um produto no carrossel.", "erro"); return; }
  try {
    await api(`/api/produtos/${identificador}/marketing`, { method: "POST", body: JSON.stringify({
      slogan: consulta.get("slogan"),
      cta: consulta.get("cta"),
      publico: consulta.get("publico"),
      objetivo: consulta.get("objetivo"),
      beneficios: consulta.get("beneficios"),
      plataformas: [...formulario.plataformas.selectedOptions].map(o => o.value),
      formatos: [...formulario.formatos.selectedOptions].map(o => o.value),
    }) });
    aviso("Marketing do produto salvo.");
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("form-produto-local").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const dados = Object.fromEntries(new FormData(evento.target).entries());
  try {
    await api("/api/produtos", { method: "POST", body: JSON.stringify(dados) });
    evento.target.reset();
    aviso("Produto local criado.");
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("form-campanha").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const dados = Object.fromEntries(new FormData(evento.target).entries());
  try {
    await api("/api/campanhas", { method: "POST", body: JSON.stringify(dados) });
    evento.target.reset();
    aviso("Campanha salva.");
    await carregarCampanhas();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("form-estudio").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const formulario = new FormData(evento.target);
  const tipos = [...evento.target.querySelector('[name="tipos"]').selectedOptions].map(o => o.value);
  const corpo = {
    produto_id: formulario.get("produto_id"),
    tipos: tipos.length ? tipos : ["post"],
    com_arte: formulario.get("com_arte") === "on",
    com_video: formulario.get("com_video") === "on",
  };
  try {
    aviso("Gerando materiais…");
    const resultado = await api("/api/estudio", { method: "POST", body: JSON.stringify(corpo) });
    const partes = Object.entries(resultado.resultados || {}).map(([chave, valor]) =>
      `<div class="item-lista"><div><div class="titulo">${texto(chave)}</div><div class="meta">${texto(valor.resumo)}</div></div></div>`).join("");
    document.getElementById("resultado-estudio").innerHTML = partes || vazio("Nada gerado.");
    await carregarConteudos();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("form-regra").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const dados = new FormData(evento.target);
  const condicao = { campo: dados.get("campo"), op: dados.get("op"), valor: isNaN(Number(dados.get("valor"))) ? dados.get("valor") : Number(dados.get("valor")) };
  try {
    await api("/api/regras", { method: "POST", body: JSON.stringify({
      nome: dados.get("nome"), condicao, acao: dados.get("acao"), prioridade: 5, ativa: true,
    }) });
    evento.target.reset();
    aviso("Regra salva.");
    await carregarRegras();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("form-config").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const dados = new FormData(evento.target);
  try {
    await api("/api/config", { method: "POST", body: JSON.stringify({
      modo_gratuito: dados.get("modo_gratuito") === "on",
      orcamento_mensal: Number(dados.get("orcamento_mensal") || 0),
      nivel_automacao: Number(dados.get("nivel_automacao") || 1),
    }) });
    aviso("Configurações salvas.");
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("botao-pipeline").addEventListener("click", () => rodarMotor("M22"));
document.getElementById("botao-atualizar-motores").addEventListener("click", () => carregarMotores());
document.getElementById("botao-agendar").addEventListener("click", async () => {
  await rodarMotor("M08");
  await carregarAgenda();
});
document.getElementById("botao-atualizar-agenda").addEventListener("click", () => carregarAgenda());

document.querySelectorAll("[data-relatorio]").forEach(botao => {
  botao.addEventListener("click", () => abrirRelatorio(botao.dataset.relatorio).catch(erro => aviso(erro.message, "erro")));
});

document.addEventListener("click", async (evento) => {
  const alvo = evento.target.closest("button");
  if (!alvo) return;

  if (alvo.dataset.rodarMotor) return rodarMotor(alvo.dataset.rodarMotor);
  if (alvo.id === "botao-sincronizar-va") {
    try {
      const resultado = await api("/api/produtos/sincronizar", { method: "POST", body: "{}" });
      aviso(`VA: ${resultado.total} produto(s) sincronizado(s).`);
      await carregarProdutos();
    } catch (erro) { aviso(erro.message, "erro"); }
    return;
  }
  const cartaoProduto = alvo.closest(".produto-cartao");
  if (cartaoProduto) return selecionarProduto(cartaoProduto.dataset.produto);
  if (alvo.dataset.alternarRegra) {
    await api(`/api/regras/${alvo.dataset.alternarRegra}/alternar`, { method: "POST", body: "{}" });
    return carregarRegras();
  }
  if (alvo.dataset.aprovarConteudo) {
    await api(`/api/conteudos/${alvo.dataset.aprovarConteudo}/aprovar`, { method: "POST", body: "{}" });
    aviso("Conteúdo aprovado.");
    return carregarConteudos();
  }
  if (alvo.dataset.verConteudo) {
    const dados = await api(`/api/conteudos/${alvo.dataset.verConteudo}`);
    const conteudo = dados.conteudo || {};
    return modal(conteudo.titulo || "Conteúdo", `<pre>${texto(conteudo.corpo || "")}</pre>`);
  }
});

document.getElementById("aula-passos").innerHTML = AULAO.map(([titulo, textoPasso], indice) => `
  <div class="passo"><h4><span class="numero">${indice + 1}</span>${titulo}</h4><p>${textoPasso}</p></div>`).join("");

(async function iniciar() {
  const inicio = Date.now();
  const splash = document.getElementById("splash");
  try {
    const config = await api("/api/config");
    estado.config = config;
    document.getElementById("versao").textContent = "versão " + config.versao;
    const formulario = document.getElementById("form-config");
    formulario.modo_gratuito.checked = !!config.modo_gratuito;
    formulario.orcamento_mensal.value = config.orcamento_mensal || 0;
    formulario.nivel_automacao.value = config.nivel_automacao || 1;
    const acoes = {
      preparar_campanha: "Preparar campanha", suspender_divulgacao: "Suspender divulgação",
      bloquear_publicacao: "Bloquear publicação", testar_alternativa: "Testar alternativa",
      priorizar_formato: "Priorizar formato", adiar_tarefa: "Adiar tarefa",
      bloquear_integracao: "Bloquear integração", solicitar_material: "Solicitar material",
      remover_email: "Remover e-mail", suspender_automacao: "Suspender automação",
    };
    document.getElementById("select-acao").innerHTML = Object.entries(acoes)
      .map(([valor, rotulo]) => `<option value="${valor}">${rotulo}</option>`).join("");
  } catch (erro) {
    aviso("Não foi possível ler a configuração: " + erro.message, "erro");
  }
  await Promise.allSettled([carregarPainel(), carregarProdutos(), carregarCampanhas(),
    carregarConteudos(), carregarRegras(), carregarMotores(), carregarEstrategias()]);
  const espera = Math.max(0, 1600 - (Date.now() - inicio));
  setTimeout(() => {
    if (splash) {
      splash.classList.add("saindo");
      setTimeout(() => splash.remove(), 600);
    }
  }, espera);
})();
