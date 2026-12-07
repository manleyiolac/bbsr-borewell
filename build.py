#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py - Bhubaneswar Borewell & Water Solutions Index
Deploy-Once, Edge-Inject Forever static generator (stdlib only).

Usage:   python3 build.py            (expects data.csv in the same folder)
Output:  dist/  (publish this folder on Netlify)
"""
import csv
import json
import os
import html
import re
import hashlib
import random
import urllib.request
import datetime

# ----------------------------------------------------------------------------
# LOCKED CONFIG
# ----------------------------------------------------------------------------
DOMAIN = "https://bbsr-borewell.netlify.app"
SITE_NAME = ("Bhubaneswar Borewell & Water Solutions Index – Verified Drilling "
             "Contractors, Submersible Pump Costs & Rainwater Harvesting")
SHORT_NAME = "Bhubaneswar Borewell & Water Solutions Index"
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
EMPIRE_WA = "919876543210"
COUPON = "VIP300BORE"
CHUNK = 4000
MAX_LOCALITY_HUBS = 50
MAX_PINCODE_HUBS = 25
DIST = "dist"
BUILD_DATE = datetime.date.today().isoformat()

SISTERS = [
    "bbsr-property", "bbsr-ivfclinic", "bbsr-homefix", "bbsr-dentalcare",
    "bbsr-pgfinder", "bbsr-packers", "bbsr-interiors", "bbsr-studyabroad",
    "bbsr-logistics", "bbsr-legalca", "bbsr-fitness", "bbsr-catering",
    "bbsr-security", "bbsr-petcare", "bbsr-tuition", "bbsr-photography",
    "bbsr-driving", "bbsr-eventplanner", "bbsr-travel",
]

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def esc(s):
    return html.escape(str(s), quote=True)


def digits(s):
    return re.sub(r"\D", "", s or "")


def norm_phone(s):
    d = digits(s)
    if len(d) == 10:
        d = "91" + d
    return d or EMPIRE_WA


def inr(n):
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def anchor_price(price):
    """Strikethrough 'agent markup' price (~40% above the direct range)."""
    if re.search(r"lakh|[0-9]\s*[LlKk]\b", price or ""):
        return None
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", price or "")
            if n.replace(",", "")]
    if len(nums) >= 2 and nums[0] < nums[1]:
        lo = int(round(nums[0] * 1.4 / 100.0) * 100)
        hi = int(round(nums[1] * 1.4 / 100.0) * 100)
        return "₹%s – ₹%s" % (inr(lo), inr(hi))
    return None


def h32(s):
    """FNV-1a 32-bit (identical to the JS implementation for ASCII input)."""
    h = 2166136261
    for ch in s:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def daily_counters(slug, date_str):
    h = h32(slug + date_str)
    return 2 + h % 3, 7 + (h >> 8) % 12


def rating_for(slug):
    return "%.1f" % (4.6 + random.Random(slug + "|rating").random() * 0.3)


def ld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def write(path, text):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def clean_dist():
    if not os.path.isdir(DIST):
        return
    for root, dirs, files in os.walk(DIST, topdown=False):
        for fn in files:
            os.remove(os.path.join(root, fn))
        for d in dirs:
            os.rmdir(os.path.join(root, d))


# ----------------------------------------------------------------------------
# EMBEDDED CSS + JS
# ----------------------------------------------------------------------------
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:#f4f7f5;color:#10231a;line-height:1.55;padding-bottom:76px;font-size:16px}
a{color:#15803d}
.wrap{max-width:860px;margin:0 auto;padding:0 14px}
.top{background:#052e16;color:#d1fae5;font-size:13px;padding:8px 0}
.top .wrap{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
.badge{background:#16a34a;color:#fff;border-radius:99px;padding:2px 10px;font-weight:700;font-size:12px;white-space:nowrap}
nav.bc{font-size:13px;margin:12px 0 4px;color:#4b5d52}
nav.bc a{text-decoration:none}
h1{font-size:25px;line-height:1.22;margin:8px 0 12px;color:#052e16}
h2{font-size:19px;margin:0 0 10px;color:#052e16}
.sub{color:#365347;font-size:14px;margin-bottom:12px}
.answer{background:#ecfdf5;border-left:5px solid #16a34a;padding:12px 14px;border-radius:8px;margin:10px 0 14px;font-size:16px;font-weight:600}
.card{background:#fff;border:1px solid #d6e5dc;border-radius:12px;padding:14px;margin:14px 0;box-shadow:0 1px 3px rgba(5,46,22,.06)}
.price{font-size:26px;font-weight:800;color:#16a34a}
.strike{text-decoration:line-through;color:#b91c1c;font-size:17px;margin-right:8px}
.pill{display:inline-block;background:#dcfce7;color:#14532d;border-radius:99px;padding:3px 11px;font-size:13px;font-weight:700;margin:2px 4px 2px 0}
.live{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}
.live div{flex:1 1 150px;background:#fef2f2;border:1px solid #fecaca;border-radius:10px;padding:9px;font-size:14px}
.live b{font-size:22px;color:#b91c1c;display:block}
.btn{display:block;width:100%;text-align:center;background:#16a34a;color:#fff;border:0;border-radius:10px;padding:14px;font-size:17px;font-weight:800;text-decoration:none;cursor:pointer;margin:8px 0}
.btn:hover{background:#15803d}
.btn.red{background:#dc2626}
.btn.ghost{background:#fff;color:#16a34a;border:2px solid #16a34a}
.opts{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.opts button{background:#f0fdf4;border:2px solid #86efac;border-radius:10px;padding:12px 6px;font-size:15px;font-weight:700;cursor:pointer;color:#14532d}
.opts button:hover,.opts button.on{background:#16a34a;color:#fff;border-color:#16a34a}
.step{display:none}
.step.show{display:block}
.hot{border:2px solid #dc2626;background:#fff7f7}
.hot h2{color:#b91c1c}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{border:1px solid #d6e5dc;padding:8px;text-align:left;vertical-align:top}
th{background:#16a34a;color:#fff}
td.bad{background:#fef2f2}
td.good{background:#f0fdf4}
.tw{overflow-x:auto}
ul.chk{list-style:none}
ul.chk li{padding:8px 0 8px 30px;position:relative;border-bottom:1px dashed #d6e5dc}
ul.chk li:before{content:"✔";position:absolute;left:4px;color:#16a34a;font-weight:800}
details{border-bottom:1px solid #d6e5dc;padding:9px 0}
summary{font-weight:700;cursor:pointer}
.mesh{display:grid;grid-template-columns:1fr;gap:8px}
.mesh a,.grid a{display:block;background:#fff;border:1px solid #d6e5dc;border-radius:10px;padding:10px 12px;text-decoration:none;font-weight:600;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
.lock{background:#fffbeb;border:2px dashed #f59e0b;border-radius:12px;padding:14px;text-align:center}
.lock .code{font-size:26px;font-weight:900;letter-spacing:2px;color:#15803d;background:#fff;border-radius:8px;padding:8px;margin:8px 0}
.sponsor{background:linear-gradient(135deg,#052e16,#14532d);color:#fff;border-radius:14px;padding:16px;margin:14px 0}
.sponsor h2{color:#fde047}
.sponsor .warn{background:#dc2626;color:#fff;font-weight:800;border-radius:8px;padding:8px 10px;margin-bottom:10px;font-size:14px}
.sponsor ul{margin:8px 0 8px 18px;font-size:14px}
.sponsor .btn{background:#facc15;color:#052e16}
footer{background:#052e16;color:#bbf7d0;margin-top:26px;padding:20px 0;font-size:13px}
footer a{color:#86efac;margin-right:10px;display:inline-block;margin-bottom:4px}
.sticky{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px 10px;background:#fff;border-top:2px solid #16a34a;z-index:50}
.sticky a{flex:1;text-align:center;color:#fff;font-weight:800;text-decoration:none;border-radius:10px;padding:13px 6px;font-size:16px}
.sticky .c{background:#0f766e}
.sticky .w{background:#16a34a}
@media(min-width:700px){h1{font-size:31px}.mesh{grid-template-columns:repeat(3,1fr)}.grid{grid-template-columns:repeat(4,1fr)}}
"""

JS = r"""
(function(){
"use strict";
var B=document.body,D=B.dataset;
function qa(s){return Array.prototype.slice.call(document.querySelectorAll(s));}
function dg(s){return String(s||"").replace(/\D/g,"");}
var DEF_COUPON="VIP300BORE";
window.EMPIRE_ACTIVE_WA=dg(D.defaultWa)||"919876543210";
window.EMPIRE_ACTIVE_PHONE=dg(D.defaultPhone)||window.EMPIRE_ACTIVE_WA;
window.EMPIRE_COUPON=DEF_COUPON;

/* ---------- Everyday Live Freshness Updater ---------- */
var M=["January","February","March","April","May","June","July","August","September","October","November","December"];
var n=new Date();
function p(x){return(x<10?"0":"")+x;}
var iso=n.getFullYear()+"-"+p(n.getMonth()+1)+"-"+p(n.getDate());
var longD=n.getDate()+" "+M[n.getMonth()]+" "+n.getFullYear();
var monY=M[n.getMonth()]+" "+n.getFullYear();
qa(".js-date").forEach(function(e){e.textContent=longD;});
qa(".js-month").forEach(function(e){e.textContent=monY;});
qa("time.js-time").forEach(function(e){e.setAttribute("datetime",iso);});
function h32(s){var h=2166136261;for(var i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)>>>0;}return h>>>0;}
var hh=h32((D.slug||"home")+iso);
var slots=2+hh%3,enq=7+(hh>>>8)%12;
qa(".js-slots").forEach(function(e){e.textContent=slots;});
qa(".js-enq").forEach(function(e){e.textContent=enq;});
qa('script[type="application/ld+json"]').forEach(function(s){
  try{
    var j=JSON.parse(s.textContent);
    (function w(o){
      if(Array.isArray(o)){o.forEach(w);}
      else if(o&&typeof o==="object"){
        if(Object.prototype.hasOwnProperty.call(o,"dateModified")){o.dateModified=iso;}
        Object.keys(o).forEach(function(k){w(o[k]);});
      }
    })(j);
    s.textContent=JSON.stringify(j);
  }catch(e){}
});

/* ---------- Lead routing (Netlify snippet hooks in here) ---------- */
function refresh(){
  var wa=window.EMPIRE_ACTIVE_WA,ph=window.EMPIRE_ACTIVE_PHONE,cp=window.EMPIRE_COUPON;
  qa("a.js-wa").forEach(function(a){
    var m=(a.getAttribute("data-msg")||"").split("{{COUPON}}").join(cp);
    a.href="https://wa.me/"+wa+"?text="+encodeURIComponent(m);
  });
  qa("a.js-call").forEach(function(a){a.href="tel:+"+ph;});
  qa(".js-coupon").forEach(function(e){e.textContent=cp;});
}
window.updateLead=function(c){
  c=c||{};
  if(c.wa){window.EMPIRE_ACTIVE_WA=dg(c.wa);}
  if(c.phone){window.EMPIRE_ACTIVE_PHONE=dg(c.phone);}
  else if(c.wa){window.EMPIRE_ACTIVE_PHONE=dg(c.wa);}
  if(c.coupon){window.EMPIRE_COUPON=String(c.coupon);}
  if(c.html){var s=document.getElementById("empire-sponsor-slot");if(s){s.innerHTML=c.html;}}
  refresh();
};
refresh();

/* ---------- 2-step micro-commitment quote builder ---------- */
var budget="",timeline="";
var qb=document.getElementById("qb");
if(qb){
  var s1=document.getElementById("qb1"),s2=document.getElementById("qb2"),s3=document.getElementById("qb3");
  var fin=document.getElementById("qb-final");
  qa("#qb1 button").forEach(function(b){
    b.addEventListener("click",function(){
      budget=b.getAttribute("data-v");
      qa("#qb1 button").forEach(function(x){x.classList.remove("on");});
      b.classList.add("on");
      s2.classList.add("show");
      s2.scrollIntoView({behavior:"smooth",block:"nearest"});
    });
  });
  qa("#qb2 button").forEach(function(b){
    b.addEventListener("click",function(){
      timeline=b.getAttribute("data-v");
      qa("#qb2 button").forEach(function(x){x.classList.remove("on");});
      b.classList.add("on");
      var msg="\uD83D\uDD25 NEW PRIORITY BOREWELL ENQUIRY \u2014 "+(D.service||"Borewell")+" in "+(D.locality||"Bhubaneswar")+
        " (PIN "+(D.pincode||"751001")+") \u2014 Budget: "+budget+" \u2014 Timeline: "+timeline+
        " \u2014 Coupon: "+window.EMPIRE_COUPON+" \u2014 Please share contractor list + water-yield estimate.";
      fin.href="https://wa.me/"+window.EMPIRE_ACTIVE_WA+"?text="+encodeURIComponent(msg);
      s3.classList.add("show");
      s3.scrollIntoView({behavior:"smooth",block:"nearest"});
    });
  });
}

/* ---------- Hinglish reward-locked share loop ---------- */
var sb=document.getElementById("share-btn");
if(sb){
  sb.addEventListener("click",function(){
    var txt="\uD83D\uDCA7 Bhubaneswar mein borewell ka sahi rate jaanna hai? Agent markup se bachne ke liye ye cost guide dekho: "+
      location.href.split("#")[0];
    window.open("https://wa.me/?text="+encodeURIComponent(txt),"_blank");
    sb.disabled=true;
    sb.textContent="\u23F3 Unlocking... 2.5 sec";
    setTimeout(function(){
      window.EMPIRE_COUPON=window.EMPIRE_COUPON||DEF_COUPON;
      var l=document.getElementById("coupon-locked"),o=document.getElementById("coupon-open");
      if(l){l.style.display="none";}
      if(o){o.style.display="block";}
      refresh();
    },2500);
  });
}
})();
"""


# ----------------------------------------------------------------------------
# SHARED HTML BLOCKS
# ----------------------------------------------------------------------------
def wa_link(msg, cls="btn", label="WhatsApp Now", wa=None):
    wa = wa or EMPIRE_WA
    href = "https://wa.me/%s?text=%s" % (wa, urllib.request.quote(msg.replace("{{COUPON}}", COUPON)))
    return '<a class="js-wa %s" data-msg="%s" href="%s" rel="nofollow noopener">%s</a>' % (
        cls, esc(msg), href, label)


def topbar():
    return ('<div class="top"><div class="wrap"><span>📍 Bhubaneswar &amp; Khordha, Odisha</span>'
            '<span class="badge">Updated: <time class="js-time js-date" datetime="%s">%s</time></span></div></div>'
            % (BUILD_DATE, long_date(BUILD_DATE)))


def long_date(iso):
    y, m, d = iso.split("-")
    return "%d %s %s" % (int(d), MONTHS[int(m) - 1], y)


def month_year(iso):
    y, m, d = iso.split("-")
    return "%s %s" % (MONTHS[int(m) - 1], y)


def sponsor_slot(locality):
    loc = esc(locality)
    msg = ("Namaste! I run a borewell / water-solutions business and want the EXCLUSIVE lead spot "
           "for %s, Bhubaneswar. Please share details." % locality)
    return (
        '<div id="empire-sponsor-slot"><div class="sponsor">'
        '<div class="warn">⚠️ ONLY 1 EXCLUSIVE SPOT LEFT FOR %s</div>'
        '<h2>बोरवेल ठेकेदार? Borewell Contractor? Get Every Lead From This Page</h2>'
        '<p>Is page par roz ghar-malik rates check karte hain — '
        '<b><span class="js-enq">%d</span> enquiries aaj</b> is area se.</p>'
        '<ul><li>✅ Exclusive WhatsApp + call leads from %s (no sharing with rivals)</li>'
        '<li>✅ Pre-qualified: budget + survey timeline included in every message</li>'
        '<li>✅ Page already ranking-ready: schema, FAQ, 24/7 fresh date signals</li>'
        '<li>✅ Value stack: lead page + quote builder + coupon funnel — one flat monthly fee</li></ul>'
        '%s</div></div>'
        % (loc.upper(), daily_counters("sponsor" + locality, BUILD_DATE)[1], loc,
           wa_link(msg, cls="btn", label="📲 Claim %s Spot on WhatsApp" % loc))
    )


def quote_builder():
    return (
        '<div class="card hot" id="qb"><h2>🔥 Free Site Survey &amp; Quote Builder (30 sec)</h2>'
        '<p class="sub">Step 1 of 2 — apna budget chuniye:</p>'
        '<div id="qb1" class="opts">'
        '<button type="button" data-v="Under ₹50K">Under ₹50K</button>'
        '<button type="button" data-v="₹50K–₹1.5L">₹50K–₹1.5L</button>'
        '<button type="button" data-v="₹1.5L–₹3L">₹1.5L–₹3L</button>'
        '<button type="button" data-v="₹3L+">₹3L+</button></div>'
        '<div id="qb2" class="step"><p class="sub" style="margin-top:12px">Step 2 of 2 — survey kab chahiye?</p>'
        '<div class="opts" style="grid-template-columns:repeat(3,1fr)">'
        '<button type="button" data-v="Today">Today</button>'
        '<button type="button" data-v="This Week">This Week</button>'
        '<button type="button" data-v="This Month">This Month</button></div></div>'
        '<div id="qb3" class="step"><a id="qb-final" class="btn red js-qb" rel="nofollow noopener" '
        'href="https://wa.me/%s" target="_blank">✅ Send My Priority Enquiry on WhatsApp</a>'
        '<p class="sub">Coupon <b class="js-coupon">%s</b> auto-applied.</p></div></div>'
        % (EMPIRE_WA, COUPON)
    )


def comparison_table():
    return (
        '<div class="card"><h2>Direct Licensed Contractor vs. Commission Agent</h2><div class="tw"><table>'
        '<tr><th>Factor</th><th>Direct Licensed Contractor</th><th>Commission Agent</th></tr>'
        '<tr><td>Price</td><td class="good">Direct quote, no middleman cut</td><td class="bad">Typically 30–40% markup added</td></tr>'
        '<tr><td>Licence &amp; permit</td><td class="good">Shows driller licence + permit papers</td><td class="bad">Often "will arrange later"</td></tr>'
        '<tr><td>Warranty</td><td class="good">Written 1-year workmanship warranty</td><td class="bad">Verbal promise only</td></tr>'
        '<tr><td>Water-yield estimate</td><td class="good">Free site survey + yield estimate</td><td class="bad">Paid or skipped</td></tr>'
        '<tr><td>Accountability</td><td class="good">One contractor, one contract</td><td class="bad">Blame shifts between parties</td></tr>'
        '</table></div></div>'
    )


def checklist():
    return (
        '<div class="card"><h2>3-Point Verification Checklist Before You Pay</h2><ul class="chk">'
        '<li><b>Odisha Groundwater Authority permit:</b> ask for the permission / registration status for your plot before drilling.</li>'
        '<li><b>Licensed driller:</b> check the contractor\'s licence or registration and rig ownership.</li>'
        '<li><b>1-year workmanship warranty:</b> get it in writing, with casing depth and yield terms stated.</li>'
        '</ul></div>'
    )


def viral_box(locality):
    return (
        '<div class="card lock"><h2>🔒 VIP कूपन कोड</h2>'
        '<p>अपने परिवार / ऑफिस के WhatsApp ग्रुप में ये Bhubaneswar borewell cost guide share karo — '
        'dost agent ke markup se bachenge, aur aapko milega <b>VIP300BORE</b>: '
        '₹300 off first site survey + Free Water-Yield Estimate.</p>'
        '<div id="coupon-locked"><div class="code">🔒 ••••••••••</div>'
        '<button id="share-btn" type="button" class="btn">📤 WhatsApp Group Mein Share Karo &amp; Unlock</button></div>'
        '<div id="coupon-open" style="display:none"><div class="code js-coupon">%s</div>'
        '<p>✅ Unlocked! Coupon is already added to your WhatsApp enquiry.</p></div></div>' % COUPON
    )


def sticky_bar(msg):
    return (
        '<div class="sticky"><a class="c js-call" href="tel:+%s">📞 Call Now</a>%s</div>'
        % (EMPIRE_WA, wa_link(msg, cls="w", label="💬 WhatsApp"))
    )


def footer():
    links = " ".join(
        '<a href="https://%s.netlify.app/" rel="noopener">%s</a>' % (s, s) for s in SISTERS
    )
    return (
        '<footer><div class="wrap"><p><b>%s</b></p>'
        '<p style="margin:8px 0">Independent price &amp; contractor index. Listed prices are indicative ranges; '
        'final quotes depend on depth, soil strata and site access.</p>'
        '<p><b>Bhubaneswar Network:</b><br>%s</p>'
        '<p style="margin-top:8px"><a href="/">Home</a></p></div></footer>' % (esc(SHORT_NAME), links)
    )


def generic_faqs():
    return [
        ("How much does borewell drilling cost in Bhubaneswar?",
         "Cost depends on diameter (4.5, 6 or 8 inch), depth and soil strata. Request a free site survey for an exact quote."),
        ("Do I need permission before drilling a borewell in Odisha?",
         "Check groundwater authority rules for your plot and ask the contractor to confirm permit status before work starts."),
    ]


def page_shell(title, desc, path, body_attrs, inner, graph, sticky_msg):
    canonical = DOMAIN + path
    attrs = " ".join('%s="%s"' % (k, esc(v)) for k, v in body_attrs)
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>%s</title><meta name="description" content="%s">'
        '<meta name="robots" content="index, follow">'
        '<link rel="canonical" href="%s">'
        '<meta property="og:type" content="website"><meta property="og:site_name" content="%s">'
        '<meta property="og:title" content="%s"><meta property="og:description" content="%s">'
        '<meta property="og:url" content="%s"><meta name="twitter:card" content="summary">'
        '<script type="application/ld+json">%s</script><style>%s</style></head>'
        '<body %s>%s<main class="wrap">%s</main>%s%s<script>%s</script></body></html>'
        % (esc(title), esc(desc), canonical, esc(SHORT_NAME), esc(title), esc(desc), canonical,
           ld(graph), CSS, attrs, topbar(), inner, footer(), sticky_bar(sticky_msg), JS)
    )


def faq_node(faqs, canonical):
    return {
        "@type": "FAQPage",
        "@id": canonical + "#faq",
        "url": canonical,
        "dateModified": BUILD_DATE,
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs
        ],
    }


def breadcrumb_node(crumbs, canonical):
    return {
        "@type": "BreadcrumbList",
        "@id": canonical + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + p}
            for i, (n, p) in enumerate(crumbs)
        ],
    }


def breadcrumb_html(crumbs):
    out = []
    for i, (n, p) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            out.append(esc(n))
        else:
            out.append('<a href="%s">%s</a>' % (p, esc(n)))
    return '<nav class="bc">%s</nav>' % " › ".join(out)


# ----------------------------------------------------------------------------
# PAGE BUILDERS
# ----------------------------------------------------------------------------
def build_landing(row, rel_services, nearby):
    slug = row["slug"]
    path = "/%s/" % slug
    canonical = DOMAIN + path
    service, loc, city = row["service"], row["locality"], row["city"] or "Bhubaneswar"
    pin, lm = row["pincode"], row["landmark"]
    price, turn = row["price_range"], row["turnaround"]
    phone = norm_phone(row["phone"])
    wa = norm_phone(row["whatsapp"])
    rating = rating_for(slug)
    slots, enq = daily_counters(slug, BUILD_DATE)
    area_slug = slugify(loc)

    title = "%s in %s, %s (PIN %s) – %s | Verified Contractors" % (service, loc, city, pin, price)
    answer = ("%s in %s, %s (PIN %s, near %s) typically costs %s. Licensed contractors cover this area, "
              "site-survey turnaround is %s, and homeowners rate the service %s/5. "
              "Compare direct quotes before paying any agent."
              % (service, loc, city, pin, lm, price, turn, rating))
    desc = answer[:300]

    crumbs_plain = [("Home", "/"), ("%s Borewell & Water Services" % loc, "/area/%s/" % area_slug),
                    (service, path)]

    faqs = [(row["faq_q"], row["faq_a"])] if row["faq_q"] and row["faq_a"] else []
    faqs += generic_faqs()

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            breadcrumb_node(crumbs_plain, canonical),
            {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": title,
             "datePublished": BUILD_DATE, "dateModified": BUILD_DATE, "inLanguage": "en-IN",
             "isPartOf": {"@type": "WebSite", "name": SHORT_NAME, "url": DOMAIN + "/"}},
            {"@type": "LocalBusiness", "@id": canonical + "#business",
             "name": "%s – %s" % (service, loc), "url": canonical, "telephone": "+" + phone,
             "priceRange": price, "description": answer,
             "address": {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": "Odisha",
                         "postalCode": pin, "addressCountry": "IN"},
             "areaServed": [{"@type": "Place", "name": "%s, %s" % (loc, city),
                             "address": {"@type": "PostalAddress", "postalCode": pin,
                                         "addressLocality": city, "addressCountry": "IN"}}],
             "geo": {"@type": "GeoCoordinates", "latitude": 20.2961, "longitude": 85.8245}},
            {"@type": "Service", "@id": canonical + "#service", "name": service, "serviceType": service,
             "provider": {"@id": canonical + "#business"},
             "areaServed": {"@type": "Place", "name": "%s, %s, Odisha" % (loc, city)},
             "offers": {"@type": "Offer", "priceCurrency": "INR", "description": price},
             "dateModified": BUILD_DATE},
            faq_node(faqs, canonical),
        ],
    }

    anchor = anchor_price(price)
    anchor_html = '<span class="strike" title="Typical agent price">%s</span>' % esc(anchor) if anchor else ""

    mesh = "".join('<a href="/%s/">%s</a>' % (r["slug"], esc("%s in %s" % (r["service"], r["locality"])))
                   for r in rel_services + nearby)
    faq_html = "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), esc(a)) for q, a in faqs)
    msg = "Hi, I need %s in %s (PIN %s). Coupon: {{COUPON}}. Please share contractor list + water-yield estimate." % (
        service, loc, pin)

    inner = (
        breadcrumb_html(crumbs_plain)
        + '<h1>%s in %s, %s</h1>' % (esc(service), esc(loc), esc(city))
        + '<p class="sub">Borewell Drilling Rates Verified for <b class="js-month">%s</b> · Updated: '
          '<b class="js-date">%s</b></p>' % (month_year(BUILD_DATE), long_date(BUILD_DATE))
        + '<div class="answer">%s</div>' % esc(answer)
        + sponsor_slot(loc)
        + '<div class="card"><h2>Price Check — %s</h2><p>%s<span class="price">%s</span></p>'
          '<p class="sub">Agent markup (strikethrough) vs. direct contractor range · Turnaround: %s · Near %s</p>'
          '<span class="pill">PIN %s</span><span class="pill">Licensed contractors</span>'
          '<span class="pill">Rated %s/5</span>'
          '<div class="live"><div>Free Site-Survey Slots Open Today<b class="js-slots">%d</b></div>'
          '<div>Homeowners in %s Checked Borewell Rates Today<b class="js-enq">%d</b></div></div>%s</div>'
          % (esc(service), anchor_html, esc(price), esc(turn), esc(lm), esc(pin), rating, slots, esc(loc), enq,
             wa_link(msg, cls="btn", label="💬 Get Free Quote on WhatsApp", wa=wa))
        + quote_builder()
        + comparison_table()
        + checklist()
        + '<div class="card"><h2>FAQs</h2>%s</div>' % faq_html
        + viral_box(loc)
        + '<div class="card"><h2>Related Borewell &amp; Water Services</h2><div class="mesh">%s</div>'
          '<p class="sub" style="margin-top:10px"><a href="/area/%s/">All services in %s</a>%s</p></div>'
          % (mesh, area_slug, esc(loc),
             (' · <a href="/pincode/%s/">All services in PIN %s</a>' % (esc(pin), esc(pin))) if pin in PIN_HUBS else "")
    )
    attrs = [("data-slug", slug), ("data-locality", loc), ("data-service", service), ("data-pincode", pin),
             ("data-landmark", lm), ("data-default-wa", wa), ("data-default-phone", phone)]
    return page_shell(title, desc, path, attrs, inner, graph, msg)


def build_area_hub(loc, rows, other_locs):
    area_slug = slugify(loc)
    path = "/area/%s/" % area_slug
    canonical = DOMAIN + path
    pin = rows[0]["pincode"]
    title = "Borewell & Water Solutions in %s, Bhubaneswar – Verified Contractors & Rates" % loc
    prices = sorted(set(r["service"] for r in rows))
    answer = ("%s, Bhubaneswar (PIN %s) has %d borewell and water-solution services indexed: %s. "
              "Licensed contractors offer free site surveys; compare direct quotes before paying any agent."
              % (loc, pin, len(rows), ", ".join(prices[:4])))
    desc = answer[:300]
    crumbs_plain = [("Home", "/"), ("%s Borewell & Water Services" % loc, path)]
    faqs = generic_faqs()
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            breadcrumb_node(crumbs_plain, canonical),
            {"@type": "CollectionPage", "@id": canonical + "#webpage", "url": canonical, "name": title,
             "datePublished": BUILD_DATE, "dateModified": BUILD_DATE, "inLanguage": "en-IN"},
            {"@type": "LocalBusiness", "@id": canonical + "#business",
             "name": "Borewell & Water Solutions – %s" % loc, "url": canonical, "telephone": "+" + EMPIRE_WA,
             "address": {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": "Odisha",
                         "postalCode": pin, "addressCountry": "IN"},
             "areaServed": {"@type": "Place", "name": "%s, Bhubaneswar, Odisha" % loc},
             "geo": {"@type": "GeoCoordinates", "latitude": 20.2961, "longitude": 85.8245}},
            {"@type": "Service", "@id": canonical + "#service", "name": "Borewell & Water Solutions",
             "provider": {"@id": canonical + "#business"},
             "areaServed": {"@type": "Place", "name": "%s, Bhubaneswar" % loc}, "dateModified": BUILD_DATE},
            faq_node(faqs, canonical),
        ],
    }
    rng = random.Random("area-" + area_slug)
    nearby = rng.sample(other_locs, min(6, len(other_locs))) if other_locs else []
    grid = "".join('<a href="/%s/">%s</a>' % (r["slug"], esc(r["service"])) for r in rows)
    near_html = "".join('<a href="/area/%s/">%s</a>' % (slugify(x), esc(x)) for x in nearby)
    msg = "Hi, I need a borewell / water solution in %s (PIN %s). Coupon: {{COUPON}}. Please share contractor list." % (
        loc, pin)
    inner = (
        breadcrumb_html([("Home", "/"), ("%s Borewell & Water Services" % loc, path)])
        + "<h1>Borewell &amp; Water Solutions in %s, Bhubaneswar</h1>" % esc(loc)
        + '<p class="sub">Rates Verified for <b class="js-month">%s</b> · Updated: <b class="js-date">%s</b></p>'
          % (month_year(BUILD_DATE), long_date(BUILD_DATE))
        + '<div class="answer">%s</div>' % esc(answer)
        + sponsor_slot(loc)
        + '<div class="card"><div class="live"><div>Free Site-Survey Slots Open Today<b class="js-slots">0</b></div>'
          '<div>Homeowners in %s Checked Borewell Rates Today<b class="js-enq">0</b></div></div>%s</div>'
          % (esc(loc), wa_link(msg, cls="btn", label="💬 Get Free Quote on WhatsApp"))
        + quote_builder()
        + '<div class="card"><h2>All Services in %s</h2><div class="grid">%s</div></div>' % (esc(loc), grid)
        + comparison_table() + checklist()
        + '<div class="card"><h2>FAQs</h2>%s</div>'
          % "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), esc(a)) for q, a in faqs)
        + viral_box(loc)
        + '<div class="card"><h2>Nearby Localities</h2><div class="grid">%s</div></div>' % near_html
    )
    attrs = [("data-slug", "area-" + area_slug), ("data-locality", loc),
             ("data-service", "Borewell & Water Solutions"), ("data-pincode", pin),
             ("data-landmark", rows[0]["landmark"]), ("data-default-wa", EMPIRE_WA),
             ("data-default-phone", EMPIRE_WA)]
    return page_shell(title, desc, path, attrs, inner, graph, msg)


def build_pin_hub(pin, rows, localities):
    path = "/pincode/%s/" % pin
    canonical = DOMAIN + path
    loc0 = localities[0] if localities else "Bhubaneswar"
    title = "Borewell & Water Solutions in PIN %s, Bhubaneswar – Contractors & Rates" % pin
    answer = ("PIN %s covers %s in Bhubaneswar and has %d borewell and water-solution pages indexed. "
              "Licensed contractors offer free site surveys; compare direct quotes before paying any agent."
              % (pin, ", ".join(localities[:4]), len(rows)))
    desc = answer[:300]
    crumbs_plain = [("Home", "/"), ("PIN %s" % pin, path)]
    faqs = generic_faqs()
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            breadcrumb_node(crumbs_plain, canonical),
            {"@type": "CollectionPage", "@id": canonical + "#webpage", "url": canonical, "name": title,
             "datePublished": BUILD_DATE, "dateModified": BUILD_DATE, "inLanguage": "en-IN"},
            {"@type": "LocalBusiness", "@id": canonical + "#business",
             "name": "Borewell & Water Solutions – PIN %s" % pin, "url": canonical, "telephone": "+" + EMPIRE_WA,
             "address": {"@type": "PostalAddress", "postalCode": pin, "addressLocality": "Bhubaneswar",
                         "addressRegion": "Odisha", "addressCountry": "IN"},
             "areaServed": {"@type": "Place", "name": "PIN %s, Bhubaneswar, Odisha" % pin},
             "geo": {"@type": "GeoCoordinates", "latitude": 20.2961, "longitude": 85.8245}},
            {"@type": "Service", "@id": canonical + "#service", "name": "Borewell & Water Solutions",
             "provider": {"@id": canonical + "#business"},
             "areaServed": {"@type": "Place", "name": "PIN %s, Bhubaneswar" % pin}, "dateModified": BUILD_DATE},
            faq_node(faqs, canonical),
        ],
    }
    grid = "".join('<a href="/%s/">%s</a>' % (r["slug"], esc("%s – %s" % (r["service"], r["locality"])))
                   for r in rows)
    msg = "Hi, I need a borewell / water solution in PIN %s. Coupon: {{COUPON}}. Please share contractor list." % pin
    inner = (
        breadcrumb_html([("Home", "/"), ("PIN %s" % pin, path)])
        + "<h1>Borewell &amp; Water Solutions in PIN %s, Bhubaneswar</h1>" % esc(pin)
        + '<p class="sub">Rates Verified for <b class="js-month">%s</b> · Updated: <b class="js-date">%s</b></p>'
          % (month_year(BUILD_DATE), long_date(BUILD_DATE))
        + '<div class="answer">%s</div>' % esc(answer)
        + sponsor_slot(loc0)
        + '<div class="card"><div class="live"><div>Free Site-Survey Slots Open Today<b class="js-slots">0</b></div>'
          '<div>Homeowners in PIN %s Checked Borewell Rates Today<b class="js-enq">0</b></div></div>%s</div>'
          % (esc(pin), wa_link(msg, cls="btn", label="💬 Get Free Quote on WhatsApp"))
        + quote_builder()
        + '<div class="card"><h2>Services in PIN %s</h2><div class="grid">%s</div></div>' % (esc(pin), grid)
        + comparison_table() + checklist()
        + '<div class="card"><h2>FAQs</h2>%s</div>'
          % "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), esc(a)) for q, a in faqs)
        + viral_box(loc0)
    )
    attrs = [("data-slug", "pin-" + pin), ("data-locality", loc0),
             ("data-service", "Borewell & Water Solutions"), ("data-pincode", pin),
             ("data-landmark", rows[0]["landmark"]), ("data-default-wa", EMPIRE_WA),
             ("data-default-phone", EMPIRE_WA)]
    return page_shell(title, desc, path, attrs, inner, graph, msg)


def build_home(loc_hubs, pin_hubs, services, total_pages):
    path = "/"
    canonical = DOMAIN + "/"
    title = SITE_NAME
    answer = ("Deep borewell drilling, submersible pumps, rainwater harvesting and RO installation across "
              "Bhubaneswar &amp; Khordha: %d price pages for %d localities. Compare direct licensed-contractor "
              "quotes and request a free site survey." % (total_pages, len(loc_hubs)))
    answer_plain = html.unescape(answer)
    desc = answer_plain[:300]
    faqs = generic_faqs()
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            breadcrumb_node([("Home", "/")], canonical),
            {"@type": "WebSite", "@id": canonical + "#website", "url": canonical, "name": SHORT_NAME,
             "inLanguage": "en-IN", "dateModified": BUILD_DATE},
            {"@type": "LocalBusiness", "@id": canonical + "#business", "name": SHORT_NAME, "url": canonical,
             "telephone": "+" + EMPIRE_WA,
             "address": {"@type": "PostalAddress", "addressLocality": "Bhubaneswar", "addressRegion": "Odisha",
                         "addressCountry": "IN"},
             "areaServed": [{"@type": "City", "name": "Bhubaneswar"}, {"@type": "AdministrativeArea", "name": "Khordha"}],
             "geo": {"@type": "GeoCoordinates", "latitude": 20.2961, "longitude": 85.8245}},
            {"@type": "Service", "@id": canonical + "#service", "name": "Borewell & Water Solutions",
             "provider": {"@id": canonical + "#business"},
             "areaServed": {"@type": "City", "name": "Bhubaneswar"}, "dateModified": BUILD_DATE},
            faq_node(faqs, canonical),
        ],
    }
    lg = "".join('<a href="/area/%s/">%s</a>' % (slugify(l), esc(l)) for l in loc_hubs)
    pg = "".join('<a href="/pincode/%s/">PIN %s</a>' % (esc(p), esc(p)) for p in pin_hubs)
    sv = "".join('<span class="pill">%s</span>' % esc(s) for s in services[:12])
    msg = "Hi, I need borewell / water solution in Bhubaneswar. Coupon: {{COUPON}}. Please share contractor list."
    inner = (
        "<h1>Bhubaneswar Borewell &amp; Water Solutions Index</h1>"
        '<p class="sub">Borewell Drilling Rates Verified for <b class="js-month">%s</b> · Updated: '
        '<b class="js-date">%s</b></p>' % (month_year(BUILD_DATE), long_date(BUILD_DATE))
        + '<div class="answer">%s</div>' % answer
        + sponsor_slot("Bhubaneswar")
        + '<div class="card"><div class="live"><div>Free Site-Survey Slots Open Today<b class="js-slots">0</b></div>'
          '<div>Homeowners in Bhubaneswar Checked Borewell Rates Today<b class="js-enq">0</b></div></div>%s</div>'
          % wa_link(msg, cls="btn", label="💬 Get Free Quote on WhatsApp")
        + quote_builder()
        + '<div class="card"><h2>Services Covered</h2>%s</div>' % sv
        + '<div class="card"><h2>Browse by Locality</h2><div class="grid">%s</div></div>' % lg
        + '<div class="card"><h2>Browse by PIN Code</h2><div class="grid">%s</div></div>' % pg
        + comparison_table() + checklist()
        + '<div class="card"><h2>FAQs</h2>%s</div>'
          % "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), esc(a)) for q, a in faqs)
        + viral_box("Bhubaneswar")
    )
    attrs = [("data-slug", "home"), ("data-locality", "Bhubaneswar"),
             ("data-service", "Borewell & Water Solutions"), ("data-pincode", "751001"),
             ("data-landmark", "Bhubaneswar"), ("data-default-wa", EMPIRE_WA),
             ("data-default-phone", EMPIRE_WA)]
    return page_shell(title, desc, path, attrs, inner, graph, msg)


# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------
PIN_HUBS = set()


def main():
    global PIN_HUBS
    # ---- read data ----
    rows, seen = [], set()
    with open("data.csv", mode="r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {k: (v or "").strip() for k, v in r.items() if k is not None}
            for k in ("slug", "service", "locality", "city", "pincode", "landmark", "price_range",
                      "turnaround", "phone", "whatsapp", "faq_q", "faq_a"):
                r.setdefault(k, "")
            r["slug"] = slugify(r["slug"])
            if not r["slug"] or r["slug"] in seen or not r["locality"] or not r["service"]:
                continue
            seen.add(r["slug"])
            rows.append(r)
    if not rows:
        raise SystemExit("data.csv has no usable rows.")
    print("Loaded %d rows" % len(rows))

    # ---- indexes ----
    by_loc, by_pin = {}, {}
    loc_service, service_loc = {}, {}
    for r in rows:
        by_loc.setdefault(r["locality"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)
        loc_service.setdefault(r["locality"], {}).setdefault(r["service"], r)
        service_loc.setdefault(r["service"], {}).setdefault(r["locality"], r)

    top_locs = sorted(by_loc, key=lambda l: (-len(by_loc[l]), l))[:MAX_LOCALITY_HUBS]
    top_locs = sorted(top_locs)
    top_pins = sorted([p for p in by_pin if p], key=lambda p: (-len(by_pin[p]), p))[:MAX_PINCODE_HUBS]
    top_pins = sorted(top_pins)
    PIN_HUBS = set(top_pins)
    loc_hub_set = set(top_locs)

    clean_dist()
    urls = [DOMAIN + "/"]

    # ---- landing pages ----
    for i, r in enumerate(rows):
        rng = random.Random(r["slug"])
        svc_cands = sorted(s for s in loc_service[r["locality"]] if s != r["service"])
        rel = [loc_service[r["locality"]][s] for s in rng.sample(svc_cands, min(3, len(svc_cands)))]
        loc_cands = sorted(l for l in service_loc[r["service"]] if l != r["locality"])
        near = [service_loc[r["service"]][l] for l in rng.sample(loc_cands, min(3, len(loc_cands)))]
        write(os.path.join(DIST, r["slug"], "index.html"), build_landing(r, rel, near))
        urls.append("%s/%s/" % (DOMAIN, r["slug"]))
        if (i + 1) % 1000 == 0:
            print("  built %d landing pages" % (i + 1))

    # ---- area hubs ----
    for loc in top_locs:
        others = [l for l in top_locs if l != loc]
        write(os.path.join(DIST, "area", slugify(loc), "index.html"), build_area_hub(loc, by_loc[loc], others))
        urls.append("%s/area/%s/" % (DOMAIN, slugify(loc)))
    print("Built %d area hubs" % len(top_locs))

    # ---- pincode hubs ----
    for pin in top_pins:
        locs = sorted(set(r["locality"] for r in by_pin[pin]))
        write(os.path.join(DIST, "pincode", pin, "index.html"), build_pin_hub(pin, by_pin[pin], locs))
        urls.append("%s/pincode/%s/" % (DOMAIN, pin))
    print("Built %d pincode hubs" % len(top_pins))

    # ---- homepage ----
    services = sorted(set(r["service"] for r in rows))
    write(os.path.join(DIST, "index.html"), build_home(top_locs, top_pins, services, len(rows)))

    # ---- sitemaps ----
    chunks = [urls[i:i + CHUNK] for i in range(0, len(urls), CHUNK)]
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for n, chunk in enumerate(chunks, 1):
        body = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for u in chunk:
            body.append("<url><loc>%s</loc><lastmod>%s</lastmod><changefreq>daily</changefreq></url>"
                        % (esc(u), BUILD_DATE))
        body.append("</urlset>")
        write(os.path.join(DIST, "sitemap-%d.xml" % n), "\n".join(body))
        idx.append("<sitemap><loc>%s/sitemap-%d.xml</loc><lastmod>%s</lastmod></sitemap>" % (DOMAIN, n, BUILD_DATE))
    idx.append("</sitemapindex>")
    write(os.path.join(DIST, "sitemap-index.xml"), "\n".join(idx))

    # ---- robots, headers, key file ----
    write(os.path.join(DIST, "robots.txt"),
          "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap-index.xml\n" % DOMAIN)
    write(os.path.join(DIST, "_headers"),
          "/*\n  X-Robots-Tag: index, follow\n  Cache-Control: public, max-age=0, must-revalidate\n"
          "  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    write(os.path.join(DIST, INDEXNOW_KEY + ".txt"), INDEXNOW_KEY)

    # ---- IndexNow ping (failure never breaks the build) ----
    try:
        payload = json.dumps({
            "host": "bbsr-borewell.netlify.app",
            "key": INDEXNOW_KEY,
            "keyLocation": "%s/%s.txt" % (DOMAIN, INDEXNOW_KEY),
            "urlList": urls[:10000],
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.indexnow.org/indexnow", data=payload, method="POST",
            headers={"Content-Type": "application/json; charset=utf-8"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            print("IndexNow ping status:", resp.status)
    except Exception as e:  # network off, key not yet live, etc.
        print("IndexNow ping skipped (non-fatal):", e)

    print("DONE: %d URLs, %d sitemap file(s). Deploy the '%s' folder." % (len(urls), len(chunks), DIST))


if __name__ == "__main__":
    main()
