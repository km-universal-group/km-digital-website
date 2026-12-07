from pathlib import Path
from collections import Counter
import json, re, posixpath, urllib.request, zipfile, tempfile, subprocess
from urllib.parse import urlsplit, urlunsplit
from bs4 import BeautifulSoup, NavigableString, Comment, Doctype
import ctranslate2
import sentencepiece as spm

ROOT=Path(".")
MANIFEST=["index.html","anfrage-erhalten/index.html"]
MANIFEST += [f"leistungen/{s}/index.html" for s in ["social-media-content-branding","webentwicklung-cms","digital-marketing-seo-geo","datenanalyse-finance-business-intelligence","geschaeftsprozessautomatisierung-ki","individuelle-software-unternehmensanwendungen"]]
MANIFEST += [f"demo-projekte/{s}/{d}index.html" for s in ["website-cms","digital-marketing","finance-operations-hub"] for d in ["","dokumentation/"]]
MANIFEST += [f"fallstudien/{s}/index.html" for s in ["echtzeit-marktdaten","ereignisverarbeitung","verteilte-datenanalyse","blockchain-datenanalyse","digitale-unternehmenspraesenz","branchen-webentwicklung"]]
MANIFEST += ["live-demos/finance/index.html","live-demos/marketing/D14/index.html"]
DEMO_JS=json.loads((ROOT/"i18n/demo_strings.json").read_text())
overrides=json.loads((ROOT/"i18n/overrides.json").read_text())
overrides.update(json.loads((ROOT/"i18n/extra_overrides.json").read_text()))
cache=dict(overrides)
manual={"index.html","anfrage-erhalten/index.html"}
base="https://km-digital.ch"
fallbacks=set()
def url_for(path):
    return "/"+path.removesuffix("index.html")
def translate_needed(s):
    return bool(re.search(r"[A-Za-zÄÖÜäöüß]{2,}",s)) and not re.fullmatch(r"(?:(?:[A-Z]{1,8}[- ]?)?\d+(?:[./:–’-]\d+)*|[A-Z][A-Z0-9_. /-]*|https?://\S+|[\w.+-]+@[\w.-]+\.\w+)",s)
def pieces(s):
    if len(s.split())<=90:return [s]
    return [p for p in re.split(r"(?<=[.!?;])\s+(?=[A-ZÄÖÜ«])",s) if p]
def all_nodes(soup):
    for node in list(soup.find_all(string=True)):
        if isinstance(node,(Comment,Doctype)) or node.parent.name in ("script","style","svg","code","pre"): continue
        value=str(node).strip()
        if value:yield node,None,value
    for tag in soup.find_all(True):
        for key in ["aria-label","alt","placeholder","title"]:
            value=tag.get(key)
            if isinstance(value,str) and value.strip():yield tag,key,value.strip()
        if tag.name=="meta" and (tag.get("name")=="description" or tag.get("property") in ["og:title","og:description"]):
            value=tag.get("content")
            if value:yield tag,"content",value
def core_number(s):
    # Compare digits and technical identifiers without treating apostrophe/decimal formatting as a change.
    return Counter(re.findall(r"\d+", re.sub(r"(?<=\d)[’',.](?=\d)","",s)))
def protected_ids(s):
    return Counter(re.findall(r"\b(?:AK-\d+|[CDNQZ]\d{1,3}|RC\d+|V\d+)\b",s))
def load_model(tmp):
    index_url="https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json"
    with urllib.request.urlopen(index_url,timeout=30) as response: index=json.load(response)
    candidates=[p for p in index if p.get("from_code")=="de" and p.get("to_code")=="en"]
    assert candidates,"German to English model not available"
    url=candidates[-1]["links"][0]
    archive=Path(tmp)/"model.argosmodel"
    print("Downloading translation model",url,flush=True)
    for model_url in [url,"https://data.argosopentech.com/argospm/v1/translate-de_en-1_3.argosmodel","https://data.argosopentech.com/argospm/v1/translate-de_en-1_0.argosmodel"]:
        try:
            urllib.request.urlretrieve(model_url,archive)
            if zipfile.is_zipfile(archive):break
        except Exception as exc:
            print("Model mirror unavailable:",str(exc),flush=True)
    else:raise RuntimeError("No accessible official model mirror")
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():
            assert not Path(n).is_absolute() and ".." not in Path(n).parts
        z.extractall(Path(tmp)/"model")
    models=list((Path(tmp)/"model").rglob("model.bin"))
    assert len(models)==1,models
    tok=list((Path(tmp)/"model").rglob("sentencepiece.model"))
    assert len(tok)==1,tok
    tr=ctranslate2.Translator(str(models[0].parent),device="cpu",compute_type="int8",intra_threads=2,inter_threads=1)
    sp=spm.SentencePieceProcessor(model_file=str(tok[0]))
    return tr,sp
def model_batch(values,tr,sp):
    output={}
    ordered=sorted(set(values))
    for i in range(0,len(ordered),128):
        block=ordered[i:i+128]
        tokens=[sp.encode(x,out_type=str) for x in block]
        outs=tr.translate_batch(tokens,beam_size=2,max_batch_size=1500,batch_type="tokens",max_input_length=768,max_decoding_length=768)
        for src,result in zip(block,outs):
            dst=sp.decode(result.hypotheses[0]).strip()
            output[src]=dst
        print("Translated segments",min(i+128,len(ordered)),"/",len(ordered),flush=True)
    return output
def safe_result(src,dst):
    return bool(dst) and core_number(src)==core_number(dst) and protected_ids(src)==protected_ids(dst)
def guard_translate(src,dst,tr,sp):
    if safe_result(src,dst):return dst
    # Re-translate only non-numerical fragments when the model changes a reference or amount.
    parts=re.split(r"(\b(?:AK-\d+|[CDNQZ]\d{1,3}|RC\d+|V\d+)\b|\d+(?:[’'.,/:–-]\d+)*)",src)
    work=[x.strip() for i,x in enumerate(parts) if i%2==0 and translate_needed(x.strip())]
    translated=model_batch(work,tr,sp) if work else {}
    result=[]
    for i,x in enumerate(parts):
        if i%2 or not x.strip():result.append(x);continue
        y=translated.get(x.strip(),x.strip())
        if not safe_result(x.strip(),y):y=x.strip()
        result.append(x[:len(x)-len(x.lstrip())]+y+x[len(x.rstrip()):])
    joined="".join(result)
    if safe_result(src,joined) and joined!=src:return joined
    fallbacks.add(src)
    return src
def to_en(src):
    return cache.get(src,src)
def add_switch(soup,path,lang):
    de=url_for(path); en="/en"+de
    if not soup.select_one(".language-switch"):
        header=soup.select_one("header .nav,header .head") or soup.header
        assert header is not None,path
        sw=soup.new_tag("div",attrs={"class":"language-switch","aria-label":"Language" if lang=="en" else "Sprache"})
        for code,target in [("DE",de),("EN",en)]:
            selected=code.lower()==lang
            tag=soup.new_tag("span" if selected else "a",attrs={"lang":code.lower()})
            tag.string=code
            if selected:tag["aria-current"]="page"
            else:
                tag["href"]=target;tag["hreflang"]=code.lower();tag["data-lang-switch"]=""
            sw.append(tag)
        header.append(sw)
        link=soup.new_tag("link",rel="stylesheet",href="/i18n/switch.css");soup.head.append(link)
        script=soup.new_tag("script");script.string="document.querySelectorAll('[data-lang-switch]').forEach(a=>a.addEventListener('click',()=>{a.href=a.href.split('#')[0]+location.hash}));";soup.body.append(script)
    for node in list(soup.select('link[rel="alternate"][hreflang]')):node.decompose()
    for code,target in [("de-CH",de),("en",en)]:
        soup.head.append(soup.new_tag("link",rel="alternate",hreflang=code,href=base+target))
    if lang=="en":
        soup.html["lang"]="en"
        for node in soup.select('link[rel="canonical"]'):node["href"]=base+en
        for node in soup.select('meta[property="og:url"]'):node["content"]=base+en
def rewrite_links(soup,path):
    for tag in soup.find_all(True):
        if tag.find_parent(class_="language-switch") or tag.get("data-lang-switch") is not None:continue
        if tag.name=="link" and ("canonical" in tag.get("rel",[]) or "alternate" in tag.get("rel",[])):continue
        for key in ("href","src","action"):
            raw=tag.get(key)
            if not isinstance(raw,str) or raw.startswith(("#","data:","mailto:","tel:","javascript:","//")):continue
            u=urlsplit(raw)
            if u.scheme or u.netloc:
                if u.netloc!="km-digital.ch":continue
            if not u.path:continue
            if u.path.startswith("/en/"):continue
            original=posixpath.normpath(u.path.lstrip("/") if u.path.startswith("/") else posixpath.join(posixpath.dirname(path),u.path))
            if original==".":original=""
            candidate=original if original.endswith(".html") else (original+"/" if original else "")+"index.html"
            if candidate in MANIFEST:
                new="/en"+url_for(candidate)
            elif original in DEMO_JS:
                new="/en/"+original
            else:
                new="/"+original
            tag[key]=urlunsplit(("","",new,u.query,u.fragment))
def localize_script(soup):
    for tag in soup.find_all("script"):
        if not tag.string:continue
        text=str(tag.string)
        text=text.replace(" Kriterien sichtbar"," criteria visible").replace("Menü öffnen","Open menu").replace("Menü schliessen","Close menu")
        tag.string=text
def write(path,soup):
    dest=ROOT/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(str(soup),encoding="utf-8")
def assert_structure(de,en,path):
    assert en.html.get("lang")=="en",path
    assert len(de.select("h1"))==len(en.select("h1")),path
    for selector in ("#criteria-table tbody tr","form","input","select","textarea","[id]"):
        if selector=="[id]":
            # Only the temporary homepage status message may be removed.
            assert {x["id"] for x in de.select(selector)} <= {x["id"] for x in en.select(selector)},(path,selector)
        else:assert len(de.select(selector))==len(en.select(selector)),(path,selector)
    assert [(t.get("name"),t.get("type"),t.get("required")) for t in de.select("form input,form select,form textarea")]==[(t.get("name"),t.get("type"),t.get("required")) for t in en.select("form input,form select,form textarea")],path
    assert en.select_one(".language-switch"),path

soups={p:BeautifulSoup((ROOT/p).read_text(encoding="utf-8"),"html.parser") for p in MANIFEST}
required=set()
for path,soup in soups.items():
    if path in manual:continue
    for node,attr,value in all_nodes(soup):
        if value not in cache and translate_needed(value):required.add(value)
print("Unique text units requiring offline translation:",len(required),flush=True)
with tempfile.TemporaryDirectory() as tmp:
    tr,sp=load_model(tmp)
    segments={p for s in required for p in pieces(s) if p not in cache and translate_needed(p)}
    raw=model_batch(segments,tr,sp)
    for src in segments:
        cache[src]=guard_translate(src,raw[src],tr,sp)
    for src in required:
        if src not in cache:cache[src]=" ".join(cache.get(p,p) for p in pieces(src))
for path,soup in soups.items():
    if path in manual:
        en=BeautifulSoup((ROOT/"en"/path).read_text(encoding="utf-8"),"html.parser")
        preview=en.select_one("#english-preview")
        if preview:preview.decompose()
    else:
        en=BeautifulSoup(str(soup),"html.parser")
        for node,attr,value in list(all_nodes(en)):
            translated=to_en(value)
            if attr:node[attr]=translated
            elif value!=translated:
                original=str(node);node.replace_with(original[:len(original)-len(original.lstrip())]+translated+original[len(original.rstrip()):])
        # Explicitly label the original source materials and external demo as such.
        for link in en.select('a[href*="onrender.com"]'):
            if "German" not in link.get_text():
                link.append(" (German-language original)")
        localize_script(en)
        note=en.new_tag("p",attrs={"style":"font-size:12px;color:#526661;max-width:1150px;margin:12px auto;padding:0 16px"})
        note.string="English translation of the German original. The German project requirements, test evidence and legal notice remain the source of record. Original screenshots and source downloads may be in German."
        if en.main:en.main.append(note)
    add_switch(soup,path,"de")
    add_switch(en,path,"en")
    rewrite_links(en,path)
    assert_structure(soup,en,path)
    write(path,soup);write("en/"+path,en)
    print("English page",path,flush=True)
for path,replacements in DEMO_JS.items():
    original=(ROOT/path).read_text(encoding="utf-8")
    result=original
    for src,dst in sorted(replacements.items(),key=lambda pair:-len(pair[0])):
        result=result.replace(src,dst)
    dest=ROOT/"en"/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(result,encoding="utf-8")
    subprocess.run(["node","--check",str(dest)],check=True)
# Check every localized internal link and every English content path.
for path in MANIFEST:
    en=BeautifulSoup((ROOT/"en"/path).read_text(encoding="utf-8"),"html.parser")
    for tag in en.find_all(True):
        for attr in ("href","src","action"):
            value=tag.get(attr)
            if not isinstance(value,str) or not value.startswith("/") or value.startswith("//"):continue
            p=urlsplit(value).path.lstrip("/")
            target=ROOT/p
            if target.is_dir():target=target/"index.html"
            assert target.is_file(),(path,value)
    # Every table retains its source rows.
    de=soups[path]
    assert len(de.select("tbody tr"))==len(en.select("tbody tr")),path
sitemap=ROOT/"sitemap.xml"
import xml.etree.ElementTree as ET
ns="http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("",ns)
tree=ET.parse(sitemap);root=tree.getroot()
originals=[e.text for e in root.findall(f"{{{ns}}}url/{{{ns}}}loc") if e.text and not e.text.startswith(base+"/en/")]
existing={e.text for e in root.findall(f"{{{ns}}}url/{{{ns}}}loc")}
for u in originals:
    loc=base+"/en"+u[len(base):]
    if loc not in existing:
        entry=ET.SubElement(root,f"{{{ns}}}url");ET.SubElement(entry,f"{{{ns}}}loc").text=loc
tree.write(sitemap,encoding="utf-8",xml_declaration=True)
print("TRANSLATION_QA",json.dumps({"english_pages":len(MANIFEST),"source_text_units":len(required),"fallback_count":len(fallbacks),"unchanged_numeric_fallbacks":sorted(fallbacks)[:20]},ensure_ascii=False),flush=True)
