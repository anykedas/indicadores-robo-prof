"use client";
import Analysis from "./Analysis";
import Knowledge from "./Library";
import Simulator, { Trades } from "./Simulator";
import React, { useEffect, useState, useRef } from "react";
import dynamic from "next/dynamic";
import { Button as B } from "./button";
import {
  LayoutDashboard,
  Library,
  BookOpen,
  Settings2,
  Bot,
  ChartNoAxesCombined,
  CodeXml,
  Plus,
  ChevronRight,
  Star,
  Send,
  Copy,
  Download,
  Maximize2,
  History,
  Search,
  FileCode2,
  PanelLeft,
  Trash2,
  Archive,
  RefreshCw,
  Activity,
  Check,
  FileUp,
  SquarePen,
  GitCompare,
  Terminal,
  ArrowUpRight,
  Braces,
} from "lucide-react";
const Code = dynamic(() => import("./Code"), { ssr: false });
const Chart = dynamic(() => import("./Chart"), { ssr: false });
const nav = [
  "Visão geral",
  "Projetos",
  "Central NTSL",
  "Configurações",
  "Estúdio",
  "Backtest",
];
const icons = [
  LayoutDashboard,
  Library,
  BookOpen,
  Settings2,
  CodeXml,
  ChartNoAxesCombined,
];
const templates = [
  "Cruzamento de médias",
  "IFR / RSI",
  "MACD",
  "Bandas de Bollinger",
  "VWAP",
  "Rompimento",
  "Volume",
  "Coloração de candles",
  "Trailing stop",
];
const link = (id: string) =>
  "https://www.nelogica.com.br/manual-ntsl/index.html?lang=pt-br#/" +
  encodeURIComponent(id);
function download(name: string, body: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([body]));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
async function api(url: string, data?: any, method?: string) {
  const file = data instanceof FormData;
  const r = await fetch("/api/" + url, {
    method: method || (data ? "POST" : "GET"),
    headers: {
      "x-studio": "1",
      ...(!file && { "Content-Type": "application/json" }),
    },
    body: file ? data : JSON.stringify(data),
  });
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => null))?.detail ||
        "Serviço indisponível. Tente novamente.",
    );
  return r.json();
}
function stamp() {
  return new Date().toLocaleString("pt-BR");
}
function version(code: string, label: string, errors: string[] = []) {
  return {
    code,
    label,
    errors,
    date: stamp(),
    status: errors.length ? "Com avisos" : "Gerado",
  };
}
export default function App() {
  const [page, go] = useState(0),
    [showLocal, showSimulation] = useState(true),
    [provider, P] = useState("Gemini"),
    [base, Base] = useState(""),
    [pending, setPending] = useState(""),
    [failure, setFailure] = useState(""),
    [st, S] = useState<any>({}),
    [list, L] = useState<any[]>([]),
    [id, I] = useState(""),
    [msg, M] = useState(""),
    [busy, W] = useState(false),
    [key, K] = useState(""),
    [model, G] = useState(""),
    [q, Q] = useState(""),
    [filter, F] = useState("Todos"),
    [docs, D] = useState<any[]>([]),
    [term, T] = useState(""),
    [draft, A] = useState(""),
    [log, H] = useState(false),
    [full, U] = useState(false),
    [diff, V] = useState<number | null>(null),
    [history, R] = useState(false),
    [slim, J] = useState(false),
    [saved, Y] = useState(""),
    [width, Z] = useState(39);
  const queue = useRef(Promise.resolve()),
    end = useRef<HTMLDivElement>(null),
    timer = useRef<any>(null);
  const p = list.find((x) => x.id === id),
    v = p?.versions.at(-1),
    report =
      showLocal && p?.simulation ? p.simulation : p?.report || p?.simulation;
  function say(t: string) {
    M(t);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => M(""), 6000);
  }
  async function run(fn: () => Promise<any>) {
    W(true);
    try {
      await fn();
    } catch (e: any) {
      say(e.message);
    } finally {
      W(false);
    }
  }
  useEffect(() => {
    run(async () => {
      const s = await api("status");
      S(s);
      G(s.model);
      P(s.provider);
      Base(s.profiles[s.provider]?.base || "");
      L(await api("projects"));
    });
    const t = setInterval(
      () =>
        api("status")
          .then(S)
          .catch(() => {}),
      8000,
    );
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (page === 2) {
      let alive = true;
      const t = setTimeout(
        () =>
          api("docs?q=" + encodeURIComponent(term))
            .then((d) => alive && D(d))
            .catch((e) => say(e.message)),
        250,
      );
      return () => {
        alive = false;
        clearTimeout(t);
      };
    }
  }, [term, page, st.total]);
  useEffect(() => {
    end.current?.scrollIntoView();
  }, [p?.messages?.length, busy, page]);
  function save(x: any) {
    L((old) => [x, ...old.filter((a) => a.id !== x.id)]);
    Y("Salvando…");
    queue.current = queue.current
      .then(async () => {
        await api("projects", x);
        Y("Salvo localmente");
      })
      .catch((e) => {
        say(e.message);
        Y("Falha ao salvar");
      });
  }
  function patch(d: any) {
    save({ ...p, ...d, updated: stamp() });
  }
  function open(x: any) {
    showSimulation(true);
    setFailure("");
    I(x.id);
    go(4);
    H(false);
    V(null);
    R(false);
    A("");
    U(false);
  }
  function create(kind: string, code = "", title = "") {
    const x = {
      kind,
      code,
      id: crypto.randomUUID(),
      title: title || kind + " " + (list.length + 1),
      tags: "",
      messages: [],
      versions: code ? [version(code, "Importação")] : [],
      updated: stamp(),
    };
    save(x);
    open(x);
  }
  async function config(data: any) {
    await run(async () => {
      const s = await api("config", { ...data, provider, base });
      S(s);
      K("");
      G(s.profiles[provider]?.model || "");
      Base(s.profiles[provider]?.base || "");
      say(
        data.clear
          ? "Configuração removida"
          : data.model
            ? "Modelo conectado"
            : "Modelos carregados",
      );
    });
  }
  function send(text = draft) {
    if (!text.trim() || busy) return;
    if (!st.model) {
      say("Conecte um modelo nas configurações.");
      return;
    }
    run(async () => {
      const prompt = log
        ? "Corrija o código completo usando o log do Profit:\n" + text
        : text;
      setPending(prompt);
      setFailure("");
      const versions = p.versions.slice();
      let fixOf = v?.profitLog ? versions.length - 1 : v?.fixOf;
      if (log && p.code) {
        if (p.code !== v?.code) versions.push(version(p.code, "Edição manual"));
        fixOf = versions.length - 1;
        versions[fixOf] = {
          ...versions[fixOf],
          profitLog: text,
          status: "Com erros",
          forgotten: false,
        };
        patch({ versions: [...versions] });
        await queue.current;
      }
      const r = await api("chat", {
        prompt,
        kind: p.kind,
        code: p.code,
        history: p.messages
          .slice(-16)
          .map(({ role, text }: any) => ({ role, text })),
      })
        .catch((error) => {
          setFailure(
            error.message || "O chat foi interrompido. Tente novamente.",
          );
          throw error;
        })
        .finally(() => setPending(""));
      const messages = [
        ...p.messages,
        { role: "Você", text: prompt },
        { role: st.provider, text: r.message, sources: r.sources },
      ];
      const code = r.code;
      if (code) {
        if (p.code && p.code !== versions.at(-1)?.code)
          versions.push(version(p.code, "Edição manual"));
        versions.push({
          ...version(code, log ? "Correção" : prompt.slice(0, 65), r.errors),
          fixOf:
            v?.status === "Compilado no Profit" && !log ? undefined : fixOf,
        });
      }
      patch({ messages, versions, code: code || p.code });
      A("");
      H(false);
      V(null);
      go(4);
    });
  }
  async function upload(file: File, type: string) {
    const form = new FormData();
    form.append("file", file);
    await run(async () => {
      const result = await api(type, form);
      if (type === "report") showSimulation(false);
      if (type === "report")
        patch({
          report: {
            ...result,
            file: file.name,
            version: p.versions.length,
            code: p.code,
          },
        });
      else {
        say("Documento importado");
        S(await api("status"));
        T(file.name);
      }
    });
  }
  function fileButton(label: string, accept: string, fn: (f: File) => void) {
    return (
      <label className="file">
        <FileUp />
        {label}
        <input
          hidden
          type="file"
          accept={accept}
          disabled={busy}
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) fn(f);
            e.target.value = "";
          }}
        />
      </label>
    );
  }
  function cards(items: any[]) {
    return items.length ? (
      items.map((x) => (
        <div className="row" key={x.id}>
          <span className={"tile " + (x.kind === "Indicador" ? "blue" : "")}>
            {x.kind === "Robô" ? <Bot /> : <Activity />}
          </span>
          <button
            className="plain flex-1 text-left min-w-0"
            onClick={() => open(x)}
          >
            <strong className="block truncate">{x.title}</strong>
            <small>
              {x.kind} · {x.versions.length} versões · {x.updated} {x.tags}
            </small>
          </button>
          <B title="Favorito" onClick={() => save({ ...x, fav: !x.fav })}>
            <Star fill={x.fav ? "#f6c66d" : "none"} />
          </B>
          {page === 1 && (
            <>
              <B
                title="Duplicar"
                onClick={() =>
                  save({
                    ...x,
                    id: crypto.randomUUID(),
                    title: x.title + " • cópia",
                    updated: stamp(),
                  })
                }
              >
                <Copy />
              </B>
              <B
                title={x.archived ? "Restaurar" : "Arquivar"}
                onClick={() => save({ ...x, archived: !x.archived })}
              >
                <Archive />
              </B>
              <B
                title="Excluir"
                onClick={() =>
                  confirm("Excluir definitivamente " + x.title + "?") &&
                  run(async () => {
                    await queue.current;
                    await api("projects/" + x.id, undefined, "DELETE");
                    L(list.filter((a) => a.id !== x.id));
                    if (x === p) I("");
                  })
                }
              >
                <Trash2 />
              </B>
            </>
          )}
          <B title="Abrir" onClick={() => open(x)}>
            <ChevronRight />
          </B>
        </div>
      ))
    ) : (
      <div className="empty">
        <FileCode2 />
        <h3>
          {list.length
            ? "Nenhum projeto nesta seleção"
            : "Seu primeiro projeto começa aqui"}
        </h3>
        <p>Crie um robô, um indicador ou importe seu código NTSL.</p>
        {fileButton("Importar código", ".ntsl,.txt", async (f) =>
          create(
            confirm(
              "É uma estratégia de execução? OK para robô, Cancelar para indicador.",
            )
              ? "Robô"
              : "Indicador",
            await f.text(),
            f.name,
          ),
        )}
      </div>
    );
  }
  const active = list.filter((a) => !a.archived);
  return (
    <div className={"shell " + (slim ? "slim" : "")}>
      <aside>
        <div className="brand">
          <span>
            <Braces />
          </span>
          <b>
            NTSL <em>Studio</em>
          </b>
        </div>
        <small>ESPAÇO DE TRABALHO</small>
        {[0, 1, 2, 3, ...(p ? [4, 5] : [])].map((i) => {
          const Icon = icons[i];
          return (
            <B
              key={i}
              title={nav[i]}
              className={page === i ? "selected" : ""}
              disabled={busy}
              onClick={() => go(i)}
            >
              <Icon />
              <span>{nav[i]}</span>
            </B>
          );
        })}
        <div className="mt-auto">
          <div className="connection">
            <b>
              <i className={st.model ? "ok" : ""} />{" "}
              {st.model ? st.provider + " ativo" : "IA pendente"}
            </b>
            <small className="truncate">
              {st.model || "Configure sua chave de API"}
            </small>
            <B onClick={() => go(3)} disabled={busy}>
              Configurar IA <ChevronRight />
            </B>
          </div>
          <small>v1.0 • Uso local</small>
        </div>
      </aside>
      <main>
        <header>
          <B title="Menu" onClick={() => J(!slim)}>
            <PanelLeft />
          </B>
          <span>Área de trabalho</span>
          <ChevronRight />
          <strong>{nav[page]}</strong>
          <div className="ml-auto flex items-center gap-2">
            <i className={st.total ? "ok" : ""} />
            {st.total ? "NTSL " + st.manual?.version : "Manual pendente"}
          </div>
        </header>
        {page < 4 && (
          <section>
            {page === 0 && (
              <>
                <div className="hero">
                  <svg viewBox="0 0 480 200" preserveAspectRatio="none">
                    {Array.from({ length: 31 }, (_, i) => {
                      const y =
                        153 -
                        i * 3.8 +
                        20 * Math.sin(i * 0.54) +
                        8 * Math.sin(i * 1.77);
                      const c = i % 5 < 2 ? "#718db4" : "#41deb2";
                      return (
                        <g key={i} fill={c}>
                          <path
                            stroke={c}
                            d={"M" + (i * 16 + 4) + " " + (y - 14) + "v49"}
                          />
                          <rect
                            x={i * 16}
                            y={y}
                            width="8"
                            height={10 + (i % 4) * 4}
                            rx="1"
                          />
                        </g>
                      );
                    })}
                    <path
                      d="M0 171 Q60 200 113 131 T225 111 T355 65 T480 23"
                      fill="none"
                      stroke="#43dcb5"
                      strokeWidth="2"
                    />
                  </svg>
                  <div className="relative">
                    <em>PROFIT PRO &nbsp; / &nbsp; NTSL</em>
                    <h1>O que vamos criar?</h1>
                    <p>
                      Descreva sua estratégia e desenvolva o código com
                      {st.provider || "IA"}.
                    </p>
                    <div className="tools mt-6">
                      <B className="primary" onClick={() => create("Robô")}>
                        <Bot />
                        Criar robô
                      </B>
                      <B onClick={() => create("Indicador")}>
                        <Activity />
                        Criar indicador
                      </B>
                    </div>
                  </div>
                </div>
                <div className="stats">
                  {[
                    [
                      "Robôs",
                      active.filter((x) => x.kind === "Robô").length,
                      Bot,
                    ],
                    [
                      "Indicadores",
                      active.filter((x) => x.kind === "Indicador").length,
                      Activity,
                    ],
                    [
                      "Versões",
                      list.reduce((s, x) => s + x.versions.length, 0),
                      History,
                    ],
                    [
                      "Tokens do chat",
                      (st.tokens || 0).toLocaleString("pt-BR"),
                      ChartNoAxesCombined,
                    ],
                  ].map(([label, n, Icon]: any) => (
                    <article key={label}>
                      <Icon />
                      <p>{label}</p>
                      <h2>{n}</h2>
                    </article>
                  ))}
                </div>
                {!st.model && (
                  <button className="notice row" onClick={() => go(3)}>
                    <Settings2 />
                    <div className="flex-1">
                      <strong>Conecte um provedor de IA</strong>
                      <p>
                        Salve a chave e selecione o modelo para iniciar uma
                        conversa.
                      </p>
                    </div>
                    <ArrowUpRight />
                  </button>
                )}
                <div className="tools justify-between">
                  <h2>Projetos recentes</h2>
                  <B className="sub" onClick={() => go(1)}>
                    Ver todos <ChevronRight />
                  </B>
                </div>
                <article>{cards(active.slice(0, 5))}</article>
              </>
            )}
            {page === 1 && (
              <>
                <h1>Projetos</h1>
                <div className="tools">
                  <B className="primary" onClick={() => create("Robô")}>
                    <Plus />
                    Robô
                  </B>
                  <B onClick={() => create("Indicador")}>
                    <Plus />
                    Indicador
                  </B>
                  {fileButton("Importar", ".ntsl,.txt,.json", async (f) =>
                    run(async () => {
                      if (f.name.endsWith(".json")) {
                        const data = JSON.parse(await f.text());
                        if (
                          !Array.isArray(data) ||
                          !data.every(
                            (x) =>
                              typeof x.title === "string" &&
                              Array.isArray(x.messages) &&
                              Array.isArray(x.versions),
                          )
                        )
                          throw Error("Backup inválido");
                        data.forEach((x) =>
                          save({ ...x, id: crypto.randomUUID() }),
                        );
                      } else
                        create(
                          confirm("OK para robô, Cancelar para indicador.")
                            ? "Robô"
                            : "Indicador",
                          await f.text(),
                          f.name,
                        );
                    }),
                  )}
                  <B
                    onClick={() =>
                      download("projetos.json", JSON.stringify(list))
                    }
                  >
                    <Download />
                    Backup
                  </B>
                </div>
                <div className="row">
                  <Search />
                  <input
                    placeholder="Pesquisar título ou etiqueta"
                    value={q}
                    onChange={(e) => Q(e.target.value)}
                  />
                  <select value={filter} onChange={(e) => F(e.target.value)}>
                    {[
                      "Todos",
                      "Robô",
                      "Indicador",
                      "Favoritos",
                      "Arquivados",
                    ].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                </div>
                <article>
                  {cards(
                    list.filter(
                      (x) =>
                        (x.title + " " + x.tags)
                          .toLowerCase()
                          .includes(q.toLowerCase()) &&
                        (filter === "Arquivados"
                          ? x.archived
                          : !x.archived &&
                            (filter === "Todos" ||
                              filter === x.kind ||
                              (filter === "Favoritos" && x.fav))),
                    ),
                  )}
                </article>
              </>
            )}
            {page === 2 && (
              <>
                <h1>Central NTSL</h1>
                <a href="/ranking.html" target="_blank" rel="noreferrer">
                  Ranking da biblioteca • 60 robôs × 4 históricos ↗
                </a>
                <Knowledge api={api} say={say} />
                <article>
                  <h3>
                    Manual oficial {st.manual?.version} · {st.manual?.date}
                  </h3>
                  <p>
                    {st.progress} · {st.total} documentos e trechos ·{" "}
                    {st.indexed} vetores locais
                  </p>
                  <div className="tools mt-4">
                    <B
                      onClick={() =>
                        run(async () => {
                          await api("sync", {});
                          say("Atualização solicitada");
                        })
                      }
                    >
                      <RefreshCw />
                      Atualizar manual
                    </B>
                    {fileButton("Adicionar documento", ".pdf,.md,.txt", (f) =>
                      upload(f, "upload"),
                    )}
                  </div>
                </article>
                <input
                  placeholder="Pesquisar função ou assunto, por exemplo Media"
                  value={term}
                  onChange={(e) => T(e.target.value)}
                />
                <article>
                  {docs.map((d) => (
                    <details key={d.id}>
                      <summary>{d.title}</summary>
                      {d.official && (
                        <a target="_blank" rel="noreferrer" href={link(d.id)}>
                          Abrir na Nelogica ↗
                        </a>
                      )}
                      <pre>{d.body}</pre>
                    </details>
                  ))}
                </article>
              </>
            )}
            {page === 3 && (
              <>
                <h1>Configurações</h1>
                <article>
                  <h2>Provedor de IA</h2>
                  <p>
                    Ativo •{" "}
                    {st.model ? st.provider + " / " + st.model : "Nenhum"}
                  </p>
                  <select
                    className="w-full my-4"
                    value={provider}
                    disabled={busy}
                    onChange={(e) => {
                      const name = e.target.value;
                      P(name);
                      K("");
                      Base(st.profiles[name]?.base || "");
                      G(st.profiles[name]?.model || "");
                    }}
                  >
                    <option value="Gemini">Google AI Studio (Gemini)</option>
                    <option>LM Studio</option>
                    <option>9Router</option>
                    <option>OpenRouter</option>
                    <option>OpenAI compatível</option>
                  </select>
                  {["LM Studio", "9Router", "OpenAI compatível"].includes(
                    provider,
                  ) && (
                    <>
                      <h3>URL base da API</h3>
                      <input
                        value={base}
                        placeholder={
                          provider === "9Router"
                            ? "192.168.1.50 ou http://192.168.1.50:20128/v1"
                            : provider === "LM Studio"
                              ? "http://192.168.1.50:1234/v1"
                              : "https://servidor/v1"
                        }
                        onChange={(e) => {
                          Base(e.target.value);
                          G("");
                        }}
                      />
                      {provider === "9Router" && (
                        <p>
                          Digite o IP do PC com o 9Router. Para IP local usamos
                          HTTP, porta 20128 e /v1 por padrão. Use HTTP apenas em
                          rede confiável. Se o servidor exigir autenticação,
                          informe a chave do 9Router.
                        </p>
                      )}
                      {provider === "LM Studio" && (
                        <p>
                          Ative o servidor no LM Studio e permita acesso na rede
                          local. Use o IP do outro PC. HTTP deve ser usado
                          somente em rede confiável.
                        </p>
                      )}
                    </>
                  )}
                  <p>
                    Conversas, código e referências são enviados ao provedor
                    ativo. Serviços externos podem gerar cobranças. A troca
                    ocorre ao testar e salvar o modelo.
                  </p>
                  {provider === "Gemini" && (
                    <a
                      href="https://aistudio.google.com/apikey"
                      target="_blank"
                      rel="noreferrer"
                    >
                      Obter chave no Google AI Studio ↗
                    </a>
                  )}
                  <h3 className="mt-6">
                    1. Chave de API{" "}
                    {!["Gemini", "OpenRouter"].includes(provider)
                      ? "(opcional)"
                      : ""}
                  </h3>
                  <input
                    type="password"
                    autoComplete="off"
                    placeholder={
                      st.profiles?.[provider]?.models?.length
                        ? "Conexão salva • deixe vazio para manter"
                        : "Cole sua chave aqui"
                    }
                    value={key}
                    onChange={(e) => K(e.target.value)}
                  />
                  <div className="tools my-4">
                    <B
                      className="primary"
                      disabled={
                        busy ||
                        (["Gemini", "OpenRouter"].includes(provider)
                          ? !key.trim() &&
                            !st.profiles?.[provider]?.models?.length
                          : !base.trim())
                      }
                      onClick={() => config({ key })}
                    >
                      Salvar e conectar
                    </B>
                    {st.profiles?.[provider]?.models?.length > 0 && (
                      <>
                        <B disabled={busy} onClick={() => config({})}>
                          Atualizar lista
                        </B>
                        <B
                          disabled={busy}
                          onClick={() =>
                            confirm("Remover chave?") && config({ clear: true })
                          }
                        >
                          Remover chave
                        </B>
                      </>
                    )}
                  </div>
                  <h3>2. Modelo de IA</h3>
                  <select
                    className="w-full"
                    value={model}
                    onChange={(e) => G(e.target.value)}
                  >
                    <option value="">Selecione o modelo</option>
                    {st.profiles?.[provider]?.models?.map((x: string) => (
                      <option key={x} value={x}>
                        {x}
                        {/exp|preview/.test(x) ? " • experimental" : ""}
                      </option>
                    ))}
                  </select>
                  <B
                    className="primary mt-4"
                    disabled={
                      !model ||
                      busy ||
                      !!key ||
                      base !== (st.profiles?.[provider]?.base || "")
                    }
                    onClick={() => config({ model })}
                  >
                    Salvar e testar modelo
                  </B>
                  <p className="mt-4">
                    {st.model
                      ? "Conectado a " + st.model
                      : "Nenhum modelo ativo"}
                  </p>
                </article>
              </>
            )}
          </section>
        )}
        {page === 4 && p && (
          <div className="studio">
            <div className="tools bar">
              <strong>{p.kind}</strong>
              <input
                disabled={busy}
                aria-label="Nome do projeto"
                value={p.title}
                onChange={(e) => patch({ title: e.target.value })}
              />
              <input
                value={p.tags}
                disabled={busy}
                placeholder="Etiquetas"
                onChange={(e) => patch({ tags: e.target.value })}
              />
              <small>{saved}</small>
              <B disabled={busy} onClick={() => go(5)}>
                <ChartNoAxesCombined />
                Backtest
              </B>
            </div>
            <div className="panes">
              <div className="chat" style={{ width: width + "%" }}>
                <div className="tools bar">
                  <Bot />
                  <strong>Assistente NTSL</strong>
                  <small className="truncate">{st.model || "Sem modelo"}</small>
                </div>
                <div className="feed">
                  {!st.model && (
                    <B className="primary" onClick={() => go(3)}>
                      Conectar IA <ChevronRight />
                    </B>
                  )}
                  {!p.messages.length && (
                    <>
                      <h2 className="mt-6">
                        Descreva seu {p.kind.toLowerCase()}
                      </h2>
                      <p>
                        Inclua as regras, o ativo, o período gráfico e os
                        parâmetros desejados.
                      </p>
                      <div className="tools mt-4">
                        {templates.map((x) => (
                          <B
                            key={x}
                            onClick={() =>
                              A(
                                "Crie um " +
                                  p.kind.toLowerCase() +
                                  " com " +
                                  x +
                                  ". Pergunte o que falta definir.",
                              )
                            }
                          >
                            {x}
                          </B>
                        ))}
                      </div>
                    </>
                  )}
                  {p.messages.map((m: any, i: number) => (
                    <article
                      key={i}
                      className={m.role === "Você" ? "mine" : ""}
                    >
                      <em>{m.role}</em>
                      <div className="whitespace-pre-wrap mt-2">{m.text}</div>
                      {m.sources?.length > 0 && (
                        <details>
                          <summary>Referências consultadas</summary>
                          {m.sources.map((s: any) => (
                            <div key={s.id}>
                              {s.official ? (
                                <a
                                  target="_blank"
                                  rel="noreferrer"
                                  href={link(s.id)}
                                >
                                  {s.title} ↗
                                </a>
                              ) : (
                                s.title
                              )}
                            </div>
                          ))}
                        </details>
                      )}
                    </article>
                  ))}
                  {pending && (
                    <>
                      <article className="mine whitespace-pre-wrap">
                        {pending}
                      </article>
                      <p role="status">
                        Consultando a biblioteca e aguardando {st.provider}…
                      </p>
                    </>
                  )}
                  {failure && (
                    <article role="status">
                      <strong>O provedor não respondeu</strong>
                      <p>{failure}</p>
                      <p>
                        Seu texto foi mantido. Você pode reenviar ou trocar o
                        modelo em Configurações.
                      </p>
                    </article>
                  )}
                  <div ref={end} />
                </div>
                <div className="composer">
                  <textarea
                    disabled={busy}
                    value={draft}
                    onChange={(e) => A(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        send();
                      }
                    }}
                    placeholder={
                      log
                        ? "Cole o log do compilador do Profit…"
                        : "Envie sua instrução…"
                    }
                  />
                  <div className="tools justify-between">
                    <B
                      className={log ? "selected" : ""}
                      onClick={() => H(!log)}
                    >
                      <Terminal />
                      {log ? "Cancelar correção" : "Corrigir erro do Profit"}
                    </B>
                    <B
                      title="Enviar"
                      className="primary"
                      disabled={busy || !draft.trim()}
                      onClick={() => send()}
                    >
                      <Send />
                    </B>
                  </div>
                </div>
              </div>
              <div
                className="split"
                onPointerDown={(e) =>
                  e.currentTarget.setPointerCapture(e.pointerId)
                }
                onPointerMove={(e) => {
                  if (e.currentTarget.hasPointerCapture(e.pointerId)) {
                    const b =
                      e.currentTarget.parentElement!.getBoundingClientRect();
                    Z(
                      Math.max(
                        26,
                        Math.min(68, ((e.clientX - b.left) * 100) / b.width),
                      ),
                    );
                  }
                }}
              />
              <div className={"editor " + (full ? "full" : "")}>
                <div className="tools bar">
                  <FileCode2 />
                  <strong>NTSL · v{p.versions.length}</strong>
                  <B title="Versões" onClick={() => R(!history)}>
                    <History />
                    Versões
                  </B>
                  <B
                    title="Copiar código"
                    disabled={!p.code}
                    onClick={() =>
                      run(async () => {
                        await navigator.clipboard.writeText(p.code);
                        say("Código copiado");
                      })
                    }
                  >
                    <Copy />
                    Copiar
                  </B>
                  <B
                    title="Baixar código"
                    onClick={() => download(p.title + ".ntsl", p.code)}
                  >
                    <Download />
                  </B>
                  <B title="Tela cheia" onClick={() => U(!full)}>
                    <Maximize2 />
                  </B>
                  {diff !== null && (
                    <B onClick={() => V(null)}>Fechar comparação</B>
                  )}
                </div>
                {history && (
                  <div className="history">
                    {p.versions.map((a: any, i: number) => (
                      <div className="row" key={i}>
                        <div className="flex-1">
                          <strong>
                            v{i + 1} • {a.label}
                          </strong>
                          <small>
                            {a.date} · {a.status}
                          </small>
                          {(a.profitLog ||
                            a.status === "Compilado no Profit") && (
                            <B
                              disabled={busy}
                              onClick={() =>
                                patch({
                                  versions: p.versions.map(
                                    (x: any, j: number) =>
                                      j === i
                                        ? { ...x, forgotten: !a.forgotten }
                                        : x,
                                  ),
                                })
                              }
                            >
                              {a.forgotten
                                ? "Incluir na memória"
                                : "Retirar da memória"}
                            </B>
                          )}
                        </div>
                        <B
                          onClick={() => {
                            V(i);
                            R(false);
                          }}
                        >
                          <GitCompare />
                          Comparar
                        </B>
                        <B
                          disabled={busy}
                          onClick={() => {
                            patch({
                              code: a.code,
                              versions: [
                                ...p.versions,
                                ...(p.code && p.code !== v?.code
                                  ? [version(p.code, "Edição manual")]
                                  : []),
                                version(
                                  a.code,
                                  "Restaurada v" + (i + 1),
                                  a.errors,
                                ),
                              ],
                            });
                            R(false);
                            V(null);
                          }}
                        >
                          Restaurar
                        </B>
                      </div>
                    ))}
                    {!v && <p>Sem versões salvas.</p>}
                  </div>
                )}
                <div className="flex-1 min-h-0 relative">
                  <Code
                    busy={busy}
                    key={p.id}
                    original={
                      diff === null ? undefined : p.versions[diff]?.code
                    }
                    value={p.code}
                    change={(code: string) => {
                      if (!busy && code !== p.code) patch({ code });
                    }}
                  />
                  {!p.code && diff === null && (
                    <small className="hint">
                      O código aparecerá aqui. Você também pode digitar ou colar
                      NTSL.
                    </small>
                  )}
                </div>
                <div className="foot">
                  <div className="tools">
                    <B
                      disabled={busy || !p.code}
                      onClick={() =>
                        run(async () => {
                          const errors = await api("check", {
                            code: p.code,
                            kind: p.kind,
                          });
                          const nv = {
                            ...version(p.code, "Revisão local", errors),
                            fixOf: v?.profitLog
                              ? p.versions.length - 1
                              : v?.fixOf,
                            status: errors.length ? "Com avisos" : "Revisado",
                          };
                          patch({ versions: [...p.versions, nv] });
                        })
                      }
                    >
                      <SquarePen />
                      Revisar e salvar
                    </B>
                    <B
                      disabled={busy || !p.code}
                      onClick={() => {
                        if (
                          confirm(
                            "Esta versão compilou no Profit? Ela poderá ser consultada em outros projetos e enviada ao provedor ativo.",
                          )
                        )
                          patch({
                            versions: [
                              ...(v?.code === p.code
                                ? p.versions.slice(0, -1)
                                : p.versions),
                              {
                                ...(v?.code === p.code
                                  ? v
                                  : version(p.code, "Edição manual")),
                                fixOf: v?.profitLog
                                  ? p.versions.length - 1
                                  : v?.fixOf,
                                profitLog: undefined,
                                forgotten: false,
                                status: "Compilado no Profit",
                              },
                            ],
                          });
                      }}
                    >
                      <Check />
                      Confirmar compilação
                    </B>
                  </div>
                  <small>
                    {v && v.code === p.code ? v.status : "Rascunho"} · Compile e
                    teste no simulador do Profit.
                  </small>
                  {v?.code === p.code &&
                    v.errors?.map((x: string) => <p key={x}>{x}</p>)}
                </div>
              </div>
            </div>
          </div>
        )}
        {page === 5 && p && (
          <section>
            <h1>Backtest · {p.title}</h1>
            <a href="/ranking.html" target="_blank" rel="noreferrer">
              Comparar estratégias da biblioteca ↗
            </a>
            {p.kind === "Robô" && (
              <Simulator
                key={p.id}
                apply={(optimization: any) => {
                  const versions = [...p.versions];
                  if (versions.at(-1)?.code !== p.code)
                    versions.push(version(p.code, "Antes da otimização"));
                  versions.push(
                    version(
                      optimization.code,
                      "Walk-Forward · " + optimization.market,
                    ),
                  );
                  patch({ optimization, versions, code: optimization.code });
                  say(
                    "Versão otimizada salva. Execute o backtest para avaliar o código fixo.",
                  );
                }}
                locked={busy}
                project={p}
                api={api}
                save={(simulation: any) => {
                  patch({ simulation });
                  showSimulation(true);
                }}
              />
            )}
            <p>
              Também é possível importar um relatório de operações já
              executadas.
            </p>
            <div className="tools my-4">
              {fileButton("Importar CSV", ".csv", (f) => upload(f, "report"))}
              <B disabled={busy} onClick={() => go(4)}>
                Voltar ao editor
              </B>
              {p.report && p.simulation && (
                <B disabled={busy} onClick={() => showSimulation(!showLocal)}>
                  {showLocal
                    ? "Exibir relatório importado"
                    : "Exibir simulação local"}
                </B>
              )}
            </div>
            {report && (
              <>
                <h3>
                  {report.file} ·{" "}
                  {typeof report.version === "number"
                    ? "v" + report.version
                    : report.version}{" "}
                  {report.code !== p.code ? "• código atual diferente" : ""}
                </h3>
                {report.trades && <Trades report={report} />}
                <div className="stats">
                  {Object.entries(report.stats).map(([k, n]: any) => (
                    <article key={k}>
                      <p>{k}</p>
                      <h2>{n.toLocaleString("pt-BR")}</h2>
                    </article>
                  ))}
                </div>
                <article>
                  <h2>Resultado acumulado (R$)</h2>
                  <Chart curve={report.curve} />
                </article>
                {[report.days, report.hours].map((group, i) => (
                  <article key={i}>
                    <h3>Resultado por {i ? "hora" : "dia"} de abertura</h3>
                    <div className="tools">
                      {Object.entries(group).map(([k, n]: any) => (
                        <span key={k}>
                          {k} •{" "}
                          {n.toLocaleString("pt-BR", {
                            style: "currency",
                            currency: "BRL",
                          })}
                        </span>
                      ))}
                    </div>
                  </article>
                ))}
                <Analysis
                  key={
                    p.id +
                    report.file +
                    report.version +
                    (report.trades ? "local" : "import")
                  }
                  report={report}
                  api={api}
                  busy={busy}
                  run={run}
                  provider={st.provider}
                  save={(analysis: any) =>
                    patch({
                      [report === p.simulation ? "simulation" : "report"]: {
                        ...report,
                        analysis,
                      },
                    })
                  }
                />
              </>
            )}
          </section>
        )}
      </main>
      {msg && <div role="alert">{msg}</div>}
      {busy && <div className="loading" />}
    </div>
  );
}
