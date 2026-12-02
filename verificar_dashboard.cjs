// Execute: node verificar_dashboard.cjs resultados/dashboard.html
// Usa Playwright já disponível no ambiente ou instalado separadamente para auditoria.
const fs = require('fs');
const path = require('path');
const assert = require('assert');
let playwright;
try { playwright = require('playwright'); }
catch { const root = path.join(process.env.LOCALAPPDATA, 'npm-cache', '_npx');
  for (const entry of fs.readdirSync(root)) { try { playwright = require(path.join(root, entry, 'node_modules', 'playwright')); break; } catch {} }
}
(async()=>{
 const browser=await playwright.chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const page=await browser.newPage(); const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('https://**/*',r=>r.abort());
 await page.goto(require('url').pathToFileURL(path.resolve(process.argv[2]||'resultados/dashboard.html')).href);
 const result=await page.evaluate(()=>{
  const assert=(x,m)=>{if(!x)throw Error(m);};
  const all=DADOS.clientes;assert(all.length>150,'base maior que 150');
  $('escopo').value='todos';$('escopo').dispatchEvent(new Event('input'));
  const primeira=$('registros').rows[0].cells[0].textContent;
  $('proxima').click();assert($('registros').rows[0].cells[0].textContent!==primeira,'paginacao avanca');
  $('anterior').click();assert($('registros').rows[0].cells[0].textContent===primeira,'paginacao retorna');
  $('busca').value=all[all.length-1].customerID;$('busca').dispatchEvent(new Event('input'));
  assert($('registros').rows.length===1,'busca após primeiros 150');
  $('busca').value='ID-QUE-NAO-EXISTE';$('busca').dispatchEvent(new Event('input'));
  assert($('registros').rows.length===0&&$('contagem').textContent.includes('Nenhum'),'busca vazia');
  $('busca').value='';$('escopo').value='ativos';$('risco').value='Alto';$('contrato').value='Month-to-month';$('internet').value='Fiber optic';$('busca').dispatchEvent(new Event('input'));
  const esperado=all.filter(c=>c.Churn==='No'&&c.faixa_risco==='Alto'&&c.Contract==='Month-to-month'&&c.InternetService==='Fiber optic').length;
  assert($('contagem').textContent.startsWith(String(esperado)),'filtros combinados');
  ['risco','contrato','internet'].forEach(id=>$(id).value='');$('busca').dispatchEvent(new Event('input'));
  $('registros').querySelector('button').click();
  assert($('registros').querySelector('button').textContent.includes('registrada'),'status local');
  return {registros:all.length,filtros_combinados:esperado,primeiro:$('registros').rows[0].cells[0].textContent};
 });
 await page.reload();assert((await page.locator('#registros button').first().textContent()).includes('registrada'));
 await page.locator('#limpar').click();assert(!(await page.locator('#registros button').first().textContent()).includes('registrada'));
 await page.setViewportSize({width:390,height:844});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout responsivo');await page.screenshot({path:'docs/dashboard-mobile.png',fullPage:true});
 assert.deepStrictEqual(errors,[]);console.log(JSON.stringify({status:'OK',offline:true,persistencia:true,limpeza:true,errors,...result},null,2));await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
