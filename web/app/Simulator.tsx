import { useEffect, useState } from "react";
import { Button as B } from "./button";
import { Play } from "lucide-react";
import Optimizer from "./Optimizer";
const markets: Record<string, string> = {
  WIN5: "WIN • 5 min",
  WIN15: "WIN • 15 min",
  WDO5: "WDO • 5 min",
  WDO15: "WDO • 15 min",
  CSV: "Meu CSV de candles",
};
export default function Simulator({ api, project, save, locked, apply }: any) {
  const [key, K] = useState<string>(project.simulation?.key || "WIN5"),
    [meta, M] = useState<any>(),
    [file, F] = useState<File>(),
    [point, P] = useState("0.20"),
    [fee, C] = useState(String(project.simulation?.fee ?? 1)),
    [slip, S] = useState("0"),
    [start, A] = useState(""),
    [end, Z] = useState(""),
    [error, E] = useState(""),
    [busy, W] = useState(false);
  useEffect(() => {
    let live = true;
    M(null);
    E("");
    A("");
    Z("");
    S(
      String(
        project.simulation?.key === key
          ? project.simulation.slip
          : key.startsWith("WDO")
            ? 0.5
            : key.startsWith("WIN")
              ? 5
              : 0,
      ),
    );
    P(key.startsWith("WDO") ? "10" : "0.20");
    if (key !== "CSV")
      api("history/" + key)
        .then((m: any) => {
          if (live) {
            M(m);
            A(m.start);
            Z(m.end);
          }
        })
        .catch((e: any) => {
          if (live) E(e.message);
        });
    return () => {
      live = false;
    };
  }, [key]);
  async function run() {
    W(true);
    E("");
    try {
      const data = new FormData();
      for (const [k, v] of Object.entries({
        key,
        point,
        fee,
        slip,
        start,
        end,
        code: String(project.code),
      }))
        data.append(k, v);
      if (file && key === "CSV") data.append("file", file);
      const result = await api("simulate", data);
      save({
        ...result,
        key,
        file: key === "CSV" ? file?.name : markets[key],
        url: meta?.url,
        code: project.code,
        version:
          project.versions.at(-1)?.code === project.code
            ? project.versions.length
            : "Rascunho",
      });
    } catch (e: any) {
      E(e.message);
    } finally {
      W(false);
    }
  }
  return (
    <article>
      <h2>Simulação local</h2>
      <p>
        Execute o código aberto sobre dados históricos, sem conectar uma
        corretora. As séries do GitHub são amostras de terceiros e podem conter
        ajustes ou lacunas.
      </p>
      <div className="grid gap-3 my-4 sm:grid-cols-3">
        <label>
          Histórico
          <select
            className="block w-full"
            value={key}
            disabled={busy}
            onChange={(e) => K(e.target.value)}
          >
            {Object.entries(markets).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Início
          <input
            type="date"
            value={start}
            min={meta?.start}
            max={meta?.end}
            onChange={(e) => A(e.target.value)}
          />
        </label>
        <label>
          Fim
          <input
            type="date"
            value={end}
            min={meta?.start}
            max={meta?.end}
            onChange={(e) => Z(e.target.value)}
          />
        </label>
        <label>
          R$ por ponto por contrato
          <input
            type="number"
            min="0"
            step="any"
            value={point}
            onChange={(e) => P(e.target.value)}
          />
        </label>
        <label>
          Custo total por contrato (R$)
          <input
            type="number"
            min="0"
            step="any"
            value={fee}
            onChange={(e) => C(e.target.value)}
          />
        </label>
        <label>
          Slippage por lado (pontos)
          <input
            type="number"
            min="0"
            step="any"
            value={slip}
            onChange={(e) => S(e.target.value)}
          />
        </label>
      </div>
      {key === "CSV" ? (
        <>
          <p>
            Data, hora, abertura, máxima, mínima e fechamento. Use um ativo por
            arquivo e confira o valor por ponto.
          </p>
          <input
            type="file"
            accept=".csv"
            onChange={(e) => F(e.target.files?.[0])}
          />
        </>
      ) : meta ? (
        <a href={meta.url} target="_blank" rel="noreferrer">
          {meta.count.toLocaleString("pt-BR")} candles disponíveis · Fonte no
          GitHub ↗
        </a>
      ) : (
        !error && <p>Carregando histórico…</p>
      )}
      <details>
        <summary>Regras e limites da simulação</summary>
        <p>
          O sinal é avaliado ao fechar o candle e a ordem executada na abertura
          seguinte. A posição final é encerrada no último fechamento. Não há
          zeragem diária automática. O resultado desconta o custo de ida e volta
          e o deslizamento informado por lado. Não calcula margem ou impostos.
        </p>
        <p>
          Suporta um subconjunto de NTSL com variáveis, condições, OHLC, médias
          simples e exponenciais, Highest, Lowest, BollingerBands, histórico e
          ordens a mercado. No PhiCube PreçoTempo, sinal contrário encerra a
          posição e sinais repetidos são ignorados. Ordens simultâneas, stops,
          alvos limitados, execução intrabar e funções não implementadas exigem
          outro motor. O resultado não equivale à compilação no Profit.
        </p>
      </details>
      <B
        className="primary mt-4"
        disabled={
          locked ||
          busy ||
          !project.code ||
          (key === "CSV" ? !file : !meta) ||
          !point ||
          !fee ||
          !slip
        }
        onClick={run}
      >
        <Play />
        {busy ? "Simulando…" : "Executar backtest"}
      </B>
      {!project.code && <p>Gere ou cole o código do robô no editor.</p>}
      <Optimizer
        key={project.code}
        api={api}
        file={file}
        settings={{ code: project.code, key, point, fee, slip, start, end }}
        disabled={locked || busy || (key === "CSV" ? !file : !meta)}
        apply={apply}
        previous={project.optimization}
      />
      {error && (
        <p role="status" style={{ color: "#ffbf84" }}>
          Simulação não executada. {error} O resultado anterior foi preservado.
        </p>
      )}
    </article>
  );
}
export function Trades({ report: r }: any) {
  return (
    <article>
      <h3>Simulação aproximada • {r.bars.toLocaleString("pt-BR")} candles</h3>
      <p>
        {r.first} até {r.last} · R$ {r.point} por ponto · Custo R$ {r.fee} ·
        Slippage {r.slip} ponto(s) por lado
      </p>
      <p>
        {Object.entries(r.params)
          .map(([k, v]) => k + " = " + v)
          .join(" · ")}
      </p>
      {!r.trades.length ? (
        <p>Nenhuma operação concluída nesta amostra.</p>
      ) : (
        <details>
          <summary>Operações ({r.trades.length})</summary>
          <div style={{ maxHeight: 340, overflow: "auto" }}>
            <table className="w-full text-left">
              <thead>
                <tr>
                  {[
                    "Entrada",
                    "Saída",
                    "Qtd (+compra / −venda)",
                    "Preço inicial",
                    "Preço final",
                    "Líquido R$",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {r.trades.map((t: any, i: number) => (
                  <tr key={i}>
                    <td>{t.start}</td>
                    <td>
                      {t.end}
                      {t.forced ? " • final" : ""}
                    </td>
                    <td>{t.qty}</td>
                    <td>{t.entry}</td>
                    <td>{t.exit}</td>
                    <td>{t.net}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </article>
  );
}
