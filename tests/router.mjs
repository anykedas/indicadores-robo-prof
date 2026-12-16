import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({channel:"chrome"});
try {
  const p = await browser.newPage();
  await p.route("**/api/config", route => route.fulfill({status:400,json:{detail:"Teste local"}}));
  await p.goto("http://localhost:3080");
  await p.getByText("Configurações",{exact:true}).first().click();
  const provider = p.locator("select").filter({hasText:"9Router"});
  await provider.selectOption("9Router");
  await p.getByPlaceholder(/20128/).fill("192.168.1.52");
  const save = p.getByRole("button",{name:"Salvar e conectar"});
  assert.ok(await save.isEnabled());
  const [request] = await Promise.all([p.waitForRequest("**/api/config"),save.click()]);
  assert.deepEqual(request.postDataJSON(),{provider:"9Router",key:"",base:"192.168.1.52"});
  await provider.selectOption("OpenAI compatível");
  await p.getByPlaceholder("https://servidor/v1").fill("http://192.168.1.52:20128/v1");
  assert.ok(await save.isEnabled());
  console.log("Conexão sem chave habilitada no Chrome");
} finally {
  await browser.close();
}
