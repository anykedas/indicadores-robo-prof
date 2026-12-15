import fs from "node:fs";
const data = JSON.parse(fs.readFileSync("benchmarks/results.json", "utf8"));
const rules = {
  0: "Orquestrador • funções adaptadas",
  1: "Orquestrador • funções adaptadas",
  2: "Mesma execução de DOISMV",
  3: "Canal de médias exponenciais",
  5: "Cruzamento 9/21 • compra",
  8: "Pivôs confirmados com atraso",
  9: "MACD padrão • saídas adaptadas",
  10: "Detector de pivôs aproximado",
  11: "Só o bloco de execução",
  16: "Renko aplicado a candles de tempo",
  21: "Inclinação EMA 9",
  23: "Stop de ganho tratado como alvo",
  25: "Períodos nulos e sinais conflitantes",
  26: "Bollinger ponderada • 20/3",
  29: "Keltner • EMA e ATR exponencial",
  34: "Grade aproximada • exposição variável",
  35: "Amplitude • posição limitada a 1",
  36: "Volatilidade e VWAP aproximados",
  38: "Estocástico lento de 14",
  40: "Recompras • posição variável",
  42: "Rompimento de Bollinger",
  46: "Hora do candle como LastCalcTime",
  47: "Mesma execução de BollingerBreakout",
  49: "Stop ATR aproximado",
  50: "Renko e condição de saída impossível",
  51: "DIDI e ADX aproximados",
  53: "HiLo de 7 aproximado",
  55: "Pivôs aproximados • Renko",
  56: "Detector de pivôs aproximado",
  57: "Estrutura sem sinal de entrada",
  58: "VWAP e stops aproximados",
  59: "Sem saída da compra",
};
if (data.length !== 240 || data.some((x) => x.err || !Number.isFinite(x.net)))
  throw Error("Lote incompleto");
const ids = data.slice(0, 60).map((x) => x.id);
for (const r of data) {
  if (ids[r.idx] !== r.id) throw Error("Ordem diferente da biblioteca");
  r.name = r.name.split("/").at(-1).trim().replace(/\s+/g, " ");
  r.ratio = r.dd > 0 ? Math.round((100 * r.net) / r.dd) / 100 : null;
  const eligible =
    [3, 5, 21, 26, 29, 35, 38, 42, 46, 53].includes(r.idx) &&
    r.maxqty === 1 &&
    r.n >= 30;
  r.group =
    r.n < 30 ? "sample" : eligible ? (r.net > 0 ? "rank" : "negative") : "lab";
  r.note =
    (r.n < 30
      ? "Amostra insuficiente"
      : eligible
        ? "Mercado"
        : "Experimental") +
    " • " +
    (rules[r.idx] ||
      (r.invalid
        ? "Stop de ganho tratado como alvo"
        : "Ordens condicionais adaptadas"));
}
fs.writeFileSync(
  "web/public/ranking.html",
  fs
    .readFileSync("benchmarks/template.html", "utf8")
    .replace("__DATA__", () => JSON.stringify(data).replaceAll("<", "\\u003c")),
);
