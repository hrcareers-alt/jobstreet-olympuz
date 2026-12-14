#!/usr/bin/env python3
"""Olympuz JobStreet inbox batch. Does not print secrets or contact fields."""
import base64, json, os, re, subprocess, time, traceback
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import sys
sys.path.insert(0, "/tmp/olympuz-work")
from cdp import CDP, page_ws

from google.oauth2 import service_account
from googleapiclient.discovery import build

MANILA = ZoneInfo("Asia/Manila")
RUN_DATE = datetime.now(MANILA)
DATE_CELL = RUN_DATE.strftime("%m/%d/%Y")  # 12/10/2026
END_Y, END_M = RUN_DATE.year, RUN_DATE.month  # current job end month
PENDING = Path("/agent/repos/jobstreet-olympuz/olympuz-resume/inbox/pending")
PENDING.mkdir(parents=True, exist_ok=True)
WORK = Path("/tmp/olympuz-work")
SHEET_ID = "12B9N-5AGpWBT8R1ePXBZIwnFmBC7MadIPo5NESUbAuw"
RANGE = "'JS Sheet'!A:O"

START_TIME = datetime.now(MANILA)
stats = {
    "detected": 0,
    "downloaded": 0,
    "extracted": 0,
    "incomplete": 0,
    "failed_downloads": 0,
    "failed_extractions": 0,
    "uploaded": 0,
    "upload_failures": 0,
    "shortlisted": 0,
    "unable_shortlist": 0,
    "with_resumes": 0,
    "without_resumes": 0,
    "using_resume": 0,
    "using_profile": 0,
    "insufficient": 0,
    "pending_retry": 0,
    "errors": [],
    "ocr": 0,
    "edu": {},
    "both_na": 0,
    "one_na": 0,
    "birth": 0,
}
processed_ids = set()

MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
    "august": 8, "aug": 8, "september": 9, "sept": 9, "sep": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
}
MON_RE = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"

BPO_BRANDS = [
    "concentrix", "convergys", "teleperformance", "alorica", "taskus", "telus",
    "sitel", "sykes", "foundever", "sitel group", "ttec", "teletech", "iqor",
    "isupport", "inspiro", "genpact", "accenture", "cognizant", "wipro", "infosys",
    "tata consultancy", "tcs", "hcl", "capgemini", "exl", "sutherland", "transcom",
    "vxi", "everise", "tdcx", "results cx", "resultscx", "qualfon", "conduent",
    "firstsource", "hinduja", "hgs", "spi global", "straive", "eclerx", "infinit-o",
    "infinito", "optum", "vertere", "movate", "startek", "acquire bpo", "acquire",
    "probe cx", "sixeleven", "afni", "support ninja", "open access", "unify cx",
    "unifycx", "cyberbacker", "ventus", "epldt", "dell international", "xerox affiliated",
    "affiliated computer", "thomson reuters", "sagility", "access healthcare",
    "shearwater", "r1 rcm", "incenter", "magellan solutions", "global ebusiness",
    "one outsource", "jivescribe", "tech-synergy", "tech synergy", "morningside",
    "sdi media", "intouchcx", "intouch cx", "in touch cx", "tech mahindra", "teleserv",
    "panasiatic", "homeaglow", "trupanion", "petsure", "peak support", "interglobe",
    "arb call", "agents only", "vmpowered", "bill gosling", "sycore", "xtendops",
    "xtend ops", "rarejob", "continental gbs", "quess", "penbrothers", "appen",
    "buwelo", "exactstar", "cybalink", "woflow", "infinity outsourcing", "outsourced doers",
    "nsource", "radius global", "remote raven", "results cx", "talk ai", "ventra health",
    "conifer", "bycloud", "indojaya", "admerex", "quantrics", "compass experience",
    "techworld 360", "psg global", "global empire", "healeze", "gameops", "wsp manila",
    "carelon", "virtual buddy", "support services group", "audimee", "clevrcare",
    "brightkeep", "rainx", "boxbrownie", "onespace", "humanatic", "bruntwork",
    "innodata", "goteam", "go team", "integreon", "amazon operation", "cardinal health",
    "telephilippines", "globalnet", "asurion", "primehub", "adec innovation", "pccw",
    "iproximity", "crosscountry", "amdatex", "entain", "support360", "staff alliance",
    "valor ph", "erc global", "change healthcare", "adp philippines", "west contact",
    "advanced contact", "nowcom", "officepartners", "teamspan", "boundless",
    "primer communications", "ups clark", "jp morgan", "jpmorgan", "wells fargo",
    "foodpanda shared", "rws", "qualfon", "qual fon", "tele tech", "converge ict",
    "tp", "cnx", "alorica", "concentrix", "ibex", "cloudstaff", "microsourcing",
    "acquire intelligence", "global payments", "telperformance", "teleperformance",
    "doxim", "fusion bpo", "fusion cx", "webhelp", "majorel", "telus international",
    "telus digital", "people work smart", "resourcing global", "kalikid",
    "outsource", "outsourcing", "bpo", "contact center", "call center", "call centre",
    "contact centre", "shared service", "shared services", "virtual assistant",
    "virtual assitant", "cyberbacker", "steady saturday", "supportninja",
    "peak support", "helpware", "task us", "teleperformance", "conduent",
    "wipro", "genpact", "exl service", "sutherland global", "ttec", "vxi global",
    "foundever", "transcom", "iqor", "sitele", "convergys", "stream global",
    "arvato", "teleperformance", "concentrix", "alorica", "taskus",
    "probe", "six eleven", "afni", "hgs", "hinduja global", "spi ",
    "eclerk", "eclerx", "infinit", "movate", "startek", "ttc", "qual fon",
    "access health", "shearwater health", "optum", "vertere global",
    "cognizant", "capgemini", "ntt data", "tech mahindra", "infosys bpm",
    "dell technologies services", "dell international services",
    "xerox", "conduent", "firstsource", "exl", "wipro bps",
    "goalline", "yngen", "wonders", "tarro", "cybalink",
    "woflow", "sagility", "radius", "remotestaff", "remote staff",
    "onlinejobs", "athena", "magic", "247", "24/7",
    "intouch", "teletech", "tele tech", "sykes", "sitel",
    "results", "resultscx", "vxi", "everise", "tdcx",
    "open access bpo", "unify", "peaksupport", "interglobe",
    "bill gosling", "sycore", "blueprint business",
    "xtend", "pen brother", "penbrothers", "appen",
    "buwelo", "exact star", "infinity outsourcing", "outsourced doers",
    "nsource", "remote raven", "conifer", "bycloud", "quantrics",
    "healeze", "gameops", "game ops", "carelon", "audimee",
    "bruntwork", "innodata", "integreon", "asurion", "pccw",
    "amdatex", "staff alliance", "change healthcare",
    "office partners", "team span", "primer communication",
    "jpmorgan chase", "jp morgan chase", "wells fargo",
    "rws", "mqa", "telus", "foundever", "sutherland",
    "support ninja", "supportninja", "cyberbacker", "virtual buddy",
    "boxbrownie", "onespace", "humanatic", "csv solutions",
    "global empire", "psg global", "techworld", "compass experience",
    "admerex", "indojaya", "talk ai", "smiles casino",
    "igt", "wsp", "skyro" , # skyro is non-bpo per notes - remove later
]
# skyro is non-BPO. Remove accidental.
BPO_BRANDS = [b for b in BPO_BRANDS if b not in ("skyro", "tp", "results", "magic", "athena", "247", "24/7", "unify", "xerox", "radius")]

BPO_EXACT_EXTRA = [
    "concentrix", "teleperformance", "alorica", "taskus", "foundever", "ttec",
    "teletech", "sykes", "sitel", "iqor", "vxi", "everise", "tdcx", "genpact",
    "wipro", "cognizant", "accenture", "convergys", "transcom", "hgs",
    "hinduja", "capgemini", "exl", "sutherland", "infosys", "qual fon", "qualfon",
    "resultscx", "results cx", "open access", "support ninja", "cyberbacker",
    "telus", "intouch", "probe cx", "afni", "sixeleven", "startek", "movate",
    "eclerx", "sagility", "optum", "innodata", "appen", "asurion", "pccw",
    "acquire", "inspiro", "isupport", "helpware", "majorel", "webhelp",
    "conduent", "firstsource", "ntt data", "tech mahindra", "dell international",
    "shearwater", "access healthcare", "r1 rcm", "change healthcare",
    "jpmorgan", "jp morgan", "wells fargo", "hsbc", "cardinal health",
    "amazon operation", "telephilippines", "globalnet", "primehub",
    "adec", "crosscountry", "amdatex", "entain", "staff alliance",
    "bill gosling", "sycore", "xtendops", "penbrothers", "rarejob",
    "buwelo", "cybalink", "woflow", "infinity outsourcing", "outsourced doers",
    "nsource", "remote raven", "conifer", "ventra", "quantrics", "healeze",
    "gameops", "carelon", "audimee", "bruntwork", "integreon", "goteam",
    "boxbrownie", "onespace", "humanatic", "virtual buddy", "homeaglow",
    "trupanion", "petsure", "peak support", "interglobe", "arb call",
    "agents only", "vmpowered", "nowcom", "officepartners", "teamspan",
    "boundless", "primer communications", "ups", "foodpanda", "rws",
    "goalline", "yngen", "tarro", "exactstar", "wonders", "people work smart",
    "resourcing global", "iproximity", "valor", "erc global", "west contact",
    "advanced contact", "support360", "clevrcare", "brightkeep", "rainx",
    "morningside", "jivescribe", "tech-synergy", "tech synergy", "sdi media",
    "magellan solutions", "one outsource", "global ebusiness", "incenter",
    "panasiatic", "teleserv", "telephilippines", "micro sourcing", "microsourcing",
    "cloudstaff", "ibex", "steady", "remotestaff", "remote staff", "athena",
    "virtualstaff", "virtual staff", "staff virtual", "outsource", "bpo",
    "call center", "contact center", "shared service", "virtual assistant",
    "eperformax", "e-performax", "fusion cx", "fusionbpo", "doxim",
    "telus digital", "telus international", "cnx", "site group",
    "qualys? ", "task us", "tele tech", "hindujan", "spi global", "straive",
    "infinit-o", "vertere", "startek", "six eleven", "probe",
    "compass experience", "techworld", "psg global", "global empire",
    "admerex", "indojaya", "bycloud", "talk ai", "smiles casino",
    "igt ", "wsp manila", "support services group", "csv solutions",
    "knw technology", "rpm gaming", "softmedia", "offside gaming", "arrowshark",
    "sbet", "red dot", "oneup", # oneup is non-bpo
    "kallidus", "kalikid", "christian filipina", "guardhouse", "boutique air",
    "adaptedmind", "cleaning force", "go1", "qualfon", "nightowl",
    "merlin", "pro-v", "prov", "hcl",
]

NON_BPO_HINTS = [
    "jollibee", "mcdonald", "mc donald", "mang inasal", "chowking", "greenwich",
    "kfc", "shakey", "pizza hut", "starbucks", "mercury drug", "watsons",
    "hospital", "clinic", "university", "college", "deped", "department of education",
    "barangay", "municipality", "city government", "provincial government",
    "j&t", "j & t", "jnt", "shopee express", "flash express", "ninjavan", "ninja van",
    "lalamove", "puregold", "sm supermarket", "robinsons supermarket", "savemore",
    "7-eleven", "seven eleven", "ministry", "philhealth", "pag-ibig", "pagibig",
    "dole", "security bank", "bdo", "bpi", "metrobank", "landbank", "eastwest",
    "chinabank", "psbank", "unionbank", "sun life", "sunlife", "manulife",
    "school", "academy", "high school", "elementary school",
    "construction", "hardware", "hatchery", "resort", "hotel", "restaurant",
    "pharmacy", "drugstore", "grocery", "sari-sari", "farm", "plantation",
    "dealership", "toyota", "honda", "mitsubishi motors", "skyro",
    "preply", "qq english", "review center", "tutorial",
]

EXCLUDE_TITLE = re.compile(
    r"\b(intern|internship|ojt|on[- ]the[- ]job|work immersion|immersion|practicum|"
    r"student[- ]trainee|trainee|volunteer|practice teaching|student teaching|"
    r"familiarization|cadet|unpaid|sangguniang kabataan)\b",
    re.I,
)
# "training" as a word inside "trainee" already covered. Do not exclude "training officer".
# Management trainee is excluded by trainee. SPES is employment — do not exclude.

def sheets_service():
    info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    return build("sheets", "v4", credentials=creds, cache_discovery=False)

def connect():
    url, page, title = page_ws()
    c = CDP(url)
    c.call("Runtime.enable")
    c.eval(r"""window.__gql = async (payload) => {
      const keys = Object.keys(localStorage).filter(k => k.includes('auth0spajs') && k.includes('https://seek/api/talent'));
      const key = keys[0] || Object.keys(localStorage).find(k => k.includes('auth0spajs'));
      const j = JSON.parse(localStorage.getItem(key));
      const exp = j.expiresAt - Date.now()/1000;
      const token = j.body.access_token;
      const res = await fetch('https://ph.employer.seek.com/graphql', {
        method:'POST', credentials:'include',
        headers:{'content-type':'application/json','seek-request-site':'cm-ui','authorization':'Bearer '+token},
        body: JSON.stringify(payload)
      });
      const text = await res.text();
      return {status: res.status, exp: Math.round(exp), text};
    }; true""")
    return c

def token_left(c):
    return c.eval(r"""(() => {
      const keys = Object.keys(localStorage).filter(k => k.includes('auth0spajs') && k.includes('https://seek/api/talent'));
      const key = keys[0] || Object.keys(localStorage).find(k => k.includes('auth0spajs'));
      const j = JSON.parse(localStorage.getItem(key));
      return Math.round(j.expiresAt - Date.now()/1000);
    })()""")

def refresh_token():
    """Open dashboard then jobs once expiry is under a minute. Reconnect after."""
    global cdp
    print("refresh: navigating dashboard")
    try:
        cdp.call("Page.navigate", {"url": "https://ph.employer.seek.com/dashboard"})
    except Exception as e:
        print("nav err", type(e).__name__)
    time.sleep(6)
    # wait until under 70s or already refreshed
    for _ in range(12):
        try:
            left = token_left(cdp)
            print("token_left", left)
            if left > 400:
                return
            if left < 70:
                break
        except Exception:
            time.sleep(2)
            url, page, title = page_ws()
            cdp = CDP(url)
            cdp.call("Runtime.enable")
        time.sleep(3)
    print("refresh: navigating jobs")
    cdp.call("Page.navigate", {"url": "https://ph.employer.seek.com/jobs"})
    time.sleep(8)
    url, page, title = page_ws()
    cdp = CDP(url)
    cdp.call("Runtime.enable")
    cdp.eval(r"""window.__gql = async (payload) => {
      const keys = Object.keys(localStorage).filter(k => k.includes('auth0spajs') && k.includes('https://seek/api/talent'));
      const key = keys[0] || Object.keys(localStorage).find(k => k.includes('auth0spajs'));
      const j = JSON.parse(localStorage.getItem(key));
      const exp = j.expiresAt - Date.now()/1000;
      const token = j.body.access_token;
      const res = await fetch('https://ph.employer.seek.com/graphql', {
        method:'POST', credentials:'include',
        headers:{'content-type':'application/json','seek-request-site':'cm-ui','authorization':'Bearer '+token},
        body: JSON.stringify(payload)
      });
      const text = await res.text();
      return {status: res.status, exp: Math.round(exp), text};
    }; true""")
    print("token_after", token_left(cdp), "url", page_ws()[1].split('?')[0])

def gql(payload, retries=4):
    global cdp
    cdp.call("Runtime.evaluate", {"expression": "window.__p = " + json.dumps(payload), "returnByValue": True})
    last = None
    for attempt in range(retries):
        try:
            left = token_left(cdp)
        except Exception:
            url, page, title = page_ws()
            cdp = connect()
            left = token_left(cdp)
        if left < 90:
            refresh_token()
        r = cdp.eval("window.__gql(window.__p)", timeout=60)
        last = r
        bad = r["status"] in (429, 401, 403) or "Too many" in r["text"] or "UNAUTHENTICATED" in r["text"]
        if not bad:
            return r
        print("gql retry", attempt, r["status"], "left", r.get("exp"))
        time.sleep(3 + attempt * 2)
        if "UNAUTHENTICATED" in r["text"] or r["status"] == 401:
            refresh_token()
    return last

def slim_app(job_id, a):
    atts = ((a.get("attachmentsV2") or {}).get("result") or [])
    att_out = []
    for att in atts:
        att_out.append({
            "attachmentId": att.get("attachmentId"),
            "attachmentType": att.get("attachmentType"),
            "fileName": att.get("fileName") or "",
        })
    prof = ((a.get("profile") or {}).get("result") or {})
    wh = []
    for w in prof.get("workHistory") or []:
        sd = w.get("startDate") or {}
        ed = w.get("endDate") or {}
        wh.append({
            "title": w.get("title") or "",
            "company": w.get("company") or "",
            "sy": sd.get("year"), "sm": sd.get("month"),
            "ey": ed.get("year"), "em": ed.get("month"),
        })
    edu = []
    for e in prof.get("education") or []:
        cd = e.get("completionDate") or {}
        if isinstance(cd, dict):
            cy, cm = cd.get("year"), cd.get("month")
        else:
            cy, cm = None, None
        edu.append({
            "name": e.get("name") or "",
            "completed": e.get("completed"),
            "institute": e.get("institute") or "",
            "credential": (e.get("credential") or "") if isinstance(e.get("credential"), str) else "",
            "cy": cy, "cm": cm,
        })
    home = (prof.get("homeLocation") or {}).get("displayDescription") or ""
    return {
        "id": a.get("id"),
        "jobId": int(job_id),
        "firstName": a.get("firstName") or "",
        "lastName": a.get("lastName") or "",
        "email": a.get("email") or "",
        "phone": a.get("phone") or "",
        "statusFolder": a.get("statusFolder") or "",
        "attachments": att_out,
        "location": home,
        "work": wh,
        "education": edu,
    }

def fetch_inbox():
    base = json.load(open(WORK / "fetch-app-1.json"))
    jobs = json.load(open(WORK / "jobs.json"))
    apps = []
    seen = set()
    for job in jobs:
        jid = int(job["id"])
        page = 1
        total_pages = 1
        while page <= total_pages:
            payload = json.loads(json.dumps(base))
            payload["variables"]["input"]["jobId"] = jid
            payload["variables"]["input"]["pagination"] = {"pageNumber": page}
            payload["variables"]["input"]["filters"]["statusFolders"] = ["INBOX"]
            payload["variables"]["nationalitiesInput2"]["jobId"] = jid
            r = gql(payload)
            data = json.loads(r["text"])
            node = (data.get("data") or {}).get("applications") or {}
            if node.get("__typename") != "ApplicationsResponseSuccess":
                print("inbox err", jid, "page", page, r["text"][:160])
                stats["errors"].append(f"job {jid} page {page} inbox read failed")
                break
            pi = node.get("pageInfo") or {}
            total_pages = pi.get("totalPages") or 1
            rows = node.get("result") or []
            if page == 1:
                print(f"inbox job {jid} total {pi.get('total')} pages {total_pages}")
            for a in rows:
                sid = a.get("id")
                if not sid or sid in seen or sid in processed_ids:
                    continue
                seen.add(sid)
                apps.append(slim_app(jid, a))
            page += 1
            time.sleep(0.4)
        time.sleep(0.45)
    return apps

def download_resume(app):
    resumes = [a for a in app["attachments"] if a.get("attachmentType") == "RESUME" and a.get("attachmentId")]
    if not resumes:
        return None
    att = resumes[0]
    url = (
        "https://ph.employer.seek.com/attachment/applications?jobId="
        + str(app["jobId"])
        + "&applicationCorrelationId=" + app["id"]
        + "&attachmentType=Resume&actionType=download&attachmentId=" + att["attachmentId"]
    )
    js = """(async () => {
      const keys = Object.keys(localStorage).filter(k => k.includes('auth0spajs') && k.includes('https://seek/api/talent'));
      const key = keys[0] || Object.keys(localStorage).find(k => k.includes('auth0spajs'));
      const j = JSON.parse(localStorage.getItem(key));
      const token = j.body.access_token;
      const res = await fetch(%s, {credentials:'include', headers:{authorization:'Bearer '+token}});
      if (!res.ok) return {ok:false, status:res.status, len:0, b64:'', ctype: res.headers.get('content-type')||''};
      const buf = await res.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let bin = '';
      const chunk = 0x8000;
      for (let i=0;i<bytes.length;i+=chunk) {
        bin += String.fromCharCode.apply(null, bytes.subarray(i, Math.min(i+chunk, bytes.length)));
      }
      return {ok:true, status:res.status, len: bytes.length, b64: btoa(bin), ctype: res.headers.get('content-type')||''};
    })()""" % json.dumps(url)
    for attempt in range(3):
        try:
            left = token_left(cdp)
            if left < 90:
                refresh_token()
        except Exception:
            pass
        try:
            r = cdp.eval(js, timeout=90)
        except Exception as e:
            print("dl eval err", app["id"][:8], type(e).__name__)
            time.sleep(2)
            continue
        if r and r.get("ok") and r.get("len", 0) > 20:
            raw = base64.b64decode(r["b64"])
            name = att.get("fileName") or "resume"
            ext = os.path.splitext(name)[1].lower()
            if raw[:4] == b"%PDF":
                ext = ".pdf"
            elif raw[:2] == b"PK":
                ext = ".docx"
            elif raw[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
                ext = ".doc"
            elif not ext or ext not in (".pdf", ".doc", ".docx", ".rtf"):
                ext = ".bin"
            safe = f"{app['jobId']}_{app['id']}{ext}"
            path = PENDING / safe
            path.write_bytes(raw)
            return {"path": str(path), "ext": ext, "fileName": name, "len": len(raw)}
        status = (r or {}).get("status")
        print("dl fail", app["id"][:8], status, "try", attempt)
        time.sleep(2 + attempt * 2)
    return {"error": "download failed", "fileName": att.get("fileName") or app["id"]}

def extract_text(path, ext):
    p = Path(path)
    raw = p.read_bytes()
    text = ""
    ocr = False
    if ext == ".pdf" or raw[:4] == b"%PDF":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(p))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception:
            text = ""
        if len(re.sub(r"\s+", "", text)) < 40:
            try:
                td = subprocess.check_output(["pdftotext", "-layout", str(p), "-"], stderr=subprocess.DEVNULL, timeout=30)
                text2 = td.decode("utf-8", "replace")
                if len(re.sub(r"\s+", "", text2)) > len(re.sub(r"\s+", "", text)):
                    text = text2
            except Exception:
                pass
        if len(re.sub(r"\s+", "", text)) < 40:
            ocr = True
            try:
                outdir = WORK / "ocr" / p.stem
                outdir.mkdir(parents=True, exist_ok=True)
                subprocess.check_call(["pdftoppm", "-png", "-r", "150", "-f", "1", "-l", "3", str(p), str(outdir / "p")], timeout=60)
                parts = []
                for img in sorted(outdir.glob("p*.png")):
                    parts.append(subprocess.check_output(["tesseract", str(img), "stdout"], stderr=subprocess.DEVNULL, timeout=60).decode("utf-8", "replace"))
                text = "\n".join(parts)
            except Exception as e:
                print("ocr err", p.name, type(e).__name__)
    elif ext == ".docx" or raw[:2] == b"PK":
        try:
            from docx import Document
            doc = Document(str(p))
            parts = [para.text for para in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        parts.append(cell.text)
            for sec in doc.sections:
                for hf in (sec.header, sec.footer):
                    if hf:
                        for para in hf.paragraphs:
                            parts.append(para.text)
            text = "\n".join(parts)
        except Exception:
            text = ""
        if len(re.sub(r"\s+", "", text)) < 20:
            try:
                import zipfile
                z = zipfile.ZipFile(str(p))
                xml = z.read("word/document.xml").decode("utf-8", "replace")
                xml = xml.replace("</w:p>", "\n")
                text = re.sub(r"<[^>]+>", "", xml)
            except Exception:
                pass
    elif ext == ".doc":
        try:
            text = subprocess.check_output(["catdoc", str(p)], stderr=subprocess.DEVNULL, timeout=30).decode("utf-8", "replace")
        except Exception:
            text = ""
    else:
        try:
            text = subprocess.check_output(["catdoc", str(p)], stderr=subprocess.DEVNULL, timeout=20).decode("utf-8", "replace")
        except Exception:
            text = raw.decode("utf-8", "replace")
    return text or "", ocr

def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()

def identity_ok(text, app):
    t = text.lower()
    em = (app.get("email") or "").strip().lower()
    if em and "@" in em and em in t:
        return True
    ln = norm(app.get("lastName") or "")
    tokens = [p for p in ln.split() if len(p) > 2 and p not in ("de", "del", "dela", "san", "los", "las", "jr", "sr", "ii", "iii", "iv")]
    if not tokens:
        tokens = [p for p in ln.split() if len(p) > 1]
    if tokens and all(p in t for p in tokens):
        return True
    # letter spaced surname
    if tokens:
        spaced = " ".join(" ".join(list(tokens[-1])))
        if spaced in t:
            return True
    return False

def cut_references(text):
    m = re.search(r"\b(character references?|references|professional references)\b", text, re.I)
    if m and m.start() > 200:
        return text[: m.start()]
    return text

def find_phone(text):
    body = cut_references(text)
    # drop linkedin and urls
    body = re.sub(r"https?://\S+", " ", body)
    body = re.sub(r"linkedin\.com/\S+", " ", body, flags=re.I)
    pats = [
        r"(?:\+63|63)[\s\-\.]*9\d{2}[\s\-\.]*\d{3}[\s\-\.]*\d{4}",
        r"0?9\d{2}[\s\-\.]*\d{3}[\s\-\.]*\d{4}",
        r"\+?\d[\d\s\-\(\)]{8,16}\d",
    ]
    for pat in pats:
        m = re.search(pat, body)
        if not m:
            continue
        raw = m.group(0).strip()
        digits = re.sub(r"\D", "", raw)
        if len(digits) < 10 or len(digits) > 13:
            continue
        if digits.startswith("19") or digits.startswith("20"):
            continue
        # normalize common PH mobile
        if digits.startswith("639") and len(digits) == 12:
            return "+" + digits
        if digits.startswith("09") and len(digits) == 11:
            return raw
        if digits.startswith("9") and len(digits) == 10:
            return "0" + digits
        return re.sub(r"\s+", " ", raw).strip()
    return ""

def looks_like_address(line):
    s = line.strip()
    if not s or len(s) < 4 or len(s) > 160:
        return False
    if "@" in s or "http" in s.lower() or "linkedin" in s.lower():
        return False
    if re.fullmatch(r"address[:\s]*", s, re.I):
        return False
    words = s.split()
    if len(words) > 18:
        return False
    if re.search(r"\b(19|20)\d{2}\b", s) and not re.search(r"\b(city|province|manila|cebu|davao|barangay|brgy|street|philippines|ph)\b", s, re.I):
        return False
    keys = r"\b(city|province|manila|cebu|davao|quezon|barangay|brgy|street|st\.|ave|avenue|philippines|ncr|caloocan|makati|pasig|taguig|pasay|paranaque|parañaque|bacoor|cavite|laguna|bulacan|pampanga|rizal|batangas|iloilo|baguio|cagayan|zamboanga|gensan|general santos|antipolo|muntinlupa|valenzuela|marikina|mandaluyong|las piñas|las pinas|san juan|metro manila|luzon|visayas|mindanao|barangay)\b"
    if re.search(keys, s, re.I):
        return True
    if re.search(r"\d", s) and re.search(r"\b(st|street|ave|road|rd|blk|block|lot|phase|subdivision|subd|village)\b", s, re.I):
        return True
    return False

def find_address(text):
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    # prefer early lines
    for ln in lines[:30]:
        if looks_like_address(ln):
            if re.search(r"\b(company|employer|worked|responsible|duties)\b", ln, re.I):
                continue
            return ln
    for ln in lines:
        if looks_like_address(ln):
            return ln
    return ""

def find_birthdate(text):
    window = text
    # only explicit labels
    lab = re.compile(r"(date of birth|birth\s*date|birthdate|birthday|born on|d\.?o\.?b\.?)\s*[:\-]?\s*(.{0,40})", re.I)
    months = {k: v for k, v in MONTHS.items()}
    mon_alt = MON_RE
    for m in lab.finditer(text):
        frag = m.group(2)
        frag = frag.split("\n")[0]
        # Month DD, YYYY — month name is its own capture
        m1 = re.search(r"(" + mon_alt + r")\.?\s+(\d{1,2}),?\s+((?:19|20)\d{2})", frag, re.I)
        if m1:
            name = m1.group(1).lower().rstrip(".")
            mon = None
            for k, v in months.items():
                if name == k or name.startswith(k) or (len(name) >= 3 and k.startswith(name)):
                    mon = v
                    break
            day = int(m1.group(2))
            year = int(m1.group(3))
            if mon and 1 <= day <= 31 and 1950 <= year <= 2012:
                return f"{mon:02d}/{day:02d}/{year}"
        # DD Month YYYY
        m2 = re.search(r"(\d{1,2})\s+(" + mon_alt + r")\.?,?\s+((?:19|20)\d{2})", frag, re.I)
        if m2:
            name = m2.group(2).lower().rstrip(".")
            mon = None
            for k, v in months.items():
                if name == k or name.startswith(k) or (len(name) >= 3 and k.startswith(name)):
                    mon = v
                    break
            day = int(m2.group(1))
            year = int(m2.group(3))
            if mon and 1 <= day <= 31 and 1950 <= year <= 2012:
                return f"{mon:02d}/{day:02d}/{year}"
        # numeric
        m3 = re.search(r"(\d{1,2})[\/\-.](\d{1,2})[\/\-.]((?:19|20)\d{2})", frag)
        if m3:
            a, b, year = int(m3.group(1)), int(m3.group(2)), int(m3.group(3))
            if not (1950 <= year <= 2012):
                continue
            if a > 12 and b <= 12:
                day, mon = a, b
            elif b > 12 and a <= 12:
                mon, day = a, b
            else:
                # ambiguous order
                continue
            if 1 <= day <= 31 and 1 <= mon <= 12:
                return f"{mon:02d}/{day:02d}/{year}"
    return ""

def fmt_dur(n):
    if n is None:
        return "N/A"
    y, m = divmod(int(n), 12)
    ys = "year" if y == 1 else "years"
    ms = "month" if m == 1 else "months"
    return f"{y} {ys} {m} {ms}"

def is_excluded(title, company):
    blob = f"{title} {company}"
    if re.search(r"\bspes\b", blob, re.I):
        return False
    return bool(EXCLUDE_TITLE.search(blob))

def is_bpo(title, company):
    blob = norm(f"{company} {title}")
    # explicit non-bpo in-house contexts that override generic customer service
    non_hits = [h for h in NON_BPO_HINTS if h in blob]
    bpo_hits = [h for h in (
        "bpo", "call center", "contact center", "call centre", "contact centre",
        "shared service", "outsourcing", "virtual assistant", "virtual assitant",
        "chat support", "customer care", "technical support", "tech support",
    ) if h in blob]
    brand = False
    for b in BPO_EXACT_EXTRA:
        nb = norm(b)
        if nb and nb in blob:
            brand = True
            break
    # foodpanda only BPO if support/shared not rider
    if "foodpanda" in blob or "food panda" in blob:
        if any(x in blob for x in ("rider", "delivery", "courier", "driver")):
            return False
        return True
    if "hsbc" in blob or "wells fargo" in blob or "jpmorgan" in blob or "jp morgan" in blob:
        return True
    if brand and not (non_hits and not brand):
        # brand wins unless it's clearly a bank branch of a local bank that was mis-tagged
        local_bank = any(x in blob for x in ("security bank", "bdo", "bpi", "metrobank", "landbank", "eastwest", "chinabank"))
        if local_bank and not brand:
            return False
        if brand:
            # local restaurant etc should not flip because title says customer service
            strong_non = any(x in blob for x in (
                "jollibee", "mcdonald", "hospital", "deped", "jollibee", "mang inasal",
                "elementary", "high school", "university of", "department of",
            ))
            # if company itself is the non-bpo and brand is only from generic words in title
            company_n = norm(company)
            brand_in_company = any(norm(b) in company_n for b in BPO_EXACT_EXTRA if len(norm(b)) > 3)
            if strong_non and not brand_in_company:
                return False
            return True
    if any(x in blob for x in ("virtual assistant", "virtual assitant", "freelance va")):
        return True
    if any(x in blob for x in ("call center", "contact center", "bpo", "shared service", "outsourcing")):
        return True
    if non_hits:
        return False
    # chat / csr without a brand: treat as BPO only with explicit center words already handled
    return False

def parse_month_token(name):
    name = name.lower().rstrip(".")
    for k, v in MONTHS.items():
        if name == k or name.startswith(k) or (len(name) >= 3 and k.startswith(name)):
            return v
    return None

def iter_ranges(text):
    """Yield dicts start (y,m or None), end, precision month|year, span text index."""
    mon = MON_RE
    # Month YYYY - Month YYYY / Present
    rx1 = re.compile(
        mon + r"\.?\s*,?\s*((?:19|20)\d{2})\s*(?:-|–|—|to|until)\s*(?:(" + mon + r")\.?\s*,?\s*((?:19|20)\d{2})|(present|current|now|date))",
        re.I,
    )
    # MM/YYYY - MM/YYYY
    rx2 = re.compile(
        r"\b(\d{1,2})[\/\-.]((?:19|20)\d{2})\s*(?:-|–|—|to)\s*(?:(\d{1,2})[\/\-.]((?:19|20)\d{2})|(present|current|now))",
        re.I,
    )
    # YYYY - YYYY / Present  (year only)
    rx3 = re.compile(
        r"\b((?:19|20)\d{2})\s*(?:-|–|—|to)\s*((?:19|20)\d{2}|present|current|now)\b",
        re.I,
    )
    used = []
    def overlaps(a, b):
        return not (a[1] <= b[0] or b[1] <= a[0])
    for m in rx1.finditer(text):
        sm = parse_month_token(m.group(0).split()[0])
        # group1 year, group2 month or None, group3 year or None, group4 present
        sy = int(m.group(1))
        smon = parse_month_token(re.match(mon, m.group(0), re.I).group(0))
        if m.group(4):
            ey, em = END_Y, END_M
        else:
            em = parse_month_token(m.group(2))
            ey = int(m.group(3))
        if smon and em:
            yield {"sy": sy, "sm": smon, "ey": ey, "em": em, "prec": "month", "span": m.span(), "present": bool(m.group(4))}
            used.append(m.span())
    for m in rx2.finditer(text):
        if any(overlaps(m.span(), u) for u in used):
            continue
        sm, sy = int(m.group(1)), int(m.group(2))
        if m.group(5):
            ey, em = END_Y, END_M
            present = True
        else:
            em, ey = int(m.group(3)), int(m.group(4))
            present = False
        if 1 <= sm <= 12 and 1 <= em <= 12:
            yield {"sy": sy, "sm": sm, "ey": ey, "em": em, "prec": "month", "span": m.span(), "present": present}
            used.append(m.span())
    for m in rx3.finditer(text):
        if any(overlaps(m.span(), u) for u in used):
            continue
        sy = int(m.group(1))
        g2 = m.group(2)
        if re.match(r"present|current|now", g2, re.I):
            ey, em = END_Y, END_M
            present = True
        else:
            ey, em = int(g2), None
            present = False
        yield {"sy": sy, "sm": None, "ey": ey, "em": em, "prec": "year", "span": m.span(), "present": present}

def nearby_role(text, span):
    start = span[0]
    prev = text[max(0, start - 250): start]
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in prev.splitlines() if ln.strip()]
    lines = lines[-4:]
    title, company = "", ""
    if lines:
        title = lines[0]
        if len(lines) > 1:
            company = lines[-1] if lines[-1] != title else (lines[1] if len(lines) > 1 else "")
        # if first line looks like a company (inc, bpo, corp) swap
        if re.search(r"\b(inc|corp|company|bpo|services|solutions)\b", title, re.I) and len(lines) > 1:
            company, title = title, lines[-1]
    return title[:120], company[:120]

def add_months(bucket, sy, sm, ey, em):
    if None in (sy, sm, ey, em):
        return "bad"
    if (ey, em) < (sy, sm):
        return "reversed"
    # cap far future present-like at run month; if end after run month, cap
    if (ey, em) > (END_Y, END_M):
        ey, em = END_Y, END_M
    if (ey, em) < (sy, sm):
        return "reversed"
    y, m = sy, sm
    guard = 0
    while (y, m) <= (ey, em):
        bucket.add((y, m))
        m += 1
        if m == 13:
            m = 1
            y += 1
        guard += 1
        if guard > 600:
            break
    return "ok"

def company_in_text(company, text):
    n = norm(company)
    tokens = [t for t in n.split() if len(t) > 3 and t not in (
        "inc", "corp", "corporation", "company", "the", "and", "philippines", "phil",
        "services", "solutions", "incorporated", "limited", "ltd", "opc", "private",
    )]
    if not tokens:
        tokens = [t for t in n.split() if len(t) > 2]
    if not tokens:
        return False
    nt = norm(text)
    hits = sum(1 for t in tokens if t in nt)
    return hits >= 1 and (hits >= len(tokens) or hits >= 1 and len(tokens) == 1 or hits >= max(1, len(tokens) - 1))

def experience(text, app):
    """Return (bpo_fmt, non_fmt)."""
    jobs = []  # {bpo, prec month/year/none, sy,sm,ey,em, excluded}
    # Profile-only has no resume text, so every dated profile job is used.
    # With a resume, keep a profile job only when that company appears in the resume.
    profile_only = not (text or "").strip()
    for w in app.get("work") or []:
        if not profile_only and not company_in_text(w.get("company") or "", text):
            continue
        if is_excluded(w.get("title") or "", w.get("company") or ""):
            continue
        prec = "none"
        sy, sm, ey, em = w.get("sy"), w.get("sm"), w.get("ey"), w.get("em")
        if sy and sm and (ey and em or (not ey and not em)):
            prec = "month"
            if not ey:
                ey, em = END_Y, END_M
        elif sy and not sm:
            prec = "year"
        jobs.append({
            "company": w.get("company") or "",
            "title": w.get("title") or "",
            "bpo": is_bpo(w.get("title") or "", w.get("company") or ""),
            "prec": prec,
            "sy": sy, "sm": sm, "ey": ey, "em": em,
            "source": "profile",
        })
    # resume ranges: add if company/title not already covered
    for rng in iter_ranges(text):
        title, company = nearby_role(text, rng["span"])
        blob = f"{title} {company}"
        if is_excluded(title, company):
            continue
        # skip education-looking ranges
        if re.search(r"\b(university|college|school|bachelor|master|senior high|elementary|ncee|tesda)\b", blob, re.I) and not re.search(r"\b(work|assistant|officer|agent|representative|specialist|staff)\b", blob, re.I):
            continue
        bpo = is_bpo(title, company)
        # if this company matches an existing profile job, upgrade precision if resume is month-level
        matched = False
        for j in jobs:
            if company and company_in_text(company, j["company"]) or (j["company"] and company_in_text(j["company"], blob)):
                matched = True
                if rng["prec"] == "month":
                    j["prec"] = "month"
                    j["sy"], j["sm"], j["ey"], j["em"] = rng["sy"], rng["sm"], rng["ey"], rng["em"]
                    j["source"] = "resume"
                break
        if matched:
            continue
        if not (title or company):
            continue
        # require some employment-like word or a company-ish token
        if not re.search(r"[A-Za-z]", blob):
            continue
        jobs.append({
            "company": company, "title": title, "bpo": bpo, "prec": rng["prec"],
            "sy": rng["sy"], "sm": rng["sm"], "ey": rng["ey"], "em": rng["em"],
            "source": "resume",
        })
    if not jobs:
        # no employment found
        return "N/A", "N/A", 0
    def summarize(group):
        if not group:
            return "EMPTY"
        month_jobs = [j for j in group if j["prec"] == "month"]
        weak = [j for j in group if j["prec"] != "month"]
        if not month_jobs:
            return "N/A"
        # reversed range invalidates category
        bucket = set()
        for j in month_jobs:
            flag = add_months(bucket, j["sy"], j["sm"], j["ey"], j["em"])
            if flag == "reversed":
                return "N/A"
        return fmt_dur(len(bucket))
    bpo_jobs = [j for j in jobs if j["bpo"]]
    non_jobs = [j for j in jobs if not j["bpo"]]
    bpo_s = summarize(bpo_jobs)
    non_s = summarize(non_jobs)
    # empty category is 0 when the other is calculable (including the other being N/A? rule: when the other can be calculated)
    def calculable(s):
        return s not in ("N/A", "EMPTY")
    if bpo_s == "EMPTY" and calculable(non_s):
        bpo_s = fmt_dur(0)
    if non_s == "EMPTY" and calculable(bpo_s):
        non_s = fmt_dur(0)
    if bpo_s == "EMPTY":
        bpo_s = "N/A"
    if non_s == "EMPTY":
        non_s = "N/A"
    # if both empty already handled. If one N/A and other empty → both N/A
    if bpo_s == "N/A" and non_s == fmt_dur(0) and not non_jobs:
        pass
    return bpo_s, non_s, len(jobs)

def highest_education(text, app):
    t = text.lower()
    # strip reference tail
    t = cut_references(text).lower()
    def has(pat):
        return re.search(pat, t, re.I) is not None
    pursuing = has(r"\b(currently pursuing|pursuing|ongoing|expected graduation|expected to graduate|in progress|undergraduate|under graduate)\b")
    year_level = None
    m = re.search(r"\b(1st|2nd|3rd|4th|first|second|third|fourth|1st year|2nd year)\b[^.\n]{0,40}\b(year|college|bachelor)", t)
    # simpler
    if has(r"\b(first year|1st year|second year|2nd year)\b"):
        year_level = 1
    elif has(r"\b(third year|3rd year|fourth year|4th year)\b"):
        year_level = 3
    latin = has(r"\b(cum laude|magna cum laude|summa cum laude)\b")
    says_grad = has(r"\b(graduated|graduate)\b")
    # master's
    master = has(r"\b(master'?s degree|master of|mba|m\.s\.|m\.a\.|masteral)\b")
    master_done = master and not has(r"master.{0,40}(pursuing|ongoing|undergraduate|expected)")
    if master and has(r"\b(currently pursuing|pursuing).{0,30}master|master.{0,30}(pursuing|ongoing|units)\b"):
        master_done = False
    bachelor = has(r"\b(bachelor'?s|bachelor of|b\.s\.|b\.a\.|bs |bsit|bscs|bsn|bsba|college degree|bachelor)\b")
    associate = has(r"\b(associate degree|associate of|associate in|a\.s\. degree)\b")
    vocational = has(r"\b(nc\s?ii|nc\s?iii|tesda|vocational|technical course|diploma in)\b")
    shs = has(r"\b(senior high|grade\s*12|year\s*12|k-?12|stem strand|abm strand|humss|tvl strand)\b")
    hs = has(r"\b(high school|secondary school|secondary education|junior high|grade\s*10)\b")
    elem = has(r"\b(elementary|grade\s*6|primary school)\b")
    undergrad_word = has(r"\bundergraduate\b")
    # completed master's
    if master_done and (says_grad or not pursuing or has(r"master")):
        # if master clearly completed
        if not has(r"master.{0,50}(pursuing|ongoing|candidate|units only)"):
            if says_grad or has(r"\b(master'?s degree|mba)\b") and not undergrad_word:
                # still require a completion signal if bachelor-like pursuing dominates
                if not has(r"(pursuing|ongoing).{0,20}(master|mba)"):
                    if says_grad or re.search(r"(master|mba).{0,40}(19|20)\d{2}", t) or has(r"master'?s degree"):
                        # avoid counting the word inside "masteral units" only
                        if not re.search(r"masteral units", t):
                            return "Master's Degree"
    bachelor_done = False
    if bachelor and (latin or has(r"\b(graduated with|degree holder|bachelor'?s degree)\b")):
        bachelor_done = True
    if bachelor and says_grad and not undergrad_word and year_level is None and not has(r"\b(pursuing|ongoing|expected)\b"):
        bachelor_done = True
    if bachelor and latin:
        bachelor_done = True
    # past completion year for bachelor without pursuing words
    if bachelor and not undergrad_word and not has(r"\b(pursuing|ongoing|expected|currently)\b") and year_level is None:
        # a bachelor range that already ended
        if re.search(r"bachelor.{0,80}(19|20)\d{2}", t) or has(r"bachelor"):
            # if end year is 2026 without graduation word, not done
            if re.search(r"(bachelor|college).{0,60}2026", t) and not latin and not has(r"graduat"):
                bachelor_done = False
            elif says_grad or latin or not re.search(r"2026", t):
                bachelor_done = True
    if undergrad_word and year_level is None:
        bachelor_done = False
    if year_level == 1:
        bachelor_done = False
    if bachelor_done and not undergrad_word:
        return "Bachelor's Degree"
    if latin and bachelor:
        return "Bachelor's Degree"
    # undergraduate word beats NC II
    if undergrad_word and year_level != 1:
        return "College Undergraduate"
    if year_level == 3 and bachelor:
        return "College Undergraduate"
    if associate and not has(r"associate.{0,30}(pursuing|ongoing)"):
        return "Associate Degree"
    if vocational and (has(r"\b(nc\s?ii|nc\s?iii|passed|completed|graduate)\b") or vocational):
        # completed vocational if NC or diploma and not only "currently enrolled"
        if not has(r"(currently enrolled|ongoing).{0,20}(tesda|nc)"):
            if has(r"\b(nc\s?ii|nc\s?iii|vocational graduate|diploma)\b"):
                # if bachelor still the story and shs completed and 1st/2nd year, SHS wins over NC only when undergraduate word — already returned
                if year_level == 1 and (shs or hs):
                    pass
                else:
                    return "Vocational Graduate"
    if year_level == 1 and shs:
        return "Senior High School Graduate"
    if year_level == 1 and hs:
        return "High School Graduate"
    if shs and (has(r"\b(graduat|completed|graduate)\b") or shs):
        if has(r"senior high|grade\s*12|year\s*12"):
            return "Senior High School Graduate"
    if hs:
        return "High School Graduate"
    if elem:
        return "Elementary Graduate"
    # profile education names that appear in the resume and are marked completed
    for e in app.get("education") or []:
        name = (e.get("name") or "").strip()
        if not name or name.lower() not in t:
            continue
        if e.get("completed") is True and not undergrad_word:
            nl = name.lower()
            if "master" in nl:
                return "Master's Degree"
            if "bachelor" in nl or nl.startswith("bs") or "bachelor" in nl:
                return "Bachelor's Degree"
            if "associate" in nl:
                return "Associate Degree"
    return "N/A"

def na(v):
    v = (v or "").strip()
    return v if v else "N/A"

def education_from_profile(app):
    """Completed profile education only. Incomplete college is College Undergraduate."""
    rows = app.get("education") or []
    completed = []
    incomplete_college = False
    for e in rows:
        blob = f"{e.get('name') or ''} {e.get('credential') or ''}".lower()
        if e.get("completed") is True:
            completed.append(blob)
        elif any(k in blob for k in ("bachelor", "college", "bs ", "bsit", "bscs", "bsba")):
            incomplete_college = True
    def has(keys, blob):
        return any(k in blob for k in keys)
    for blob in completed:
        if has(("master", "mba", "masteral"), blob):
            return "Master's Degree"
    for blob in completed:
        if has(("bachelor", "college degree", "bsit", "bscs", "bsba", "bs "), blob) or blob.strip().startswith("bs"):
            return "Bachelor's Degree"
    for blob in completed:
        if "associate" in blob:
            return "Associate Degree"
    for blob in completed:
        if has(("vocational", "tesda", "nc ii", "nc iii", "nc2", "diploma"), blob):
            return "Vocational Graduate"
    for blob in completed:
        if has(("senior high", "grade 12", "year 12"), blob):
            return "Senior High School Graduate"
    for blob in completed:
        if has(("high school", "secondary"), blob):
            return "High School Graduate"
    for blob in completed:
        if has(("elementary", "primary"), blob):
            return "Elementary Graduate"
    if incomplete_college:
        return "College Undergraduate"
    return "N/A"

def build_row(app, text, method):
    if method == "PROFILE-ONLY":
        phone = na(app.get("phone"))
        email = na(app.get("email"))
        addr = na(app.get("location"))
        bpo, non, _n = experience("", app)
        edu = education_from_profile(app)
        bday = "N/A"
    else:
        body = text
        phone = find_phone(body) or (app.get("phone") or "")
        email = ""
        em = (app.get("email") or "").strip()
        # resume email preferred if present
        m = re.search(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", body, re.I)
        if m:
            email = m.group(0)
        if not email:
            email = em
        # Address always from JobStreet profile Location (not resume text)
        addr = app.get("location") or ""
        bpo, non, _n = experience(body, app)
        edu = highest_education(body, app)
        bday = find_birthdate(body) or "N/A"
        phone = na(phone)
        email = na(email)
        addr = na(addr)
        # if phone from resume dropped a digit vs profile 11-13, use profile
        if phone != "N/A" and app.get("phone"):
            d1 = re.sub(r"\D", "", phone)
            d2 = re.sub(r"\D", "", app.get("phone") or "")
            if d2 and len(d1) + 1 == len(d2) and d2.endswith(d1[-7:]):
                phone = app["phone"]
    last = na(app.get("lastName"))
    first = na(app.get("firstName"))
    # basic cleanup
    last = re.sub(r"\s+", " ", last).strip()
    first = re.sub(r"\s+", " ", first).strip()
    row = [DATE_CELL, last, first, phone, addr, email, bpo, non, edu, bday if method != "PROFILE-ONLY" else "N/A", "", "", "", "", "Harvested"]
    # ensure 15
    assert len(row) == 15
    for i in range(10):
        if row[i] is None or str(row[i]).strip() == "":
            row[i] = "N/A"
    return row

def count_na(row):
    return sum(1 for x in row[1:10] if x == "N/A")

def process_app(app):
    resume_meta = None
    has_resume = any(a.get("attachmentType") == "RESUME" and a.get("attachmentId") for a in app["attachments"])
    if has_resume:
        stats["with_resumes"] += 1
        resume_meta = download_resume(app)
        time.sleep(0.25)
        if not resume_meta or resume_meta.get("error"):
            stats["failed_downloads"] += 1
            stats["errors"].append(f"{app['id']} download failed {((resume_meta or {}).get('fileName') or '')}")
            # profile-only still allowed? Prompt: failed downloads should not be treated as success extract from missing file.
            # "Do not shortlist failed downloads". We can still try profile-only? The sequence says download first when available.
            # If download fails, do not extract as success and do not shortlist. Save for retry.
            stats["pending_retry"] += 1
            return None
        stats["downloaded"] += 1
        text, ocr = extract_text(resume_meta["path"], resume_meta["ext"])
        if ocr:
            stats["ocr"] += 1
        if identity_ok(text, app) and len(re.sub(r"\s+", "", text)) >= 40:
            method = "RESUME"
            row = build_row(app, text, method)
            if count_na(row) >= 4:
                stats["incomplete"] += 1
        else:
            method = "PROFILE-ONLY"
            row = build_row(app, "", method)
            if not text or len(re.sub(r"\s+", "", text)) < 40:
                stats["incomplete"] += 1
    else:
        stats["without_resumes"] += 1
        method = "PROFILE-ONLY"
        row = build_row(app, "", method)
    # validate 9 fields
    nine = row[1:10]
    if any(x is None or str(x).strip() == "" for x in nine):
        stats["failed_extractions"] += 1
        stats["errors"].append(f"{app['id']} extraction missing fields")
        return None
    stats["extracted"] += 1
    if method == "RESUME":
        pass
    if row[6] == "N/A" and row[7] == "N/A":
        stats["both_na"] += 1
    elif row[6] == "N/A" or row[7] == "N/A":
        stats["one_na"] += 1
    if row[9] != "N/A":
        stats["birth"] += 1
    stats["edu"][row[8]] = stats["edu"].get(row[8], 0) + 1
    if count_na(row) >= 4:
        stats["insufficient"] += 1
    return {"app": app, "row": row, "method": method, "file": (resume_meta or {}).get("path")}

def append_rows(svc, items):
    values = [it["row"] for it in items]
    res = svc.spreadsheets().values().append(
        spreadsheetId=SHEET_ID,
        range=RANGE,
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": values},
    ).execute()
    updates = res.get("updates") or {}
    ur = updates.get("updatedRange")
    un = updates.get("updatedRows")
    if not ur or un != len(values):
        return None, f"append mismatch rows {un} range {ur}"
    got = svc.spreadsheets().values().get(spreadsheetId=SHEET_ID, range=ur).execute().get("values") or []
    if len(got) != len(values):
        return None, f"reread len {len(got)} != {len(values)} {ur}"
    for i, (a, b) in enumerate(zip(values, got)):
        bb = list(b) + [""] * (15 - len(b))
        aa = list(a)
        # compare as strings
        for c in range(15):
            if str(aa[c]) != str(bb[c]):
                return None, f"cell mismatch row {i} col {c} range {ur}"
    return ur, None

def shortlist(items):
    global cdp
    by_job = {}
    for it in items:
        by_job.setdefault(it["app"]["jobId"], []).append(it["app"]["id"])
    mutation = """mutation BulkUpdateApplicationStatus($input: BulkUpdateApplicationStatusInput!) {
  bulkUpdateApplicationStatus(input: $input) {
    ... on BulkUpdateApplicationStatusResponseSuccess { failureCount successCount }
    ... on ResponseError { error }
    __typename
  }
}"""
    ok_ids = []
    fail_ids = []
    for jid, ids in by_job.items():
        for i in range(0, len(ids), 20):
            chunk = ids[i:i+20]
            payload = {
                "operationName": "BulkUpdateApplicationStatus",
                "query": mutation,
                "variables": {"input": {"jobId": int(jid), "statusFolder": "SHORTLIST", "ids": chunk}},
            }
            r = gql(payload)
            try:
                data = json.loads(r["text"])
                node = (data.get("data") or {}).get("bulkUpdateApplicationStatus") or {}
            except Exception:
                node = {}
            sc = node.get("successCount")
            fc = node.get("failureCount")
            print(f"shortlist job {jid} n={len(chunk)} success={sc} fail={fc} type={node.get('__typename')} err={node.get('error')}")
            if node.get("__typename") == "BulkUpdateApplicationStatusResponseSuccess" and fc == 0 and sc == len(chunk):
                ok_ids.extend(chunk)
            else:
                # retry once after refresh
                refresh_token()
                r = gql(payload)
                try:
                    data = json.loads(r["text"])
                    node = (data.get("data") or {}).get("bulkUpdateApplicationStatus") or {}
                except Exception:
                    node = {}
                sc = node.get("successCount")
                fc = node.get("failureCount")
                print(f"shortlist retry job {jid} success={sc} fail={fc} type={node.get('__typename')} err={node.get('error')}")
                if node.get("__typename") == "BulkUpdateApplicationStatusResponseSuccess" and fc == 0 and sc == len(chunk):
                    ok_ids.extend(chunk)
                else:
                    fail_ids.extend(chunk)
                    stats["errors"].append(f"job {jid} shortlist failed n={len(chunk)} type={node.get('__typename')}")
    return ok_ids, fail_ids

def main():
    global cdp
    print("start", START_TIME.isoformat(), "datecell", DATE_CELL)
    cdp = connect()
    print("token", token_left(cdp))
    apps = fetch_inbox()
    # unique new
    fresh = []
    for a in apps:
        if a["id"] in processed_ids:
            continue
        processed_ids.add(a["id"])
        fresh.append(a)
    stats["detected"] = len(fresh)
    print("detected", len(fresh))
    ready = []
    for i, app in enumerate(fresh):
        try:
            item = process_app(app)
        except Exception as e:
            stats["failed_extractions"] += 1
            stats["errors"].append(f"{app['id']} extract exception {type(e).__name__}")
            traceback.print_exc()
            continue
        if item:
            ready.append(item)
        if (i + 1) % 10 == 0:
            print(f"progress {i+1}/{len(fresh)} extracted {stats['extracted']} dl {stats['downloaded']}")
    print("READY", len(ready))
    print("edu", stats["edu"])
    print("both_na", stats["both_na"], "one_na", stats["one_na"], "birth", stats["birth"], "ocr", stats["ocr"])
    print("incomplete", stats["incomplete"], "insufficient", stats["insufficient"])
    # methods
    print("methods", sum(1 for x in ready if x["method"]=="RESUME"), "resume", sum(1 for x in ready if x["method"]=="PROFILE-ONLY"), "profile")
    # save rows for upload (local)
    (WORK / "ready.json").write_text(json.dumps([{
        "id": it["app"]["id"], "jobId": it["app"]["jobId"], "method": it["method"], "row": it["row"]
    } for it in ready]))
    svc = sheets_service()
    uploaded_items = []
    for i in range(0, len(ready), 12):
        chunk = ready[i:i+12]
        try:
            ur, err = append_rows(svc, chunk)
        except Exception as e:
            ur, err = None, type(e).__name__ + " " + str(e)[:180]
        if err:
            print("UPLOAD FAIL", err)
            stats["upload_failures"] += len(chunk)
            stats["pending_retry"] += len(chunk)
            stats["errors"].append(f"upload fail {err}")
            (WORK / "retry.json").write_text(json.dumps([it["row"] for it in chunk]))
            continue
        print("uploaded", ur)
        stats["uploaded"] += len(chunk)
        for it in chunk:
            if it["method"] == "RESUME":
                stats["using_resume"] += 1
            else:
                stats["using_profile"] += 1
        uploaded_items.extend(chunk)
    if uploaded_items:
        ok, bad = shortlist(uploaded_items)
        stats["shortlisted"] += len(ok)
        stats["unable_shortlist"] += len(bad)
        for i in ok:
            processed_ids.add(i)
    # Later waves pick up applications that arrived while the previous wave was open.
    for wave in range(2, 6):
        print("wave", wave, "check")
        try:
            more = fetch_inbox()
        except Exception as e:
            print("wave", wave, "err", type(e).__name__)
            break
        more = [a for a in more if a["id"] not in processed_ids]
        print("wave", wave, "new", len(more))
        if not more:
            break
        ready2 = []
        for app in more:
            processed_ids.add(app["id"])
            stats["detected"] += 1
            try:
                item = process_app(app)
            except Exception as e:
                stats["failed_extractions"] += 1
                stats["errors"].append(f"{app['id']} extract exception {type(e).__name__}")
                continue
            if item:
                ready2.append(item)
        if not ready2:
            continue
        uploaded2 = []
        for i in range(0, len(ready2), 12):
            chunk = ready2[i:i+12]
            try:
                ur, err = append_rows(svc, chunk)
            except Exception as e:
                ur, err = None, str(e)[:180]
            if err:
                stats["upload_failures"] += len(chunk)
                stats["pending_retry"] += len(chunk)
                stats["errors"].append(f"upload fail wave{wave} {err}")
                continue
            print("uploaded wave", wave, ur)
            stats["uploaded"] += len(chunk)
            for it in chunk:
                if it["method"] == "RESUME":
                    stats["using_resume"] += 1
                else:
                    stats["using_profile"] += 1
            uploaded2.extend(chunk)
        if uploaded2:
            ok, bad = shortlist(uploaded2)
            stats["shortlisted"] += len(ok)
            stats["unable_shortlist"] += len(bad)
    end = datetime.now(MANILA)
    print("ENDSTATS")
    out = dict(stats)
    out["start"] = START_TIME.strftime("%Y-%m-%d %I:%M %p Asia/Manila")
    out["end"] = end.strftime("%Y-%m-%d %I:%M %p Asia/Manila")
    # errors only
    print(json.dumps({k: out[k] for k in out if k != "edu"}, indent=2))
    print("edu", out["edu"])
    (WORK / "stats.json").write_text(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()