import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
const p = await browser.newPage();
p.setDefaultTimeout(10000);
const click = (name) =>
  p.getByRole("button", { name, exact: true }).first().click();
let project = {
  id: "demo",
  kind: "Robô",
  title: "Teste SMA",
  tags: "",
  code: "begin if CurrentBar = 0 then BuyAtMarket; if IsBought then ClosePosition; end;",
  messages: [],
  versions: [],
};
try {
  await p.route("**/api/projects", (r) => {
    if (r.request().method() === "POST") project = r.request().postDataJSON();
    return r.fulfill({ json: [project] });
  });
  await p.goto("http://localhost:3080");
  await p.getByText("Teste SMA", { exact: true }).click();
  await click("Backtest");
  await click("Executar backtest");
  await p.getByText(/Simulação aproximada/).waitFor();
  assert.equal(project.simulation.bars, 9601);
  await p.locator("select").selectOption("CSV");
  await p
    .locator("input[type=file]")
    .first()
    .setInputFiles({
      name: "candles.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        "Data;Hora;Abertura;Máxima;Mínima;Fechamento\n01/01/2025;09:00;10;11;9;10\n01/01/2025;09:05;18;20;18;20\n01/01/2025;09:10;28;30;28;30",
      ),
    });
  await click("Executar backtest");
  await p.getByText(/Simulação aproximada • 3 candles/).waitFor();
  await p
    .locator("input[type=file]")
    .last()
    .setInputFiles({
      name: "trades.csv",
      mimeType: "text/csv",
      buffer: Buffer.from("Abertura;Res. Operação\n12/12/2025 10:12;25,00"),
    });
  await click("Exibir simulação local");
  assert.equal(project.simulation.trades[0].net, 1);
  assert.equal(project.report.stats["Resultado (R$)"], 25);
  let attempts=0;
  await p.route("**/api/analysis", async route=>{
    const req=route.request().postDataJSON();
    assert.equal(req.stats["Resultado (R$)"],1);
    assert(!("code" in req));
    if(++attempts===1)return route.fulfill({status:503,json:{detail:"Servidor em manutenção"}});
    return route.fulfill({json:{provider:"Teste",model:"mock",message:"Resultado de teste ok"}});
  });
  await click("Analisar com IA");
  await p.getByText(/Servidor em manutenção/).waitFor();
  await click("Tentar novamente");
  await p.getByText("Resultado de teste ok").waitFor();
  await p.waitForFunction(()=>document.body.innerText.includes("Resultado de teste ok"));
  await click("Exibir relatório importado");
  assert.equal(await p.getByText("Resultado de teste ok").count(),0);
  await click("Exibir simulação local");
  await p.getByText("Resultado de teste ok").waitFor();
  await p.goto("http://localhost:3080/ranking.html");
  assert.equal(await p.locator("tbody tr").count(),7);
  await p.locator("#scope").selectOption("all");
  assert.equal(await p.locator("tbody tr").count(),240);
  await p.locator("#market").selectOption("WIN5");
  assert.equal(await p.locator("tbody tr").count(),60);
  console.log("Backtest OK");
} finally {
  await browser.close();
}
