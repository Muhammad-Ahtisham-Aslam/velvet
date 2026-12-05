#!/usr/bin/env python3
"""
Velvet System builder — generates the protected portal set from the
original uploaded HTML files, keeping the UI pixel-identical.

Run:  python3 build.py
Outputs into ./velvet-system/
"""
import json, re, os

SRC = '/home/user/uploads'
OUT = '/home/user/velvet-system'

def read(name):
    with open(os.path.join(SRC, name), encoding='utf-8') as f:
        return f.read()

def write(name, content):
    path = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  ✓ {name}  ({len(content)/1024:.1f} KB)")

def replace_all(html, old, new, label):
    n = html.count(old)
    assert n >= 1, f"ANCHOR NOT FOUND: {label} ({old[:60]})"
    print(f"  ↳ {label}: replaced {n}x")
    return html.replace(old, new)

def replace_once(html, old, new, label):
    n = html.count(old)
    assert n >= 1, f"ANCHOR NOT FOUND: {label} ({old[:60]})"
    print(f"  ↳ {label}: replaced {n}x (once)")
    return html.replace(old, new, 1)

def extract_balanced(html, start_marker, open_tag='div'):
    """Extract a balanced block of <div>...</div> starting at start_marker."""
    i = html.find(start_marker)
    assert i != -1, f"start marker not found: {start_marker[:60]}"
    depth = 0
    pat = re.compile(r'<(/?)div(?=[\s>])', re.I)
    pos = i
    end = None
    for m in pat.finditer(html, i):
        if m.group(1) == '':
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                end = html.find('>', m.start()) + 1
                break
    assert end, "unbalanced div block"
    return html[i:end]

HEAD_SHIELD = (
    '<script src="velvet-core.js"></script>\n'
    '<script>\n'
    '  /* SECURITY SHIELD — injected by Velvet build */\n'
    '  window.VS && VS.guard.requireManagement("__TAG__");\n'
    '</script>\n'
)

# Member-level shield: any valid Velvet session (management OR ordinary member)
MEMBER_SHIELD = (
    '<script src="velvet-core.js"></script>\n'
    '<script>\n'
    '  /* SECURITY SHIELD (member-level) — injected by Velvet build */\n'
    '  window.VS && VS.guard.requireMember("__TAG__");\n'
    '</script>\n'
)

landing = read('landingpage.html')
unified = read('THE_VELVET_UNIFIED_PORTAL.html')
console = read('Thevelvatportal-2.html')
bms     = read('velvetBMS.html')

# ------------------------------------------------------------
# Landing se PUBLIC image-change options REMOVE (Ahtisham ke
# Master Control se hi images change hongi ab).
# Display logic (saved logo/photo dikhana) waise hi rehta hai.
# ------------------------------------------------------------
print('• landing cleanup (upload options remove)')
n_logo_lbl = len(re.findall(r'<label for="logoUploadInput".*?</label>\s*', landing, re.S))
landing = re.sub(r'<label for="logoUploadInput".*?</label>\s*', '', landing, flags=re.S)
landing = re.sub(r'<input id="logoUploadInput"[^>]*/>\s*', '', landing)

n_bld = len(re.findall(r'<div class="absolute top-28 right-8 sm:right-12 z-20">.*?</div>\s*', landing, re.S))
landing = re.sub(r'<div class="absolute top-28 right-8 sm:right-12 z-20">.*?</div>\s*', '', landing, flags=re.S)

n_gal = len(re.findall(r'<label class="absolute bottom-[^>]*>Change[^<]*<input[^>]*gallery-input[^>]*/></label>\s*', landing, re.S))
landing = re.sub(r'<label class="absolute bottom-[^>]*>Change[^<]*<input[^>]*gallery-input[^>]*/></label>\s*', '', landing, flags=re.S)

n_note = len(re.findall(r'<p class="text-xs text-\[#9C9482\] tracking-wide">Har photo ke upar.*?</p>\s*', landing, re.S))
landing = re.sub(r'<p class="text-xs text-\[#9C9482\] tracking-wide">Har photo ke upar.*?</p>\s*', '', landing, flags=re.S)

n_js1 = len(re.findall(r"document\.getElementById\('logoUploadInput'\)\.addEventListener\('change', \(e\) => \{.*?\}\);\s*", landing, re.S))
landing = re.sub(r"document\.getElementById\('logoUploadInput'\)\.addEventListener\('change', \(e\) => \{.*?\}\);\s*", '', landing, flags=re.S)
n_js2 = len(re.findall(r"document\.getElementById\('buildingUploadInput'\)\.addEventListener\('change', \(e\) => \{.*?\}\);\s*", landing, re.S))
landing = re.sub(r"document\.getElementById\('buildingUploadInput'\)\.addEventListener\('change', \(e\) => \{.*?\}\);\s*", '', landing, flags=re.S)
n_js3 = len(re.findall(r"\(function initGallery\(\) \{.*?\}\)\(\);\s*", landing, re.S))
landing = re.sub(r"\(function initGallery\(\) \{.*?\}\)\(\);\s*", '', landing, flags=re.S)

print(f'  ↳ logo upload: {n_logo_lbl}x, building photo btn: {n_bld}x, gallery change: {n_gal}x, note: {n_note}x, JS handlers: {n_js1+n_js2+n_js3}x')

bundle = json.loads(re.search(
    r'<script type="application/json" id="velvet-modules-bundle">(.*?)</script>',
    unified, re.S).group(1))

# ============================================================
# 1) index.html — official landing (public)
#    (nayi landing pehle se apply.html/gateway.html pe wired hai)
# ============================================================
print('• index.html')
idx = landing.replace('onclick="openApplyModal()"', "onclick=\"location.href='apply.html'\"")
write('index.html', idx)

# ============================================================
# 2) apply.html — the application form ONLY (public)
# ============================================================
print('• apply.html')
cand = bundle['candidates']
cand_style = re.search(r'<style>(.*?)</style>', cand, re.S).group(1)
form_html  = re.search(r'(<section id="formSection".*?</section>)', cand, re.S).group(1)
success_html = extract_balanced(cand, '<div id="successModal"')

compress_fn = re.search(r'function compressImage\(file, maxWidth, maxHeight, quality, callback\) \{.*?\n  \}', cand, re.S).group(0)
submit_fn   = re.search(r'async function handleCandidateSubmit\(e\) \{.*?\n  \}', cand, re.S).group(0)
clean_fn    = re.search(r'function cleanInstaUrl\(url\) \{.*?\n  \}', cand, re.S).group(0)
toggle_fn   = re.search(r'function toggleModal\(id, show\) \{.*?\n  \}', cand, re.S).group(0)

apply = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>THE VELVET — Membership Application</title>
<script src="https://cdn.tailwindcss.com"></script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<style>{cand_style}
  html {{ scroll-behavior: smooth; }}
</style>
</head>
<body class="min-h-screen pb-12">

  <!-- HEADER (display only — no controls, no access options) -->
  <header class="border-b border-purple-900/50 bg-black/40 sticky top-0 z-40 backdrop-blur-md">
    <div class="max-w-6xl mx-auto px-4 py-3 flex items-center justify-center gap-3">
      <div class="flex items-center gap-3">
        <div class="relative">
          <img id="headerLogoImg" src="" alt="Velvet Logo" class="w-10 h-10 rounded-full object-cover border-2 border-fuchsia-500 hidden" />
          <div id="headerLogoFallback" class="w-10 h-10 rounded-full btn-gradient flex items-center justify-center font-bold text-white shadow-lg">V</div>
        </div>
        <div>
          <h1 class="text-lg sm:text-xl font-extrabold tracking-wider bg-gradient-to-r from-fuchsia-400 via-pink-400 to-purple-300 bg-clip-text text-transparent">THE VELVET</h1>
          <p class="text-[9px] sm:text-[10px] text-purple-300/60 uppercase tracking-widest">Candidate Registration Portal</p>
        </div>
      </div>
    </div>
  </header>

  <!-- MAIN -->
  <main class="max-w-6xl mx-auto px-4 pt-6 sm:pt-8 space-y-8">
    {form_html}
  </main>

  <!-- SUCCESS MODAL (exact original) -->
  {success_html}

<script src="velvet-core.js"></script>
<script>
  /* ============================================================
     APPLY-ONLY BUILD — pure application form.
     No login, no review board, no import/export, no admin tools.
     Writes into the SAME VelvetPortalDB 'candidates' store that
     the management Review Board reads — the flow is unchanged.
     ============================================================ */
  var DB_NAME = 'VelvetPortalDB';
  var DB_VERSION = 1;
  var db = null;
  var candidates = [];
  var logoUrl = '';
  var isLoggedIn = false;

  function initDB() {{
    return new Promise(function (resolve, reject) {{
      var request = indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = function (e) {{
        db = e.target.result;
        if (!db.objectStoreNames.contains('candidates')) db.createObjectStore('candidates', {{ keyPath: 'id' }});
        if (!db.objectStoreNames.contains('adminProfiles')) db.createObjectStore('adminProfiles', {{ keyPath: 'id' }});
        if (!db.objectStoreNames.contains('settings')) db.createObjectStore('settings', {{ keyPath: 'key' }});
      }};
      request.onsuccess = function (e) {{ db = e.target.result; resolve(db); }};
      request.onerror = function (e) {{ reject(e.target.error); }};
    }});
  }}

  function dbPut(storeName, value) {{
    /* mirror every stored candidate into the system vault (total backup) */
    if (storeName === 'candidates' && window.VS) {{ try {{ VS.vault.mirrorApplication(value); }} catch (_) {{}} }}
    return new Promise(function (resolve, reject) {{
      var tx = db.transaction(storeName, 'readwrite');
      tx.objectStore(storeName).put(value);
      tx.oncomplete = function () {{ resolve(); }};
      tx.onerror = function () {{ reject(tx.error); }};
    }});
  }}

  function dbGetAll(storeName) {{
    return new Promise(function (resolve, reject) {{
      var tx = db.transaction(storeName, 'readonly');
      var req = tx.objectStore(storeName).getAll();
      req.onsuccess = function () {{ resolve(req.result); }};
      req.onerror = function () {{ reject(req.error); }};
    }});
  }}

  function clearApplyForm() {{
    document.getElementById('applyForm').reset();
  }}

  function renderLogo() {{
    var img = document.getElementById('headerLogoImg');
    var fallback = document.getElementById('headerLogoFallback');
    if (logoUrl) {{
      img.src = logoUrl;
      img.classList.remove('hidden');
      fallback.classList.add('hidden');
    }} else {{
      img.classList.add('hidden');
      fallback.classList.remove('hidden');
    }}
  }}

  {clean_fn}

  {toggle_fn}

  {compress_fn}

  {submit_fn}

  window.onload = async function () {{
    try {{ await initDB(); }} catch (e) {{ console.error('DB init failed', e); }}
    try {{
      var logoSetting = await new Promise(function (r) {{
        if (!db || !db.objectStoreNames.contains('settings')) return r(null);
        var tx = db.transaction('settings', 'readonly');
        var rq = tx.objectStore('settings').get('logo');
        rq.onsuccess = function () {{ r(rq.result); }};
        rq.onerror = function () {{ r(null); }};
      }});
      logoUrl = logoSetting ? logoSetting.val : '';
    }} catch (e) {{ logoUrl = ''; }}
    try {{ candidates = await dbGetAll('candidates'); }} catch (e) {{ candidates = []; }}
    renderLogo();
  }};
</script>
</body>
</html>
'''
write('apply.html', apply)

# ============================================================
# 3) portal.html — NEON VAULT console (management only)
# ============================================================
print('• portal.html')
port = replace_all(console, '<title>NEON VAULT — Core Management Console</title>',
                    '<title>NEON VAULT — Core Management Console</title>\n' +
                    MEMBER_SHIELD.replace('__TAG__', 'neon-vault-console'),
                    'member security shield inject')
write('portal.html', port)

# ============================================================
# 3b) queens.html — Hall of Queens (any logged-in member)
# ============================================================
print('• queens.html')
q = replace_all(bundle['queens'], '<title>Velvet Club — Hall of Queens & Leadership Archives</title>',
                '<title>Velvet Club — Hall of Queens & Leadership Archives</title>\n' +
                MEMBER_SHIELD.replace('__TAG__', 'hall-of-queens'),
                'member security shield inject')
write('queens.html', q)

# ============================================================
# 4) unified.html — unified portal (management only) + CF junk strip
# ============================================================
print('• unified.html')
uni = replace_all(unified, '<title>THE VELVET — Unified Executive Portal</title>',
                  '<title>THE VELVET — Unified Executive Portal</title>\n' +
                  HEAD_SHIELD.replace('__TAG__', 'unified-portal'),
                  'security shield inject')
cf = uni.find('<script>(function(){function c(){var b=a.contentDocument')
if cf != -1:
    end = uni.find('</script>', cf)
    uni = uni[:cf] + '<!-- stripped: dead Cloudflare probe script -->' + uni[end + len('</script>'):]
    print('  ↳ stripped dead Cloudflare script')
write('unified.html', uni)

# ============================================================
# 5) bms.html — Velvet BMS (management only; keeps its own login)
# ============================================================
print('• bms.html')
bmsx = replace_all(bms, '<title>Velvet Club · BMS (Pro Layout)</title>',
                   '<title>Velvet Club · BMS (Pro Layout)</title>\n' +
                   HEAD_SHIELD.replace('__TAG__', 'velvet-bms'),
                   'security shield inject')
write('bms.html', bmsx)

# ============================================================
# 5b) BACK BUTTON (sab portals) + PORTAL MOBILE RESPONSIVENESS
# ============================================================
print('• back button (portals) + portal mobile CSS')

BACK_BTN_CSS = '''
    /* VELVET BACK BUTTON — build-injected */
    #velvetBackBtn {
      position: fixed; left: 14px; bottom: 14px; z-index: 99990;
      width: 46px; height: 46px; border-radius: 50%;
      border: 1.5px solid rgba(246, 207, 93, 0.55);
      background: linear-gradient(145deg, #171227, #0a0a12);
      color: #f6cf5d; font: 900 20px/44px 'Orbitron', sans-serif; text-align: center;
      text-decoration: none; cursor: pointer;
      box-shadow: 0 8px 22px rgba(0, 0, 0, 0.55), 0 0 14px rgba(246, 207, 93, 0.18);
      transition: transform .15s, border-color .15s;
    }
    #velvetBackBtn:hover { transform: translateY(-2px); border-color: #f6cf5d; }
    @media (max-width: 640px) {
      #velvetBackBtn { left: 10px; bottom: 10px; width: 42px; height: 42px; line-height: 40px; font-size: 18px; }
    }
'''

BACK_BTN_JS = '''
  /* VELVET BACK BUTTON — build-injected */
  (function () {
    var b = document.getElementById('velvetBackBtn');
    if (!b) return;
    b.addEventListener('click', function (e) {
      e.preventDefault();
      /* wapis gateway pe — portals ka entry point gateway hi hai,
         fresh tab / deep history dono cases mein predictable */
      try { location.href = 'gateway.html'; } catch (_) {}
    });
  })();
'''

BACK_SNIPPET = (
    '<!-- VELVET BACK BUTTON (build-injected) -->\n'
    '<style>' + BACK_BTN_CSS + '</style>\n'
    '<a href="#" id="velvetBackBtn" title="Wapis jao (Back)" aria-label="Back">&#8592;</a>\n'
    '<script>' + BACK_BTN_JS + '</script>\n'
)

PORTAL_MOBILE_CSS = '''
  /* ============================================================
     MOBILE RESPONSIVENESS — Velvet build injection (portal only)
     ============================================================ */
  @media (max-width: 640px) {
    html { -webkit-text-size-adjust: 100%; }
    /* iOS: input focus par keyboard-zoom band */
    select, input, textarea { font-size: 16px !important; }
    /* HEADER: Export/Import/Seed/Reset buttons agli line pe wrap */
    header .flex.items-center.gap-3 { flex-wrap: wrap !important; row-gap: 8px; }
    header .flex.items-center.gap-3 > button { flex-shrink: 0; }
    /* compact sticky header */
    header > div { padding: 8px 10px !important; gap: 8px !important; }
    /* tighter cards — zyada content nazar aaye */
    main { padding-top: 14px !important; }
    .card-panel { padding: 14px !important; border-radius: 16px !important; }
    /* popups: chhoti screen pe poori scrollable */
    #popupOverlay, #loginAsOverlay { align-items: flex-start !important; overflow-y: auto !important; }
    #popupBox, #loginAsOverlay > div {
      max-height: calc(100vh - 28px) !important;
      overflow-y: auto !important;
      padding: 16px !important;
    }
    /* TABLES: sirf aadha hissa nazar — horizontal swipe se baqi dekho */
    .overflow-x-auto {
      max-width: 100% !important;
      overflow-x: auto !important;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: thin;
      padding-bottom: 6px;
    }
    .overflow-x-auto table { min-width: 640px; }
    /* koi bhi JS-rendered cheez page ko wide na kheenche */
    main { overflow-x: clip; }
    section.card-panel { max-width: 100%; }
    /* mini 2-col grids thora khule */
    .grid.grid-cols-2 { gap: 8px !important; }
  }
  @media (max-width: 380px) {
    .card-panel { padding: 12px !important; }
  }
'''

def inject_back(htmlx, label):
    assert '</body>' in htmlx, f'</body> not found for {label}'
    out = htmlx.replace('</body>', BACK_SNIPPET + '</body>', 1)
    print(f'  ↳ back button: {label}')
    return out

port = replace_once(port, '</head>', '<style>' + PORTAL_MOBILE_CSS + '</style>\n</head>', 'portal mobile CSS')
port = inject_back(port, 'portal.html')
q    = inject_back(q, 'queens.html')
uni  = inject_back(uni, 'unified.html')
bmsx = inject_back(bmsx, 'bms.html')
write('portal.html', port)
write('queens.html', q)
write('unified.html', uni)
write('bms.html', bmsx)

# ============================================================
# 6) master/THE_VELVET_MASTER.html — the whole system, one file
# ============================================================
print('• master/THE_VELVET_MASTER.html')

m_land = landing
m_land = replace_all(m_land, "onclick=\"location.href='apply.html'\"",
                     'onclick="parent.MASTER.gotoApply()"', 'Apply buttons → master apply tab')
m_land = replace_all(m_land, '<a href="gateway.html" onclick="handlePortalLogin(event)"',
                     '<a href="#" onclick="parent.MASTER.gotoGate();return false"', 'Member Login links → master gate')
m_land = m_land.replace('<a href="gateway.html"', '<a href="#" onclick="parent.MASTER.gotoGate();return false"')
print('  ↳ plain gateway anchors neutralised')

apply_inner = apply.replace('<script src="velvet-core.js"></script>\n<script>', '<script>')

master_tpl = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>THE VELVET — MASTER FILE (All-in-One System)</title>
<script src="../velvet-core.js"></script>
<style>
  :root { --gold:#f6cf5d; --line:rgba(246,207,93,.22); }
  * { box-sizing: border-box; }
  body { margin:0; background:#05060a; color:#e8eaf2; font-family:'Segoe UI',sans-serif; }

  #gate {
    position:fixed; inset:0; z-index:60; display:flex; flex-direction:column; align-items:center; justify-content:center;
    background: radial-gradient(800px 460px at 80% -10%, rgba(120,60,200,.18), transparent 60%),
                radial-gradient(700px 420px at -10% 110%, rgba(212,175,55,.12), transparent 60%), #05060a;
    padding: 22px 14px; overflow:auto;
  }
  .crest { width:78px;height:78px;border-radius:20px;border:1.5px solid rgba(246,207,93,.55);
    background:linear-gradient(145deg,#171227,#0a0a12); display:flex;align-items:center;justify-content:center;
    margin-bottom:14px; box-shadow:0 0 30px rgba(246,207,93,.16); overflow:hidden; }
  .crest img { width:100%;height:100%;object-fit:cover;display:none; }
  .crest span { font-family:Orbitron,sans-serif; font-size:30px; font-weight:900; color:var(--gold); }
  .brand { font-family:Orbitron,sans-serif; font-weight:900; font-size:clamp(20px,4vw,26px); letter-spacing:.34em; text-indent:.34em;
    background:linear-gradient(120deg,#fbe9a6,#f6cf5d 45%,#caa53d); -webkit-background-clip:text; background-clip:text;
    -webkit-text-fill-color:transparent; text-align:center; margin:0; }
  .sub { color:rgba(232,234,242,.55); letter-spacing:.4em; text-indent:.4em; font-size:10px; text-transform:uppercase; margin-top:8px; text-align:center; }
  .gcard { width:100%; max-width:440px; background:linear-gradient(160deg,rgba(22,18,36,.9),rgba(9,9,16,.95));
    border:1px solid var(--line); border-radius:22px; padding:24px; margin-top:20px;
    box-shadow:0 24px 60px rgba(0,0,0,.6); }
  .gfield { margin-top:14px; }
  .gfield label { display:block; font-size:10px; letter-spacing:.22em; text-transform:uppercase;
    color:rgba(246,207,93,.6); margin-bottom:6px; font-weight:800; }
  .gfield input { width:100%; padding:12px 14px; border-radius:12px; background:rgba(5,6,12,.8);
    border:1px solid rgba(246,207,93,.24); color:#e8eaf2; font:600 14px 'Segoe UI'; outline:none; }
  .gfield input:focus { border-color:var(--gold); }
  .gbtn { width:100%; margin-top:18px; padding:12px; border:none; border-radius:12px; cursor:pointer;
    font:900 12px Orbitron,sans-serif; letter-spacing:.2em; text-transform:uppercase; color:#171104;
    background:linear-gradient(120deg,#fbe9a6,#f6cf5d 55%,#d9a93c); box-shadow:0 10px 24px rgba(246,207,93,.28); }
  .gerr { display:none; margin-top:12px; padding:9px 13px; border-radius:10px; background:rgba(70,8,20,.55);
    border:1px solid rgba(244,63,94,.4); color:#fecdd3; font-size:13px; text-align:center; }

  #app { display:none; flex-direction:column; min-height:100vh; }
  nav.bar { position:sticky; top:0; z-index:50; background:rgba(8,7,14,.92); backdrop-filter:blur(10px);
    border-bottom:1px solid var(--line); display:flex; align-items:center; gap:8px; padding:9px 12px;
    overflow-x:auto; white-space:nowrap; }
  .tab { border:1px solid transparent; background:transparent; color:rgba(232,234,242,.6); cursor:pointer;
    font:700 12px Orbitron,sans-serif; letter-spacing:.06em; padding:7px 13px; border-radius:999px; transition:.15s; flex-shrink:0; }
  .tab:hover { color:#f6cf5d; }
  .tab.active { color:#171104; background:linear-gradient(120deg,#fbe9a6,#f6cf5d 55%,#d9a93c); }
  .bar .spacer { flex:1; }
  .lockbtn { border:1px solid rgba(244,63,94,.4); background:rgba(244,63,94,.1); color:#fda4af; cursor:pointer;
    font:700 11px Orbitron,sans-serif; padding:7px 13px; border-radius:999px; flex-shrink:0; }
  .frames { flex:1; position:relative; }
  .frame { position:absolute; inset:0; width:100%; height:100%; border:none; display:none; background:#0d0205; }
  .frame.active { display:block; }
  .vaultbar { display:flex; gap:10px; align-items:center; padding:8px 12px; border-bottom:1px solid var(--line);
    background:rgba(8,7,14,.85); font-size:12px; color:rgba(232,234,242,.6); flex-wrap:wrap; }
  .vbtn { border:1px solid var(--line); background:rgba(246,207,93,.08); color:var(--gold); cursor:pointer;
    font:700 11px Orbitron,sans-serif; letter-spacing:.08em; padding:7px 14px; border-radius:10px; }
  .vbtn:hover { background:rgba(246,207,93,.16); }
  .note { color:rgba(232,234,242,.4); font-size:11px; }
</style>
</head>
<body>

<!-- ================= SECURITY GATE ================= -->
<div id="gate">
  <div class="crest"><img id="mCrestImg" alt="" /><span id="mCrestLetter">V</span></div>
  <h1 class="brand">THE VELVET</h1>
  <div class="sub">Master File · Secure Gateway · Restricted</div>
  <div class="gcard">
    <form id="mGateForm" autocomplete="off">
      <div class="gfield" style="margin-top:0;">
        <label>Username or Email</label>
        <input id="mGateId" type="text" placeholder="Member username or email" required />
      </div>
      <div class="gfield">
        <label>Password</label>
        <input id="mGatePass" type="password" placeholder="••••••••" required />
      </div>
      <div class="gerr" id="mGateErr"></div>
      <button class="gbtn" type="submit" id="mGateBtn">Unlock Master System</button>
    </form>
    <p style="color:rgba(232,234,242,.45); font-size:11.5px; margin-top:14px; text-align:center; line-height:1.6;">
      Management login unlocks every portal inside this file.<br/>Ordinary members see nothing beyond the gate.
    </p>
  </div>
</div>

<!-- ================= APP ================= -->
<div id="app">
  <div class="vaultbar">
    <span style="font-family:Orbitron; font-weight:800; color:var(--gold); letter-spacing:.18em; font-size:11px;">DATA VAULT</span>
    <button class="vbtn" onclick="MASTER.exportAll()">⬇ Export Total Backup</button>
    <button class="vbtn" onclick="document.getElementById('mImportFile').click()">♻️ Import / Restore</button>
    <input type="file" id="mImportFile" accept=".json,application/json" style="display:none;" />
    <span class="note">one JSON file = the entire app (all databases + stored keys)</span>
  </div>
  <nav class="bar" id="tabbar">
    <button class="tab active" data-tab="landing"   onclick="MASTER.switchTab('landing')">🏰 Official Site</button>
    <button class="tab" data-tab="apply"     onclick="MASTER.switchTab('apply')">📝 Apply</button>
    <button class="tab" data-tab="candidates" onclick="MASTER.switchTab('candidates')">🗂 Candidate Review</button>
    <button class="tab" data-tab="tracker"   onclick="MASTER.switchTab('tracker')">👑 Roster Tracker</button>
    <button class="tab" data-tab="queens"    onclick="MASTER.switchTab('queens')">🏛 Hall of Queens</button>
    <button class="tab" data-tab="bms"       onclick="MASTER.switchTab('bms')">💼 BMS</button>
    <button class="tab" data-tab="admin"     onclick="MASTER.switchTab('admin')">🔐 Cyber Admin</button>
    <span class="spacer"></span>
    <button class="lockbtn" onclick="MASTER.lock()">⏻ Lock</button>
  </nav>
  <div class="frames">
    <iframe id="frame-landing"   class="frame active" title="Official Site"></iframe>
    <iframe id="frame-apply"     class="frame" title="Membership Application"></iframe>
    <iframe id="frame-candidates" class="frame" title="Candidate Review Board"></iframe>
    <iframe id="frame-tracker"   class="frame" title="Roster Tracker"></iframe>
    <iframe id="frame-queens"    class="frame" title="Hall of Queens"></iframe>
    <iframe id="frame-bms"       class="frame" title="Velvet BMS"></iframe>
    <iframe id="frame-admin"     class="frame" title="Cyber Admin"></iframe>
  </div>
</div>

<script type="application/json" id="master-bundle">{modules_json}</script>

<script>
window.MASTER = {
  loaded: {},
  switchTab: function (id) {
    if (!window.MASTER_META[id]) return;
    document.querySelectorAll('.tab').forEach(function (b) {
      b.classList.toggle('active', b.dataset.tab === id);
    });
    document.querySelectorAll('.frame').forEach(function (f) {
      f.classList.toggle('active', f.id === 'frame-' + id);
    });
    if (!MASTER.loaded[id]) {
      document.getElementById('frame-' + id).srcdoc = MASTER_BUNDLE[id] || '';
      MASTER.loaded[id] = true;
    }
  },
  gotoApply: function () { MASTER.switchTab('apply'); },
  gotoGate: function () { MASTER.lock(); },
  exportAll: function () { VS.backup.exportAll().catch(function(e){ VS.toast('Export failed: '+e.message,'error'); }); },
  lock: function () {
    VS.session.destroy();
    document.getElementById('app').style.display = 'none';
    document.getElementById('gate').style.display = 'flex';
    VS.toast('Master system locked.', 'info');
  },
  unlock: function () {
    document.getElementById('gate').style.display = 'none';
    document.getElementById('app').style.display = 'flex';
  }
};

var MASTER_META = { landing:1, apply:1, candidates:1, tracker:1, queens:1, bms:1, admin:1 };
var MASTER_BUNDLE = JSON.parse(document.getElementById('master-bundle').textContent);

(function init() {
  VS.auth.ensureBase().catch(function(){}).then(function () { return VS.vault.readLogo(); })
    .then(function (logo) {
      if (logo) {
        var img = document.getElementById('mCrestImg');
        img.src = logo; img.style.display = 'block';
        document.getElementById('mCrestLetter').style.display = 'none';
      }
      var s = VS.session.read();
      if (s && s.isManagement) { MASTER.unlock(); MASTER.switchTab('landing'); }
      else if (s) { VS.session.destroy(); }
    });

  document.getElementById('mGateForm').addEventListener('submit', function (e) {
    e.preventDefault();
    var btn = document.getElementById('mGateBtn'), err = document.getElementById('mGateErr');
    err.style.display = 'none'; btn.disabled = true; btn.textContent = 'Verifying…';
    VS.auth.login(document.getElementById('mGateId').value, document.getElementById('mGatePass').value)
      .then(function (u) {
        var s = VS.session.create(u);
        if (!s.isManagement) {
          err.innerHTML = 'This member account does not have portal rights.<br/>Portals open with a management login only.';
          err.style.display = 'block';
          VS.session.destroy();
        } else {
          document.getElementById('mGatePass').value = '';
          MASTER.unlock(); MASTER.switchTab('landing');
          VS.toast('Master system unlocked — ' + u.name, 'success');
        }
      })
      .catch(function () { err.textContent = '✖ Invalid credentials — access denied.'; err.style.display = 'block'; })
      .then(function () { btn.disabled = false; btn.textContent = 'Unlock Master System'; });
  });

  document.getElementById('mImportFile').addEventListener('change', function (e) {
    var file = e.target.files && e.target.files[0];
    e.target.value = '';
    if (!file) return;
    VS.backup.importFromFile(file).then(function (payload) {
      var sum = VS.backup.summary(payload);
      if (!confirm('RESTORE TOTAL BACKUP?\\n\\nBackup date: ' + (sum.exportedAt||'unknown') +
        '\\nRecords: ' + sum.total + '\\n\\nThis REPLACES all current data. Page will reload.')) return;
      return VS.backup.restore(payload).then(function () {
        alert('Restored. Reloading…'); location.reload();
      });
    }).catch(function (err) { VS.toast(err.message, 'error'); });
  });
})();
</script>
</body>
</html>
'''

modules = {
    'landing': m_land,
    'apply': apply_inner,
    'candidates': bundle['candidates'],
    'tracker': bundle['tracker'],
    'queens': bundle['queens'],
    'bms': bms,
    'admin': bundle['admin'],
}
modules_json = json.dumps(modules).replace('</', '<\\/')
write('master/THE_VELVET_MASTER.html', master_tpl.replace('{modules_json}', modules_json))

print('\nAll pages generated ✔')
