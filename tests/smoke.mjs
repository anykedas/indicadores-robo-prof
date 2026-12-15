import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage({ viewport: { width: 1380, height: 850 } });
const base = "http://localhost:3080";
const headers = { "x-studio": "1" };
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.setDefaultTimeout(15000);
const click = (name) =>
  page.getByRole("button", { name, exact: true }).first().click();
let id;
page.on("request", (r) => {
  if (r.url().endsWith("/api/projects") && r.method() === "POST")
    id = r.postDataJSON().id;
});
try {
  await page.goto(base);
  await page.getByText("NTSL 4.8").waitFor();
  if (process.env.SCREEN) await page.screenshot({ path: process.env.SCREEN });
  await click("Central NTSL");
  await page.getByPlaceholder(/Pesquisar função/).fill("Media");
  await page.getByText("Media", { exact: true }).first().click();
  await click("Visão geral");
  await click("Criar indicador");
  await page.locator(".monaco-editor").first().waitFor();
  await page.locator(".monaco-editor .view-lines").first().click();
  await page.keyboard.insertText("begin Plot(Close); end;");
  await click("Revisar e salvar");
  await page.getByText(/Revisado ·/).waitFor();
  await click("Versões");
  await click("Restaurar");
  await page.getByText("NTSL · v2").waitFor();
  await click("Backtest");
  await page
    .locator("input[type=file]")
    .first()
    .setInputFiles({
      name: "test.csv",
      mimeType: "text/csv",
      buffer: Buffer.from("Abertura;Res. Operação\n12/12/2025 10:12;25,00"),
    });
  await page.getByText("Resultado (R$)").waitFor();
  await page.getByText("Analisar com Gemini").waitFor();
  await page.waitForTimeout(500);
  const projects = await (
    await page.request.get(base + "/api/projects", { headers })
  ).json();
  assert.equal(
    projects.find((x) => x.id === id).report.stats["Resultado (R$)"],
    25,
  );
  assert.deepEqual(errors, []);
  console.log("Smoke OK");
} catch (e) {
  console.log(errors, (await page.locator("body").innerText()).slice(-650));
  throw e;
} finally {
  if (id) await page.request.delete(base + "/api/projects/" + id, { headers });
  await browser.close();
}
