"use strict";

const estado = {
  produtos: [], campanhas: [], conteudos: [], motores: [], regras: [], config: {},
  formatos: {}, fotosFicha: [], produtoFicha: null, rascunho: "",
};

const TITULOS = {
  painel: ["Painel", "O marketing da loja: catálogo, anúncios e o que foi publicado."],
  catalogo: ["Catálogo", "Os produtos vêm do Assistente de Vendas; aqui eles ganham anúncio."],
  anuncios: ["Anúncios", "Um produto, todos os tamanhos que cada plataforma pede."],
  campanhas: ["Campanhas", "Objetivo, orçamento e nível de automação de cada frente."],
  integracoes: ["Integrações", "Quem cadastra, quem publica, quem atende e onde o Marketron entra."],
  estrategias: ["Estratégias", "Biblioteca de abordagens e regras editáveis."],
  motores: ["Motores", "Os 21 motores autônomos do Marketron."],
  agenda: ["Calendário", "Agendamento por desempenho histórico."],
  relatorios: ["Relatórios", "Resultados dos motores, com números do banco local."],
  aula: ["Modo aula", "Aprenda o programa em sete passos."],
  config: ["Configurações", "Custos, automação e privacidade."],
};

const AULAO = [
  ["Puxe o catálogo", "O Assistente de Vendas é quem cadastra produto, preço e estoque. O Marketron lê esse catálogo, copia as fotos e monta o marketing em cima."],
  ["Monte o anúncio", "Escolha o produto e os formatos: feed, carrossel, story, banner e foto de loja saem no tamanho certo, com preço e chamada."],
  ["Gere o vídeo e a página", "O videomaker monta o vídeo vertical com os cartões; a vitrine gera a página do produto com foto e botão de compra."],
  ["Aprove e agende", "Os textos aprovados viram pacote pronto. O motor Agenda escolhe a melhor hora de cada plataforma pelo histórico."],
  ["Publique com apoio", "O Publicador monta o pacote por plataforma. Nada sai sem a sua autorização; quem posta é o CMP."],
  ["Meça e ajuste", "Estatístico, Funil e A/B mostram o que vende. O Otimizador corrige a agenda automaticamente."],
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
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function numero(valor) {
  return Number(valor || 0).toLocaleString("pt-BR");
}

function reais(valor) {
  return Number(valor || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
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
  if (marcador >= 0) return "/saida/" + normalizado.slice(marcador + 8);
  for (const pasta of ["anuncios", "conteudos", "vitrine", "relatorios", "publicacoes"]) {
    const posicao = normalizado.lastIndexOf("/" + pasta + "/");
    if (posicao >= 0) return "/saida" + normalizado.slice(posicao);
  }
  return null;
}

function urlFoto(foto) {
  return foto ? "/foto/" + String(foto).split("/").map(encodeURIComponent).join("/") : null;
}

function aviso(mensagem, tipo = "") {
  const caixa = document.createElement("div");
  caixa.className = "toast " + tipo;
  caixa.textContent = mensagem;
  document.getElementById("toasts").appendChild(caixa);
  setTimeout(() => caixa.remove(), 5200);
}

let limparPlayerRoteiro = null;
function encerrarPlayerRoteiro() {
  const limpar = limparPlayerRoteiro;
  limparPlayerRoteiro = null;
  if (limpar) limpar();
}
function modal(titulo, html, largura) {
  encerrarPlayerRoteiro();
  document.getElementById("titulo-modal").textContent = titulo;
  document.getElementById("corpo-modal").innerHTML = html;
  document.getElementById("caixa-modal").style.width = largura || "";
  document.getElementById("modal").hidden = false;
}

function fecharModal() {
  encerrarPlayerRoteiro();
  document.getElementById("modal").hidden = true;
  document.getElementById("corpo-modal").innerHTML = "";
  document.getElementById("caixa-modal").style.width = "";
}

document.getElementById("fechar-modal").addEventListener("click", fecharModal);

function vazio(mensagem) {
  return `<div class="vazio">${texto(mensagem)}</div>`;
}

function iniciais(nome) {
  return String(nome || "?").trim().slice(0, 2).toUpperCase();
}

/* ---------------------------------------------------------------- painel */
async function carregarPainel() {
  const dados = await api("/api/inicio");
  document.getElementById("tiles-painel").innerHTML = [
    ["Produtos", numero(dados.produtos)],
    ["Campanhas ativas", numero(dados.campanhas_ativas)],
    ["Alcance 30 dias", numero(dados.alcance_30d)],
    ["Conversões 30 dias", numero(dados.conversoes_30d)],
    ["Gasto com anúncio", "R$ 0"],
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

/* -------------------------------------------------------------- catálogo */
function cartaoProduto(produto) {
  const capa = urlFoto(produto.capa);
  const preco = Number(produto.preco_exibir || 0);
  const antigo = Number(produto.preco || 0);
  const promo = Number(produto.preco_promocional || 0) > 0 && antigo > Number(produto.preco_promocional);
  const foto = capa
    ? `<img src="${capa}" alt="${texto(produto.nome)}" loading="lazy">`
    : `<div class="sem-foto"><span>${iniciais(produto.nome)}</span></div>`;
  const estoque = Number(produto.estoque || 0);
  const servico = /servi[cç]o/i.test(produto.tipo || "");
  return `<article class="produto">
    <div class="foto">${foto}${promo ? '<span class="oferta">oferta</span>' : ""}</div>
    <div class="dados">
      <small>${texto(produto.categoria || produto.tipo || "produto")}</small>
      <b>${texto(produto.nome)}</b>
      <div class="preco">${preco > 0 ? reais(preco) : "Consulte"}
        ${promo ? `<s>${reais(antigo)}</s>` : ""}</div>
      <div class="rodape">
        <span class="etiqueta ${servico || estoque > 0 ? "ok" : "alerta"}">${servico ? "Serviço" : estoque > 0 ? estoque + " em estoque" : "sem estoque"}</span>
        <span class="etiqueta">${produto.origem === "va" ? "VA" : "Local / importado"}</span>
      </div>
      <button class="botao pequeno" type="button" data-abrir-produto="${produto.id}">Abrir ficha</button>
      <button class="botao pequeno ciano" type="button" data-anunciar-produto="${produto.id}">Criar anúncio</button>
    </div>
  </article>`;
}

async function carregarProdutos() {
  const dados = await api("/api/produtos");
  estado.produtos = dados.produtos || [];
  const opcoes = estado.produtos.map(p => `<option value="${p.id}">${texto(p.nome)}</option>`).join("");
  const campanha = document.getElementById("select-produto-campanha");
  const anuncio = document.getElementById("select-produto-anuncio");
  const anteriorCampanha = campanha.value, anteriorAnuncio = anuncio.value;
  campanha.innerHTML = `<option value="">Sem produto</option>` + opcoes;
  anuncio.innerHTML = opcoes || `<option value="">Cadastre um produto</option>`;
  if ([...campanha.options].some(o => o.value === anteriorCampanha)) campanha.value = anteriorCampanha;
  if ([...anuncio.options].some(o => o.value === anteriorAnuncio)) anuncio.value = anteriorAnuncio;

  const resumo = dados.va || {};
  document.getElementById("resumo-catalogo").textContent = resumo.disponivel
    ? `${estado.produtos.length} produtos aqui; ${resumo.total} no Assistente de Vendas.`
    : `${estado.produtos.length} produtos. O Assistente de Vendas não foi encontrado nesta máquina.`;

  renderCatalogo();
  atualizarFotosCenasVideo();
}

function renderCatalogo() {
  const normalizar = valor => String(valor ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const termo = normalizar(document.getElementById("busca-catalogo").value.trim());
  const origem = document.getElementById("origem-catalogo").value;
  const produtos = estado.produtos.filter(p =>
    (!origem || (origem === "va" ? p.origem === "va" : p.origem !== "va")) &&
    (!termo || [p.nome, p.marca, p.categoria, p.sku].some(v => normalizar(v).includes(termo))));
  document.getElementById("contagem-catalogo").textContent = produtos.length + " de " + estado.produtos.length + " produtos";
  const carrossel = document.getElementById("carrossel-produtos");
  carrossel.innerHTML = produtos.length
    ? produtos.map(cartaoProduto).join("")
    : vazio(estado.produtos.length ? "Nenhum produto corresponde aos filtros." : "Nenhum produto no catálogo. Puxe do Assistente de Vendas ou cadastre um.");
  carrossel.scrollLeft = 0;

  document.getElementById("tabela-produtos").innerHTML = produtos.length ? `
    <table><thead><tr><th>Produto</th><th>Categoria</th><th>Preço</th><th>Estoque</th><th>Origem</th><th></th></tr></thead>
    <tbody>${produtos.map(p => `
      <tr><td><strong>${texto(p.nome)}</strong><div class="meta">${texto((p.descricao || "").slice(0, 80))}</div></td>
        <td>${texto(p.categoria)}</td>
        <td>${Number(p.preco || 0) > 0 ? reais(p.preco) : "—"}</td>
        <td>${numero(p.estoque)}</td>
        <td><span class="etiqueta">${p.origem === "va" ? "assistente de vendas" : "local"}</span></td>
        <td style="white-space:nowrap">
          <button class="botao pequeno" data-abrir-produto="${p.id}">Abrir ficha</button>
          <button class="botao pequeno perigo" data-excluir-produto="${p.id}">Excluir</button>
        </td></tr>`).join("")}</tbody></table>` : vazio("Nenhum produto para exibir.");
}

/* ------------------------------------------------------------ ficha produto */
function fichaProduto(produto) {
  estado.produtoFicha = produto ? { ...produto } : null;
  estado.fotosFicha = produto && Array.isArray(produto.fotos) ? [...produto.fotos] : [];
  estado.rascunho = produto ? "" : "r" + Date.now().toString(36);
  const p = estado.produtoFicha || {
    nome: "", sku: "", tipo: "produto", categoria: "", marca: "", descricao: "",
    publico: "", preco: 0, preco_promocional: 0, estoque: 0, link_compra: "", sites: "", tags: "",
  };
  const sites = (estado.config.sites || []).map(site => {
    const marcado = String(p.sites || "").split(",").map(s => s.trim()).includes(site);
    return `<label class="etiqueta-site ${marcado ? "on" : ""}">
      <input type="checkbox" value="${texto(site)}" ${marcado ? "checked" : ""} data-site> ${texto(site)}</label>`;
  }).join("");

  modal(produto ? "Ficha do produto" : "Novo produto", `
    <form id="form-ficha" class="ficha">
      <div class="fotos-zona" id="zona-fotos">
        <div class="cabeca-fotos">
          <b>Fotos do produto</b>
          <span class="sub">A primeira é a capa do anúncio. Arraste as imagens para cá ou escolha no computador.</span>
          <input type="file" id="entrada-fotos" accept="image/*" multiple hidden>
          <button class="botao pequeno" type="button" id="botao-fotos">Escolher fotos</button>
        </div>
        <div class="fotos" id="fotos-ficha"></div>
        <p class="dica" id="dica-fotos">Sem foto o anúncio sai com o fundo da marca. Foto real vende mais.</p>
      </div>

      <div class="campos">
        <div class="campo" style="grid-column:1/-1"><label>Nome do produto</label>
          <input name="nome" value="${texto(p.nome)}" required maxlength="120" placeholder="Produto + marca + o que ele é"></div>
        <div class="campo"><label>Tipo</label><select name="tipo">${[...new Set(["produto", "serviço", "digital", p.tipo || "produto"])].map(t => `<option value="${texto(t)}" ${t === p.tipo ? "selected" : ""}>${texto(t)}</option>`).join("")}</select></div>
        <div class="campo"><label>Categoria</label><input name="categoria" value="${texto(p.categoria)}" maxlength="60" placeholder="Capa, áudio, casa…"></div>
        <div class="campo"><label>Marca</label><input name="marca" value="${texto(p.marca)}" maxlength="60" placeholder="vazio = sem marca"></div>
        <div class="campo"><label>Código (SKU)</label><input name="sku" value="${texto(p.sku)}" maxlength="40"></div>
        <div class="campo"><label>Estoque</label><input name="estoque" type="number" min="0" value="${Number(p.estoque || 0)}"></div>
        <div class="campo"><label>Preço (R$)</label><input name="preco" type="number" step="0.01" min="0" value="${Number(p.preco || 0)}"></div>
        <div class="campo"><label>Preço de oferta (R$)</label><input name="preco_promocional" type="number" step="0.01" min="0" value="${Number(p.preco_promocional || 0)}"></div>
        <div class="campo"><label>Link de compra</label><input name="link_compra" value="${texto(p.link_compra)}" placeholder="https://shopee.com.br/..."></div>
        <div class="campo"><label>Público</label><input name="publico" value="${texto(p.publico)}" maxlength="90" placeholder="quem compra online"></div>
        <div class="campo" style="grid-column:1/-1"><label>Descrição</label>
          <textarea name="descricao" rows="3" maxlength="600" placeholder="O que é, para que serve, o que vem na caixa, medidas.">${texto(p.descricao)}</textarea></div>
        <div class="campo" style="grid-column:1/-1"><label>Onde vai anunciar</label><div class="sites">${sites}</div></div>
        <div class="campo" style="grid-column:1/-1"><label>Palavras-chave</label>
          <input name="tags" value="${texto(p.tags)}" placeholder="capa, celular, proteção"></div>
      </div>

      <div class="acoes-ficha">
        <button class="botao primario" type="submit">Salvar produto</button>
        <button class="botao" type="button" id="cancelar-ficha">Cancelar</button>
        <span class="sub" id="aviso-ficha"></span>
      </div>
    </form>`, "860px");

  renderFotosFicha();
  document.getElementById("botao-fotos").addEventListener("click", () => document.getElementById("entrada-fotos").click());
  document.getElementById("entrada-fotos").addEventListener("change", evento => enviarFotos(evento.target.files));
  document.getElementById("cancelar-ficha").addEventListener("click", fecharModal);
  const zona = document.getElementById("zona-fotos");
  zona.addEventListener("dragover", evento => { evento.preventDefault(); zona.classList.add("arrastando"); });
  zona.addEventListener("dragleave", () => zona.classList.remove("arrastando"));
  zona.addEventListener("drop", evento => {
    evento.preventDefault();
    zona.classList.remove("arrastando");
    enviarFotos(evento.dataTransfer.files);
  });
  document.getElementById("form-ficha").addEventListener("submit", salvarFicha);
}

function renderFotosFicha() {
  const alvo = document.getElementById("fotos-ficha");
  if (!alvo) return;
  alvo.innerHTML = estado.fotosFicha.map((foto, indice) => `
    <div class="foto-item ${indice === 0 ? "capa" : ""}">
      <img src="${urlFoto(foto)}" alt="Foto ${indice + 1}">
      ${indice === 0 ? "<span>capa</span>" : `<button type="button" class="botao pequeno" data-capa="${indice}">capa</button>`}
      <button type="button" class="remover" data-remover-foto="${indice}" title="Remover">×</button>
    </div>`).join("") || `<div class="vazio">Nenhuma foto ainda.</div>`;
  alvo.querySelectorAll("[data-remover-foto]").forEach(botao => {
    botao.addEventListener("click", () => {
      estado.fotosFicha.splice(Number(botao.dataset.removerFoto), 1);
      renderFotosFicha();
    });
  });
  alvo.querySelectorAll("[data-capa]").forEach(botao => {
    botao.addEventListener("click", () => {
      const indice = Number(botao.dataset.capa);
      const [foto] = estado.fotosFicha.splice(indice, 1);
      estado.fotosFicha.unshift(foto);
      renderFotosFicha();
    });
  });
}

async function enviarFotos(arquivos) {
  if (!arquivos || !arquivos.length) return;
  const produtoId = estado.produtoFicha && estado.produtoFicha.id ? estado.produtoFicha.id : 0;
  for (const arquivo of arquivos) {
    if (!arquivo.type.startsWith("image/")) continue;
    const dados = await new Promise(resolver => {
      const leitor = new FileReader();
      leitor.onload = () => resolver(leitor.result);
      leitor.readAsDataURL(arquivo);
    });
    try {
      const resposta = await api("/api/produtos/foto", {
        method: "POST",
        body: JSON.stringify({ dados, nome: arquivo.name, produto_id: produtoId, rascunho: estado.rascunho }),
      });
      if (resposta.foto) estado.fotosFicha.push(resposta.foto);
      if (resposta.token && !produtoId) estado.rascunho = resposta.token;
    } catch (erro) { aviso(erro.message, "erro"); }
  }
  renderFotosFicha();
}

async function salvarFicha(evento) {
  evento.preventDefault();
  const formulario = new FormData(evento.target);
  const sites = [...evento.target.querySelectorAll("[data-site]")].filter(c => c.checked).map(c => c.value);
  const corpo = {
    id: estado.produtoFicha && estado.produtoFicha.id ? estado.produtoFicha.id : 0,
    nome: formulario.get("nome"),
    categoria: formulario.get("categoria"),
    marca: formulario.get("marca"),
    sku: formulario.get("sku"),
    tipo: formulario.get("tipo") || "produto",
    estoque: formulario.get("estoque"),
    preco: formulario.get("preco"),
    preco_promocional: formulario.get("preco_promocional"),
    link_compra: formulario.get("link_compra"),
    publico: formulario.get("publico"),
    descricao: formulario.get("descricao"),
    tags: formulario.get("tags"),
    sites,
    fotos: estado.fotosFicha,
  };
  try {
    await api("/api/produtos", { method: "POST", body: JSON.stringify(corpo) });
    aviso("Produto salvo.");
    fecharModal();
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
}

/* --------------------------------------------------------------- anúncios */
function montarFormatos() {
  const formatos = estado.config.formatos || {};
  document.getElementById("lista-formatos").innerHTML = Object.entries(formatos).map(([chave, dado]) => `
    <label class="formato">
      <input type="checkbox" value="${chave}" ${["feed", "story", "carrossel"].includes(chave) ? "checked" : ""}>
      <span><b>${texto(dado.nome)}</b><small>${dado.largura}×${dado.altura} · ${texto(dado.plataformas)}</small></span>
    </label>`).join("");
  document.getElementById("select-canais").innerHTML = (estado.config.canais || [])
    .map(canal => `<option value="${texto(canal)}">${texto(canal)}</option>`).join("");
}

function painelAuditoriaVisual(auditoria) {
  if (!auditoria || !["ok","revisar"].includes(auditoria.estado)) return "";
  const avisos = Array.isArray(auditoria.avisos) ? auditoria.avisos : [];
  const contraste = Array.isArray(auditoria.contraste) ? auditoria.contraste : [];
  const campos = Array.isArray(auditoria.campos) ? auditoria.campos : [];
  const rotulos = {ok:"Integral", reduzido:"Fonte reduzida", abreviado:"Abreviado", omitido:"Omitido"};
  return `<div class="auditoria-visual"><strong>Layout · ${auditoria.estado==="ok"?"Sem alertas":"Revisar"}</strong>
    ${avisos.map(a=>`<p class="roteiro-invalido">${texto(a)}</p>`).join("")}
    ${campos.length || contraste.length ? `<details><summary>Detalhes de legibilidade</summary>
      ${campos.map(c=>`<p class="sub">${texto(c.campo)}: ${texto(rotulos[c.estado] || c.estado)}${Number.isFinite(c.fonte) ? " · "+c.fonte+" px" : ""}</p>`).join("")}
      ${contraste.map(c=>`<p class="sub">${texto(c.campo)}: ${Number.isFinite(c.razao) ? c.razao.toFixed(2).replace(".",",") : "—"}:1 · ${c.adequado ? "adequado" : "revisar"}</p>`).join("")}
      </details>` : ""}
    <p class="sub">Encaixe e contraste nominal dos textos, presença de foto; não é OCR nem avaliação estética.</p></div>`;
}
function painelAuditoriaCenas(cenas) {
  return (Array.isArray(cenas)?cenas:[]).map((c,i)=>c.auditoria_visual
    ? `<div><b>Cena ${i+1}</b>${painelAuditoriaVisual(c.auditoria_visual)}</div>`:"").join("");
}

function galeria(resultados) {
  const pecas = [];
  const coletar = objeto => {
    if (!objeto) return;
    if (Array.isArray(objeto)) return objeto.forEach(coletar);
    if (typeof objeto === "object") {
      if (objeto.arquivo) pecas.push(objeto);
      Object.values(objeto).forEach(coletar);
    }
  };
  coletar(resultados);
  const vistos = new Set();
  const unicas = pecas.filter(peca => {
    const chave = peca.arquivo;
    if (vistos.has(chave)) return false;
    vistos.add(chave);
    return true;
  });
  if (!unicas.length) return vazio("Nada gerado.");
  return unicas.map(peca => {
    const url = urlSaida(peca.arquivo);
    const arquivo = String(peca.arquivo || "").toLowerCase();
    const video = arquivo.endsWith(".mp4");
    const audio = arquivo.endsWith(".wav");
    if (!url) return "";
    return `<figure class="peca">
      ${video ? `<video src="${url}" controls preload="metadata" style="aspect-ratio:${peca.formato === "horizontal" ? "16 / 9" : "9 / 16"}"></video>`
              : audio ? `<audio src="${url}" controls preload="none" style="width:100%"></audio>`
              : `<img src="${url}" alt="${texto(peca.nome_formato || peca.formato || "peça")}">`}
      <figcaption>${texto(peca.nome_formato || peca.formato || "")}${peca.largura ? ` · ${peca.largura}×${peca.altura}` : ""}${peca.variante ? ` · Variante ${texto(peca.variante)}` : ""}</figcaption>
      ${painelAuditoriaVisual(peca.auditoria_visual)}
    </figure>`;
  }).join("");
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
          <button class="botao pequeno" data-previa="${c.id}">Prévia</button>
          <button class="botao pequeno ciano" data-aprovar-conteudo="${c.id}">Gostei</button>
          <button class="botao pequeno" data-ajuste="${c.id}">Pedir ajuste</button>
        </div>
      </div>`).join("")
    : vazio("Nada produzido ainda. Monte um anúncio.");
}

/* ------------------------------------------------------------ integrações */
async function carregarIntegracoes() {
  const dados = await api("/api/integracoes");
  document.getElementById("lista-integracoes").innerHTML = (dados.pecas || []).map(peca => `
    <article class="peca-integr ${peca.instalado ? "ok" : ""}">
      <header><b>${texto(peca.nome)}</b>
        <span class="etiqueta ${peca.instalado ? "ok" : "alerta"}">${peca.instalado ? "encontrado" : "não encontrado"}</span></header>
      <p>${texto(peca.papel)}</p>
      <small>${texto(peca.caminho || "sem pasta no computador")}</small>
      ${peca.produtos !== undefined ? `<small>${numero(peca.produtos)} produtos no banco</small>` : ""}
    </article>`).join("");
  const va = dados.va || {};
  document.getElementById("va-estado").textContent = va.disponivel
    ? `Banco encontrado: ${va.caminho} (${va.total} produtos).`
    : "Banco do Assistente de Vendas não encontrado nesta máquina.";
}

/* ------------------------------------------------------------------ resto */
async function abrirModelosCampanha() {
  try {
    const [r,p] = await Promise.all([api("/api/modelos-campanha"),api("/api/produtos")]);
    const modelos = r.modelos || [];
    const canais = ["Instagram","Facebook","TikTok","Kwai","YouTube","Shopee","Mercado Livre","Pinterest","Telegram","WhatsApp Business","Google","E-mail","Site próprio"];
    modal("Biblioteca de campanhas orgânicas",`<form id="usar-modelo-campanha">
      <label>Modelo<select name="modelo" required><option value="">Escolha</option>${modelos.map(m=>`<option value="${Number(m.id)}">${texto(m.nome)}</option>`).join("")}</select></label>
      <p id="resumo-modelo-campanha" class="sub">Selecione um modelo para ver o briefing.</p>
      <label>Produto<select name="produto_id" required><option value="">Escolha</option>${(p.produtos||[]).map(x=>`<option value="${Number(x.id)}">${texto(x.nome)}</option>`).join("")}</select></label>
      <label>Nome da nova campanha<input name="nome" required maxlength="90"></label>
      <button class="botao primario">Criar campanha manual, custo zero</button>
      </form><hr><form id="novo-modelo-campanha">
      <h4>Novo modelo reutilizável</h4><label>Nome<input name="nome" required maxlength="90"></label>
      <label>Objetivo<select name="objetivo"><option value="alcance">Alcance</option><option value="vendas">Vendas</option><option value="cliques">Cliques</option><option value="seguidores">Seguidores</option></select></label>
      <label>Público pretendido (segmento definido por você)<textarea name="publico" required maxlength="500"></textarea></label>
      <label>Mensagem central<textarea name="mensagem" required maxlength="1000"></textarea></label>
      <label>Restrições e cuidados<textarea name="restricoes" maxlength="500"></textarea></label>
      <label>Dias por semana<input name="frequencia" type="number" min="1" max="6" value="3" required></label>
      <p class="sub">Selecione de 1 a 4 canais. Nenhuma mensagem será enviada.</p>
      <div class="lista">${canais.map(c=>`<label><input type="checkbox" name="canal" value="${texto(c)}"> ${texto(c)}</label>`).join("")}</div>
      <button class="botao">Salvar modelo</button></form>`,"850px");
    const usar=document.getElementById("usar-modelo-campanha");
    usar.elements.modelo.addEventListener("change",()=>{
      const m=modelos.find(x=>String(x.id)===usar.elements.modelo.value);
      document.getElementById("resumo-modelo-campanha").textContent=m?
        [m.briefing.publico,m.briefing.mensagem,m.briefing.restricoes,m.briefing.canais.join(", "),m.briefing.frequencia+" dias/semana"].filter(Boolean).join(" · "):"Escolha um modelo.";
    });
    usar.addEventListener("submit",async e=>{
      e.preventDefault();const f=new FormData(usar),b=usar.querySelector("button");b.disabled=true;
      try {
        const r=await api("/api/modelos-campanha/"+Number(f.get("modelo"))+"/aplicar",{method:"POST",
          body:JSON.stringify({produto_id:Number(f.get("produto_id")),nome:f.get("nome")})});
        if(!r.ok)throw new Error(r.erro||"Falha ao criar campanha.");
        aviso("Campanha criada a partir do modelo.");await carregarCampanhas();await revisarPlanoCampanha(r.id);
      }catch(erro){aviso(erro.message,"erro");b.disabled=false;}
    });
    document.getElementById("novo-modelo-campanha").addEventListener("submit",async e=>{
      e.preventDefault();const f=new FormData(e.currentTarget),b=e.currentTarget.querySelector("button");b.disabled=true;
      try {
        const dados=Object.fromEntries(f.entries());delete dados.canal;
        dados.canais=f.getAll("canal");dados.frequencia=Number(dados.frequencia);
        const r=await api("/api/modelos-campanha",{method:"POST",body:JSON.stringify(dados)});
        if(!r.ok)throw new Error(r.erro||"Falha ao salvar modelo.");
        aviso("Modelo salvo.");await abrirModelosCampanha();
      }catch(erro){aviso(erro.message,"erro");b.disabled=false;}
    });
  }catch(erro){aviso(erro.message,"erro");}
}
async function revisarPlanoCampanha(id) {
  try {
    const r=await api("/api/motores/M03/executar",{method:"POST",body:JSON.stringify({campanha_id:id,somente_previa:true})});
    if(r.status!=="ok" || !r.saida?.plano?.length)throw new Error(r.resumo||"Plano indisponível.");
    const b=r.saida.briefing;
    modal("Planejamento orgânico",`<p>${texto(r.resumo)}</p>
      ${b?`<p><b>Público:</b> ${texto(b.publico)}</p><p><b>Mensagem:</b> ${texto(b.mensagem)}</p><p><b>Restrições:</b> ${texto(b.restricoes||"—")}</p>`:""}
      <table><thead><tr><th>Dia</th><th>Hora</th><th>Canal</th><th>Formato</th><th>Base</th></tr></thead><tbody>
      ${r.saida.plano.map(x=>`<tr><td>${texto(x.data)}</td><td>${texto(x.hora)}</td><td>${texto(x.canal)}</td><td>${texto(x.formato)}</td><td>${texto(x.base)}</td></tr>`).join("")}</tbody></table>
      <p class="sub">Ao confirmar, o motor recalcula a agenda com os dados disponíveis. Não publica nem gasta dinheiro.</p>
      <button class="botao primario" id="gravar-plano-campanha">Gerar horários na agenda</button>`,"950px");
    document.getElementById("gravar-plano-campanha").addEventListener("click",async e=>{
      e.currentTarget.disabled=true;
      await rodarMotor("M03",{campanha_id:id});await carregarAgenda();await carregarCampanhas();
    },{once:true});
  }catch(erro){aviso(erro.message,"erro");}
}
document.getElementById("abrir-modelos-campanha").addEventListener("click",abrirModelosCampanha);

async function carregarCampanhas() {
  const dados = await api("/api/campanhas");
  estado.campanhas = dados.campanhas;
  document.getElementById("tabela-campanhas").innerHTML = estado.campanhas.length ? `
    <table><thead><tr><th>Campanha</th><th>Produto</th><th>Objetivo</th><th>Automação</th><th>Status</th><th>Planejamento</th></tr></thead>
    <tbody>${estado.campanhas.map(c => `
      <tr><td>${texto(c.nome)}</td><td>${texto(c.produto || "—")}</td><td>${texto(c.objetivo)}</td>
        <td>nível ${texto(c.nivel_automacao)}</td>
        <td><span class="etiqueta ${c.status === "ativa" ? "ok" : ""}">${texto(c.status)}</span></td>
        <td>${c.tem_briefing ? `<button class="botao pequeno" data-planejar-modelo="${Number(c.id)}">Revisar plano</button>` : "—"}</td></tr>`).join("")}</tbody></table>`
    : vazio("Nenhuma campanha criada.");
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
  if (nome === "integracoes") carregarIntegracoes().catch(erro => aviso(erro.message, "erro"));
}

async function abrirHistoricoConcorrente(id) {
  if (!Number.isSafeInteger(id) || id<=0) return aviso("Referência inválida.","erro");
  try {
    const r=await api("/api/concorrentes/"+id+"/historico");
    if(!r.ok) throw new Error(r.erro||"Histórico indisponível.");
    const moeda = p => Number.isFinite(p) && p>0 ? p.toLocaleString("pt-BR",{style:"currency",currency:"BRL"}) : "Não informado";
    const variacao = Number.isFinite(r.variacao_pct) ? r.variacao_pct.toFixed(2).replace(".",",")+"%" : "Sem comparação";
    modal("Histórico — "+r.referencia.nome,`<p>Variação nominal das duas últimas observações manuais: <b>${variacao}</b></p>
      <p class="sub">${texto(r.aviso)} Até 100 registros mais recentes.</p>
      <div style="overflow:auto;max-height:340px"><table><thead><tr><th>Data</th><th>Preço</th><th>Origem</th><th>Notas</th></tr></thead>
      <tbody>${r.observacoes.map(o=>`<tr><td>${texto(o.observado_em||"Sem data")}</td><td>${moeda(o.preco)}</td>
      <td>${o.origem==="manual"?"Manual":"Legado não verificado"}</td><td>${texto(o.notas||"")}</td></tr>`).join("")}</tbody></table></div>
      <form id="form-observacao-concorrente"><h4>Nova observação da mesma referência</h4>
      <label>Preço em R$ (vazio = indisponível)<input name="preco" type="number" min="0.01" max="1000000000000" step="0.01"></label>
      <label>Notas e condições<textarea name="notas" maxlength="1000"></textarea></label>
      <button type="submit" class="botao primario">Registrar observação</button>
      <button type="button" class="botao" id="voltar-comparacao-concorrente">Voltar à comparação</button></form>`,"900px");
    document.getElementById("voltar-comparacao-concorrente").addEventListener("click",abrirComparacaoConcorrentes);
    document.getElementById("form-observacao-concorrente").addEventListener("submit",async e=>{
      e.preventDefault();
      const f=new FormData(e.currentTarget), b=e.currentTarget.querySelector("button");
      b.disabled=true;
      try {
        const salvo=await api("/api/concorrentes/"+id+"/historico",{method:"POST",body:JSON.stringify({
          preco_ref:f.get("preco")===""?null:Number(f.get("preco")),notas:f.get("notas")})});
        if(!salvo.ok)throw new Error(salvo.erro||"Não foi possível registrar.");
        aviso("Observação registrada.");await abrirHistoricoConcorrente(id);
      }catch(erro){aviso(erro.message,"erro");b.disabled=false;}
    });
  }catch(erro){aviso(erro.message,"erro");}
}

async function abrirComparacaoConcorrentes() {
  try {
    const [catalogo, refs] = await Promise.all([api("/api/produtos"), api("/api/concorrentes")]);
    modal("Comparar referências comerciais", `<form id="form-referencias">
      <label for="produto-comparar">Produto</label><select id="produto-comparar" required><option value="">Escolha</option>
      ${(catalogo.produtos||[]).map(p=>`<option value="${Number(p.id)}">${texto(p.nome)}</option>`).join("")}</select>
      <p class="sub">Selecione somente referências equivalentes. Zero ou preço ausente não significa gratuidade.</p>
      <div class="lista">${(refs.concorrentes||[]).map(c=>`<label><input type="checkbox" name="referencia" value="${Number(c.id)}"> ${texto(c.nome)} · ${c.preco_ref>0?"R$ "+numero(c.preco_ref):"Preço não informado"} · ${texto(c.notas||"")} · ${texto(c.atualizado_em||"Sem data")}</label>`).join("") || "<p>Nenhuma referência cadastrada.</p>"}</div>
      <p><label><input type="checkbox" name="equivalencia" required> Confirmo unidade, moeda e condições comerciais equivalentes.</label></p>
      <button type="submit" class="botao primario">Comparar selecionados</button></form>
      <hr><form id="form-historico-concorrente"><h4>Histórico de uma referência</h4>
      <label>Referência<select name="referencia" required><option value="">Escolha</option>
      ${(refs.concorrentes||[]).map(c=>`<option value="${Number(c.id)}">${texto(c.nome)}</option>`).join("")}</select></label>
      <button type="submit" class="botao">Consultar / registrar novo preço</button></form>
      <hr><form id="form-nova-referencia"><h4>Registrar observação manual</h4>
      <label>Produto/concorrente<input name="nome" required maxlength="160"></label>
      <label>Preço observado em R$ (opcional)<input type="number" name="preco" min="0.01" max="1000000000000" step="0.01"></label>
      <label>Notas: unidade, condições e fonte<textarea name="notas" maxlength="1000"></textarea></label>
      <button type="submit" class="botao">Registrar referência</button></form>`, "900px");
    document.getElementById("form-referencias").addEventListener("submit", async e=>{
      e.preventDefault();
      const form=new FormData(e.currentTarget);
      const ids=form.getAll("referencia").map(Number);
      if(!ids.length) return aviso("Selecione pelo menos uma referência.","erro");
      e.currentTarget.querySelector("button").disabled=true;
      await rodarMotor("M02",{produto_id:Number(document.getElementById("produto-comparar").value),
        concorrentes_ids:ids,equivalencia_confirmada:form.get("equivalencia")==="on"});
    });
    document.getElementById("form-historico-concorrente").addEventListener("submit", e=>{
      e.preventDefault();
      abrirHistoricoConcorrente(Number(new FormData(e.currentTarget).get("referencia")));
    });
    document.getElementById("form-nova-referencia").addEventListener("submit",async e=>{
      e.preventDefault();
      const form=new FormData(e.currentTarget), btn=e.currentTarget.querySelector("button");
      btn.disabled=true;
      try {
        const r=await api("/api/concorrentes",{method:"POST",body:JSON.stringify({nome:form.get("nome"),notas:form.get("notas"),
          preco_ref:form.get("preco")===""?null:Number(form.get("preco"))})});
        if(!r.ok) throw new Error(r.erro||"Não foi possível registrar.");
        aviso("Referência registrada."); await abrirComparacaoConcorrentes();
      } catch(erro){aviso(erro.message,"erro");btn.disabled=false;}
    });
  } catch(erro) {aviso(erro.message,"erro");}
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

document.getElementById("botao-novo-produto").addEventListener("click", () => fichaProduto(null));

document.getElementById("botao-importar-va").addEventListener("click", async () => {
  try {
    aviso("Lendo o catálogo do Assistente de Vendas…");
    const resultado = await api("/api/produtos/importar-va", { method: "POST", body: "{}" });
    if (!resultado.ok) return aviso(resultado.erro || "Não foi possível importar.", "erro");
    aviso(`${resultado.criados} novos, ${resultado.atualizados} atualizados, ${resultado.fotos} fotos.`);
    await carregarProdutos();
    await carregarIntegracoes();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("busca-catalogo").addEventListener("input", renderCatalogo);
document.getElementById("origem-catalogo").addEventListener("change", renderCatalogo);

document.getElementById("carrossel-voltar").addEventListener("click", () => {
  document.getElementById("carrossel-produtos").scrollBy({ left: -420, behavior: "smooth" });
});
document.getElementById("carrossel-avancar").addEventListener("click", () => {
  document.getElementById("carrossel-produtos").scrollBy({ left: 420, behavior: "smooth" });
});

function briefingAnuncio(formulario) {
  return {
    estilo_anuncio: formulario.get("estilo_anuncio") || "neon",
    composicao: formulario.get("composicao") || "equilibrada",
    slogan: formulario.get("slogan") || "",
    cta: formulario.get("cta") || "",
    exibir_preco: formulario.get("exibir_preco") === "on",
    paleta_anuncio: formulario.get("paleta_personalizada") === "on"
      ? {fundo: formulario.get("cor_fundo"), destaque: formulario.get("cor_destaque")} : {},
  };
}

const CHAVE_MODELOS_ANUNCIO = "marketron.modelos.anuncio.v1";
function modelosAnuncio() {
  try {
    const dados = JSON.parse(localStorage.getItem(CHAVE_MODELOS_ANUNCIO) || "[]");
    return Array.isArray(dados) ? dados.filter(m => m && typeof m.nome === "string" && m.briefing && typeof m.briefing === "object").slice(0, 50) : [];
  } catch (erro) { return []; }
}
function atualizarModelosAnuncio(selecionado = "") {
  const lista = document.getElementById("lista-modelos-anuncio");
  lista.replaceChildren(new Option("Escolha um modelo", ""));
  for (const modelo of modelosAnuncio()) lista.add(new Option(modelo.nome, modelo.nome));
  lista.value = selecionado;
}
function persistirModelosAnuncio(modelos) {
  try { localStorage.setItem(CHAVE_MODELOS_ANUNCIO, JSON.stringify(modelos)); return true; }
  catch (erro) { aviso("Não foi possível salvar modelos neste dispositivo.", "erro"); return false; }
}
function atualizarCoresAnuncio() {
  document.getElementById("cores-anuncio").hidden = !document.getElementById("paleta-personalizada").checked;
}
document.getElementById("paleta-personalizada").addEventListener("change", atualizarCoresAnuncio);
document.getElementById("salvar-modelo-anuncio").addEventListener("click", () => {
  const nome = document.getElementById("nome-modelo-anuncio").value.trim();
  if (!nome || nome.length > 60) return aviso("Informe um nome de até 60 caracteres.", "erro");
  const modelos = modelosAnuncio();
  const indice = modelos.findIndex(m => m.nome === nome);
  if (indice >= 0 && !confirm("Substituir este modelo?")) return;
  if (indice < 0 && modelos.length >= 50) return aviso("Limite de 50 modelos. Remova um antes.", "erro");
  const novo = {nome, briefing: briefingAnuncio(new FormData(document.getElementById("form-anuncio")))};
  if (indice >= 0) modelos[indice] = novo; else modelos.push(novo);
  if (persistirModelosAnuncio(modelos)) { atualizarModelosAnuncio(nome); aviso("Modelo salvo neste dispositivo."); }
});
document.getElementById("aplicar-modelo-anuncio").addEventListener("click", () => {
  const nome = document.getElementById("lista-modelos-anuncio").value;
  const modelo = modelosAnuncio().find(m => m.nome === nome);
  if (!modelo) return aviso("Escolha um modelo.", "erro");
  const b = modelo.briefing, form = document.getElementById("form-anuncio");
  for (const campo of ["estilo_anuncio", "composicao"]) {
    const el = form.elements[campo];
    if ([...el.options].some(o => o.value === b[campo])) el.value = b[campo];
  }
  form.elements.slogan.value = String(b.slogan || "").slice(0, 100);
  form.elements.cta.value = String(b.cta || "").slice(0, 60);
  form.elements.exibir_preco.checked = b.exibir_preco !== false;
  const p = b.paleta_anuncio || {};
  const valida = /^#[0-9a-f]{6}$/i.test(p.fundo || "") && /^#[0-9a-f]{6}$/i.test(p.destaque || "");
  form.elements.paleta_personalizada.checked = valida;
  if (valida) { form.elements.cor_fundo.value = p.fundo; form.elements.cor_destaque.value = p.destaque; }
  atualizarCoresAnuncio();
  document.getElementById("nome-modelo-anuncio").value = nome;
  aviso("Modelo aplicado; revise a campanha antes de gerar.");
});
document.getElementById("remover-modelo-anuncio").addEventListener("click", () => {
  const nome = document.getElementById("lista-modelos-anuncio").value;
  if (!nome || !confirm("Remover este modelo salvo?")) return;
  if (persistirModelosAnuncio(modelosAnuncio().filter(m => m.nome !== nome))) atualizarModelosAnuncio();
});
atualizarModelosAnuncio();
atualizarCoresAnuncio();

let estudioOcupado = false;
function bloquearEstudio(bloquear) {
  estudioOcupado = bloquear;
  document.getElementById("botao-previa-anuncio").disabled = bloquear;
  document.getElementById("previa-roteiro-video").disabled = bloquear;
  document.querySelector('#form-anuncio button[type="submit"]').disabled = bloquear;
}

document.getElementById("botao-previa-anuncio").addEventListener("click", () => {
  if (estudioOcupado) return;
  const form = document.getElementById("form-anuncio");
  const formulario = new FormData(form);
  const formatos = [...form.querySelectorAll("#lista-formatos input:checked")].map(c => c.value);
  if (!formulario.get("produto_id") || !formatos.length) return aviso("Escolha um produto e formato.", "erro");
  const briefing = {produto_id: formulario.get("produto_id"), comparar: true,
    variantes: Number(formulario.get("variantes") || 1), ...briefingAnuncio(formulario)};
  const opcoes = formatos.map(f => `<option value="${texto(f)}">${texto(estado.config?.formatos?.[f]?.nome || f)}</option>`).join("");
  modal("Comparação — sem salvar", `<div class="campo"><label for="formato-comparacao">Formato</label><select id="formato-comparacao">${opcoes}</select></div><p class="sub">Compare os cartões antes de gerar. O carrossel tem três cartões; os outros formatos respeitam a quantidade escolhida.</p><div id="painel-comparacao" class="comparacao-anuncios" aria-live="polite"></div><button id="medir-layout-tecnico" type="button">Medir 3 composições e guardar auditoria local</button><p id="resultado-layout-tecnico" role="status"></p><p class="sub">Nenhum material será cadastrado ou enviado nesta prévia.</p>`, "1100px");
  const seletor = document.getElementById("formato-comparacao");
  const painel = document.getElementById("painel-comparacao");
  let pedido = 0;
  async function mostrar() {
    const atual = ++pedido;
    seletor.disabled = true;
    painel.textContent = "Renderizando prévias…";
    bloquearEstudio(true);
    try {
      const resultado = await api("/api/estudio/previa", {method: "POST",
        body: JSON.stringify({...briefing, formato: seletor.value})});
      if (resultado.erro) throw new Error(resultado.erro);
      const previas = resultado.previas;
      if (!Array.isArray(previas) || !previas.length || previas.length > 3 ||
          previas.some(p => !/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(p.imagem || ""))) {
        throw new Error("Prévia inválida.");
      }
      if (atual !== pedido || !painel.isConnected) return;
      painel.innerHTML = previas.map(p => `<figure class="peca"><img src="${p.imagem}" alt="Variante ${texto(p.variante)}"><figcaption>Variante ${texto(p.variante)} · ${numero(p.largura)} × ${numero(p.altura)}</figcaption>${painelAuditoriaVisual(p.auditoria_visual)}</figure>`).join("");
    } catch (erro) {
      if (painel.isConnected && atual === pedido) painel.textContent = erro.message;
    } finally {
      if (atual === pedido) { seletor.disabled = false; bloquearEstudio(false); }
    }
  }
  const medir = document.getElementById("medir-layout-tecnico");
  const auditoria = document.getElementById("resultado-layout-tecnico");
  medir.addEventListener("click", async()=>{
    const formato = seletor.value;
    medir.disabled = true;
    auditoria.textContent = "Executando três auditorias técnicas locais, sem envio…";
    try{
      const r=await api("/api/estudio/aprender-layout",{method:"POST",body:JSON.stringify({...briefing,formato,medir:true})});
      if(r.erro) throw new Error(r.erro);
      const d=r.sugestao_previa;
      auditoria.textContent = formato+": "+Object.entries(r.auditoria).map(([k,v])=>k+" "+(v?"ok":"revisar")).join(" · ")+
        ". "+(d.estado==="sugestao_tecnica"?"Sugestão técnica anterior: "+d.composicao+".":"Sem mudança de composição.")+
        " Nenhuma aprovação ou publicação foi feita.";
    }catch(e){auditoria.textContent=e.message;}finally{medir.disabled=false;}
  });
  seletor.addEventListener("change", mostrar);
  mostrar();
});

function distribuirCenasVideo(total, quantidade) {
  const decimos = Math.round(total * 10);
  if (!Number.isFinite(total) || !Number.isInteger(quantidade) || quantidade < 2 || quantidade > 6 || decimos < quantidade * 10) return null;
  if (decimos === 64 && quantidade === 3) return [2, 2, 2.4];
  const base = Math.floor(decimos / quantidade), resto = decimos % quantidade;
  return Array.from({length: quantidade}, (_,i) => (base + (i < resto ? 1 : 0)) / 10);
}
function roteiroVideoValido(cenas, total) {
  return cenas.length >= 2 && cenas.length <= 6 && cenas.every(c => Number.isFinite(c.duracao) &&
    c.duracao >= 1 && c.duracao <= 29 && Math.abs(c.duracao * 10 - Math.round(c.duracao * 10)) < 1e-6 &&
    typeof c.cta === "string" && c.cta.length <= 60 &&
    (c.foto === undefined || (typeof c.foto === "string" && c.foto.length <= 512))) &&
    cenas.reduce((s,c) => s + Math.round(c.duracao * 10), 0) === Math.round(total * 10);
}
function moverCenaVideo(cenas, origem, destino) {
  if (!Array.isArray(cenas) || !Number.isInteger(origem) || !Number.isInteger(destino) ||
      origem < 0 || destino < 0 || origem >= cenas.length || destino >= cenas.length) return null;
  const novas = cenas.slice();
  const [cena] = novas.splice(origem, 1);
  novas.splice(destino, 0, cena);
  return novas;
}
function destinoArrasteCena(origem, alvo, depois, quantidade) {
  if (!Number.isInteger(origem) || !Number.isInteger(alvo) || !Number.isInteger(quantidade) ||
      quantidade < 2 || quantidade > 6 || origem < 0 || alvo < 0 ||
      origem >= quantidade || alvo >= quantidade || typeof depois !== "boolean") return -1;
  const insercao = alvo + (depois ? 1 : 0);
  return insercao > origem ? insercao - 1 : insercao;
}

function cenasVideo() {
  return [...document.querySelectorAll("#lista-cenas-video .cena-video")].map(el => ({
    duracao: Number(el.querySelector("[data-duracao-cena]").value),
    cta: el.querySelector("[data-cta-cena]").value.trim(),
    foto: el.querySelector("[data-foto-cena]").value,
  }));
}
function renderCenasVideo(cenas) {
  const lista = document.getElementById("lista-cenas-video");
  lista.innerHTML = cenas.map((c,i) => `<div class="cena-video" data-posicao-cena="${i}">
    <div class="cabecalho-cena"><span class="alca-cena" draggable="true" data-arrastar-cena="${i}" title="Arraste para reordenar" aria-hidden="true">⠿</span><b>Cena ${i+1}</b>
      <button type="button" class="botao pequeno" data-cena-acao="subir" data-cena-indice="${i}" aria-label="Mover cena ${i+1} para cima" ${i===0?"disabled":""}>↑</button>
      <button type="button" class="botao pequeno" data-cena-acao="descer" data-cena-indice="${i}" aria-label="Mover cena ${i+1} para baixo" ${i===cenas.length-1?"disabled":""}>↓</button>
      <button type="button" class="botao pequeno" data-cena-acao="duplicar" data-cena-indice="${i}" ${cenas.length>=6?"disabled":""} aria-label="Duplicar cena ${i+1}">Duplicar</button>
      <button type="button" class="botao pequeno" data-cena-acao="remover" data-cena-indice="${i}" ${cenas.length<=2?"disabled":""} aria-label="Remover cena ${i+1}">Remover</button></div>
    <label for="duracao-cena-${i+1}">Segundos</label><input id="duracao-cena-${i+1}" type="number" data-duracao-cena min="1" max="29" step="0.1">
    <label for="cta-cena-${i+1}">Chamada</label><input id="cta-cena-${i+1}" data-cta-cena maxlength="60" placeholder="Herdar chamada da campanha">
    <label for="foto-cena-${i+1}">Fotografia</label><select id="foto-cena-${i+1}" data-foto-cena></select>
    <div class="foto-cena-video" data-miniatura-cena></div></div>`).join("");
  [...lista.querySelectorAll(".cena-video")].forEach((el,i) => {
    el.querySelector("[data-duracao-cena]").value = Number.isFinite(cenas[i].duracao) ? cenas[i].duracao : "";
    el.querySelector("[data-cta-cena]").value = cenas[i].cta;
    preencherFotoCena(el, cenas[i].foto || "");
  });
  atualizarLinhaTempoVideo();
}

function fotosProdutoVideo() {
  const id = document.getElementById("select-produto-anuncio").value;
  const produto = estado.produtos.find(p => String(p.id) === id);
  return Array.isArray(produto?.fotos) ? [...new Set(produto.fotos.filter(f => typeof f === "string" && f && f.length <= 512))] : [];
}
function preencherFotoCena(el, selecionada) {
  const select = el.querySelector("[data-foto-cena]");
  const fotos = fotosProdutoVideo();
  select.replaceChildren(new Option(fotos.length ? "Automática (pela posição)" : "Sem fotos cadastradas", ""));
  fotos.forEach((foto,i) => select.add(new Option("Foto " + (i+1), foto)));
  if (selecionada && !fotos.includes(selecionada)) {
    select.add(new Option("Foto indisponível — selecione outra", selecionada));
  }
  select.value = selecionada || "";
  atualizarMiniaturaCena(el);
}
function atualizarMiniaturaCena(el) {
  const foto = el.querySelector("[data-foto-cena]").value;
  const painel = el.querySelector("[data-miniatura-cena]");
  painel.replaceChildren();
  if (!foto) return;
  if (!fotosProdutoVideo().includes(foto)) {
    painel.textContent = "A foto não está mais no catálogo deste produto.";
    return;
  }
  const img = document.createElement("img");
  img.alt = "Fotografia escolhida para a cena";
  img.src = urlFoto(foto);
  img.addEventListener("error", () => { painel.textContent = "Arquivo da fotografia não disponível."; });
  painel.appendChild(img);
}
function atualizarFotosCenasVideo() {
  for (const el of document.querySelectorAll("#lista-cenas-video .cena-video")) {
    preencherFotoCena(el, el.querySelector("[data-foto-cena]").value);
  }
  atualizarLinhaTempoVideo();
}
document.getElementById("select-produto-anuncio").addEventListener("change", atualizarFotosCenasVideo);
document.getElementById("lista-cenas-video").addEventListener("change", evento => {
  if (evento.target.matches("[data-foto-cena]")) {
    atualizarMiniaturaCena(evento.target.closest(".cena-video"));
    atualizarLinhaTempoVideo();
  }
});
function atualizarLinhaTempoVideo() {
  const total = Number(document.getElementById("duracao-video").value);
  const cenas = cenasVideo();
  const soma = cenas.reduce((s,c) => s + (Number.isFinite(c.duracao) ? c.duracao : 0), 0);
  const fotosValidas = cenas.every(c => !c.foto || fotosProdutoVideo().includes(c.foto));
  const valido = roteiroVideoValido(cenas, total) && fotosValidas;
  const status = document.getElementById("total-roteiro-video");
  status.textContent = "Total: " + soma.toFixed(1).replace(".", ",") + " / " + total.toFixed(1).replace(".", ",") + " s" +
    (valido ? " — válido" : fotosValidas ? " — ajuste os tempos" : " — revise as fotos selecionadas");
  status.classList.toggle("roteiro-invalido", !valido);
  const linha = document.getElementById("linha-tempo-video");
  linha.replaceChildren();
  for (const [i,cena] of cenas.entries()) {
    const bloco = document.createElement("span");
    bloco.style.flexGrow = String(Math.max(0, Math.min(29, cena.duracao || 0)));
    bloco.textContent = "C" + (i + 1);
    bloco.title = "Cena " + (i + 1) + " · " + (Number.isFinite(cena.duracao) ? cena.duracao : 0) + " s";
    linha.appendChild(bloco);
  }
  document.getElementById("adicionar-cena-video").disabled = cenas.length >= 6;
}
function equilibrarRoteiroVideo(cenas = cenasVideo()) {
  const total = Number(document.getElementById("duracao-video").value);
  const tempos = distribuirCenasVideo(total, cenas.length);
  if (!tempos) return aviso("Duração insuficiente para a quantidade de cenas.", "erro");
  renderCenasVideo(cenas.map((c,i) => ({...c, duracao: tempos[i]})));
}
document.getElementById("duracao-video").addEventListener("change", () => equilibrarRoteiroVideo());
document.getElementById("equilibrar-roteiro-video").addEventListener("click", () => equilibrarRoteiroVideo());
document.getElementById("lista-cenas-video").addEventListener("input", atualizarLinhaTempoVideo);
document.getElementById("adicionar-cena-video").addEventListener("click", () => {
  const cenas = cenasVideo();
  if (cenas.length >= 6) return;
  equilibrarRoteiroVideo([...cenas, {duracao: 1, cta: ""}]);
});
document.getElementById("lista-cenas-video").addEventListener("click", evento => {
  const botao = evento.target.closest("[data-cena-acao]");
  if (!botao || botao.disabled) return;
  const cenas = cenasVideo(), indice = Number(botao.dataset.cenaIndice);
  if (!Number.isInteger(indice) || indice < 0 || indice >= cenas.length) return;
  const acao = botao.dataset.cenaAcao;
  if (acao === "remover" && cenas.length > 2) {
    if ((cenas[indice].cta || cenas[indice].foto) && !confirm("Remover esta cena e suas configurações?")) return;
    cenas.splice(indice, 1);
    equilibrarRoteiroVideo(cenas);
  } else if (acao === "duplicar" && cenas.length < 6) {
    cenas.splice(indice + 1, 0, {...cenas[indice]});
    equilibrarRoteiroVideo(cenas);
    document.querySelectorAll("#lista-cenas-video .cena-video")[indice+1]?.querySelector("[data-cta-cena]")?.focus();
  } else if (acao === "subir" || acao === "descer") {
    aplicarMovimentoCena(indice, indice + (acao === "subir" ? -1 : 1));
  }
});

function aplicarMovimentoCena(origem, destino) {
  const novas = moverCenaVideo(cenasVideo(), origem, destino);
  if (!novas || origem === destino) return;
  renderCenasVideo(novas);
  document.querySelectorAll("#lista-cenas-video .cena-video")[destino]?.querySelector("[data-cta-cena]")?.focus();
  aviso("Cena " + (origem + 1) + " movida para a posição " + (destino + 1) + ".");
}
const listaArrasteCenas = document.getElementById("lista-cenas-video");
let origemArrasteCena = null;
function limparMarcadoresCena() {
  listaArrasteCenas.querySelectorAll(".cena-drop-antes,.cena-drop-depois").forEach(el =>
    el.classList.remove("cena-drop-antes", "cena-drop-depois"));
}
function limparArrasteCena() {
  origemArrasteCena = null;
  limparMarcadoresCena();
  listaArrasteCenas.querySelectorAll(".cena-arrastando").forEach(el => el.classList.remove("cena-arrastando"));
}
listaArrasteCenas.addEventListener("dragstart", evento => {
  const alca = evento.target.closest("[data-arrastar-cena]");
  if (!alca || estudioOcupado || !evento.dataTransfer) { evento.preventDefault(); return; }
  limparArrasteCena();
  origemArrasteCena = Number(alca.dataset.arrastarCena);
  evento.dataTransfer.effectAllowed = "move";
  evento.dataTransfer.setData("text/plain", String(origemArrasteCena));
  alca.closest(".cena-video").classList.add("cena-arrastando");
});
listaArrasteCenas.addEventListener("dragover", evento => {
  const alvo = evento.target.closest("[data-posicao-cena]");
  if (origemArrasteCena === null || !alvo || estudioOcupado) return;
  evento.preventDefault();
  evento.dataTransfer.dropEffect = "move";
  limparMarcadoresCena();
  const r = alvo.getBoundingClientRect();
  alvo.classList.add(evento.clientY >= r.top + r.height / 2 ? "cena-drop-depois" : "cena-drop-antes");
});
listaArrasteCenas.addEventListener("dragleave", evento => {
  if (!listaArrasteCenas.contains(evento.relatedTarget)) limparMarcadoresCena();
});
listaArrasteCenas.addEventListener("drop", evento => {
  const alvo = evento.target.closest("[data-posicao-cena]");
  if (origemArrasteCena === null || !alvo || estudioOcupado) return;
  evento.preventDefault();
  const r = alvo.getBoundingClientRect(), origem = origemArrasteCena;
  const destino = destinoArrasteCena(origem, Number(alvo.dataset.posicaoCena),
    evento.clientY >= r.top + r.height / 2, cenasVideo().length);
  limparArrasteCena();
  aplicarMovimentoCena(origem, destino);
});
listaArrasteCenas.addEventListener("dragend", limparArrasteCena);
renderCenasVideo([2,2,2.4].map(duracao => ({duracao, cta: ""})));

function indiceCenaNoTempo(quadros, tempo) {
  if (!quadros.length) return -1;
  const t = Math.max(0, tempo);
  for (let i = 0; i < quadros.length; i++) {
    if (t < quadros[i].inicio + quadros[i].duracao - 1e-8) return i;
  }
  return quadros.length - 1;
}
function efeitoPreviaVideo(movimento, tempo, duracao) {
  const t = Math.max(0, Math.min(duracao, tempo));
  return {
    escala: movimento === "zoom" ? 1 + .025 * (1 - Math.cos(2 * Math.PI * t / 3)) / 2 : 1,
    opacidade: movimento === "fade" ? Math.max(0, Math.min(1, t / .35, (duracao - t) / .35)) : 1,
  };
}
function opacidadeTransicaoVideo(quadros, tempo, transicao, duracao = .4) {
  if (!["escurecer", "clarear"].includes(transicao)) return 1;
  const meia = [.2,.4,.6].includes(duracao) ? duracao / 2 : .2;
  let opacidade = 1;
  for (let i = 1; i < quadros.length; i++) {
    opacidade = Math.min(opacidade, Math.abs(tempo - quadros[i].inicio) / meia);
  }
  return Math.max(0, opacidade);
}
function quadrosPreviaValidos(quadros, duracao) {
  if (!Array.isArray(quadros) || quadros.length < 2 || quadros.length > 6 || ![6.4,9,15,30].includes(duracao)) return false;
  let inicio = 0;
  for (const q of quadros) {
    if (!q || !Number.isFinite(q.inicio) || Math.abs(q.inicio - inicio) > 1e-6 ||
        !Number.isFinite(q.duracao) || q.duracao < 1 ||
        !/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(q.imagem || "")) return false;
    inicio += q.duracao;
  }
  return Math.abs(inicio - duracao) < 1e-6;
}

const volumeTrilhaVideo = document.getElementById("volume-trilha-video");
function atualizarVolumeTrilhaVideo() {
  document.getElementById("valor-volume-trilha").textContent = volumeTrilhaVideo.value + "%";
}
volumeTrilhaVideo.addEventListener("input", atualizarVolumeTrilhaVideo);
atualizarVolumeTrilhaVideo();

/* BEGIN NARRACAO_PCM */
function analisarWavNarracao(buffer, limiteSegundos = 30, recorteInicio = 0, recorteFim = null) {
  if (![30,60].includes(limiteSegundos)) throw new Error("Limite de áudio inválido.");
  const dv = new DataView(buffer);
  const tag = p => String.fromCharCode(dv.getUint8(p), dv.getUint8(p+1), dv.getUint8(p+2), dv.getUint8(p+3));
  if (dv.byteLength < 44 || dv.byteLength > 6 * 1024 * 1024 || tag(0) !== "RIFF" || tag(8) !== "WAVE") {
    throw new Error("Arquivo WAV inválido ou maior que 6 MiB.");
  }
  const fim = dv.getUint32(4,true) + 8;
  if (fim > dv.byteLength || fim < 44) throw new Error("WAV incompleto.");
  let formato = null, dados = null;
  for (let p = 12; p + 8 <= fim;) {
    const nome = tag(p), tamanho = dv.getUint32(p+4,true), inicio = p+8;
    if (inicio + tamanho > fim) throw new Error("Bloco WAV incompleto.");
    if (nome === "fmt " && !formato) {
      if (tamanho < 16) throw new Error("Formato WAV incompleto.");
      formato = {pcm:dv.getUint16(inicio,true), canais:dv.getUint16(inicio+2,true),
        taxa:dv.getUint32(inicio+4,true), alinhamento:dv.getUint16(inicio+12,true),
        bits:dv.getUint16(inicio+14,true)};
    }
    if (nome === "data" && !dados) { dados = {inicio, tamanho}; }
    p = inicio + tamanho + (tamanho % 2);
    if (formato && dados) break;
  }
  if (!formato || !dados || formato.pcm !== 1 || ![1,2].includes(formato.canais) ||
      formato.taxa !== 44100 || formato.bits !== 16 || formato.alinhamento !== formato.canais*2) {
    throw new Error("Use WAV PCM de 16 bits, 44.100 Hz, mono ou estéreo.");
  }
  const original = dados.tamanho / formato.alinhamento;
  if (!Number.isInteger(original) || original < 1 || original > 44100*limiteSegundos) throw new Error("O áudio deve ter até " + limiteSegundos + " segundos e conter amostras completas.");
  for (const valor of recorteFim === null ? [recorteInicio] : [recorteInicio,recorteFim]) {
    if (!Number.isFinite(valor) || valor < 0 || valor > limiteSegundos ||
        Math.abs(valor*100-Math.round(valor*100))>1e-6) throw new Error("Recorte inválido; use centésimos de segundo.");
  }
  const primeiro = Math.round(recorteInicio*44100), ultimo = recorteFim===null ? original : Math.round(recorteFim*44100);
  if (!(primeiro>=0 && primeiro<ultimo && ultimo<=original)) throw new Error("Escolha um trecho não vazio dentro do áudio original.");
  const n = ultimo-primeiro, quantidade = Math.min(160,n), picos = [];
  for (let b=0; b<quantidade; b++) {
    let pico = 0;
    for (let i=Math.floor(b*n/quantidade); i<Math.floor((b+1)*n/quantidade); i++) {
      const p = dados.inicio+(primeiro+i)*formato.alinhamento;
      let amostra = dv.getInt16(p,true);
      if (formato.canais===2) amostra = (amostra+dv.getInt16(p+2,true))/2;
      pico = Math.max(pico, Math.abs(amostra)/32768);
    }
    picos.push(pico);
  }
  return {duracao:n/44100, amostras:n, canais:formato.canais, picos, duracaoOriginal:original/44100};
}
function limiteInicioNarracao(total, amostras) {
  return Math.max(0, Math.floor((Math.round(total*44100)-amostras)/4410 + 1e-9)/10);
}
function narracaoCabe(total, inicio, amostras) {
  return Number.isFinite(total) && Number.isFinite(inicio) && inicio>=0 && inicio<total &&
    Math.abs(inicio*10-Math.round(inicio*10))<1e-6 &&
    Math.round(inicio*44100)+amostras<=Math.round(total*44100);
}
function posicaoArrasteVoz(inicio, deslocamentoPx, larguraPx, total, amostras) {
  if (![inicio,deslocamentoPx,larguraPx,total].every(Number.isFinite) || larguraPx<=0 ||
      total<=0 || !Number.isInteger(amostras) || amostras<=0 || amostras>Math.round(total*44100)) return null;
  const maximo = limiteInicioNarracao(total,amostras);
  return Math.max(0,Math.min(maximo,Math.round((inicio+deslocamentoPx/larguraPx*total)*10)/10));
}
/* END NARRACAO_PCM */
const campoNarracaoVideo = document.getElementById("narracao-video");
const volumeVozVideo = document.getElementById("volume-voz-video");
const inicioVozVideo = document.getElementById("inicio-voz-video");
const reducaoMusicaVideo = document.getElementById("reducao-musica-video");
const deslizarVozVideo = document.getElementById("deslizar-voz-video");
let arquivoAnalisado = null, analiseVoz = null, erroVoz = "", carregandoVoz = false, promessaVoz = null;
let ondaRenderizada = null, arrasteVoz = null, bufferVoz = null;
const recorteInicioVoz = document.getElementById("recorte-inicio-voz");
const recorteFimVoz = document.getElementById("recorte-fim-voz");
const duracaoOriginalVoz = document.getElementById("duracao-original-voz");
function opcoesRecorteVoz(form) {
  const a = form.get("recorte_inicio_voz"), b = form.get("recorte_fim_voz");
  return {recorte_inicio_voz:Number(a || 0), recorte_fim_voz:b===null||b===""?null:Number(b)};
}
function atualizarRecorteVoz() {
  finalizarArrasteVoz(null);
  if (!bufferVoz) return;
  try {
    analiseVoz = analisarWavNarracao(bufferVoz,30,Number(recorteInicioVoz.value||0),recorteFimVoz.value===""?null:Number(recorteFimVoz.value));
    erroVoz = "";
  } catch (erro) { analiseVoz=null; erroVoz=erro.message; }
  atualizarFaixaVoz();
}
[recorteInicioVoz,recorteFimVoz].forEach(el=>el.addEventListener("change",atualizarRecorteVoz));
document.getElementById("restaurar-recorte-voz").addEventListener("click",()=>{
  recorteInicioVoz.value="0"; recorteFimVoz.value=""; atualizarRecorteVoz();
});
volumeVozVideo.addEventListener("input", () => {
  document.getElementById("valor-volume-voz").textContent = volumeVozVideo.value + "%";
});
reducaoMusicaVideo.addEventListener("input", () => {
  document.getElementById("valor-reducao-musica").textContent = reducaoMusicaVideo.value + "%";
});
function atualizarFaixaVoz() {
  const total = Number(document.getElementById("duracao-video").value);
  const inicio = Number(inicioVozVideo.value);
  const status = document.getElementById("status-faixa-voz");
  const faixa = document.getElementById("faixa-voz-video");
  const onda = document.getElementById("onda-voz-video");
  const info = analiseVoz;
  const maximo = info ? limiteInicioNarracao(total, info.amostras) : Math.max(0,total-.1);
  inicioVozVideo.max = maximo.toFixed(1);
  deslizarVozVideo.max = maximo.toFixed(1);
  deslizarVozVideo.value = String(Math.min(maximo,Math.max(0,inicio||0)));
  deslizarVozVideo.disabled = !info || info.duracao>total;
  faixa.hidden = !info;
  const redesenharOnda = ondaRenderizada !== info;
  if (redesenharOnda) { onda.replaceChildren(); ondaRenderizada = info; }
  const cabe = !!info && narracaoCabe(total,inicio,info.amostras);
  status.classList.toggle("roteiro-invalido",!!erroVoz || (!!info && !cabe));
  if (carregandoVoz) status.textContent = "Analisando WAV…";
  else if (erroVoz) status.textContent = erroVoz;
  else if (!info) status.textContent = "Nenhuma narração selecionada.";
  else {
    status.textContent = "Voz: " + info.duracao.toFixed(2).replace(".",",") + " s · início " +
      inicio.toFixed(1).replace(".",",") + " s · fim " + (inicio+info.duracao).toFixed(2).replace(".",",") +
      " s / vídeo " + total.toFixed(1).replace(".",",") + " s" +
      (cabe ? "" : " — a narração não cabe; ajuste o início ou a duração.");
    faixa.style.left = Math.max(0,Math.min(100,(inicio||0)/total*100))+"%";
    faixa.style.width = Math.max(0,Math.min(100,info.duracao/total*100))+"%";
    faixa.classList.toggle("faixa-voz-invalida",!cabe);
    if (!redesenharOnda) return;
    const ns = "http://www.w3.org/2000/svg";
    const frag = document.createDocumentFragment();
    const passo = 1000/info.picos.length;
    info.picos.forEach((p,i) => {
      const linha = document.createElementNS(ns,"line");
      linha.setAttribute("x1",String((i+.5)*passo));
      linha.setAttribute("x2",String((i+.5)*passo));
      const altura = Math.max(1,p*48);
      linha.setAttribute("y1",String(50-altura));
      linha.setAttribute("y2",String(50+altura));
      linha.setAttribute("stroke-width",String(Math.max(1,passo*.65)));
      frag.appendChild(linha);
    });
    onda.appendChild(frag);
  }
}
function analisarArquivoVoz(arquivo) {
  if (!arquivo) return Promise.resolve(null);
  if (arquivo === arquivoAnalisado && promessaVoz) return promessaVoz;
  finalizarArrasteVoz(null);
  arquivoAnalisado = arquivo;
  analiseVoz = null; bufferVoz=null; erroVoz = ""; carregandoVoz = true;
  recorteInicioVoz.value="0"; recorteFimVoz.value=""; duracaoOriginalVoz.textContent="";
  atualizarFaixaVoz();
  promessaVoz = (async () => {
    try {
      if (!/\.wav$/i.test(arquivo.name) || arquivo.size>6*1024*1024) throw new Error("Selecione um WAV de até 6 MiB.");
      const buffer = await arquivo.arrayBuffer();
      const info = analisarWavNarracao(buffer);
      if (arquivoAnalisado===arquivo) {
        bufferVoz=buffer;
        duracaoOriginalVoz.textContent="Original: "+info.duracao.toFixed(3)+" s";
        atualizarRecorteVoz();
      }
      return buffer;
    } catch (erro) {
      if (arquivoAnalisado===arquivo) erroVoz=erro.message;
      throw erro;
    } finally {
      if (arquivoAnalisado===arquivo) { carregandoVoz=false; atualizarFaixaVoz(); }
    }
  })();
  return promessaVoz;
}
function limparAnaliseVoz() {
  finalizarArrasteVoz(null);
  arquivoAnalisado=null; promessaVoz=null; analiseVoz=null; bufferVoz=null; erroVoz=""; carregandoVoz=false;
  recorteInicioVoz.value="0"; recorteFimVoz.value=""; duracaoOriginalVoz.textContent="";
  atualizarFaixaVoz();
}
campoNarracaoVideo.addEventListener("change", () => {
  if (!campoNarracaoVideo.files[0]) return limparAnaliseVoz();
  analisarArquivoVoz(campoNarracaoVideo.files[0]).catch(() => {});
});
document.getElementById("limpar-narracao-video").addEventListener("click", () => {
  campoNarracaoVideo.value=""; limparAnaliseVoz();
});
inicioVozVideo.addEventListener("input",atualizarFaixaVoz);
deslizarVozVideo.addEventListener("input",() => {
  inicioVozVideo.value=deslizarVozVideo.value; atualizarFaixaVoz();
});
const faixaArrastavelVoz = document.getElementById("faixa-voz-video");
function finalizarArrasteVoz(evento, cancelar = false) {
  if (!arrasteVoz || (evento && evento.pointerId !== arrasteVoz.id)) return;
  const anterior = arrasteVoz;
  arrasteVoz = null;
  faixaArrastavelVoz.classList.remove("voz-arrastando");
  if (cancelar && analiseVoz === anterior.info) {
    inicioVozVideo.value = anterior.valor;
    atualizarFaixaVoz();
  }
  if (faixaArrastavelVoz.hasPointerCapture(anterior.id)) faixaArrastavelVoz.releasePointerCapture(anterior.id);
}
faixaArrastavelVoz.addEventListener("pointerdown", evento => {
  if (evento.button !== 0 || !evento.isPrimary || arrasteVoz || !analiseVoz || estudoVozBloqueado()) return;
  const total = Number(document.getElementById("duracao-video").value);
  const largura = faixaArrastavelVoz.parentElement.getBoundingClientRect().width;
  if (analiseVoz.amostras > Math.round(total*44100) || largura<=0) return;
  const valor = inicioVozVideo.value;
  arrasteVoz = {id:evento.pointerId, x:evento.clientX, valor, inicio:Math.min(limiteInicioNarracao(total,analiseVoz.amostras),Math.max(0,Number(valor)||0)),
    info:analiseVoz, total, largura};
  faixaArrastavelVoz.setPointerCapture(evento.pointerId);
  faixaArrastavelVoz.classList.add("voz-arrastando");
  evento.preventDefault();
});
function estudoVozBloqueado() { return estudioOcupado; }
faixaArrastavelVoz.addEventListener("pointermove", evento => {
  if (!arrasteVoz || evento.pointerId !== arrasteVoz.id) return;
  if (analiseVoz !== arrasteVoz.info || Number(document.getElementById("duracao-video").value)!==arrasteVoz.total || estudoVozBloqueado()) {
    finalizarArrasteVoz(evento); return;
  }
  const t = posicaoArrasteVoz(arrasteVoz.inicio,evento.clientX-arrasteVoz.x,arrasteVoz.largura,arrasteVoz.total,arrasteVoz.info.amostras);
  if (t !== null) { inicioVozVideo.value=String(t); atualizarFaixaVoz(); }
});
faixaArrastavelVoz.addEventListener("pointerup",evento=>finalizarArrasteVoz(evento));
faixaArrastavelVoz.addEventListener("pointercancel",evento=>finalizarArrasteVoz(evento,true));
faixaArrastavelVoz.addEventListener("lostpointercapture",evento=>finalizarArrasteVoz(evento));
document.getElementById("duracao-video").addEventListener("change",() => { finalizarArrasteVoz(null); atualizarFaixaVoz(); });
atualizarFaixaVoz();
function musicaCabe(inicio, amostras) {
  return Number.isFinite(inicio) && inicio >= 0 && inicio < 60 &&
    Number.isInteger(amostras) && amostras > 0 && amostras <= 60*44100 &&
    Math.round(inicio*44100) < amostras;
}
const campoMusicaVideo = document.getElementById("musica-video");
const estiloMusicaVideo = document.getElementById("estilo-trilha");
const inicioMusicaVideo = document.getElementById("inicio-musica-video");
const statusMusicaVideo = document.getElementById("status-musica-video");
let versaoMusicaVideo = 0;
function atualizarPainelMusica() {
  document.getElementById("painel-musica-importada").hidden = estiloMusicaVideo.value !== "importada";
}
async function analisarMusicaVideo() {
  const versao = ++versaoMusicaVideo, arquivo = campoMusicaVideo.files[0];
  if (!arquivo) { statusMusicaVideo.textContent = "Selecione um WAV PCM 16 bits, 44,1 kHz, de até 6 MiB e 60 s."; return; }
  try {
    if (!/\.wav$/i.test(arquivo.name) || arquivo.size > 6*1024*1024) throw new Error("Selecione um WAV de até 6 MiB.");
    const info = analisarWavNarracao(await arquivo.arrayBuffer(), 60);
    if (!musicaCabe(Number(inicioMusicaVideo.value), info.amostras)) throw new Error("Duração ou ponto de início da música inválido.");
    if (versao === versaoMusicaVideo) statusMusicaVideo.textContent = "Música: " + (info.amostras/44100).toFixed(2) + " s. O trecho será ajustado ao vídeo.";
  } catch (erro) { if (versao === versaoMusicaVideo) statusMusicaVideo.textContent = erro.message; }
}
estiloMusicaVideo.addEventListener("change", atualizarPainelMusica);
campoMusicaVideo.addEventListener("change", analisarMusicaVideo);
inicioMusicaVideo.addEventListener("change", analisarMusicaVideo);
atualizarPainelMusica();
async function lerMusicaVideo(formulario) {
  if (formulario.get("trilha") !== "importada") return null;
  const arquivo = campoMusicaVideo.files[0];
  if (!arquivo || !/\.wav$/i.test(arquivo.name) || arquivo.size > 6*1024*1024) throw new Error("Selecione uma trilha WAV de até 6 MiB.");
  const info = analisarWavNarracao(await arquivo.arrayBuffer(), 60);
  if (!musicaCabe(Number(formulario.get("inicio_musica")), info.amostras)) throw new Error("Revise o início ou a duração da música.");
  return new Promise((resolve,reject) => {
    const leitor = new FileReader();
    leitor.onload = () => {
      const dados = String(leitor.result||"").split(",",2)[1];
      if (!dados) return reject(new Error("Música vazia."));
      resolve("data:audio/wav;base64,"+dados);
    };
    leitor.onerror=leitor.onabort=()=>reject(new Error("Falha ao ler música."));
    leitor.readAsDataURL(arquivo);
  });
}
async function lerNarracaoVideo(formulario) {
  const arquivo = campoNarracaoVideo.files[0];
  if (!arquivo) return null;
  const buffer = await analisarArquivoVoz(arquivo);
  const recorte = opcoesRecorteVoz(formulario);
  const info = analisarWavNarracao(buffer,30,recorte.recorte_inicio_voz,recorte.recorte_fim_voz);
  const total = Number(formulario.get("duracao_video"));
  const inicio = Number(formulario.get("inicio_voz") || 0);
  if (!narracaoCabe(total,inicio,info.amostras)) throw new Error("A narração não cabe no tempo restante do vídeo.");
  return new Promise((resolve,reject) => {
    const leitor = new FileReader();
    leitor.onload = () => {
      const dados = String(leitor.result||"").split(",",2)[1];
      if (!dados) return reject(new Error("Narração vazia."));
      resolve("data:audio/wav;base64,"+dados);
    };
    leitor.onerror=leitor.onabort=()=>reject(new Error("Falha ao ler narração."));
    leitor.readAsDataURL(arquivo);
  });
}

function painelAuditoriaAudio(auditoria) {
  if (!auditoria || !["ok","revisar","sem_audio"].includes(auditoria.estado)) return "";
  const db = v => Number.isFinite(v) ? v.toFixed(1).replace(".",",")+" dBFS" : "−∞ dBFS";
  if (auditoria.estado === "sem_audio") return '<div class="auditoria-audio"><strong>Auditoria sonora</strong><p class="sub">Sem faixa de áudio selecionada.</p></div>';
  const avisos = Array.isArray(auditoria.avisos) ? auditoria.avisos : [];
  const silencio = Number.isFinite(auditoria.silencio_percentual) ? auditoria.silencio_percentual.toFixed(1).replace(".",",")+"%" : "—";
  return `<div class="auditoria-audio"><strong>Auditoria sonora · ${auditoria.estado === "ok" ? "Sem alertas" : "Revisar"}</strong>
    <p class="sub">Pico: ${db(auditoria.pico_dbfs)} · RMS: ${db(auditoria.rms_dbfs)} · Silêncio aproximado: ${silencio}</p>
    ${avisos.map(aviso=>`<p class="roteiro-invalido">${texto(aviso)}</p>`).join("")}
    <p class="sub">Análise do WAV mixado antes do AAC; não mede inteligibilidade, LUFS ou true peak.</p></div>`;
}

function abrirPlayerRoteiro(resultado) {
  const quadros = resultado.quadros, duracao = resultado.duracao;
  if (!quadrosPreviaValidos(quadros, duracao)) throw new Error("Roteiro de prévia inválido.");
  const temAudio = resultado.audio === true;
  if (temAudio && (typeof resultado.trilha_audio !== "string" || resultado.trilha_audio.length > 3600000 ||
      !/^data:audio\/wav;base64,[A-Za-z0-9+/=]+$/.test(resultado.trilha_audio))) throw new Error("Trilha de prévia inválida.");
  modal(temAudio ? "Prévia do vídeo — com trilha" : "Prévia do vídeo — sem áudio", `<div class="player-roteiro" id="player-roteiro"><div class="player-roteiro-palco"><img alt="Cena da propaganda"></div>
    <div class="player-roteiro-controles"><button type="button" class="botao primario" id="play-roteiro">Reproduzir</button>
    <button type="button" class="botao" id="reiniciar-roteiro">Reiniciar</button>
    <span id="tempo-previa-roteiro" aria-live="off"></span></div>
    <div class="player-roteiro-controles" ${temAudio ? "" : "hidden"}><label for="volume-roteiro">Volume de escuta</label><input id="volume-roteiro" type="range" min="0" max="1" step="0.05" value="1"><button type="button" class="botao pequeno" id="mudo-roteiro">Silenciar</button></div>
    <input id="progresso-roteiro" type="range" min="0" max="${duracao}" step="0.1" value="0" aria-label="Posição do vídeo">
    <div id="navegacao-roteiro" class="player-roteiro-controles"></div>
    <p class="sub">Simulação do roteiro ${temAudio ? (resultado.narracao ? "com narração e mixagem de áudio" : "com a trilha selecionada a " + numero(resultado.volume_trilha ?? 100) + "%") : "sem áudio"}. Os efeitos e a qualidade do MP4 final podem variar. Nada será salvo ou publicado.</p>${painelAuditoriaAudio(resultado.auditoria_audio)}${painelAuditoriaCenas(quadros)}</div>`, "900px");
  const player = document.getElementById("player-roteiro");
  const img = player.querySelector("img"), play = player.querySelector("#play-roteiro");
  const barra = player.querySelector("#progresso-roteiro"), legenda = player.querySelector("#tempo-previa-roteiro");
  const nav = player.querySelector("#navegacao-roteiro");
  let tempo = 0, tocando = false, anterior = null, frame = 0, ultima = -1;
  let audio = temAudio ? new Audio(resultado.trilha_audio) : null, pedidoPlay = 0, fechado = false;
  const volume = player.querySelector("#volume-roteiro"), mudo = player.querySelector("#mudo-roteiro");
  if (audio) { audio.preload = "auto"; audio.volume = Number(volume.value); }
  volume.addEventListener("input", () => { if (audio) audio.volume = Number(volume.value); });
  mudo.addEventListener("click", () => {
    if (!audio) return;
    audio.muted = !audio.muted;
    mudo.textContent = audio.muted ? "Ativar som" : "Silenciar";
    mudo.setAttribute("aria-pressed", String(audio.muted));
  });
  function posicionar(t) {
    tempo = Math.max(0, Math.min(duracao, t));
    anterior = null;
    if (audio) audio.currentTime = tempo;
    desenhar();
  }
  const botoes = quadros.map((q,i) => {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "botao pequeno"; btn.textContent = "Cena " + (i+1);
    btn.addEventListener("click", () => posicionar(q.inicio));
    nav.appendChild(btn);
    return btn;
  });
  // Pré-carrega os cartões já recebidos para reduzir atrasos nas trocas.
  const imagens = quadros.map(q => { const i = new Image(); i.src = q.imagem; return i; });
  function desenhar() {
    const indice = indiceCenaNoTempo(quadros, tempo);
    if (indice !== ultima) {
      img.src = imagens[indice].src;
      img.alt = "Cena " + (indice+1) + " de " + quadros.length;
      botoes.forEach((b,i) => b.setAttribute("aria-pressed", String(i === indice)));
      ultima = indice;
    }
    const efeito = efeitoPreviaVideo(resultado.movimento, tempo, duracao);
    img.style.transform = "scale(" + efeito.escala + ")";
    const opacidade = opacidadeTransicaoVideo(quadros, tempo, resultado.transicao, resultado.duracao_transicao);
    img.parentElement.style.backgroundColor = resultado.transicao === "clarear" && opacidade < 1 ? "#ffffff" : "#000000";
    img.style.opacity = String(efeito.opacidade * opacidade);
    barra.value = String(tempo);
    legenda.textContent = tempo.toFixed(1) + " / " + duracao.toFixed(1) + " s · Cena " + (indice+1);
  }
  function pausar() {
    tocando = false; anterior = null; pedidoPlay++;
    cancelAnimationFrame(frame);
    if (audio) audio.pause();
    play.textContent = "Reproduzir";
    play.disabled = false;
  }
  if (audio) {
    audio.addEventListener("ended", () => { if (!fechado) { tempo = duracao; desenhar(); pausar(); } });
    audio.addEventListener("error", () => {
      if (fechado || !audio) return;
      pausar();
      audio.removeAttribute("src");
      audio = null;
      volume.disabled = true; mudo.disabled = true;
      aviso("Falha na trilha. A prévia pode continuar sem som.", "erro");
    });
  }
  limparPlayerRoteiro = () => {
    fechado = true;
    pausar();
    if (audio) { audio.removeAttribute("src"); audio.load(); audio = null; }
  };
  function tick(agora) {
    if (!player.isConnected || !tocando) { pausar(); return; }
    if (audio) tempo = Math.min(duracao, audio.currentTime);
    else if (anterior !== null) tempo = Math.min(duracao, tempo + (agora - anterior) / 1000);
    anterior = agora;
    desenhar();
    if (tempo >= duracao) { pausar(); return; }
    frame = requestAnimationFrame(tick);
  }
  play.addEventListener("click", async () => {
    if (tocando) return pausar();
    if (tempo >= duracao) posicionar(0);
    const pedido = ++pedidoPlay;
    play.disabled = true;
    try {
      if (audio) { audio.currentTime = tempo; await audio.play(); }
      if (fechado || pedido !== pedidoPlay || !player.isConnected) return;
      anterior = null; tocando = true; play.textContent = "Pausar";
      frame = requestAnimationFrame(tick);
    } catch (erro) {
      if (!fechado && pedido === pedidoPlay) {
        pausar();
        aviso("Não foi possível reproduzir a trilha. Tente novamente.", "erro");
      }
    } finally { if (!fechado && pedido === pedidoPlay) play.disabled = false; }
  });
  player.querySelector("#reiniciar-roteiro").addEventListener("click", () => { pausar(); posicionar(0); });
  barra.addEventListener("input", () => posicionar(Number(barra.value)));
  desenhar();
}
document.getElementById("previa-roteiro-video").addEventListener("click", async () => {
  if (estudioOcupado) return;
  const form = new FormData(document.getElementById("form-anuncio"));
  const cenas = cenasVideo(), duracao = Number(form.get("duracao_video"));
  if (!form.get("produto_id")) return aviso("Escolha um produto.", "erro");
  if (!roteiroVideoValido(cenas, duracao) || cenas.some(c => c.foto && !fotosProdutoVideo().includes(c.foto))) {
    return aviso("Revise os tempos e as fotos do roteiro.", "erro");
  }
  bloquearEstudio(true);
  try {
    const resultado = await api("/api/estudio/previa-video", {method:"POST", body:JSON.stringify({
      produto_id:form.get("produto_id"), formato_video:form.get("formato_video"),
      duracao_video:duracao, movimento_video:form.get("movimento_video"),
      transicao_video:form.get("transicao_video") || "corte",
      duracao_transicao:Number(form.get("duracao_transicao") || .4), cenas_video:cenas,
      trilha:form.get("trilha") || "sem",
      musica_wav:await lerMusicaVideo(form), inicio_musica:Number(form.get("inicio_musica") || 0),
      volume_trilha:Number(form.get("volume_trilha") ?? 100),
      volume_voz:Number(form.get("volume_voz") ?? 100), narracao_wav:await lerNarracaoVideo(form),
      inicio_voz:Number(form.get("inicio_voz") || 0), reducao_musica:Number(form.get("reducao_musica") ?? 0),
      ...opcoesRecorteVoz(form),
      ...briefingAnuncio(form)
    })});
    if (resultado.erro) throw new Error(resultado.erro);
    abrirPlayerRoteiro(resultado);
  } catch (erro) { aviso(erro.message,"erro"); }
  finally { bloquearEstudio(false); }
});

document.getElementById("form-anuncio").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  if (estudioOcupado) return;
  const formulario = new FormData(evento.target);
  const formatos = [...evento.target.querySelectorAll("#lista-formatos input:checked")].map(c => c.value);
  const canais = [...document.getElementById("select-canais").selectedOptions].map(o => o.value);
  if (!formulario.get("produto_id")) return aviso("Escolha o produto.", "erro");
  if (!formatos.length) return aviso("Escolha pelo menos um formato.", "erro");
  const cenas = cenasVideo();
  if (formulario.get("com_video") === "on" && cenas.some(c => c.foto && !fotosProdutoVideo().includes(c.foto))) {
    document.getElementById("editor-roteiro-video").open = true;
    return aviso("Revise as fotografias indisponíveis nas cenas.", "erro");
  }
  if (formulario.get("com_video") === "on" && !roteiroVideoValido(cenas, Number(formulario.get("duracao_video")))) {
    document.getElementById("editor-roteiro-video").open = true;
    return aviso("Ajuste a duração das cenas para coincidir com o total.", "erro");
  }
  const alvo = document.getElementById("resultado-anuncio");
  alvo.innerHTML = `<div class="vazio">Montando as peças…</div>`;
  bloquearEstudio(true);
  try {
    const resultado = await api("/api/estudio", {
      method: "POST",
      body: JSON.stringify({
        produto_id: formulario.get("produto_id"),
        formatos,
        canais,
        com_imagem: formulario.get("com_imagem") === "on",
        com_video: formulario.get("com_video") === "on",
        trilha: formulario.get("trilha") || "sem",
        musica_wav: formulario.get("com_video") === "on" ? await lerMusicaVideo(formulario) : null,
        inicio_musica: Number(formulario.get("inicio_musica") || 0),
        volume_trilha: Number(formulario.get("volume_trilha") ?? 100),
        volume_voz: Number(formulario.get("volume_voz") ?? 100),
        inicio_voz: Number(formulario.get("inicio_voz") || 0),
        ...opcoesRecorteVoz(formulario),
        reducao_musica: Number(formulario.get("reducao_musica") ?? 0),
        narracao_wav: formulario.get("com_video") === "on" ? await lerNarracaoVideo(formulario) : null,
        formato_video: formulario.get("formato_video") || "story",
        duracao_video: Number(formulario.get("duracao_video") || 6.4),
        movimento_video: formulario.get("movimento_video") || "estatico",
        transicao_video: formulario.get("transicao_video") || "corte",
        duracao_transicao: Number(formulario.get("duracao_transicao") || .4),
        cenas_video: cenas,
        variantes: Number(formulario.get("variantes") || 1),
        ...briefingAnuncio(formulario),
      }),
    });
    if (resultado.erro) { alvo.innerHTML = vazio(resultado.erro); return aviso(resultado.erro, "erro"); }
    alvo.innerHTML = galeria(resultado.resultados) || vazio("Nada gerado.");
    const auditoria = resultado.resultados?.video?.saida?.auditoria_audio;
    if (auditoria) alvo.insertAdjacentHTML("beforeend", painelAuditoriaAudio(auditoria));
    const roteiroAuditado = resultado.resultados?.video?.saida?.roteiro;
    if (roteiroAuditado) alvo.insertAdjacentHTML("beforeend", painelAuditoriaCenas(roteiroAuditado));
    const avisos = resultado.avisos || [];
    if (avisos.length) {
      alvo.insertAdjacentHTML("beforeend", `<div class="vazio" role="alert">${avisos.map(texto).join(" · ")}</div>`);
      aviso("Produção parcial: confira os avisos.", "erro");
    } else {
      aviso("Anúncio montado.");
    }
    await carregarConteudos();
  } catch (erro) { aviso(erro.message, "erro"); alvo.innerHTML = vazio(erro.message); }
  finally { bloquearEstudio(false); }
});

document.getElementById("botao-vitrine").addEventListener("click", () => rodarMotor("M20"));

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

document.getElementById("form-va").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const dados = new FormData(evento.target);
  try {
    await api("/api/config", { method: "POST", body: JSON.stringify({ va_banco: dados.get("va_banco") }) });
    aviso("Caminho salvo.");
    await carregarIntegracoes();
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
});

let pipelineOcupado = false;
document.getElementById("botao-pipeline").addEventListener("click", async () => {
  if (pipelineOcupado) return;
  const botao = document.getElementById("botao-pipeline");
  pipelineOcupado = true; botao.disabled = true;
  try {
    const r = await api("/api/motores/M21/executar", {
      method:"POST", body:JSON.stringify({somente_previa_pipeline:true})
    });
    if (r.status !== "ok" || r.saida?.estado_pipeline !== "previa") {
      throw new Error(r.resumo || "Não foi possível validar o pipeline.");
    }
    const plano = r.saida.plano;
    if (!Array.isArray(plano) || !plano.length) throw new Error("Pipeline vazio.");
    modal("Revisar sequência de motores", `<p>Confira a ordem antes de executar. A sequência para na primeira falha ou pausa.</p>
      <div class="lista">${plano.map((e,i)=>`<div class="item-lista"><div><b>${i+1}. ${texto(e.motor)} — ${texto(e.nome)}</b><div class="meta">${texto(e.escopo)}</div></div></div>`).join("")}</div>
      <p class="sub">Agenda e Publicador podem processar a fila geral de conteúdos aprovados. O Publicador prepara pacotes locais, sem publicar automaticamente.</p>
      <button type="button" class="botao primario" id="confirmar-pipeline">Executar esta sequência</button>`);
    document.getElementById("confirmar-pipeline").addEventListener("click", async evento => {
      if (pipelineOcupado) return;
      pipelineOcupado = true; botao.disabled = true; evento.currentTarget.disabled = true;
      try { await rodarMotor("M21",{motores:plano.map(e=>e.motor)}); }
      finally { pipelineOcupado=false; botao.disabled=false; }
    }, {once:true});
  } catch(erro) { aviso(erro.message,"erro"); }
  finally { pipelineOcupado=false; botao.disabled=false; }
});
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
  const alvo = evento.target.closest("[data-anunciar-produto], [data-abrir-produto], [data-rodar-motor], [data-alternar-regra], [data-aprovar-conteudo], [data-ver-conteudo], [data-excluir-produto], [data-planejar-modelo]");
  if (!alvo) return;
  if (alvo.dataset.planejarModelo) return revisarPlanoCampanha(Number(alvo.dataset.planejarModelo));

  if (alvo.dataset.anunciarProduto) {
    const select = document.getElementById("select-produto-anuncio");
    if (![...select.options].some(o => o.value === alvo.dataset.anunciarProduto)) return aviso("Produto indisponível.", "erro");
    select.value = alvo.dataset.anunciarProduto;
    atualizarFotosCenasVideo();
    trocarSecao("anuncios");
    select.focus();
    return;
  }
  if (alvo.dataset.abrirProduto) {
    const produto = estado.produtos.find(p => String(p.id) === alvo.dataset.abrirProduto);
    return fichaProduto(produto || null);
  }
  if (alvo.dataset.rodarMotor === "M02") return abrirComparacaoConcorrentes();
  if (alvo.dataset.rodarMotor) return rodarMotor(alvo.dataset.rodarMotor);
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
  if (alvo.dataset.excluirProduto) {
    if (!confirm("Excluir este produto do catálogo do Marketron? O Assistente de Vendas não é afetado.")) return;
    await api(`/api/produtos/${alvo.dataset.excluirProduto}`, { method: "DELETE" });
    aviso("Produto excluído.");
    return carregarProdutos();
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
    estado.formatos = config.formatos || {};
    document.getElementById("versao").textContent = "versão " + config.versao;
    const formulario = document.getElementById("form-config");
    formulario.modo_gratuito.checked = !!config.modo_gratuito;
    formulario.orcamento_mensal.value = config.orcamento_mensal || 0;
    formulario.nivel_automacao.value = config.nivel_automacao || 1;
    document.getElementById("campo-va-banco").value = config.va_banco || "";
    const acoes = {
      preparar_campanha: "Preparar campanha", suspender_divulgacao: "Suspender divulgação",
      bloquear_publicacao: "Bloquear publicação", testar_alternativa: "Testar alternativa",
      priorizar_formato: "Priorizar formato", adiar_tarefa: "Adiar tarefa",
      bloquear_integracao: "Bloquear integração", solicitar_material: "Solicitar material",
      remover_email: "Remover e-mail", suspender_automacao: "Suspender automação",
    };
    document.getElementById("select-acao").innerHTML = Object.entries(acoes)
      .map(([valor, rotulo]) => `<option value="${valor}">${rotulo}</option>`).join("");
    montarFormatos();
    if (config.va && config.va.disponivel) {
      document.getElementById("va-estado").textContent =
        `Banco encontrado: ${config.va.caminho} (${config.va.total} produtos).`;
    }
  } catch (erro) {
    aviso("Não foi possível ler a configuração: " + erro.message, "erro");
  }
  await Promise.allSettled([carregarPainel(), carregarProdutos(), carregarCampanhas(),
    carregarConteudos(), carregarRegras(), carregarMotores(), carregarEstrategias(),
    carregarIntegracoes()]);
  const espera = Math.max(0, 1600 - (Date.now() - inicio));
  setTimeout(() => {
    if (splash) {
      splash.classList.add("saindo");
      setTimeout(() => splash.remove(), 600);
    }
  }, espera);
})();


/* ----------------------------------------------- prévia, aprovação e aprendizado */
const CANAIS_PREVIA = ["Instagram", "Facebook", "TikTok", "Kwai", "YouTube",
  "Shopee", "Mercado Livre", "Pinterest", "Telegram", "E-mail", "Site próprio"];

const MOLDURAS = {
  Instagram: { proporcao: "1 / 1", rotulo: "Feed 1080×1080", largura: 300 },
  Facebook: { proporcao: "1 / 1", rotulo: "Feed 1080×1080", largura: 300 },
  TikTok: { proporcao: "9 / 16", rotulo: "Vertical 1080×1920", largura: 250 },
  Kwai: { proporcao: "9 / 16", rotulo: "Vertical 1080×1920", largura: 250 },
  YouTube: { proporcao: "16 / 9", rotulo: "Horizontal 1920×1080", largura: 420 },
  Shopee: { proporcao: "1 / 1", rotulo: "Foto do anúncio 1200×1200", largura: 300 },
  "Mercado Livre": { proporcao: "1 / 1", rotulo: "Foto do anúncio 1200×1200", largura: 300 },
};

function urlSaida(caminho) {
  const normalizado = String(caminho || "").replace(/\\/g, "/");
  const marcador = normalizado.lastIndexOf("/saidas/");
  return marcador >= 0 ? "/saida/" + normalizado.slice(marcador + 8) : null;
}

function desenhoDaPeca(conteudo) {
  const arquivo = String(conteudo.arquivo || "");
  const url = urlSaida(arquivo);
  if (url && /\.(png|jpe?g|webp)$/i.test(arquivo)) {
    return `<img class="imagem" src="${url}" alt="">`;
  }
  return `<div class="fundo-arte" style="aspect-ratio:1/1">${texto((conteudo.titulo || "Produto").slice(0, 28))}</div>`;
}

function moldura(canal, conteudo, corpo) {
  const peca = MOLDURAS[canal] || { proporcao: "4 / 5", rotulo: "Publicação", largura: 280 };
  return `<article class="previa-peca" style="width:${peca.largura}px">
    <div class="topo"><span class="avatar"></span><b>${texto(canal)}</b></div>
    ${desenhoDaPeca(conteudo)}
    <div class="legenda">${texto(corpo).slice(0, 420)}</div>
    <div class="acoes-post">♡ Curtir &nbsp; 💬 Comentar &nbsp; ↗ Compartilhar · <span class="previa-formato">${peca.rotulo}</span></div>
  </article>`;
}

async function abrirPrevia(identificador) {
  const dados = await api(`/api/conteudos/${identificador}`);
  const conteudo = dados.conteudo || {};
  const corpo = conteudo.corpo || "";
  const canais = CANAIS_PREVIA.map(canal => `
    <label><input type="checkbox" value="${canal}" ${["Instagram", "TikTok", "Kwai", "YouTube"].includes(canal) ? "checked" : ""}>
      <span>${canal}</span></label>`).join("");
  modal(conteudo.titulo || "Prévia do anúncio", `
    <p class="sub">Escolha onde vai publicar e veja como o post fica em cada plataforma.</p>
    <div class="previa-canais" id="previa-canais">${canais}</div>
    <div class="previa-palco" id="previa-palco"></div>
    <div style="display:flex;gap:10px;margin-top:18px;flex-wrap:wrap">
      <button class="botao primario" id="botao-aprovar-envio">Gostei, pode enviar</button>
      <button class="botao" id="botao-pedir-ajuste">Pedir ajuste</button>
    </div>`, "min(1100px, 96vw)");

  const desenhar = () => {
    const escolhidos = [...document.querySelectorAll("#previa-canais input:checked")].map(i => i.value);
    document.getElementById("previa-palco").innerHTML = escolhidos.length
      ? escolhidos.map(canal => moldura(canal, conteudo, corpo)).join("")
      : `<div class="vazio">Marque pelo menos uma plataforma.</div>`;
  };
  document.querySelectorAll("#previa-canais input").forEach(caixa => caixa.addEventListener("change", desenhar));
  desenhar();

  document.getElementById("botao-aprovar-envio").addEventListener("click", async () => {
    const escolhidos = [...document.querySelectorAll("#previa-canais input:checked")].map(i => i.value);
    if (!escolhidos.length) { aviso("Marque pelo menos uma plataforma.", "erro"); return; }
    const resposta = await api(`/api/conteudos/${identificador}/decisao`, {
      method: "POST", body: JSON.stringify({ decisao: "ok", canais: escolhidos }),
    });
    aviso(resposta.resumo || "Enviado para a fila.");
    fecharModal();
    await carregarConteudos();
    await carregarAprendizado();
  });

  document.getElementById("botao-pedir-ajuste").addEventListener("click", async () => {
    const nota = prompt("O que você quer mudar no anúncio? (formato, cor, texto, tamanho…)") || "";
    if (!nota.trim()) return;
    const resposta = await api(`/api/conteudos/${identificador}/decisao`, {
      method: "POST", body: JSON.stringify({ decisao: "ajuste", nota }),
    });
    aviso(resposta.resumo || "Ajuste registrado.");
    fecharModal();
    await carregarConteudos();
    await carregarAprendizado();
  });
}

async function carregarAprendizado() {
  const alvo = document.getElementById("aprendizado-lista");
  if (!alvo) return;
  try {
    const dados = await api("/api/aprendizado");
    const prefs = dados.preferencias || {};
    document.getElementById("aprendizado-leitura").textContent = prefs.leitura || "";
    const formatos = (prefs.formatos_preferidos || []).map(f => `<span class="etiqueta ok">${texto(f)}</span>`).join(" ");
    const canais = (prefs.canais_preferidos || []).map(c => `<span class="etiqueta">${texto(c)}</span>`).join(" ");
    const ultimas = (dados.ultimas || []).map(item => `
      <div class="item-lista">
        <div><div class="titulo">${texto(item.titulo || "Conteúdo")}</div>
          <div class="meta">${item.decisao === "ok" ? "aprovado" : "pedido de ajuste"}${item.nota ? " · " + texto(item.nota) : ""}</div></div>
        <span class="etiqueta ${item.decisao === "ok" ? "ok" : "alerta"}">${texto(item.decisao)}</span>
      </div>`).join("");
    alvo.innerHTML = `
      <div class="item-lista"><div><div class="titulo">Formatos que você mais aprova</div>
        <div class="meta">${formatos || "ainda sem dados"}</div></div></div>
      <div class="item-lista"><div><div class="titulo">Plataformas preferidas</div>
        <div class="meta">${canais || "ainda sem dados"}</div></div></div>
      ${ultimas || ""}`;
  } catch (erro) {
    alvo.innerHTML = `<div class="vazio">${texto(erro.message)}</div>`;
  }
}

document.addEventListener("click", async (evento) => {
  const alvo = evento.target.closest("[data-previa], [data-ajuste]");
  if (!alvo) return;
  if (alvo.dataset.previa) return abrirPrevia(alvo.dataset.previa);
  if (alvo.dataset.ajuste) {
    const nota = prompt("O que você quer mudar neste anúncio?") || "";
    if (!nota.trim()) return;
    const resposta = await api(`/api/conteudos/${alvo.dataset.ajuste}/decisao`, {
      method: "POST", body: JSON.stringify({ decisao: "ajuste", nota }),
    });
    aviso(resposta.resumo || "Ajuste registrado.");
    await carregarConteudos();
    await carregarAprendizado();
  }
});

document.getElementById("form-coletar")?.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const url = new FormData(evento.target).get("url");
  try {
    aviso("Lendo o anúncio…");
    const resultado = await api("/api/catalogo/coletar", { method: "POST", body: JSON.stringify({ url }) });
    if (resultado.erro) {
      document.getElementById("resultado-coleta").innerHTML =
        `<div class="vazio">${texto(resultado.erro)}<br><small>${texto(resultado.dica || "")}</small></div>`;
      aviso(resultado.erro, "erro");
      return;
    }
    document.getElementById("resultado-coleta").innerHTML = `
      <div class="item-lista">
        <div><div class="titulo">${texto(resultado.titulo)}</div>
          <div class="meta">${texto(resultado.origem)} · ${Number(resultado.preco) > 0 ? "R$ " + Number(resultado.preco).toFixed(2).replace(".", ",") : "sem preço"} · ${texto(resultado.aviso || "foto baixada")}</div></div>
        <span class="etiqueta ok">coletado</span>
      </div>`;
    evento.target.reset();
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
});

carregarAprendizado();


/* ------------------------------------------------------- loja inteira */
function avisoShopee() {
  const caixa = document.getElementById("aviso-shopee");
  if (caixa) caixa.hidden = false;
  const alvo = document.getElementById("resultado-loja");
  if (alvo) alvo.innerHTML = "";
}

async function abrirLojaNoNavegador(url) {
  try {
    const resultado = await api("/api/loja/navegador", {
      method: "POST", body: JSON.stringify({ url }),
    });
    aviso(resultado.resumo || resultado.erro || "Abrindo a loja no navegador…",
          resultado.erro ? "erro" : "");
    if (resultado.dica) aviso(resultado.dica, "erro");
    return resultado;
  } catch (erro) { aviso(erro.message, "erro"); return { erro: erro.message }; }
}

function linhaTentativas(estado) {
  const tentativas = estado.tentativas || [];
  if (!tentativas.length) return "";
  const texto = tentativas.map(t => `${texto_(t.caminho)}: ${texto_(t.resultado)}`).join(" · ");
  return `<div class="meta">Tentei — ${texto}</div>`;
}

function texto_(valor) { return String(valor == null ? "" : valor); }

async function acompanharLoja() {
  const alvo = document.getElementById("resultado-loja");
  for (let tentativa = 0; tentativa < 900; tentativa++) {
    await new Promise(espera => setTimeout(espera, 1000));
    let estado;
    try { estado = await api("/api/catalogo/loja"); } catch (erro) { continue; }
    if (alvo) {
      if (estado.estado === "lendo") {
        const fase = estado.fase === "salvando" ? "Salvando os produtos" : "Detectando a plataforma";
        alvo.innerHTML = `<div class="item-lista"><div><div class="titulo">${fase}…</div>
          <div class="meta">${estado.plataforma ? texto_(estado.plataforma) + " · " : ""}${estado.feitos || 0} de ${estado.total || "?"}</div></div>
          <span class="etiqueta">lendo</span></div>`;
      } else if (estado.estado === "pronto") {
        alvo.innerHTML = `<div class="item-lista"><div><div class="titulo">${texto(estado.resumo || "Produtos da loja")}</div>
          ${linhaTentativas(estado)}</div><span class="etiqueta ok">pronto</span></div>`;
      } else if (estado.estado === "erro") {
        alvo.innerHTML = `<div class="vazio">${texto(estado.erro || "Não consegui ler a loja.")}
          <br><small>${texto(estado.dica || "")}</small>${linhaTentativas(estado)}</div>`;
      }
    }
    if (estado.estado === "lendo" || estado.estado === "parado") continue;
    aviso(estado.resumo || estado.erro || "Coleta encerrada.", estado.estado === "erro" ? "erro" : "");
    if (estado.estado === "pronto") await carregarProdutos();
    return;
  }
  aviso("A loja demorou demais; confira os produtos na lista.", "erro");
}

document.getElementById("form-loja")?.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const url = String(new FormData(evento.target).get("url") || "");
  if (!url.trim()) { aviso("Informe o link da loja.", "erro"); return; }
  if (/shopee/i.test(url)) {
    avisoShopee();
    await abrirLojaNoNavegador(url);
    const alvo = document.getElementById("resultado-loja");
    if (alvo) {
      alvo.innerHTML = `<div class="vazio">A vitrine da Shopee não abre para o programa (login do Google + captcha).
        Para trazer os produtos: salve a página da loja no navegador (Ctrl+S) e use
        “Escolher página salva do navegador”, ou cole a tabela exportada.</div>`;
    }
    return;
  }
  try {
    const inicio = await api("/api/catalogo/loja", {
      method: "POST", body: JSON.stringify({ url }),
    });
    if (inicio.erro) { aviso(inicio.erro, "erro"); return; }
    aviso(inicio.resumo || "Lendo a loja…");
    await acompanharLoja();
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("botao-janela-loja")?.addEventListener("click", async () => {
  const url = document.querySelector('#form-loja [name="url"]')?.value || prompt("Link da loja:") || "";
  if (!url.trim()) return;
  if (/shopee/i.test(url)) { avisoShopee(); await abrirLojaNoNavegador(url); return; }
  try {
    const resultado = await api("/api/loja/janela", { method: "POST", body: JSON.stringify({ url }) });
    aviso(resultado.resumo || resultado.erro || "Janela aberta.", resultado.erro ? "erro" : "");
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("botao-loja-navegador")?.addEventListener("click", async () => {
  const url = document.querySelector('#form-loja [name="url"]')?.value || "";
  if (!url.trim()) return;
  await abrirLojaNoNavegador(url);
});

document.getElementById("botao-meus-produtos")?.addEventListener("click", async () => {
  await abrirLojaNoNavegador("https://seller.shopee.com.br/portal/product/list");
});

document.getElementById("botao-capturar-loja")?.addEventListener("click", async () => {
  const alvo = document.getElementById("resultado-loja");
  const botao = document.getElementById("botao-capturar-loja");
  const urlLoja = document.querySelector('#form-loja [name="url"]')?.value || "";
  if (/shopee/i.test(urlLoja)) {
    avisoShopee();
    aviso("A captura automática não funciona na Shopee. Use a tabela exportada ou os links.", "erro");
    return;
  }
  try {
    botao.disabled = true;
    const inicio = await api("/api/loja/capturar", { method: "POST", body: "{}" });
    if (inicio.erro) { aviso(inicio.erro, "erro"); botao.disabled = false; return; }
    aviso("Lendo a página da loja…");
    for (let tentativa = 0; tentativa < 20; tentativa++) {
      await new Promise(espera => setTimeout(espera, 1500));
      const estado = await api("/api/loja/captura");
      if (estado.estado === "lendo") continue;
      if (estado.estado === "pronto") {
        alvo.innerHTML = `<div class="item-lista"><div><div class="titulo">${texto(estado.resumo || "Produtos capturados")}</div>
          <div class="meta">${estado.links || 0} links · ${estado.criados || 0} novos · ${estado.repetidos || 0} repetidos</div></div>
          <span class="etiqueta ok">pronto</span></div>`;
        aviso(estado.resumo || "Produtos capturados.");
        await carregarProdutos();
        break;
      }
      if (estado.estado === "vazio") {
        alvo.innerHTML = `<div class="vazio">${texto(estado.resumo || "Nenhum produto encontrado.")}
          <br><small>${texto(estado.dica || "")}</small>
          <br><small>Página: ${texto(estado.titulo || "")} · ${texto(estado.url || "")}</small></div>`;
        aviso(estado.resumo || "Nenhum produto encontrado.", "erro");
        break;
      }
      if (estado.estado === "erro") { aviso(estado.resumo || "Falha ao ler.", "erro"); break; }
      break;
    }
  } catch (erro) { aviso(erro.message, "erro"); }
  finally { botao.disabled = false; }
});

document.getElementById("botao-links-lote")?.addEventListener("click", async () => {
  const texto = document.getElementById("links-lote")?.value || "";
  const urls = texto.split(/\s+/).filter(Boolean);
  if (!urls.length) { aviso("Cole pelo menos um link.", "erro"); return; }
  try {
    const resultado = await api("/api/catalogo/links", { method: "POST", body: JSON.stringify({ urls }) });
    aviso(resultado.resumo || "Links importados.");
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
});


async function acompanharPagina(inicio) {
  const alvo = document.getElementById("resultado-loja");
  if (inicio.erro) { aviso(inicio.erro, "erro"); if (inicio.dica) aviso(inicio.dica, "erro"); return; }
  if (inicio.estado !== "lendo") {
    if (alvo) {
      alvo.innerHTML = `<div class="item-lista"><div><div class="titulo">${texto(inicio.resumo || "Produtos importados")}</div>
        <div class="meta">${inicio.criados || 0} novos · ${inicio.repetidos || 0} repetidos</div></div>
        <span class="etiqueta ok">pronto</span></div>`;
    }
    aviso(inicio.resumo || "Produtos importados.");
    await carregarProdutos();
    return;
  }
  const total = inicio.total || 0;
  if (alvo) {
    alvo.innerHTML = `<div class="item-lista"><div><div class="titulo">Abrindo os links dos produtos…</div>
      <div class="meta" id="progresso-pagina">0 de ${total}</div></div>
      <span class="etiqueta">lendo</span></div>`;
  }
  aviso(inicio.resumo || "Lendo os links dos produtos…");
  for (let tentativa = 0; tentativa < 900; tentativa++) {
    await new Promise(espera => setTimeout(espera, 1000));
    let estado;
    try { estado = await api("/api/catalogo/pagina"); } catch (erro) { continue; }
    const linha = document.getElementById("progresso-pagina");
    if (linha) linha.textContent = `${estado.feitos || 0} de ${estado.total || total} · ${estado.criados || 0} produto(s)`;
    if (estado.estado === "lendo" || estado.estado === "parado") continue;
    if (estado.estado === "pronto") {
      if (alvo) {
        alvo.innerHTML = `<div class="item-lista"><div><div class="titulo">${texto(estado.resumo || "Produtos coletados")}</div>
          <div class="meta">${estado.criados || 0} novos · ${estado.repetidos || 0} repetidos</div></div>
          <span class="etiqueta ok">pronto</span></div>`;
      }
      aviso(estado.resumo || "Produtos coletados.");
      await carregarProdutos();
      return;
    }
    aviso(estado.erro || estado.resumo || "A coleta parou.", "erro");
    return;
  }
  aviso("A coleta demorou demais; confira a lista de produtos.", "erro");
}

document.getElementById("botao-pagina-loja")?.addEventListener("click", async () => {
  const pagina = document.getElementById("pagina-loja")?.value || "";
  if (!pagina.trim()) { aviso("Cole a página da loja copiada do navegador.", "erro"); return; }
  try {
    const resultado = await api("/api/catalogo/pagina", {
      method: "POST", body: JSON.stringify({ texto: pagina }),
    });
    await acompanharPagina(resultado);
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("botao-pagina-recente")?.addEventListener("click", async () => {
  try {
    const resultado = await api("/api/loja/pagina-recente", { method: "POST", body: "{}" });
    if (resultado.erro) { aviso(resultado.erro, "erro"); if (resultado.dica) aviso(resultado.dica, "erro"); return; }
    if (resultado.arquivo) aviso(`Lendo a página salva: ${resultado.arquivo}`);
    await acompanharPagina(resultado);
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("botao-arquivo-loja")?.addEventListener("click", async () => {
  try {
    const resultado = await api("/api/loja/arquivo", { method: "POST", body: "{}" });
    await acompanharPagina(resultado);
  } catch (erro) { aviso(erro.message, "erro"); }
});

document.getElementById("botao-importar-tabela")?.addEventListener("click", async () => {
  const tabela = document.getElementById("tabela-catalogo")?.value || "";
  if (!tabela.trim()) { aviso("Cole a tabela exportada da loja.", "erro"); return; }
  try {
    const resultado = await api("/api/catalogo/tabela", { method: "POST", body: JSON.stringify({ tabela }) });
    if (resultado.erro) { aviso(resultado.erro, "erro"); return; }
    aviso(resultado.resumo || "Tabela importada.");
    await carregarProdutos();
  } catch (erro) { aviso(erro.message, "erro"); }
});

/* ---------------------------------------------------------------- ponte dos especialistas V0.4 */
(() => {
  const $ = id => document.getElementById("ponte-" + id);
  if (!$("research")) return;
  const pacotes = {research:null, creative:null, report:null};
  const tipos = {research:"ResearchPack", creative:"CreativePack", report:"AnalysisReport"};
  const revisoes = {research:0,creative:0,report:0};
  let ocupado = false, geracao = 0;
  const controles = ["research","creative","report","receita","limpar"];
  function atualizar() {
    for(const k of controles) $(k).disabled=ocupado;
    $("criar").disabled=ocupado || !pacotes.research || !$("receita").value;
    $("revisar").disabled=ocupado || !pacotes.research || !pacotes.creative;
    $("analisar").disabled=ocupado || !pacotes.creative || !pacotes.report;
  }
  function invalidar() {
    geracao++;
    $("resultado").replaceChildren();
  }
  function receitas() {
    const select=$("receita");
    select.replaceChildren(new Option("Escolha uma receita",""));
    if(!Array.isArray(pacotes.research?.receitas))return;
    for(const r of pacotes.research.receitas) {
      if(r && ["faq","demonstracao","educativo"].includes(r.id) && r.versao==="1" && r.estado==="hipotese")
        select.add(new Option(String(r.tecnica||r.id),r.id));
    }
  }
  for(const k of Object.keys(pacotes)) {
    $(k).addEventListener("change",async () => {
      const versao=++revisoes[k];
      pacotes[k]=null;invalidar();if(k==="research")receitas();atualizar();
      const arquivo=$(k).files[0];
      if(!arquivo){$("status").textContent="Seleção removida.";return;}
      try {
        if(arquivo.size>8*1024*1024)throw new Error("Arquivo acima de 8 MiB.");
        const dados=JSON.parse((await arquivo.text()).replace(/^\uFEFF/,""));
        if(versao!==revisoes[k])return;
        if(!dados || dados.tipo!==tipos[k] || dados.schema_version!=="1.0")
          throw new Error("Tipo ou versão esperada: "+tipos[k]+" V1.");
        pacotes[k]=dados;
        if(k==="research")receitas();
        $("status").textContent=tipos[k]+" selecionado; integridade será conferida na operação.";
      } catch(e) {
        if(versao!==revisoes[k])return;
        $(k).value="";$("status").textContent=e.message;aviso(e.message,"erro");
      } finally {atualizar();}
    });
  }
  $("receita").addEventListener("change",()=>{invalidar();atualizar();});
  $("limpar").addEventListener("click",()=>{
    for(const k of Object.keys(pacotes)){revisoes[k]++;pacotes[k]=null;$(k).value="";}
    receitas();invalidar();$("status").textContent="Nenhum pacote selecionado.";atualizar();
  });
  function salvarResultado(dados,nome,mensagem) {
    const box=$("resultado");box.replaceChildren();
    const p=document.createElement("p");p.textContent=mensagem;
    const b=document.createElement("button");b.type="button";b.className="botao primario";b.textContent="Baixar "+nome;
    b.addEventListener("click",()=>{
      const url=URL.createObjectURL(new Blob([JSON.stringify(dados,null,2)+"\n"],{type:"application/json;charset=utf-8"}));
      const a=document.createElement("a");a.href=url;a.download=nome;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    });
    box.append(p,b);
  }
  async function executar(acao,extras={}) {
    if(ocupado)throw new Error("Operação em andamento.");
    ocupado=true;atualizar();
    try {
      const r=await api("/api/integracoes/especialistas",{method:"POST",body:JSON.stringify({acao,...pacotes,...extras})});
      if(!r.ok)throw new Error(r.erro||"Não foi possível validar.");
      $("status").textContent=r.aviso_experiencia||"Operação validada localmente.";
      return r.resultado;
    } finally {ocupado=false;atualizar();}
  }
  async function operacao(fn) {
    try {await fn();} catch(e){$("status").textContent=e.message;aviso(e.message,"erro");}
  }
  $("criar").addEventListener("click",()=>operacao(async()=>{
    invalidar();
    const r=await executar("solicitar-criativo",{receita:$("receita").value});
    salvarResultado(r,"pedido-criador.json","Pedido pronto para importar no Criador. Não foi iniciado automaticamente.");
  }));
  $("analisar").addEventListener("click",()=>operacao(async()=>{
    invalidar();
    const r=await executar("revisar-relatorio");
    salvarResultado(r,"retorno-analista.json","Relatório vinculado ao produto e variantes; resultados descritivos.");
    const pre=document.createElement("pre");pre.style.whiteSpace="pre-wrap";pre.style.overflowWrap="anywhere";
    pre.textContent=JSON.stringify(r.relatorio?.variantes||[],null,2);$("resultado").append(pre);
  }));
  $("revisar").addEventListener("click",()=>operacao(async()=>{
    invalidar();
    const versao=geracao;
    const r=await executar("revisar-criativo");
    if(versao!==geracao)return;
    modal("Revisão de distribuição assistida",`<form id="ponte-aprovacao" class="campos">
      <div class="campo" style="grid-column:1/-1"><label>Variante<select name="variante" required>${r.variantes.map((v,i)=>`<option value="${i}">Proposta ${i+1}</option>`).join("")}</select></label></div>
      <div class="campo" style="grid-column:1/-1"><label>Conteúdo a revisar</label><p id="ponte-previa-titulo" style="font-weight:bold;overflow-wrap:anywhere"></p><p id="ponte-previa-texto" style="white-space:pre-wrap;overflow-wrap:anywhere"></p></div>
      <div class="campo"><label>Campanha<input name="campanha" required maxlength="128"></label></div>
      <div class="campo"><label>Identificador da intenção<input name="intencao" required maxlength="128" placeholder="Ex.: campanha-01-post-01"></label></div>
      <div class="campo"><label>Destino<input name="destino" required maxlength="120" placeholder="Instagram"></label></div>
      <div class="campo"><label>Referência da conta (sem credenciais)<input name="conta" required maxlength="128"></label></div>
      <div class="campo" style="grid-column:1/-1"><label>Data, hora e fuso (ISO 8601)<input name="horario" required maxlength="64" placeholder="2026-12-20T10:00:00-03:00"></label></div>
      <label style="grid-column:1/-1"><input type="checkbox" name="aprovado" required> Revisei fatos, texto e destino; aprovo esta variante para preparar um pedido local.</label>
      <p class="sub" style="grid-column:1/-1">O pedido não publica nem autentica a conta. Será importado no Publicador.</p>
      <button type="submit" class="botao primario">Preparar pedido aprovado</button>
      </form>`,"820px");
    const form=document.getElementById("ponte-aprovacao");
    function previa() {
      const v=r.variantes[Number(form.elements.variante.value)];
      document.getElementById("ponte-previa-titulo").textContent=v.titulo;
      document.getElementById("ponte-previa-texto").textContent=v.texto;
      form.elements.aprovado.checked=false;
    }
    form.elements.variante.addEventListener("change",previa);
    for(const k of ["campanha","intencao","destino","conta","horario"])
      form.elements[k].addEventListener("input",()=>{form.elements.aprovado.checked=false;});
    previa();
    form.addEventListener("submit",e=>{
      e.preventDefault();
      operacao(async()=>{
        if(versao!==geracao || !form.elements.aprovado.checked)throw new Error("Revisão não está mais válida.");
        const v=r.variantes[Number(form.elements.variante.value)];
        const b=form.querySelector("button[type=submit]");b.disabled=true;
        try {
          const pedido=await executar("solicitar-publicacao",{decisao:{variante_id:v.id,hash_aprovado:v.id,aprovado:true,
            campanha:form.elements.campanha.value,intencao_id:form.elements.intencao.value,destino:form.elements.destino.value,
            conta_ref:form.elements.conta.value,agendado_em:form.elements.horario.value}});
          fecharModal();
          salvarResultado(pedido,"pedido-publicador.json","Pedido preparado. Importe no Publicador; nenhuma publicação foi realizada.");
        } finally {b.disabled=false;}
      });
    });
  }));
  atualizar();
})();
