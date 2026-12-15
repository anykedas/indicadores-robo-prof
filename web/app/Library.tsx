import { useEffect, useState } from "react";
import { Button as B } from "./button";
export default function Library({ api, say }: any) {
  const [data, set] = useState<any>(),
    [term, T] = useState(""),
    [kind, K] = useState(""),
    [item, I] = useState<any>();
  useEffect(() => {
    let live = true;
    const timer = setTimeout(
      () =>
        api(
          "library?kind=" +
            encodeURIComponent(kind) +
            "&q=" +
            encodeURIComponent(term),
        )
          .then((r: any) => live && set(r))
          .catch((e: any) => say(e.message)),
      250,
    );
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [term, kind]);
  if (!data) return <p>Carregando biblioteca…</p>;
  return (
    <>
      <article>
        <h2>Memória do Profit · {data.memory.length}</h2>
        <p>
          Logs registram falhas. Apenas versões com compilação confirmada servem
          de referência positiva. Trechos relevantes podem ser enviados ao
          provedor ativo em outros projetos.
        </p>
        <B
          onClick={async () => {
            try {
              await api("memory", { enabled: !data.enabled });
              set({ ...data, enabled: !data.enabled });
            } catch (e: any) {
              say(e.message);
            }
          }}
        >
          {data.enabled
            ? "Pausar memória entre projetos"
            : "Ativar memória entre projetos"}
        </B>
        <details>
          <summary>Consultar aprendizados</summary>
          <p>
            Para retirar um registro, abra Versões no projeto de origem. Apagar
            o projeto também remove seus aprendizados.
          </p>
          {data.memory.map((m: any) => (
            <details key={m.id}>
              <summary>{m.title}</summary>
              <pre>{m.body}</pre>
            </details>
          ))}
        </details>
      </article>
      <article>
        <h2>Exemplos do GitHub</h2>
        <p>
          {data.robots} robôs · {data.indicators} indicadores · licença MIT.
          Exemplos externos sem confirmação de compilação.
        </p>
        <div className="row">
          <input
            placeholder="Pesquisar exemplos ou funções"
            value={term}
            onChange={(e) => T(e.target.value)}
          />
          <select value={kind} onChange={(e) => K(e.target.value)}>
            <option value="">Todos</option>
            <option>Robô</option>
            <option>Indicador</option>
          </select>
        </div>
        <div style={{ maxHeight: 390, overflow: "auto" }}>
          {data.examples.length === 0 && <p>Nenhum exemplo encontrado.</p>}
          {data.examples.map((x: any) => (
            <details key={x.id} open={item?.id === x.id}>
              <summary
                onClick={async (e) => {
                  e.preventDefault();
                  try {
                    I(
                      item?.id === x.id
                        ? null
                        : { ...x, ...(await api("example/" + x.id)) },
                    );
                  } catch (e: any) {
                    say(e.message);
                  }
                }}
              >
                {x.kind} · {x.title}
              </summary>
              {item?.id === x.id && (
                <>
                  <a href={item.url} target="_blank" rel="noreferrer">
                    Ver fonte no GitHub ↗
                  </a>
                  <pre>{item.body}</pre>
                  <pre>{item.license}</pre>
                </>
              )}
            </details>
          ))}
        </div>
      </article>
    </>
  );
}
