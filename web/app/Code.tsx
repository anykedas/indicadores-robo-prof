"use client";
import Editor, { DiffEditor, loader } from "@monaco-editor/react";
loader.config({ paths: { vs: "/vs" } });
function setup(m: any) {
  if (m.languages.getLanguages().some((l: any) => l.id === "ntsl")) return;
  m.languages.register({ id: "ntsl" });
  m.languages.setMonarchTokensProvider("ntsl", {
    ignoreCase: true,
    tokenizer: {
      root: [
        [/\/\/.*$/, "comment"],
        [/\{[^}]*\}/, "comment"],
        [/"[^"]*"/, "string"],
        [
          /\b(input|var|begin|end|if|then|else|and|or|not|true|false|for|to|do|while|function|const)\b/,
          "keyword",
        ],
        [/\b(float|integer|boolean|serie|string)\b/, "type"],
        [/[a-z_]\w*(?=\s*\()/, "type"],
        [/\d+(\.\d+)?/, "number"],
      ],
    },
  });
}
export default function Code({ original, value, change, busy }: any) {
  const opts = {
    minimap: { enabled: false },
    fontSize: 14,
    lineHeight: 23,
    automaticLayout: true,
    scrollBeyondLastLine: false,
  };
  return original !== undefined ? (
    <DiffEditor
      beforeMount={setup}
      theme="vs-dark"
      language="ntsl"
      original={original}
      modified={value}
      options={{ ...opts, readOnly: true }}
    />
  ) : (
    <Editor
      beforeMount={setup}
      language="ntsl"
      theme="vs-dark"
      value={value}
      onChange={(v) => change(v || "")}
      options={{ ...opts, readOnly: busy }}
    />
  );
}
