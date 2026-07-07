"""SSD Inspector Pro - Web GUI with EN/ZH language toggle."""

import http.server, json, logging, os, sys, threading, urllib.parse, webbrowser
from http import cookies

logger = logging.getLogger(__name__)

L10N = {
    "title": {"en": "SSD Inspector Pro", "zh": "SSD Inspector Pro"},
    "subtitle": {"en": "Enterprise SSD Inspection Platform", "zh": "企业级 SSD 检测分析平台"},
    "load_data": {"en": "Load SMART Data", "zh": "加载 SMART 数据"},
    "drop_hint": {"en": "Drop smartctl output file here", "zh": "将 smartctl 输出文件拖放到此处"},
    "click_browse": {"en": "or click to browse", "zh": "或点击选择文件"},
    "or_paste": {"en": "or", "zh": "或"},
    "paste_placeholder": {"en": "Paste smartctl output...", "zh": "粘贴 smartctl 输出内容..."},
    "analyze_btn": {"en": "Analyze", "zh": "分析"},
    "analyzing": {"en": "Analyzing...", "zh": "分析中..."},
    "new_analysis": {"en": "New Analysis", "zh": "新建分析"},
    "error_title": {"en": "Error", "zh": "错误"},
    "not_found": {"en": "Not Found", "zh": "未找到"},
    "no_attrs": {"en": "No attributes", "zh": "无 SMART 属性"},
    "no_file": {"en": "No file data", "zh": "未读取到文件数据"},
    "lang_en": {"en": "English", "zh": "英文"},
    "lang_zh": {"en": "Chinese", "zh": "中文"},
    # Result labels
    "risk": {"en": "Risk", "zh": "风险等级"},
    "score": {"en": "Score", "zh": "评分"},
    "confidence": {"en": "Confidence", "zh": "置信度"},
    "life": {"en": "Life", "zh": "剩余寿命"},
    "firmware": {"en": "Firmware", "zh": "固件"},
    "yes": {"en": "Yes", "zh": "是"},
    "no": {"en": "No", "zh": "否"},
    "verified": {"en": "Verified", "zh": "数据真实"},
    "reset": {"en": "Reset", "zh": "清零检测"},
    "refurb": {"en": "Refurbish", "zh": "翻新检测"},
    "summary": {"en": "Summary", "zh": "分析摘要"},
    "evidence": {"en": "Evidence", "zh": "分析证据"},
    "smart_title": {"en": "SMART Attributes", "zh": "SMART 属性"},
    "th_id": {"en": "ID", "zh": "编号"},
    "th_name": {"en": "Name", "zh": "名称"},
    "th_val": {"en": "Val", "zh": "当前值"},
    "th_worst": {"en": "Worst", "zh": "最差值"},
    "th_thr": {"en": "Thr", "zh": "阈值"},
    "th_raw": {"en": "Raw", "zh": "原始值"},
    "th_status": {"en": "Status", "zh": "状态"},
    "status_ok": {"en": "OK", "zh": "正常"},
    "status_fail": {"en": "FAIL", "zh": "异常"},
}

def T(key, lang="en"):
    d = L10N.get(key)
    return d.get(lang, d.get("en", key)) if d else key

_PAGE_TPL = """<!DOCTYPE html><html lang={lang}><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>SSD Inspector Pro</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f5f6fa;color:#2c3e50}}
.header{{background:linear-gradient(135deg,#2c3e50,#3498db);color:#fff;padding:20px 40px;display:flex;align-items:center;justify-content:space-between}}
.header h1{{font-size:24px;margin:0}}.header p{{opacity:.8;margin:2px 0 0;font-size:14px}}
.lang-btn{{background:rgba(255,255,255,.15);color:#fff;border:1px solid rgba(255,255,255,.3);padding:6px 16px;border-radius:6px;cursor:pointer;font-size:13px;transition:.2s}}
.lang-btn:hover{{background:rgba(255,255,255,.25)}}
.container{{max-width:1200px;margin:0 auto;padding:20px}}
.card{{background:#fff;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.08);padding:20px;margin-bottom:20px}}
.upload-zone{{border:2px dashed #3498db;border-radius:12px;padding:40px;text-align:center;cursor:pointer;transition:.2s}}
.upload-zone:hover{{border-color:#2980b9;background:#ebf5fb}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:8px 12px;border-bottom:1px solid #ecf0f1}}
th{{background:#34495e;color:#fff;font-weight:600}}
tr.fail{{background:#fde8e8}}tr:hover{{background:#f1f2f6}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:15px 0}}
.stat{{text-align:center;padding:15px;background:#f8f9fa;border-radius:8px;position:relative}}
.stat .val{{font-size:24px;font-weight:bold;margin:4px 0}}
.stat .lbl{{font-size:12px;color:#7f8c8d;text-transform:uppercase;letter-spacing:.5px}}
.evidence-item{{padding:8px 12px;margin:4px 0;border-radius:4px;font-size:13px}}
.ev-CRITICAL{{background:#fde8e8;border-left:3px solid #e74c3c}}
.ev-RISK{{background:#fef5e7;border-left:3px solid #e67e22}}
.ev-WARNING{{background:#fef9e7;border-left:3px solid #f1c40f}}
.ev-INFO{{background:#eaf2f8;border-left:3px solid #3498db}}
#loading{{display:none;text-align:center;padding:40px}}
@media(prefers-color-scheme:dark){{body{{background:#1a1a2e;color:#e0e0e0}}.card{{background:#16213e;color:#e0e0e0;border:1px solid #0f3460}}.header{{background:linear-gradient(135deg,#16213e,#0f3460)}}table{{background:#16213e}}th{{background:#0f3460}}td{{border-color:#333}}.stat{{background:#1a1a2e}}.upload-zone{{border-color:#0f3460}}input,textarea{{background:#1a1a2e;color:#e0e0e0;border-color:#333}}.evidence-item.ev-INFO{{background:#1a1a3e}}}}</style></head><body>
<div class=header><div><h1>SSD Inspector Pro</h1><p>{subtitle}</p></div>
<button class=lang-btn onclick=toggleLang()>{toggle_label}</button></div>
<div class=container>
<div class=card><h2>{load_data}</h2>
<form id=uf action=/analyze method=post enctype=multipart/form-data>
<div class=upload-zone id=dz onclick=document.getElementById("fi").click()>
<p style=font-size:18px>{drop_hint}</p><p style=color:#7f8c8d>{click_browse}</p>
<input type=file id=fi name=file accept=.txt,.json,.log style=display:none>
</div></form>
<p style=text-align:center;color:#95a5a6>{or_paste}</p>
<textarea id=ta rows=4 style="width:100%;padding:10px;border:1px solid #ddd;border-radius:6px;font-family:monospace;font-size:12px" placeholder="{paste_ph}"></textarea>
<button class=btn onclick=sp() style="margin-top:8px;padding:8px 20px;background:#3498db;color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:14px">{analyze_btn}</button>
</div>
<div id=loading style=display:none;text-align:center;padding:40px><p style=color:#7f8c8d>{analyzing}</p></div>
<div id=r></div></div>
<script>
function getCookie(n){{var c=document.cookie.match(new RegExp('(^| )'+n+'=([^;]+)'));return c?c[2]:''}}
function toggleLang(){{var l=getCookie('lang')=='zh'?'en':'zh';document.cookie='lang='+l+';path=/;max-age=86400';location.reload()}}
document.getElementById("fi").onchange=function(){{if(this.files.length)document.getElementById("uf").submit()}};
document.getElementById("dz").ondragover=function(e){{e.preventDefault()}};
document.getElementById("dz").ondrop=function(e){{e.preventDefault();document.getElementById("fi").files=e.dataTransfer.files;if(document.getElementById("fi").files.length)document.getElementById("uf").submit()}};
async function sp(){{var t=document.getElementById("ta").value.trim();if(!t)return;
document.getElementById("loading").style.display="block";
var r=await fetch("/analyze_text",{{method:"POST",headers:{{"Content-Type":"text/plain"}},body:t}});
document.getElementById("r").innerHTML=await r.text();
document.getElementById("loading").style.display="none"}}
</script></body></html>"""


def _page(lang):
    toggle_to = "zh" if lang == "en" else "en"
    toggle_label = T("lang_" + toggle_to, lang)
    return _PAGE_TPL.format(
        lang=lang, subtitle=T("subtitle", lang),
        toggle_label=toggle_label,
        load_data=T("load_data", lang),
        drop_hint=T("drop_hint", lang),
        click_browse=T("click_browse", lang),
        or_paste=T("or_paste", lang),
        paste_ph=T("paste_placeholder", lang),
        analyze_btn=T("analyze_btn", lang),
        analyzing=T("analyzing", lang),
    )


class H(http.server.BaseHTTPRequestHandler):
    def _lang(self):
        c = self.headers.get("Cookie", "")
        m = cookies.SimpleCookie(c)
        return m.get("lang", "en").value if "lang" in m else "en"

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p in ("/", "/index.html"):
            lang = self._lang()
            self._html(200, _page(lang), lang)
        else:
            self._html(404, "<h1>Not Found</h1>", "en")

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        lang = self._lang()
        if p == "/analyze": self._upload(lang)
        elif p == "/analyze_text": self._text(lang)
        else: self._html(404, "<h1>Not Found</h1>", lang)

    def _upload(self, lang):
        blen = int(self.headers["Content-Length"])
        body = self.rfile.read(blen)
        bdy = self.headers["Content-Type"].split("boundary=")[-1].encode()
        for p in body.split(b"--" + bdy):
            if b'filename="' in p:
                hd = p.find(b"\r\n\r\n")
                if hd > 0:
                    self._go(p[hd+4:].rstrip(b"\r\n--").decode("utf-8", "replace"), lang)
                    return
        self._html(400, f"<h1>{T('not_found',lang)}</h1>", lang)

    def _text(self, lang):
        blen = int(self.headers["Content-Length"])
        self._go(self.rfile.read(blen).decode("utf-8", "replace"), lang)

    def _go(self, text, lang):
        try:
            pkg = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            sys.path.insert(0, pkg)
            from app.parser import parse_smartctl_output
            from app.analyzer import Analyzer
            d = parse_smartctl_output(text)
            r = Analyzer().analyze(d)
            self._html(200, self._result(d, r, lang), lang)
        except Exception as e:
            import traceback
            self._html(200, f"<div class=card><h2>{T('error_title',lang)}</h2><pre style=color:red>{e}\n{traceback.format_exc()}</pre></div>", lang)

    def _result(self, data, result, lang):
        dev = data.device_info
        rc = {"LOW":"#27ae60","MEDIUM":"#f39c12","HIGH":"#e67e22","CRITICAL":"#e74c3c"}
        c = rc.get(result.risk_level.value, "#95a5a6")
        life = f"{result.remaining_life:.1f}%" if result.remaining_life else "N/A"

        ev = "".join(
            f'<div class="evidence-item ev-{e.severity.value}"><strong>{e.severity.value}</strong> [{e.rule_name}] {e.message}<br><small>{e.detail}</small></div>'
            for e in result.evidence
        )
        at = "".join(
            f"<tr{' class=fail' if a.is_critical() else ''}><td>{a.id}</td><td>{a.name}</td><td>{a.normalized}</td><td>{a.worst}</td><td>{a.threshold or '-'}</td><td>{a.raw:,}</td><td>{T('status_fail',lang) if a.is_critical() else T('status_ok',lang)}</td></tr>"
            for a in sorted(data.attributes.values(), key=lambda x: x.id)
        ) or f'<tr><td colspan=7 style=text-align:center;color:#95a5a6>{T("no_attrs",lang)}</td></tr>'

        yes_no = lambda v: T("yes",lang) if v else T("no",lang)

        return f"""<div class=card><div class=grid>
<div class=stat><div class=lbl>{T("risk",lang)}</div><div class=val style=color:{c}>{result.risk_level.value}</div></div>
<div class=stat><div class=lbl>{T("score",lang)}</div><div class=val>{result.score.total_score}/{result.score.max_score}</div></div>
<div class=stat><div class=lbl>{T("confidence",lang)}</div><div class=val>{result.confidence_score:.0f}%</div></div>
<div class=stat><div class=lbl>{T("life",lang)}</div><div class=val>{life}</div></div></div>
<p><strong>{dev.vendor} {dev.model_name}</strong> - {dev.serial_number}<br>
{T('firmware',lang)}: {dev.firmware_version} | {dev.interface_type.value} | {dev.capacity_gib():.1f} GiB<br>
{T('verified',lang)}: {yes_no(result.verified)} | {T('reset',lang)}: {yes_no(result.reset_detected)} | {T('refurb',lang)}: {yes_no(result.refurbish_detected)}</p>
<h3>{T("summary",lang)}</h3><p>{result.summary}</p></div>
<div class=card><h3>{T("evidence",lang)} ({len(result.evidence)})</h3>{ev}</div>
<div class=card><h3>{T("smart_title",lang)} ({len(data.attributes)})</h3>
<table><tr><th>{T("th_id",lang)}</th><th>{T("th_name",lang)}</th><th>{T("th_val",lang)}</th><th>{T("th_worst",lang)}</th><th>{T("th_thr",lang)}</th><th>{T("th_raw",lang)}</th><th>{T("th_status",lang)}</th></tr>{at}</table></div>
<p style=text-align:center><button class=btn onclick='document.getElementById("r").innerHTML=""' style="padding:8px 20px;background:#3498db;color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:14px">{T("new_analysis",lang)}</button></p>"""

    def _html(self, status, html, lang="en"):
        self.send_response(status)
        self.send_header("Content-Type", "text/html;charset=utf-8")
        self.send_header("Set-Cookie", f"lang={lang}; path=/; max-age=86400")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def log_message(self, *a): pass


def run_gui(port=0):
    pkg = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, pkg)
    s = http.server.HTTPServer(("127.0.0.1", port), H)
    p = s.server_address[1]
    print(f"SSD Inspector Pro GUI running at http://127.0.0.1:{p}")
    threading.Thread(target=lambda: webbrowser.open(f"http://127.0.0.1:{p}"), daemon=True).start()
    try: s.serve_forever()
    except KeyboardInterrupt: s.shutdown()
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(run_gui())
