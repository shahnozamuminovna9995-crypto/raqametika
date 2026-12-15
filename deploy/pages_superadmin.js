/* Super admin markazi: Tizim holati (server, bot, AI, yuklashlar – qizil «?» bilan), Rollar va ruxsatlar (xodimlar kesimida),
   Rollar statistikasi (foydalanish darajasi – jadval va diagrammalar). Faqat super admin (admin roli) ko‘radi. */
"use strict";
(function () {
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    if (M.admin && !M.admin.some(g => g[1].some(x => x[0] === "sa-holat"))) {
      M.admin.splice(1, 0, [t("Super admin"), [["sa-holat", "🛡", t("Tizim holati")], ["sa-rollar", "🔑", t("Rollar va ruxsatlar")], ["sa-stat", "📊", t("Rollar statistikasi")]]]);
    }
    return M;
  };

  const CSS = `
.sa{--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--s5:#ee7fac;--s6:#008a17;--s7:#6a4ce2;--s8:#ec4647;
  --ok:#0f9d58;--ok-bg:#e7f7ee;--warn:#b26a00;--warn-bg:#fff6e0;--bad:#d93025;--bad-bg:#fdecea;--off:#8a94a6;--off-bg:#eef1f5;--seq:#257de0}
:root[data-theme="dark"] .sa{--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#e24d8b;--s6:#0aac23;--s7:#9887ef;--s8:#eb6263;
  --ok:#34c77b;--ok-bg:#12291d;--warn:#f0b13d;--warn-bg:#2d2412;--bad:#ff6b5e;--bad-bg:#33171a;--off:#8a94a6;--off-bg:#1e2533;--seq:#338ced}
.sa-hero{border-radius:20px;padding:20px 24px;color:#fff;display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin-bottom:16px;
  background:linear-gradient(125deg,#065f46,#059669 55%,#34d399)}
.sa-hero.xato{background:linear-gradient(125deg,#7f1d1d,#dc2626 55%,#f87171)}.sa-hero.ogoh{background:linear-gradient(125deg,#78350f,#d97706 55%,#fbbf24)}
.sa-hero .big{font-size:26px;font-weight:800;line-height:1.2}.sa-hero .sub{opacity:.92;margin-top:4px;font-size:13px}
.sa-hero .ico{width:64px;height:64px;border-radius:50%;background:rgba(255,255,255,.2);display:grid;place-items:center;font-size:34px;font-weight:800;flex:none}
.sa-hero .sp{flex:1;min-width:200px}.sa-hero .btn.ghost{background:rgba(255,255,255,.95);color:#111;border:0}
.sa-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:16px}
.sa-g{text-decoration:none;color:inherit;background:var(--surface);border-radius:18px;padding:16px 18px;border:2px solid transparent;box-shadow:var(--shadow);display:flex;gap:14px;align-items:center;cursor:pointer}
.sa-g.xato{border-color:var(--bad);background:var(--bad-bg)}.sa-g.ogoh{border-color:var(--warn)}
.sa-g .em{font-size:30px}.sa-g b{display:block;font-size:16px}.sa-g small{color:var(--ink2)}
.sa-st{width:30px;height:30px;border-radius:50%;display:inline-grid;place-items:center;font-weight:800;font-size:16px;flex:none;color:#fff}
.sa-st.ok{background:var(--ok)}.sa-st.ogoh{background:var(--warn)}.sa-st.xato{background:var(--bad);animation:saPulse 1.4s infinite}.sa-st.ochiq{background:var(--off)}
@keyframes saPulse{0%{box-shadow:0 0 0 0 rgba(217,48,37,.55)}70%{box-shadow:0 0 0 10px rgba(217,48,37,0)}100%{box-shadow:0 0 0 0 rgba(217,48,37,0)}}
.sa-g .sa-st{margin-left:auto}
.sa-list{display:flex;flex-direction:column;gap:8px}
.sa-it{display:flex;gap:12px;align-items:flex-start;border-radius:14px;padding:12px 14px;background:var(--surface2);border:1px solid var(--line)}
.sa-it.xato{background:var(--bad-bg);border-color:var(--bad)}.sa-it.ogoh{background:var(--warn-bg);border-color:var(--warn)}
.sa-it .tx{flex:1;min-width:0}.sa-it .tx b{display:block}.sa-it .tx .m{font-size:13px}.sa-it ul{margin:6px 0 0;padding-left:18px;font-size:12.5px;color:var(--ink2)}
.sa-it .meta{font-size:11.5px;color:var(--ink2);text-align:right;white-space:nowrap}
.sa-gh{font-size:12px;font-weight:700;color:var(--ink2);text-transform:uppercase;letter-spacing:.06em;margin:14px 0 6px}
.sa-tbl{width:100%;border-collapse:collapse;font-size:13.5px}.sa-tbl th,.sa-tbl td{padding:8px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.sa-tbl th{font-size:12px;color:var(--ink2);font-weight:600}.sa-tbl td.n,.sa-tbl th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.sa-tbl tr.click{cursor:pointer}.sa-tbl tr.click:hover{background:var(--pri-soft,rgba(37,125,224,.06))}
.sa-chip{display:inline-flex;align-items:center;gap:5px;border-radius:99px;padding:2px 10px;font-size:12px;font-weight:600;margin:2px 4px 2px 0;background:var(--off-bg);white-space:nowrap}
.sa-chip i{width:9px;height:9px;border-radius:50%;display:inline-block}
.sa-chip.x button{border:0;background:none;cursor:pointer;color:var(--ink2);font-size:14px;padding:0 0 0 2px;line-height:1}
.sa-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}.sa-tabs button{border:1px solid var(--line);background:var(--surface);border-radius:99px;padding:6px 13px;cursor:pointer;font:inherit;color:var(--ink)}
.sa-tabs button.on{background:var(--pri2);color:#fff;border-color:var(--pri2)}
.sa-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-bottom:14px}
.sa-k{background:var(--surface);border-radius:16px;padding:12px 14px;box-shadow:var(--shadow);border-top:4px solid var(--c,var(--line))}
.sa-k .l{font-size:12.5px;color:var(--ink2);font-weight:600}.sa-k .v{font-size:24px;font-weight:800;margin-top:2px}.sa-k .d{font-size:12px;color:var(--ink2)}
.sa-mx td.c,.sa-mx th.c{text-align:center}.sa-mx .y{color:var(--ok);font-weight:800}.sa-mx .no{color:var(--line)}
.sa-grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px;margin-bottom:14px}
.sa-svg text{font-family:inherit}.sa-legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;margin-top:6px}
.sa-legend span{display:inline-flex;align-items:center;gap:6px}.sa-legend i{width:14px;height:3px;border-radius:2px;display:inline-block}
.sa-heat td.h{text-align:center;font-variant-numeric:tabular-nums;border-radius:6px;font-size:12.5px}
.sa-perm{columns:2 240px;font-size:13px}.sa-perm div{break-inside:avoid;margin-bottom:8px}.sa-perm b{display:block;font-size:12px;color:var(--ink2);text-transform:uppercase;letter-spacing:.04em}
.sa-perm span{display:block;padding:1px 0}
.sa-q{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--bad,#d93025);color:#fff;font-weight:800;font-size:12px;margin-left:6px;animation:saPulse 1.4s infinite;flex:none}
.sa-q.ogoh{background:#d97706;animation:none}
.sa-topq{display:inline-flex;align-items:center;gap:6px;border-radius:99px;padding:4px 11px;background:#fdecea;color:#b3261e;font-weight:700;font-size:12.5px;text-decoration:none}
.sa-topq .sa-q{margin:0}
.sa-mini{font-size:12px;color:var(--ink2)}
.sa-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.sa-modal{max-width:760px}.sa-modal h3{margin-top:0}
@media(max-width:640px){.sa-grid2{grid-template-columns:1fr}.sa-hero .big{font-size:21px}.sa-it .meta{display:none}}
`;
  function css() { if (!document.getElementById("saCss")) { const s = document.createElement("style"); s.id = "saCss"; s.textContent = CSS; document.head.appendChild(s); } }

  const ROLES = ["talaba", "oqituvchi", "rahbariyat", "buxgalter", "registrator", "dekan", "kutubxonachi", "admin"];
  const RC = r => `var(--s${ROLES.indexOf(r) + 1 || 8})`;
  const RN = () => ({ talaba: t("Talaba"), oqituvchi: t("O‘qituvchi"), rahbariyat: t("Rahbariyat"), admin: t("Super admin"),
    buxgalter: t("Rahbariyat · Buxgalteriya"), registrator: t("Registrator ofisi rahbari"), dekan: t("Dekan (Registrator ofisi)"), kutubxonachi: t("Kutubxonachi") });
  const rn = r => RN()[r] || r;
  const chip = (r, extra = "") => `<span class="sa-chip"><i style="background:${RC(r)}"></i>${esc(rn(r))}${extra}</span>`;
  const STI = { ok: "✓", ogoh: "!", xato: "?", ochiq: "–" };
  const stIco = h => `<span class="sa-st ${h}" role="img" aria-label="${esc(HN()[h] || h)}">${STI[h] || "?"}</span>`;
  const HN = () => ({ ok: t("Ishlayapti"), ogoh: t("E’tibor bering"), xato: t("Ishlamayapti"), ochiq: t("O‘rnatilmagan") });
  const GR = () => ({ server: ["🖥", t("Server")], bot: ["✈", t("Telegram bot")], ai: ["🧠", t("Sun’iy intellekt (AI)")], yuklash: ["📤", t("Fayl yuklashlar")] });
  const ago = s => { if (!s) return "—"; const d = (Date.now() - new Date(s).getTime()) / 1000; if (d < 90) return t("hozirgina"); if (d < 3600) return t("{0} daqiqa oldin", Math.round(d / 60)); if (d < 86400) return t("{0} soat oldin", Math.round(d / 3600)); return fdate(s); };
  const nf = v => v == null ? "—" : Number.isInteger(+v) ? String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, " ") : fmtNum(v, 1);
  const pc = v => v == null ? "—" : Math.round(v * 100) + "%";

  /* -------------------------------------------------- shell: qizil «?» belgisi (menyu va yuqori panelda) */
  let LAST = null, timer = null;
  async function poll() {
    if (!ST.me || ST.me.role !== "admin") return;
    try { LAST = await api("/api/sa/holat/qisqa"); } catch (e) { return; }
    mark();
  }
  function mark() {
    if (!LAST) return;
    const a = document.querySelector('.nav a[data-k="sa-holat"]');
    if (a) { a.querySelectorAll(".sa-q").forEach(x => x.remove()); if (LAST.holat !== "ok") a.insertAdjacentHTML("beforeend", `<span class="sa-q ${LAST.holat === "ogoh" ? "ogoh" : ""}" title="${esc(t("Tizimda muammo bor"))}">${LAST.holat === "ogoh" ? "!" : "?"}</span>`); }
    const who = document.querySelector(".top .who"); if (!who) return;
    const old = document.getElementById("saTopQ"); if (old) old.remove();
    if (LAST.holat === "xato") who.insertAdjacentHTML("afterbegin", `<a id="saTopQ" class="sa-topq" href="#/sa-holat"><span class="sa-q">?</span>${t("{0} ta funksiya ishlamayapti", LAST.xato)}</a>`);
  }
  const oldShell = window.shell;
  if (typeof oldShell === "function") {
    window.shell = function () {
      const r = oldShell.apply(this, arguments);
      try {
        if (ST.me && ST.me.role === "admin") { css(); mark(); poll(); if (!timer) timer = setInterval(poll, 120000); }
        else if (timer) { clearInterval(timer); timer = null; }
      } catch (e) { }
      return r;
    };
  }

  /* -------------------------------------------------- Tizim holati */
  async function aiBrowserCheck() {
    const t0 = performance.now();
    let ok = false, xato = "";
    try {
      const cn = await api("/api/aitahlil/ulanish");
      let url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=5"; const h = {};
      if (cn.mode === "q") url += "&key=" + encodeURIComponent(cn.key); else if (cn.mode === "b") h.Authorization = "Bearer " + cn.key; else h["x-goog-api-key"] = cn.key;
      const ctl = new AbortController(), tm = setTimeout(() => ctl.abort(), 15000);
      try {
        const r = await fetch(url, { headers: h, signal: ctl.signal });
        if (r.ok) ok = true; else { let m = "HTTP " + r.status; try { const j = await r.json(); m = (j.error && j.error.message) || m; } catch (e) { } xato = m; }
      } finally { clearTimeout(tm); }
    } catch (e) { xato = e.name === "AbortError" ? t("Javob kelmadi (15 soniya)") : e.message; }
    return api("/api/sa/holat/ai", { method: "POST", body: { ok, xato, ms: Math.round(performance.now() - t0) } });
  }

  PAGES["sa-holat"] = async function (c, fresh) {
    css();
    const d = await api("/api/sa/holat" + (fresh ? "?yangila=1" : ""));
    LAST = d.summary; mark();
    const S = d.summary, G = GR();
    const head = S.holat === "ok" ? [t("Hammasi ishlayapti"), t("Barcha panellar 100% ishlayapti")]
      : S.holat === "xato" ? [t("{0} ta funksiya ishlamayapti", S.xato), d.adminlar.length ? t("Qizil «?» belgili qismlarni tekshiring. Super adminlarga Telegram orqali xabar yuborildi.") : t("Qizil «?» belgili qismlarni tekshiring. Telegram xabari uchun super adminlar botga ulanishi kerak.")]
        : [t("{0} ta ogohlantirish", S.ogoh), t("Tizim ishlayapti, lekin e’tibor talab qiladigan joylar bor")];
    const byG = {}; d.items.forEach(i => (byG[i.guruh] = byG[i.guruh] || []).push(i));
    const item = i => `<div class="sa-it ${i.holat}">${stIco(i.holat)}<div class="tx"><b>${esc(t(i.nomi))}</b><div class="m">${esc(i.xabar || "")}</div>
      ${(i.tafsilot || []).length ? `<ul>${i.tafsilot.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}</div>
      <div class="meta">${esc(HN()[i.holat] || "")}<br>${t("tekshirildi")}: ${esc(ago(i.tekshirildi))}${i.ms != null ? `<br>${i.ms} ms` : ""}${i.holat !== "ok" && i.ozgardi ? `<br>${t("shu holatda")}: ${esc(ago(i.ozgardi))}` : ""}</div></div>`;
    const up = d.ishlayapti, upTxt = up > 86400 ? t("{0} kun", Math.floor(up / 86400)) : up > 3600 ? t("{0} soat", Math.floor(up / 3600)) : t("{0} daqiqa", Math.max(1, Math.floor(up / 60)));
    c.innerHTML = `<div class="sa">
      <div class="sa-hero ${S.holat}"><div class="ico">${S.holat === "ok" ? "✓" : S.holat === "xato" ? "?" : "!"}</div>
        <div class="sp"><div class="big">${esc(head[0])}</div><div class="sub">${esc(head[1])}</div>
        <div class="sub">${t("Oxirgi tekshiruv")}: ${esc(ago(d.oxirgi))} · ${t("Server ishlab turibdi")}: ${esc(upTxt)} · Python ${esc(d.python)}</div></div>
        <button class="btn ghost" id="saRe">⟳ ${t("Hozir tekshirish")}</button></div>
      <div class="sa-groups">${Object.keys(G).map(g => { const s = (S.guruhlar[g] || { holat: "ochiq" }); const n = (byG[g] || []).filter(i => i.holat !== "ok" && i.holat !== "ochiq").length;
        return `<a class="sa-g ${s.holat}" href="#sa-g-${g}" data-g="${g}"><span class="em">${G[g][0]}</span><div><b>${esc(G[g][1])}</b><small>${n ? t("{0} ta muammo", n) : esc(HN()[s.holat])}</small></div>${stIco(s.holat)}</a>`; }).join("")}</div>
      <div class="card">${Object.keys(G).map(g => `<div class="sa-gh" id="sa-g-${g}">${G[g][0]} ${esc(G[g][1])}</div><div class="sa-list">${(byG[g] || []).map(item).join("")}</div>`).join("")}</div>
      <div class="sa-grid2" style="margin-top:14px">
        <div class="card"><h3>✈ ${t("Telegram orqali ogohlantirish")}</h3>
          <p class="sub">${t("Biror funksiya ishlamay qolsa yoki qayta tiklansa, botga ulangan super adminlarga darhol xabar boradi. Xato davom etsa har 6 soatda eslatiladi.")}</p>
          <p>${d.adminlar.length ? t("Xabar oladi") + ": " + d.adminlar.map(a => `<span class="sa-chip">👤 ${esc(a.name)}</span>`).join("") : `<span class="sa-chip" style="background:var(--bad-bg);color:var(--bad)">${t("Hech bir super admin botga ulanmagan")}</span>`}</p>
          <label class="sa-row"><input type="checkbox" id="saTg" ${d.tg_ogoh ? "checked" : ""}> ${t("Telegram ogohlantirishlari yoqilgan")}</label>
          <div class="sa-row" style="margin-top:10px"><button class="btn small" id="saTest">📨 ${t("Sinov xabari yuborish")}</button><a class="btn ghost small" href="#/telegram">${t("Botga ulanish")}</a></div>
          <p class="sa-mini" style="margin-top:10px">${t("Tekshiruv har 10 daqiqada avtomatik bajariladi (saytga kirilganda). Tunda ham ishlashi uchun PythonAnywhere «Tasks» bo‘limiga quyidagi manzilni qo‘shing")}:</p>
          <div class="sa-row"><code id="saCron" class="sa-mini" style="word-break:break-all">…</code><button class="btn ghost small" id="saCronB">${t("Nusxa")}</button></div></div>
        <div class="card"><h3>🧠 ${t("AI tekshiruvi")}</h3><p class="sub">${t("AI so‘rovlari brauzer orqali yuboriladi, shuning uchun AI ulanishi shu sahifadan tekshiriladi.")}</p>
          <button class="btn small" id="saAi">🧠 ${t("AI ulanishini tekshirish")}</button><div id="saAiR" class="sa-mini" style="margin-top:8px"></div>
          <h3 style="margin-top:16px">🕘 ${t("O‘zgarishlar tarixi")}</h3>
          ${d.tarix.length ? `<table class="sa-tbl"><tbody>${d.tarix.slice(0, 10).map(x => `<tr><td class="sa-mini">${esc(fdate(x.ts))}</td><td>${stIco(x.yangi)}</td><td><b>${esc(t(x.nomi || x.kalit))}</b><div class="sa-mini">${esc(x.xabar || "")}</div></td><td class="sa-mini">${x.yuborildi ? "✈" : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="sa-mini">${t("Hali o‘zgarish bo‘lmagan")}</p>`}</div></div>
      <div class="card" style="margin-top:14px"><h3>⚠ ${t("Oxirgi server xatolari")}</h3><p class="sub">${t("Qaysi bo‘limda, qaysi rol foydalanuvchisida xato chiqqani")}</p>
        ${d.xatolar.length ? `<div style="overflow:auto"><table class="sa-tbl"><thead><tr><th>${t("Vaqt")}</th><th>${t("Bo‘lim")}</th><th>${t("So‘rov")}</th><th>${t("Rol")}</th><th>${t("Xato")}</th></tr></thead><tbody>
          ${d.xatolar.map(x => `<tr><td class="sa-mini">${esc(fdate(x.ts))}</td><td>${esc(t(x.bolim))}</td><td><code class="sa-mini">${esc(x.metod)} ${esc(x.yol)}</code></td><td>${x.rol ? chip(x.rol) : "—"}</td><td class="sa-mini">${esc(x.xato || ("HTTP " + x.status))}</td></tr>`).join("")}</tbody></table></div>`
          : `<p class="sa-mini">✓ ${t("Server xatolari qayd etilmagan")}</p>`}</div></div>`;
    c.querySelector("#saRe").onclick = async e => { e.target.disabled = true; e.target.textContent = t("Tekshirilmoqda…"); try { if (d.items.some(i => i.kalit === "ai.kalit" && !/kiritilmagan/.test(i.xabar))) await aiBrowserCheck().catch(() => { }); await PAGES["sa-holat"](c, true); toast(t("Tekshiruv tugadi"), "ok"); } catch (x) { toast(x.message, "bad"); e.target.disabled = false; } };
    c.querySelectorAll(".sa-g").forEach(a => a.onclick = e => { e.preventDefault(); const el = c.querySelector("#sa-g-" + a.dataset.g); el && el.scrollIntoView({ behavior: "smooth", block: "start" }); });
    c.querySelector("#saTg").onchange = async e => { try { await api("/api/sa/holat/sozlama", { method: "PUT", body: { tg_ogoh: e.target.checked } }); toast(t("Saqlandi"), "ok"); } catch (x) { toast(x.message, "bad"); } };
    c.querySelector("#saTest").onclick = async () => { try { const r = await api("/api/sa/holat/sinov", { method: "POST" }); toast(t("Yuborildi: {0} / {1}", r.yuborildi, r.jami), r.yuborildi ? "ok" : "bad"); } catch (x) { toast(x.message, "bad"); } };
    c.querySelector("#saAi").onclick = async e => { e.target.disabled = true; const o = c.querySelector("#saAiR"); o.textContent = t("Tekshirilmoqda…");
      try { const r = await aiBrowserCheck(); const it = r.items.find(i => i.kalit === "ai.kalit"); o.innerHTML = `${stIco(it.holat)} ${esc(it.xabar)}`; } catch (x) { o.textContent = x.message; } e.target.disabled = false; };
    api("/api/sa/cron-url").then(r => { c.querySelector("#saCron").textContent = r.url; c.querySelector("#saCronB").onclick = () => navigator.clipboard.writeText(r.url).then(() => toast(t("Nusxa olindi"), "ok")); }).catch(() => { });
  };

  /* -------------------------------------------------- Rollar va ruxsatlar */
  function menuPerms(role) {
    let M; try { M = MENUS(); } catch (e) { return []; }
    return (M[role] || []).map(([h, items]) => [h, items.map(x => x[2])]);
  }
  function permMatrix() {
    let M; try { M = MENUS(); } catch (e) { return ""; }
    const roles = ["talaba", "oqituvchi", "rahbariyat", "admin"], rows = new Map();
    roles.forEach(r => (M[r] || []).forEach(([h, items]) => items.forEach(([k, ic, tt]) => { if (!rows.has(k)) rows.set(k, { ic, tt, h, on: new Set() }); rows.get(k).on.add(r); })));
    return `<div style="overflow:auto"><table class="sa-tbl sa-mx"><thead><tr><th>${t("Bo‘lim")}</th>${roles.map(r => `<th class="c">${chip(r)}</th>`).join("")}</tr></thead><tbody>
      ${[...rows.values()].map(x => `<tr><td>${esc(x.ic)} ${esc(x.tt)}</td>${roles.map(r => `<td class="c">${x.on.has(r) ? '<span class="y" aria-label="ha">✓</span>' : '<span class="no" aria-label="yo‘q">·</span>'}</td>`).join("")}</tr>`).join("")}
      <tr><td><b>${t("Rol rejimi (boshqa rolga o‘tib sinash)")}</b></td><td class="c no">·</td><td class="c no">·</td><td class="c no">·</td><td class="c"><span class="y">✓</span></td></tr></tbody></table></div>`;
  }
  let RF = "hammasi", RQ = "";
  PAGES["sa-rollar"] = async function (c) {
    css();
    const d = await api("/api/sa/rollar");
    const SR = d.subroles;
    const cnt = { hammasi: d.users.length };
    d.users.forEach(u => { cnt[u.role] = (cnt[u.role] || 0) + 1; u.qoshimcha.forEach(q => cnt[q.rol] = (cnt[q.rol] || 0) + 1); });
    const tabs = ["hammasi", "admin", "rahbariyat", "oqituvchi"].concat(Object.keys(SR).filter(k => cnt[k]));
    const permCount = u => menuPerms(u.role).reduce((a, [, i]) => a + i.length, 0) + u.qoshimcha.reduce((a, q) => a + ((SR[q.rol] || {}).ruxsat || []).length, 0);
    const draw = () => {
      const q = RQ.toLowerCase();
      const list = d.users.filter(u => (RF === "hammasi" || u.role === RF || u.qoshimcha.some(x => x.rol === RF)) && (!q || (u.full_name || "").toLowerCase().includes(q) || u.login.toLowerCase().includes(q)));
      c.querySelector("#saUs").innerHTML = list.length ? list.map(u => `<tr class="click" data-u="${u.id}">
        <td><b>${esc(u.full_name || u.login)}</b><div class="sa-mini">${esc(u.login)}${u.fakultet ? " · " + esc(u.fakultet) : ""}</div></td>
        <td>${chip(u.role)}</td>
        <td>${u.qoshimcha.map(x => chip(x.rol, x.fakultet ? " · " + esc(x.fakultet) : "")).join("") || '<span class="sa-mini">—</span>'}</td>
        <td class="n">${permCount(u)}</td>
        <td class="n">${nf(u.faollik)}<div class="sa-mini">${u.oxirgi ? esc(u.oxirgi) : t("faol emas")}</div></td>
        <td>${u.telegram ? "✈" : ""}</td>
        <td>${u.active ? `<span class="sa-chip" style="background:var(--ok-bg);color:var(--ok)">${t("Faol")}</span>` : `<span class="sa-chip" style="background:var(--bad-bg);color:var(--bad)">${t("Bloklangan")}</span>`}</td>
        <td><button class="btn ghost small">${t("Boshqarish")}</button></td></tr>`).join("") : `<tr><td colspan="8" class="sa-mini">${t("Hech kim topilmadi")}</td></tr>`;
      c.querySelectorAll("[data-u]").forEach(tr => tr.onclick = () => userModal(+tr.dataset.u, d, () => PAGES["sa-rollar"](c)));
      c.querySelectorAll(".sa-tabs button").forEach(b => b.classList.toggle("on", b.dataset.f === RF));
    };
    c.innerHTML = `<div class="sa">
      <div class="sa-kpis">${["admin", "rahbariyat", "oqituvchi"].map(r => `<div class="sa-k" style="--c:${RC(r)}"><div class="l">${esc(rn(r))}</div><div class="v">${nf(cnt[r] || 0)}</div><div class="d">${t("asosiy rol")}</div></div>`).join("")}
        ${Object.keys(SR).map(r => `<div class="sa-k" style="--c:${RC(r)}"><div class="l">${esc(rn(r))}</div><div class="v">${nf(cnt[r] || 0)}</div><div class="d">${t("qo‘shimcha rol")}</div></div>`).join("")}
        <div class="sa-k" style="--c:${RC("talaba")}"><div class="l">${t("Talaba")}</div><div class="v">${nf(d.talabalar)}</div><div class="d">${t("ro‘yxatdan o‘tgan")}</div></div></div>
      <div class="card"><h3>👥 ${t("Xodimlar kesimida rollar")}</h3><p class="sub">${t("Har bir xodimga asosiy va qo‘shimcha rollar beriladi. Qatorni bosing – kimga qaysi ruxsatlar berilgani to‘liq ko‘rinadi.")}</p>
        <div class="sa-row" style="margin-bottom:10px"><input id="saQ" placeholder="${t("Ism yoki login bo‘yicha qidirish")}" value="${esc(RQ)}" style="max-width:280px"></div>
        <div class="sa-tabs">${tabs.map(k => `<button data-f="${k}">${k === "hammasi" ? t("Hammasi") : esc(rn(k))} · ${cnt[k] || 0}</button>`).join("")}</div>
        <div style="overflow:auto"><table class="sa-tbl"><thead><tr><th>${t("Xodim")}</th><th>${t("Asosiy rol")}</th><th>${t("Qo‘shimcha rollar")}</th><th class="n">${t("Ruxsatlar")}</th><th class="n">${t("Faollik (30 kun)")}</th><th>TG</th><th>${t("Holat")}</th><th></th></tr></thead><tbody id="saUs"></tbody></table></div></div>
      <div class="card" style="margin-top:14px"><h3>🔐 ${t("Rollar va ruxsatlar matritsasi")}</h3><p class="sub">${t("Qaysi rol qaysi bo‘limga kira oladi (menyudan avtomatik olinadi – yangi bo‘lim qo‘shilsa shu yerda ham chiqadi)")}</p>${permMatrix()}</div>
      <div class="card" style="margin-top:14px"><h3>➕ ${t("Qo‘shimcha rollar nima beradi")}</h3>
        <div class="sa-grid2" style="margin:0">${Object.entries(SR).map(([k, v]) => `<div><div>${chip(k)} <span class="sa-mini">${t("kimga beriladi")}: ${v.asos.map(rn).join(", ")}${v.fakultet ? " · " + t("fakultet bilan") : ""}</span></div><ul style="margin:6px 0 0;padding-left:18px">${v.ruxsat.map(x => `<li>${esc(t(x))}</li>`).join("")}</ul></div>`).join("")}</div></div></div>`;
    c.querySelector("#saQ").oninput = e => { RQ = e.target.value; draw(); };
    c.querySelectorAll(".sa-tabs button").forEach(b => b.onclick = () => { RF = b.dataset.f; draw(); });
    draw();
  };

  async function userModal(uid, d, after) {
    const u = d.users.find(x => x.id === uid); const SR = d.subroles;
    let det; try { det = await api("/api/sa/rollar/" + uid); } catch (e) { return toast(e.message, "bad"); }
    const avail = Object.entries(SR).filter(([k, v]) => v.asos.includes(u.role) && !u.qoshimcha.some(q => q.rol === k));
    const perms = menuPerms(u.role);
    const fa = det.faollik;
    const me = uid === d.men;
    modal(`<div class="sa sa-modal"><h3>${esc(u.full_name || u.login)} <span class="sa-mini">· ${esc(u.login)}</span></h3>
      <div class="sa-row" style="margin-bottom:12px"><label class="sa-mini">${t("Asosiy rol")}</label>
        <select id="mBase" ${u.role === "talaba" || me ? "disabled" : ""}>${["oqituvchi", "rahbariyat", "admin"].map(r => `<option value="${r}" ${u.role === r ? "selected" : ""}>${esc(rn(r))}</option>`).join("")}</select>
        <button class="btn small" id="mBaseS" ${me ? "disabled" : ""}>${t("Saqlash")}</button>${me ? `<span class="sa-mini">${t("O‘z rolingizni o‘zgartira olmaysiz")}</span>` : ""}</div>
      <div style="margin-bottom:12px"><div class="sa-mini" style="margin-bottom:4px">${t("Qo‘shimcha rollar")}</div>
        ${u.qoshimcha.map(q => `<span class="sa-chip x"><i style="background:${RC(q.rol)}"></i>${esc(rn(q.rol))}${q.fakultet ? " · " + esc(q.fakultet) : ""}<button data-del="${q.rol}" aria-label="${t("Olib tashlash")}" title="${t("Olib tashlash")}">×</button></span>`).join("") || `<span class="sa-mini">${t("yo‘q")}</span>`}
        ${avail.length ? `<div class="sa-row" style="margin-top:8px"><select id="mSub">${avail.map(([k]) => `<option value="${k}">${esc(rn(k))}</option>`).join("")}</select>
          <select id="mFac" style="display:none"><option value="">${t("Fakultetni tanlang")}</option>${d.fakultetlar.map(f => `<option value="${f.id}">${esc(f.name)}</option>`).join("")}</select>
          <button class="btn small" id="mSubA">➕ ${t("Rol berish")}</button></div>` : ""}</div>
      <div class="sa-mini" style="margin-bottom:4px">${t("Ushbu xodim ko‘ra oladigan bo‘limlar")}</div>
      <div class="sa-perm">${perms.map(([h, items]) => `<div><b>${esc(h)}</b>${items.map(x => `<span>✓ ${esc(x)}</span>`).join("")}</div>`).join("")}
        ${u.qoshimcha.map(q => `<div><b>${esc(rn(q.rol))}</b>${((SR[q.rol] || {}).ruxsat || []).map(x => `<span>✓ ${esc(t(x))}</span>`).join("")}</div>`).join("")}</div>
      <div class="sa-mini" style="margin:10px 0 4px">${t("Faollik (30 kun)")}: ${t("{0} kun faol", fa.faollik_kun || fa.faol_kunlar || 0)} · ${t("oxirgi kirish")}: ${esc(fa.oxirgi_kirish ? fdate(fa.oxirgi_kirish) : "—")}</div>
      ${fa.bolimlar.length ? `<table class="sa-tbl"><tbody>${fa.bolimlar.slice(0, 8).map(b => `<tr><td>${esc(t(b.bolim))}</td><td class="n">${nf(b.s)} ${t("so‘rov")}</td><td class="n">${nf(b.a)} ${t("amal")}</td><td class="n sa-mini">${esc(b.oxirgi)}</td></tr>`).join("")}</tbody></table>` : ""}
      <div class="err" id="mErr"></div>
      <div class="row" style="margin-top:12px">${me ? "" : `<button class="btn ${u.active ? "danger" : ""} small" id="mAct">${u.active ? t("Bloklash") : t("Faollashtirish")}</button>`}<span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div></div>`, bg => {
      const err = m => bg.querySelector("#mErr").textContent = m;
      const done = msg => { toast(msg, "ok"); bg.remove(); after(); };
      const sub = bg.querySelector("#mSub"), fac = bg.querySelector("#mFac");
      const sync = () => { if (sub) fac.style.display = SR[sub.value].fakultet ? "" : "none"; }; if (sub) { sub.onchange = sync; sync(); }
      const bs = bg.querySelector("#mBaseS"); if (bs) bs.onclick = async () => {
        const r = bg.querySelector("#mBase").value; if (r === u.role) return;
        try { await api(`/api/sa/rollar/${uid}/asosiy`, { method: "PUT", body: { role: r } }); done(t("Rol o‘zgartirildi. Xodim qayta kirishi kerak.")); } catch (e) { err(e.message); } };
      const sa = bg.querySelector("#mSubA"); if (sa) sa.onclick = async () => {
        try { await api(`/api/sa/rollar/${uid}/qoshimcha`, { method: "POST", body: { rol: sub.value, faculty_id: fac.value ? +fac.value : null } }); done(t("Rol berildi")); } catch (e) { err(e.message); } };
      bg.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => {
        try { await api(`/api/sa/rollar/${uid}/qoshimcha/${b.dataset.del}`, { method: "DELETE" }); done(t("Rol olib tashlandi")); } catch (e) { err(e.message); } });
      const ac = bg.querySelector("#mAct"); if (ac) ac.onclick = async () => {
        try { await api(`/api/sa/rollar/${uid}/faol`, { method: "PUT", body: { active: !u.active } }); done(u.active ? t("Bloklandi") : t("Faollashtirildi")); } catch (e) { err(e.message); } };
    });
  }

  /* -------------------------------------------------- Rollar statistikasi */
  function hbarSvg(rows) {  // foydalanish darajasi: bir rang, gorizontal ustunlar
    const W = 560, rh = 34, padL = 190, padR = 58, H = rows.length * rh + 26, x = v => padL + (W - padL - padR) * v;
    let b = "";
    for (let i = 0; i <= 4; i++) b += `<line x1="${x(i / 4)}" x2="${x(i / 4)}" y1="0" y2="${H - 20}" stroke="var(--grid)"/><text x="${x(i / 4)}" y="${H - 6}" font-size="11" fill="var(--ink2)" text-anchor="middle">${i * 25}%</text>`;
    rows.forEach((r, i) => {
      const y = i * rh + 6, v = r.daraja || 0, w = Math.max(v > 0 ? 4 : 0, x(v) - padL);
      b += `<text x="${padL - 10}" y="${y + 17}" font-size="12.5" fill="var(--ink)" text-anchor="end">${esc(rn(r.rol))}</text>`;
      b += `<g class="hit" data-tip="<b>${esc(rn(r.rol))}</b><br>${esc(t("Faol"))}: ${r.oy} / ${r.jami}<br>${esc(t("Foydalanish darajasi"))}: ${pc(r.daraja)}"><rect x="${padL}" y="${y}" width="${W - padL - padR}" height="24" fill="transparent"/>
        <path d="M${padL},${y + 2}h${Math.max(0, w - 4)}a4,4 0 0 1 4,4v12a4,4 0 0 1 -4,4h-${Math.max(0, w - 4)}z" fill="${RC(r.rol)}"/></g>`;
      b += `<text x="${padL + w + 6}" y="${y + 17}" font-size="12" font-weight="700" fill="var(--ink)">${pc(r.daraja)}</text>`;
    });
    return `<svg class="sa-svg" viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(t("Foydalanish darajasi"))}">${b}</svg>`;
  }
  function stackSvg(days, series, W, label) {  // kunlik: har kun – rollar bo‘yicha ustma-ust ustun (2px oraliq)
    const H = 250, padL = 40, padR = 10, top = 12, padB = 28;
    const tot = days.map((_, i) => series.reduce((a, s) => a + (s.v[i] || 0), 0));
    const max = Math.max(4, ...tot); const p10 = Math.pow(10, Math.floor(Math.log10(max))); let mx = Math.ceil(max / p10) * p10; mx = Math.ceil(mx / 4) * 4;
    const sy = v => top + (H - top - padB) * (1 - v / mx), gw = (W - padL - padR) / days.length, bw = Math.max(3, Math.min(26, gw - 3));
    let b = "";
    for (let i = 0; i <= 4; i++) { const v = mx * i / 4; b += `<line x1="${padL}" x2="${W - padR}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--grid)"/><text x="${padL - 6}" y="${sy(v) + 4}" font-size="11" fill="var(--ink2)" text-anchor="end">${nf(v)}</text>`; }
    const step = Math.ceil(days.length / 8);
    days.forEach((d, i) => {
      const x = padL + i * gw + (gw - bw) / 2; let acc = 0;
      if ((i % step === 0 && days.length - 1 - i >= step / 2) || i === days.length - 1) b += `<text x="${x + bw / 2}" y="${H - 8}" font-size="11" fill="var(--ink2)" text-anchor="middle">${d.slice(5).replace("-", ".")}</text>`;
      const segs = series.filter(s => s.v[i] > 0);
      segs.forEach((s, k) => {
        const y1 = sy(acc + s.v[i]), y0 = sy(acc); acc += s.v[i];
        const h = Math.max(1, y0 - y1 - (k ? 2 : 0)), r = k === segs.length - 1 ? Math.min(4, h / 2, bw / 2) : 0;
        b += `<path d="M${x},${y1 + h}v${-(h - r)}a${r},${r} 0 0 1 ${r},${-r}h${bw - 2 * r}a${r},${r} 0 0 1 ${r},${r}v${h - r}z" fill="${RC(s.rol)}"/>`;
      });
      b += `<rect class="hit" x="${padL + i * gw}" y="${top}" width="${gw}" height="${H - top - padB}" fill="transparent" data-tip="<b>${esc(d)}</b> · ${esc(t("Jami"))}: ${tot[i]}${series.filter(s => s.v[i]).map(s => `<br><span style='color:${RC(s.rol)}'>■</span> ${esc(rn(s.rol))}: ${s.v[i]}`).join("")}"/>`;
    });
    return `<svg class="sa-svg" viewBox="0 0 ${W} ${H}" width="100%" style="max-width:${W}px" role="img" aria-label="${esc(label)}">${b}</svg>
      <div class="sa-legend">${series.map(s => `<span><i style="background:${RC(s.rol)};height:10px;width:10px"></i>${esc(rn(s.rol))}</span>`).join("")}</div>`;
  }
  let SD = 30;
  PAGES["sa-stat"] = async function (c) {
    css();
    const d = await api("/api/sa/statistika?kun=" + SD);
    const R = d.rollar;
    const ser = R.map(r => ({ rol: r.rol, v: d.faol[r.rol] || [] }));
    const sor = R.map(r => ({ rol: r.rol, v: d.seriya[r.rol] || [] }));
    const bol = [...new Set(d.bolimlar.map(x => x.bolim))];
    const cell = {}; let cmax = 1; d.bolimlar.forEach(x => { cell[x.bolim + "|" + x.rol] = x.s; cmax = Math.max(cmax, x.s); });
    bol.sort((a, b) => R.reduce((s, r) => s + (cell[b + "|" + r.rol] || 0), 0) - R.reduce((s, r) => s + (cell[a + "|" + r.rol] || 0), 0));
    const heat = v => { if (!v) return ""; const a = 0.12 + 0.78 * Math.sqrt(v / cmax); return `background:color-mix(in srgb, var(--seq) ${Math.round(a * 100)}%, transparent);color:${a > .55 ? "#fff" : "var(--ink)"}`; };
    const tot = R.reduce((a, r) => ({ j: a.j + r.jami, f: a.f + r.oy, s: a.s + r.sorovlar, b: a.b + r.bugun }), { j: 0, f: 0, s: 0, b: 0 });
    c.innerHTML = `<div class="sa">
      <div class="sa-row" style="margin-bottom:12px"><div class="sa-tabs" style="margin:0">${[7, 30, 90].map(k => `<button data-d="${k}" class="${SD === k ? "on" : ""}">${t("{0} kun", k)}</button>`).join("")}</div>
        <span class="sa-mini">${d.boshlangan ? t("Statistika {0} dan yig‘ilmoqda", d.boshlangan) : t("Statistika endi yig‘ila boshlaydi – foydalanuvchilar kirgan sari to‘ladi")}</span></div>
      <div class="sa-kpis">
        <div class="sa-k"><div class="l">${t("Bugun faol foydalanuvchilar")}</div><div class="v">${nf(tot.b)}</div><div class="d">${t("barcha rollar")}</div></div>
        <div class="sa-k"><div class="l">${t("{0} kunda faol", SD)}</div><div class="v">${nf(tot.f)}</div><div class="d">${t("jami {0} foydalanuvchidan", nf(tot.j))} · ${pc(tot.j ? tot.f / tot.j : null)}</div></div>
        <div class="sa-k"><div class="l">${t("So‘rovlar soni")}</div><div class="v">${nf(tot.s)}</div><div class="d">${t("{0} kunda", SD)}</div></div>
        ${R.map(r => `<div class="sa-k" style="--c:${RC(r.rol)}"><div class="l">${esc(rn(r.rol))}</div><div class="v">${pc(r.daraja)}</div><div class="d">${t("faol")}: ${r.oy} / ${r.jami}</div></div>`).join("")}</div>
      <div class="sa-grid2">
        <div class="card"><h3>${t("Foydalanish darajasi")}</h3><p class="sub">${t("{0} kunda kamida bir marta kirgan foydalanuvchilar ulushi (rol bo‘yicha)", SD)}</p>${R.length ? hbarSvg(R) : `<p class="sa-mini">${t("Ma’lumot yo‘q")}</p>`}</div>
        <div class="card"><h3>${t("Kunlik faol foydalanuvchilar")}</h3><p class="sub">${t("Har kuni nechta foydalanuvchi platformadan foydalangani (rollar kesimida)")}</p>${stackSvg(d.kunlar, ser, 620, t("Kunlik faol foydalanuvchilar"))}</div></div>
      <div class="card"><h3>📋 ${t("Rollar kesimida foydalanish jadvali")}</h3><p class="sub">${t("Har bir rolning aniq harakatlari: kirganlar, so‘rovlar, o‘zgartirishlar va eng ko‘p ishlatilgan bo‘limlar")}</p>
        <div style="overflow:auto"><table class="sa-tbl"><thead><tr><th>${t("Rol")}</th><th class="n">${t("Jami")}</th><th class="n">${t("Bugun")}</th><th class="n">${t("7 kun")}</th><th class="n">${t("{0} kun", SD)}</th><th class="n">${t("Daraja")}</th><th class="n">${t("So‘rovlar")}</th><th class="n">${t("O‘zgartirishlar")}</th><th class="n">${t("1 kishiga")}</th><th>${t("Eng ko‘p ishlatilgan bo‘limlar")}</th></tr></thead><tbody>
        ${R.map(r => `<tr><td>${chip(r.rol)}</td><td class="n">${nf(r.jami)}</td><td class="n">${nf(r.bugun)}</td><td class="n">${nf(r.hafta)}</td><td class="n">${nf(r.oy)}</td><td class="n"><b>${pc(r.daraja)}</b></td><td class="n">${nf(r.sorovlar)}</td><td class="n">${nf(r.amallar)}</td><td class="n">${nf(r.ortacha)}</td>
          <td class="sa-mini">${r.bolimlar.map(b => `${esc(t(b.bolim))} (${nf(b.s)})`).join(", ") || "—"}</td></tr>`).join("")}</tbody></table></div></div>
      <div class="card" style="margin-top:14px"><h3>${t("Kunlik so‘rovlar")}</h3><p class="sub">${t("Har bir rol kuniga qancha harakat qilgani")}</p>${stackSvg(d.kunlar, sor, 1100, t("Kunlik so‘rovlar"))}</div>
      <div class="card" style="margin-top:14px"><h3>🔥 ${t("Bo‘limlar × rollar")}</h3><p class="sub">${t("Qaysi rol qaysi bo‘limdan qancha foydalangan (so‘rovlar soni; rang qanchalik to‘q – shuncha ko‘p)")}</p>
        ${bol.length ? `<div style="overflow:auto"><table class="sa-tbl sa-heat"><thead><tr><th>${t("Bo‘lim")}</th>${R.map(r => `<th class="n">${chip(r.rol)}</th>`).join("")}</tr></thead><tbody>
          ${bol.map(b => `<tr><td>${esc(t(b))}</td>${R.map(r => { const v = cell[b + "|" + r.rol] || 0; return `<td class="h" style="${heat(v)}">${v ? nf(v) : "·"}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div>` : `<p class="sa-mini">${t("Ma’lumot yo‘q")}</p>`}</div>
      <div class="sa-row" style="margin-top:12px"><button class="btn ghost small" id="saCsv">⇩ ${t("Jadvalni yuklab olish (CSV)")}</button></div></div>`;
    c.querySelectorAll("[data-d]").forEach(b => b.onclick = () => { SD = +b.dataset.d; PAGES["sa-stat"](c); });
    c.querySelector("#saCsv").onclick = () => {
      const head = [t("Rol"), t("Jami"), t("Bugun"), t("7 kun"), t("{0} kun", SD), t("Daraja"), t("So‘rovlar"), t("O‘zgartirishlar")];
      const rows = R.map(r => [rn(r.rol), r.jami, r.bugun, r.hafta, r.oy, r.daraja == null ? "" : Math.round(r.daraja * 100) + "%", r.sorovlar, r.amallar]);
      const csv = "﻿" + [head, ...rows].map(a => a.map(v => `"${String(v).replace(/"/g, '""')}"`).join(";")).join("\r\n");
      const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" })); a.download = `rollar_statistikasi_${SD}kun.csv`; a.click();
    };
  };
})();
