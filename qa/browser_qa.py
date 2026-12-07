from playwright.sync_api import sync_playwright
from pathlib import Path
import json, re
ROOT="http://127.0.0.1:8765"
paths=["/","/leistungen/social-media-content-branding/","/leistungen/webentwicklung-cms/","/leistungen/digital-marketing-seo-geo/","/leistungen/datenanalyse-finance-business-intelligence/","/leistungen/geschaeftsprozessautomatisierung-ki/","/leistungen/individuelle-software-unternehmensanwendungen/"]+[f"/demo-projekte/{s}/{tail}" for s in ["website-cms","digital-marketing","finance-operations-hub"] for tail in ["","dokumentation/"]]+[f"/fallstudien/{s}/" for s in ["echtzeit-marktdaten","ereignisverarbeitung","verteilte-datenanalyse","blockchain-datenanalyse","digitale-unternehmenspraesenz","branchen-webentwicklung"]]+["/live-demos/finance/","/live-demos/marketing/D14/","/anfrage-erhalten/"]
out=Path("qa-evidence");out.mkdir(exist_ok=True)
results=[];errors=[]
def check(label, fn):
 try:
  fn();results.append({"test":label,"ok":True});print("PASS",label,flush=True)
 except Exception as e:
  results.append({"test":label,"ok":False,"error":str(e)[:1000]});print("FAIL",label,str(e)[:500],flush=True)
def require(b, msg):
 assert b,msg
with sync_playwright() as p:
 browser=p.chromium.launch(args=["--no-sandbox"])
 for width,height in [(1440,900),(390,844)]:
  page=browser.new_page(viewport={"width":width,"height":height})
  page.on("pageerror",lambda error: errors.append(str(error)))
  for ix,path in enumerate(paths):
   def view():
    response=page.goto(ROOT+path,wait_until="load")
    require(response and response.ok,"HTTP response failed")
    require(page.locator("h1").count()>=1,"Missing h1")
    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"),"Page horizontal overflow: "+str(page.evaluate("document.documentElement.scrollWidth")))
    require(page.locator("img").evaluate_all("(imgs)=>imgs.every(i=>i.loading==='lazy' || (i.complete && i.naturalWidth>0))"),"Broken non-lazy image")
    if ix in [0,2,12,19,20]:
     page.screenshot(path=str(out/f"{width}-{ix}.png"),full_page=True)
   check(f"{width}px {path}",view)
  page.close()
 page=browser.new_page(viewport={"width":390,"height":844})
 page.on("pageerror",lambda error: errors.append(str(error)))
 def nav():
  page.goto(ROOT+"/")
  page.locator(".menu").click()
  require(page.locator(".menu").get_attribute("aria-expanded")=="true","Menu did not open")
  page.locator(".navlinks a[href='#leistungen']").click()
  require(page.locator(".menu").get_attribute("aria-expanded")=="false","Menu did not close")
 check("Mobile navigation",nav)
 def form():
  page.goto(ROOT+"/#kontakt")
  require(page.locator("#service option").count()==7,"Wrong number of service options")
  names=page.locator("#leistungen .service h3").all_text_contents()
  require(page.locator("#service option").all_text_contents()[:6]==names,"Service labels differ")
  require(not page.locator("#inquiry").evaluate("(f)=>f.checkValidity()"),"Blank form valid")
  page.locator("#email").fill("invalid")
  require(not page.locator("#email").evaluate("(e)=>e.checkValidity()"),"Invalid email accepted")
  page.locator("#email").fill("qa@example.invalid")
  page.locator("#brief").fill("Synthetic QA only")
  require(page.locator("#inquiry").evaluate("(f)=>f.checkValidity()"),"Valid fields rejected")
  # Never submit a live inquiry.
  page.locator("#inquiry").evaluate("(f)=>f.reset()")
  page.goto(ROOT+"/#datenschutz")
  require(page.locator("#datenschutz").get_attribute("open") is not None,"Privacy details did not open")
 check("Form validation and privacy link (no submit)",form)
 def docs():
  for slug in ["website-cms","digital-marketing","finance-operations-hub"]:
   page.goto(ROOT+f"/demo-projekte/{slug}/dokumentation/")
   n=page.locator("#criteria-table tbody tr").count()
   require(n in [75,77,84],"Unexpected matrix length")
   page.locator("#criteria-search").fill("no-matching-qa-string")
   require(page.locator("#criteria-table tbody tr:visible").count()==0,"Filter failed")
   page.locator("#criteria-search").fill("")
   require(page.locator("#criteria-table tbody tr:visible").count()==n,"Reset filter failed")
 check("All three documentation filters",docs)
 def finance():
  page.goto(ROOT+"/live-demos/finance/")
  for i in range(6):
   page.locator(f"#list button[data-i='{i}']").click()
   page.select_option("#role","SACH")
   page.locator("#import").click()
   if i==0:
    page.locator("#declared").fill("1.00")
    page.locator("#validate").click()
    require("blockiert" in page.locator("#message").inner_text(),"Incorrect gross accepted")
    page.locator("#declared").fill("1081.00")
   page.locator("#validate").click()
   require("Validiert" in page.locator("#stage").inner_text(),"Validation failed")
   if i==0:
    page.locator("#approve").click()
    require("abgewiesen" in page.locator("#message").inner_text(),"Wrong role accepted")
   page.select_option("#role","FIN")
   page.locator("#approve").click()
   page.locator("#ack").click()
   require("ACK akzeptiert" in page.locator("#stage").inner_text(),"ACK failed")
  page.locator("#dup").click()
  require("Duplikat erkannt" in page.locator("#message").inner_text(),"Duplicate check failed")
  page.locator("#bank").click()
  t=page.locator("#cards").inner_text()
  require("1’445.96" in t and "87.41" in t and "47’936.40" in t,"Wrong financial control totals: "+t)
  for scenario in ["unresolved","difference"]:
   page.select_option("#scenario",scenario)
   page.locator("#close").click()
   require("blockiert" in page.locator("#message").inner_text(),"Unsafe closure")
  page.select_option("#scenario","clean")
  page.locator("#close").click()
  require(page.locator("#close").is_disabled(),"Closure not locked")
  page.locator("#reset").click()
  require(page.locator("#import").is_enabled(),"Reset failed")
 check("Finance six cases, wrong gross, role, duplicate, bank, closing and reset",finance)
 def marketing():
  page.goto(ROOT+"/live-demos/marketing/D14/")
  metric=page.locator("[data-metric='rides']")
  require(metric.get_attribute("data-value")=="668","Unexpected original total")
  page.select_option("#channel","google")
  require(metric.get_attribute("data-value")!="668","Channel filter failed")
  page.select_option("#from","2027-05")
  page.select_option("#to","2027-05")
  require(page.locator("#from").input_value()=="2027-05","Date filter failed")
  with page.expect_download() as d: page.locator("#export").click()
  require(d.value.suggested_filename.endswith(".csv"),"No CSV")
  page.locator("#reset").click()
  require(metric.get_attribute("data-value")=="668","Reset failed")
 check("Marketing filter, export and reset",marketing)
 browser.close()
check("No uncaught JavaScript errors",lambda:require(not errors,str(errors[:10])))
(out/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
print("QA_SUMMARY",sum(x["ok"] for x in results),"/",len(results),flush=True)
assert all(x["ok"] for x in results)
