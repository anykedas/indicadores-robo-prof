import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
const p = await browser.newPage();
const code = "input Periodo(8); begin if IsBought then ClosePosition else if Close > Media(Periodo,Close) then BuyAtMarket; end;";
let project = {id:"test",title:"Teste de otimização",kind:"Robô",messages:[],versions:[],code};
try {
  await p.route("**/api/projects", route => {
    if (route.request().method()==="POST") project=route.request().postDataJSON();
    return route.fulfill({json:[project]});
  });
  await p.goto("http://localhost:3080");
  await p.getByText(project.title,{exact:true}).click();
  const click=name=>p.getByRole("button",{name,exact:true}).first().click();
  await click("Backtest");
  await click("Detectar parâmetros");
  await p.getByLabel(/Periodo · original/).fill("6,10");
  await click("Otimizar robô");
  await p.getByText(/Trajetórias com prejuízo/).waitFor();
  const saved=p.waitForResponse(r=>r.url().endsWith("/api/projects")&&r.request().method()==="POST");
  await click("Salvar como nova versão");
  await saved;
  assert.equal(project.versions[0].code,code);
  assert.equal(project.versions[1].code,project.optimization.code);
  assert.equal(project.optimization.steps.length,3);
  assert.match(project.code,/Periodo\((6|10)\)/);
  console.log("Walk-Forward, Monte Carlo e nova versão OK");
} finally {
  await browser.close();
}
