import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage();
page.setDefaultTimeout(12000);
const base = "http://localhost:3080";
const headers = { "x-studio": "1" };
let id;
const click = (name) =>
  page.getByRole("button", { name, exact: true }).first().click();
page.on("dialog", (d) => d.accept());
page.on("request", (r) => {
  if (r.url().endsWith("/api/projects") && r.method() === "POST")
    id = r.postDataJSON().id;
});
await page.route("**/api/chat", (r) =>
  r.fulfill({
    json: {
      message: "correção simulada",
      code: "begin Plot(Close); end;",
      errors: [],
      sources: [],
    },
  }),
);
try {
  await page.goto(base);
  await page.getByText("NTSL 4.8").waitFor();
  await click("Configurações");
  const selector = page.locator("select").first();
  await selector.selectOption("LM Studio");
  await page.locator("input[placeholder*=http]").waitFor();
  await selector.selectOption("OpenRouter");
  await click("Visão geral");
  await click("Criar indicador");
  await page.locator(".monaco-editor .view-lines").first().click();
  await page.keyboard.insertText("begin ficticia(); end;");
  await click("Corrigir erro do Profit");
  await page
    .locator(".composer textarea")
    .fill("Parser: ficticia desconhecida teste_unico");
  await page.getByTitle("Enviar").click();
  await page.getByText("NTSL · v2").waitFor();
  const memories = async () =>
    (
      await (await page.request.get(base + "/api/library", { headers })).json()
    ).memory.filter((m) => m.id.startsWith(id + ":"));
  await page.waitForTimeout(400);
  assert.deepEqual(
    (await memories()).map((m) => m.state),
    ["Erro observado"],
  );
  await click("Confirmar compilação");
  await page.waitForTimeout(500);
  assert.equal((await memories())[1].state, "Correção confirmada");
  await click("Central NTSL");
  await page.getByText(/robôs · .*indicadores · licença/).waitFor();
  await page.getByPlaceholder("Pesquisar exemplos ou funções").fill("macd");
  await page.waitForTimeout(600);
  await page
    .locator("summary")
    .filter({ hasText: /Indicador · .*macd/i })
    .first()
    .click();
  await page.getByText("Ver fonte no GitHub ↗").first().waitFor();
  console.log("Memory OK");
} finally {
  if (id) await page.request.delete(base + "/api/projects/" + id, { headers });
  await browser.close();
}
