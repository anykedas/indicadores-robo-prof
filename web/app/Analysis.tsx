import { useState } from "react";
import { Button as B } from "./button";
export default function Analysis({
  report: r,
  api,
  run,
  busy,
  save,
  provider,
}: any) {
  const [error, E] = useState(""),
    [pending, P] = useState(false);
  const n = r.stats["Operações"],
    total = r.stats["Resultado (R$)"],
    dd = r.stats["Drawdown (R$)"];
  const money = (x: number) =>
    x.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  function analyze() {
    run(async () => {
      P(true);
      E("");
      try {
        const {
          stats,
          days,
          hours,
          first,
          last,
          point,
          fee,
          slip,
          bars,
          params,
          version,
        } = r;
        const result = await api("analysis", {
          stats,
          days,
          hours,
          first,
          last,
          point,
          fee,
          slip,
          bars,
          params,
          version,
          origem: r.trades ? "Simulação local" : "Relatório importado",
        });
        save({ ...result, at: new Date().toLocaleString("pt-BR") });
      } catch (e: any) {
        E(e.message || "O provedor não respondeu.");
      } finally {
        P(false);
      }
    });
  }
  return (
    <article>
      <h2>Leitura do backtest</h2>
      <p>
        Resumo local ·{" "}
        {n
          ? n +
            " operações, média de " +
            money(total / n) +
            " por operação e drawdown de " +
            money(dd) +
            " nas operações encerradas."
          : "Sem operações para avaliar."}
      </p>
      {r.trades && !r.fee && !r.slip && (
        <p>Custos e slippage estão zerados nesta simulação.</p>
      )}
      <div className="tools my-4">
        <B className="primary" disabled={busy} onClick={analyze}>
          {pending
            ? "Analisando…"
            : error
              ? "Tentar novamente"
              : "Analisar com IA"}
        </B>
        <small>Somente métricas e parâmetros são enviados a {provider}.</small>
      </div>
      <div role="status" aria-live="polite">
        {pending && <p>Aguardando {provider}. A análise aparecerá aqui.</p>}
        {error && (
          <p style={{ color: "#ffbc83" }}>
            {error} Você também pode trocar de modelo nas Configurações.
          </p>
        )}
        {r.analysis && (
          <>
            <small>
              {r.analysis.provider} · {r.analysis.model} · {r.analysis.at}
            </small>
            <div className="whitespace-pre-wrap mt-3">{r.analysis.message}</div>
          </>
        )}
      </div>
    </article>
  );
}
