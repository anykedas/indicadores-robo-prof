import { useState } from "react";
import { Button as B } from "./button";
import { SlidersHorizontal } from "lucide-react";

const money = (v: number) =>
  v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const describe = (p: any) =>
  Object.entries(p)
    .map(([k, v]) => k + " = " + v)
    .join(" · ");
const values = (v: string) => [
  ...new Set(
    v
      .trim()
      .split(/[;,\s]+/)
      .filter(Boolean),
  ),
];

export default function Optimizer({
  api,
  settings,
  file,
  disabled,
  apply,
  previous,
}: any) {
  const [fields, setFields] = useState<any>(),
    [ranges, setRanges] = useState<Record<string, string>>({}),
    [folds, F] = useState(3),
    [minimum, M] = useState("10"),
    [busy, W] = useState(""),
    [error, E] = useState(""),
    [result, R] = useState<any>(previous),
    [copied, C] = useState(false);
  const grid = Object.fromEntries(
    Object.entries(ranges).map(([k, v]) => [k, values(v)]),
  );
  const count = Object.values(grid).reduce((a, b) => a * b.length, 1);
  async function execute(read: boolean) {
    W(read ? "Lendo parâmetros…" : "Testando combinações e validando etapas…");
    E("");
    C(false);
    try {
      const form = new FormData();
      form.append("code", settings.code);
      if (read) {
        const fields = await api("parameters", form);
        setFields(fields);
        setRanges(
          Object.fromEntries(
            Object.keys(fields).map((k) => [k, fields[k].values.join(", ")]),
          ),
        );
      } else {
        for (const [k, v] of Object.entries(settings)) form.set(k, String(v));
        if (settings.key === "CSV") form.append("file", file);
        form.set(
          "optimization",
          JSON.stringify({ folds, minimum: Number(minimum), grid }),
        );
        const data = await api("simulate", form);
        R({
          ...data,
          settings,
          grid,
          minimum,
          market: settings.key === "CSV" ? file.name : settings.key,
        });
      }
    } catch (e: any) {
      E(e.message);
    } finally {
      W("");
    }
  }
  const r = result;
  return (
    <section className="mt-5 border-t border-slate-700 pt-4">
      <h3 className="flex gap-2 items-center">
        <SlidersHorizontal size={18} /> Otimizador automático
      </h3>
      <p>
        Walk-Forward e Monte Carlo com o histórico, custos e datas acima. Use
        robôs compatíveis com o simulador local.
      </p>
      <B disabled={!!busy || !settings.code} onClick={() => execute(true)}>
        {fields ? "Restaurar grade sugerida" : "Detectar parâmetros"}
      </B>
      {fields && (
        <fieldset disabled={!!busy} className="mt-4">
          <p>
            Separe valores por vírgula e use ponto decimal. Um único valor
            mantém o parâmetro fixo. Janelas literais de mesmo período mudam
            juntas.
          </p>
          <div className="grid gap-3 sm:grid-cols-2 my-3">
            {Object.keys(fields).map((k) => (
              <label key={k}>
                {k} · original {fields[k].default}
                <input
                  value={ranges[k]}
                  onChange={(e) =>
                    setRanges({ ...ranges, [k]: e.target.value })
                  }
                />
              </label>
            ))}
            <label>
              Etapas Walk-Forward
              <select
                className="block w-full"
                value={folds}
                onChange={(e) => F(Number(e.target.value))}
              >
                {[2, 3, 4, 5].map((i) => (
                  <option key={i}>{i}</option>
                ))}
              </select>
            </label>
            <label>
              Mínimo de operações no treino
              <input
                type="number"
                min={1}
                max={10000}
                value={minimum}
                onChange={(e) => M(e.target.value)}
              />
            </label>
          </div>
          <p>
            {count} combinações · limite de 2 a 64. O primeiro treino usa metade
            dos pregões. Cada etapa amplia o treino e testa a escolha nos
            pregões seguintes.
          </p>
          <B
            className="primary"
            disabled={
              disabled ||
              !!busy ||
              count < 2 ||
              count > 64 ||
              Number(minimum) < 1
            }
            onClick={() => execute(false)}
          >
            Otimizar robô
          </B>
        </fieldset>
      )}
      {busy && <p role="status">{busy} Mantenha esta tela aberta.</p>}
      {error && (
        <p role="alert" style={{ color: "#ffbf84" }}>
          {error}
        </p>
      )}
      {r && (
        <div className="mt-5">
          <h3>Último estudo · {r.market}</h3>
          <p>
            {r.first} a {r.steps.at(-1).end} · {r.count} combinações · R${" "}
            {r.settings.point}/ponto · custo R$ {r.settings.fee} · slippage{" "}
            {r.settings.slip}
          </p>
          <h3>Resultados fora do treino</h3>
          <div className="grid gap-3 sm:grid-cols-2 my-3">
            {[r.original, r.test].map((s, i) => (
              <div key={i} className="rounded-xl bg-slate-900 p-4">
                {i ? "Walk-Forward" : "Original"} · {s.n} operações
                <strong
                  className="block text-xl"
                  style={{ color: s.net > 0 ? "var(--accent)" : "#ffbf84" }}
                >
                  {money(s.net)}
                </strong>
                Drawdown {money(s.dd)}
              </div>
            ))}
          </div>
          <p>
            {r.test.net > 0 &&
            r.test.net > r.original.net &&
            r.test.dd < r.original.dd
              ? "A estratégia ajustada aumentou o lucro e reduziu o drawdown nesta amostra."
              : "A validação não confirmou lucro positivo com melhora simultânea dos dois indicadores."}
          </p>
          {r.steps.map((s: any, i: number) => (
            <details key={i}>
              <summary>
                {i + 1} · {s.start} a {s.end} · {money(s.test.net)}
              </summary>
              <p>{describe(s.params)}</p>
              <p>
                Treino desde {r.first} até antes desta etapa ·{" "}
                {money(s.train.net)} · DD {money(s.train.dd)} · {s.train.n}{" "}
                operações
              </p>
              <p>
                Teste · {s.test.n} operações · DD {money(s.test.dd)} · Original{" "}
                {money(s.original.net)} · DD {money(s.original.dd)}
              </p>
            </details>
          ))}
          <h3 className="mt-4">Monte Carlo · 1.000 trajetórias</h3>
          {r.mc ? (
            <>
              <p>
                Reamostragem das operações de teste com reposição. A ordem
                temporal e a dependência entre operações se perdem.
              </p>
              <p>
                Trajetórias com prejuízo <b>{r.mc.loss}%</b> · Líquido P5{" "}
                <b>{money(r.mc.p5)}</b> · Drawdown P95 <b>{money(r.mc.p95)}</b>
              </p>
            </>
          ) : (
            <p>Menos de duas operações de teste.</p>
          )}
          {r.test.n < 30 && (
            <p>Amostra pequena. As estimativas podem ser instáveis.</p>
          )}
          <h3 className="mt-4">Código da última etapa</h3>
          <p>
            O total combina parâmetros de várias etapas. Este código reproduz a
            configuração da última, que pode ter desempenho inferior ao
            original. Confira no Profit.
          </p>
          <p>{describe(r.steps.at(-1).params)}</p>
          <details>
            <summary>Ver código NTSL completo</summary>
            <pre className="max-h-96 overflow-auto">{r.code}</pre>
          </details>
          <div className="tools mt-3">
            <B
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(r.code);
                  C(true);
                } catch {
                  E("Abra o código e copie manualmente.");
                }
              }}
            >
              {copied ? "Copiado" : "Copiar NTSL"}
            </B>
            <B asChild>
              <a
                download="otimizado.ntsl"
                href={
                  "data:text/plain;charset=utf-8," + encodeURIComponent(r.code)
                }
              >
                Baixar NTSL
              </a>
            </B>
            <B
              className="primary"
              disabled={
                disabled ||
                !!busy ||
                settings.code !== r.settings.code ||
                r === previous
              }
              onClick={() => apply(r)}
            >
              Salvar como nova versão
            </B>
          </div>
        </div>
      )}
    </section>
  );
}
