"use strict";

// Rótulos em português de cada campo. As faixas e o exemplo vêm da API (/metadados).
const ROTULOS = {
  acesso_eletricidade: "Acesso à eletricidade (% da população)",
  acesso_cozinha_limpa: "Acesso a combustíveis limpos para cozinhar (%)",
  energia_per_capita: "Consumo de energia por pessoa (kWh)",
  gdp_per_capita: "PIB per capita (US$)",
  gdp_growth: "Crescimento do PIB (%)",
  intensidade_energia: "Intensidade energética (MJ por US$ de PIB)",
  co2_kt: "Emissões de CO2 (quilotoneladas)",
  eletr_fossil: "Eletricidade de fósseis (TWh)",
  eletr_nuclear: "Eletricidade nuclear (TWh)",
  densidade: "Densidade populacional (pessoas/km²)",
  area_km2: "Área (km²)",
};

const formatoPorcentagem = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });

const elementos = {
  formulario: document.getElementById("formulario"),
  grupoNumericas: document.getElementById("grupo-numericas"),
  botaoPrever: document.getElementById("botao-prever"),
  botaoExemplo: document.getElementById("botao-exemplo"),
  mensagemGeral: document.getElementById("mensagem-geral"),
  resultado: document.getElementById("resultado"),
  resultadoRotulo: document.getElementById("resultado-rotulo"),
  resultadoPontuacao: document.getElementById("resultado-pontuacao"),
  resultadoAusentes: document.getElementById("resultado-ausentes"),
};

let metadados = null;

// ---------------------------------------------------------------- construção do formulário
function criarCampo(coluna, meta) {
  const bloco = document.createElement("div");
  bloco.className = "campo";

  const rotulo = document.createElement("label");
  rotulo.htmlFor = `campo-${coluna}`;
  rotulo.textContent = ROTULOS[coluna] || coluna;

  const input = document.createElement("input");
  input.type = "number";
  input.id = `campo-${coluna}`;
  input.name = coluna;
  input.min = meta.minimo;
  input.max = meta.maximo;
  input.step = "any";

  const dica = document.createElement("span");
  dica.className = "dica";
  dica.textContent = `Opcional. Entre ${meta.minimo} e ${meta.maximo}`;

  const erro = document.createElement("span");
  erro.className = "erro-campo";
  erro.id = `erro-${coluna}`;
  input.setAttribute("aria-describedby", erro.id);

  bloco.append(rotulo, input, dica, erro);
  return bloco;
}

function construirFormulario() {
  for (const coluna of metadados.colunas) {
    elementos.grupoNumericas.append(criarCampo(coluna, metadados.numericas[coluna]));
  }
}

function preencherExemplo() {
  for (const coluna of metadados.colunas) {
    document.getElementById(`campo-${coluna}`).value = metadados.exemplo[coluna];
  }
  limparMensagens();
}

// ---------------------------------------------------------------- leitura e envio
function lerFormulario() {
  const dados = {};
  for (const coluna of metadados.colunas) {
    const valor = document.getElementById(`campo-${coluna}`).value;
    dados[coluna] = valor === "" ? null : Number(valor);
  }
  return dados;
}

async function enviarPredicao(dados) {
  const resposta = await fetch("/predicao", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dados),
  });
  const corpo = await resposta.json().catch(() => ({}));
  return { ok: resposta.ok, status: resposta.status, corpo };
}

// ---------------------------------------------------------------- exibição
function limparMensagens() {
  elementos.mensagemGeral.hidden = true;
  elementos.mensagemGeral.textContent = "";
  elementos.resultado.hidden = true;
  for (const erro of document.querySelectorAll(".erro-campo")) {
    erro.textContent = "";
  }
  for (const controle of document.querySelectorAll("[aria-invalid]")) {
    controle.removeAttribute("aria-invalid");
  }
}

function mostrarMensagemGeral(texto) {
  elementos.mensagemGeral.textContent = texto;
  elementos.mensagemGeral.hidden = false;
}

function mostrarErrosDeValidacao(detalhes) {
  const semCampo = [];
  for (const { campo, mensagem } of detalhes) {
    const controle = document.getElementById(`campo-${campo}`);
    if (controle) {
      controle.setAttribute("aria-invalid", "true");
      document.getElementById(`erro-${campo}`).textContent = mensagem;
    } else {
      semCampo.push(mensagem);
    }
  }
  mostrarMensagemGeral(semCampo.length ? semCampo.join(" ") : "Corrija os campos destacados e tente de novo.");
}

function mostrarResultado(predicao) {
  const ehAlto = predicao.classe_prevista === 1;
  elementos.resultado.className = `resultado ${ehAlto ? "hit" : "nao-hit"}`;
  elementos.resultadoRotulo.textContent = ehAlto
    ? "Participação de renováveis provavelmente alta (30% ou mais)"
    : "Participação de renováveis provavelmente baixa (abaixo de 30%)";
  elementos.resultadoPontuacao.textContent =
    `Pontuação do modelo para "alta": ${formatoPorcentagem.format(predicao.probabilidade_renovavel_alto)}`;
  elementos.resultadoAusentes.textContent = predicao.indicadores_ausentes > 0
    ? `${predicao.indicadores_ausentes} indicador(es) não informado(s) foram preenchidos pela mediana do treino.`
    : "";
  elementos.resultado.hidden = false;
}

async function aoEnviar(evento) {
  evento.preventDefault();
  limparMensagens();
  if (!elementos.formulario.reportValidity()) {
    return;
  }

  elementos.botaoPrever.disabled = true;
  try {
    const { ok, status, corpo } = await enviarPredicao(lerFormulario());
    if (ok) {
      mostrarResultado(corpo);
    } else if (status === 422 && Array.isArray(corpo.detalhes)) {
      mostrarErrosDeValidacao(corpo.detalhes);
    } else {
      mostrarMensagemGeral("Não foi possível obter a previsão. Tente novamente em instantes.");
    }
  } catch (erro) {
    mostrarMensagemGeral("Não foi possível falar com a API. Verifique se o servidor está no ar.");
  } finally {
    elementos.botaoPrever.disabled = false;
  }
}

// ---------------------------------------------------------------- inicialização
async function iniciar() {
  try {
    const resposta = await fetch("/metadados");
    if (!resposta.ok) {
      throw new Error("resposta inválida");
    }
    metadados = await resposta.json();
  } catch (erro) {
    mostrarMensagemGeral("Não foi possível carregar o formulário. Verifique se a API está no ar e recarregue a página.");
    return;
  }

  construirFormulario();
  elementos.formulario.addEventListener("submit", aoEnviar);
  elementos.botaoExemplo.addEventListener("click", preencherExemplo);
  elementos.botaoPrever.disabled = false;
  elementos.botaoExemplo.disabled = false;
}

iniciar();
