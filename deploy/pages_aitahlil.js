/* AI tahlil markazi: psixologik diagnostika, raqamli etika tekshiruvi, SWOT tahlillar.
   Server ball va anonim promptni tayyorlaydi (/api/aitahlil/boshlash), brauzer Gemini'ga oqim bilan so'rov yuboradi
   (PA bepul serveridan Google'ga POST osilib qoladi) va natijani bazaga yozadi (/api/aitahlil/{id}/natija).
   Yakunlanmagan hisobotlar xodim brauzeri markazni ochganda avtomatik yakunlanadi. */
"use strict";
(function () {
  const AI = { cat: null, c: null, busy: false };
  const E = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const TT = s => (typeof t === "function" ? t(s) : s);

  /* ---------------------------------------------------------------- menyu (app.js MENUS ga tegmasdan) */
  const ITEM = () => ["aitahlil", "🧠", TT("AI tahlil markazi")];
  function addAi(m) {
    try {
      for (const r of Object.keys(m)) {
        const groups = m[r]; if (!Array.isArray(groups)) continue;
        if (groups.some(([, it]) => (it || []).some(x => x[0] === "aitahlil"))) continue;
        let g = groups.find(([, it]) => (it || []).some(x => ["diagnostika", "panel", "signallar", "tadqiqot"].includes(x[0])));
        if (!g) g = groups[groups.length > 1 ? 1 : 0];
        if (g) g[1].unshift(ITEM());
      }
    } catch (e) { console.error(e); }
    return m;
  }
  function hook() {
    const cur = window.ISHSTOL_ADD;
    if (cur && cur.__ai) return;
    const base = cur || (x => x);
    const f = x => addAi(base(x)); f.__ai = 1;
    window.ISHSTOL_ADD = f;
  }
  hook();
  document.addEventListener("DOMContentLoaded", hook);
  window.addEventListener("hashchange", hook, true);

  /* ---------------------------------------------------------------- dizayn */
  const CSS = `
.aix-hero{border-radius:20px;padding:24px 26px;color:#fff;background:linear-gradient(120deg,#0f766e 0%,#2563eb 50%,#7c3aed 100%);position:relative;overflow:hidden;margin-bottom:16px}
.aix-hero h2{margin:0 0 6px;font-size:25px}.aix-hero p{margin:0;opacity:.93;max-width:800px}
.aix-hero:after{content:"";position:absolute;right:-50px;top:-70px;width:240px;height:240px;border-radius:50%;background:rgba(255,255,255,.12)}
.aix-pill{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;background:rgba(255,255,255,.2);margin-top:10px;position:relative;z-index:1}
.aix-tabs{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}
.aix-tabs button{border:1px solid var(--line,#e5e7eb);background:var(--card,#fff);color:inherit;padding:8px 14px;border-radius:999px;cursor:pointer;font-weight:600}
.aix-tabs button.on{background:#2563eb;color:#fff;border-color:#2563eb}
.aix-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.aix-card{border:1px solid var(--line,#e5e7eb);background:var(--card,#fff);border-radius:16px;padding:16px;cursor:pointer;transition:transform .15s,box-shadow .15s}
.aix-card:hover{transform:translateY(-2px);box-shadow:0 10px 24px rgba(15,23,42,.12)}
.aix-card .ic{font-size:30px}.aix-card h4{margin:6px 0 4px;font-size:16px}.aix-card p{margin:0;font-size:13px;opacity:.8}
.aix-sec{border:1px solid var(--line,#e5e7eb);background:var(--card,#fff);border-radius:14px;padding:16px;margin-bottom:12px}
.aix-sec h3{margin:0 0 8px}
.aix-q{padding:10px 0;border-top:1px dashed var(--line,#e5e7eb)}.aix-q:first-of-type{border-top:0}
.aix-q .tx{font-weight:600;margin-bottom:6px}
.aix-opts{display:flex;flex-wrap:wrap;gap:6px}
.aix-opts label{border:1px solid var(--line,#d1d5db);border-radius:10px;padding:6px 10px;cursor:pointer;font-size:13px;user-select:none}
.aix-opts input{display:none}.aix-opts label:has(input:checked){background:#2563eb;color:#fff;border-color:#2563eb}
.aix-q.miss{background:rgba(239,68,68,.08);border-radius:8px}
.aix-sec textarea{width:100%;min-height:90px;box-sizing:border-box}
.aix-prog{height:6px;background:var(--line,#e5e7eb);border-radius:9px;overflow:hidden;margin:6px 0 12px}.aix-prog i{display:block;height:100%;background:#2563eb;transition:width .2s}
.aix-score{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin:8px 0}
.aix-sc{border-radius:12px;padding:12px;background:var(--bg2,#f1f5f9)}.aix-sc b{font-size:24px;display:block}.aix-sc small{opacity:.75}
.aix-bar{height:8px;background:rgba(148,163,184,.3);border-radius:9px;overflow:hidden;margin-top:6px}.aix-bar i{display:block;height:100%}
.aix-swot{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.aix-swot>div{border-radius:12px;padding:12px;color:#0f172a}.aix-swot h4{margin:0 0 6px}.aix-swot ul{margin:0;padding-left:18px}
.aix-S{background:#dcfce7}.aix-W{background:#fee2e2}.aix-O{background:#dbeafe}.aix-T{background:#fef3c7}
.aix-risk{display:inline-block;padding:3px 10px;border-radius:999px;font-weight:700;font-size:12px}
.aix-r-past{background:#dcfce7;color:#166534}.aix-r-o{background:#fef3c7;color:#92400e}.aix-r-yuqori{background:#fee2e2;color:#991b1b}
.aix-live{white-space:pre-wrap;font-family:ui-monospace,monospace;font-size:12px;max-height:180px;overflow:auto;opacity:.7;background:var(--bg2,#f1f5f9);padding:8px;border-radius:8px}
.aix-list .row{align-items:center}
.aix-tbl{width:100%;border-collapse:collapse}.aix-tbl td,.aix-tbl th{border-bottom:1px solid var(--line,#e5e7eb);padding:7px;text-align:left;vertical-align:top;font-size:14px}
.aix-st{font-size:12px;padding:2px 8px;border-radius:999px;background:#e2e8f0;color:#334155}.aix-st.tayyor{background:#dcfce7;color:#166534}.aix-st.navbat{background:#fef3c7;color:#92400e}
@media (max-width:640px){.aix-swot{grid-template-columns:1fr}}
@media print{.aix-noprint,.side,.top,nav,header{display:none!important}.aix-sec{break-inside:avoid;border:1px solid #ccc}}
`;
  function css() { if (!document.getElementById("aixCss")) { const s = document.createElement("style"); s.id = "aixCss"; s.textContent = CSS; document.head.appendChild(s); } }

  /* ---------------------------------------------------------------- Gemini (brauzerdan, oqim bilan) */
  const GAPI = "https://generativelanguage.googleapis.com/v1beta/";
  function gAuth(cn, url) { const h = {}; if (cn.mode === "q") url += (url.includes("?") ? "&" : "?") + "key=" + encodeURIComponent(cn.key); else if (cn.mode === "b") h.Authorization = "Bearer " + cn.key; else h["x-goog-api-key"] = cn.key; return [url, h]; }
  const ver = n => { const m = n.match(/gemini-(\d+(?:\.\d+)?)/); return (m ? +m[1] : 2) * 10 - (/lite/.test(n) ? 3 : 0) - (/preview|exp/.test(n) ? 2 : 0); };
  async function gModels(cn) {
    if (AI.models) return AI.models;
    try { const c = JSON.parse(sessionStorage.getItem("tqGemOrder") || "null"); if (c && c.length) return (AI.models = c); } catch (e) { }
    let names = [];
    try {
      const [u, h] = gAuth(cn, GAPI + "models?pageSize=200"); const j = await (await fetch(u, { headers: h })).json();
      names = (j.models || []).filter(m => (m.supportedGenerationMethods || []).includes("generateContent") && /gemini/.test(m.name) && /flash/.test(m.name) && !/image|tts|audio|live|embed|transcribe|omni|nano|banana|customtools|robotics|computer/.test(m.name)).map(m => m.name);
    } catch (e) { }
    names.sort((a, b) => ver(b) - ver(a));
    const probe = async m => {
      const ctl = new AbortController(), tm = setTimeout(() => ctl.abort(), 12000);
      try {
        const [u, h] = gAuth(cn, GAPI + m + ":generateContent");
        const r = await fetch(u, { method: "POST", headers: Object.assign({ "Content-Type": "application/json" }, h), signal: ctl.signal, body: JSON.stringify({ contents: [{ parts: [{ text: "OK deb javob bering" }] }] }) });
        return r.ok ? m : null;
      } catch (e) { return null; } finally { clearTimeout(tm); }
    };
    AI.models = (await Promise.all(names.slice(0, 10).map(probe))).filter(Boolean).sort((a, b) => ver(b) - ver(a));
    if (AI.models.length) sessionStorage.setItem("tqGemOrder", JSON.stringify(AI.models));
    return AI.models;
  }
  async function gemOnce(cn, model, prompt, onChunk) {
    const body = { contents: [{ role: "user", parts: [{ text: prompt }] }], generationConfig: { temperature: 0.5, maxOutputTokens: 12000, responseMimeType: "application/json" } };
    const ctl = new AbortController(); let first = false;
    const t1 = setTimeout(() => { if (!first) ctl.abort(); }, 45000), t2 = setTimeout(() => ctl.abort(), 240000);
    try {
      const [u, h] = gAuth(cn, GAPI + model + ":streamGenerateContent?alt=sse");
      const res = await fetch(u, { method: "POST", headers: Object.assign({ "Content-Type": "application/json" }, h), body: JSON.stringify(body), signal: ctl.signal });
      if (!res.ok) { let m = String(res.status); try { const j = await res.json(); m = (j.error && j.error.message) || m; } catch (e) { } const er = new Error("AI: " + m); er.status = res.status; throw er; }
      const rd = res.body.getReader(), dec = new TextDecoder(); let buf = "", out = "";
      for (;;) {
        const { done, value } = await rd.read(); if (done) break;
        buf += dec.decode(value, { stream: true }); let i;
        while ((i = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1);
          if (!line.startsWith("data:")) continue;
          try { const j = JSON.parse(line.slice(5)); first = true; for (const p of ((((j.candidates || [])[0] || {}).content || {}).parts || [])) if (p.text && !p.thought) { out += p.text; onChunk && onChunk(out); } } catch (e) { }
        }
      }
      return out;
    } finally { clearTimeout(t1); clearTimeout(t2); }
  }
  const okJson = txt => { const x = String(txt || "").replace(/^\s*```(?:json)?|```\s*$/g, "").trim(); try { const j = JSON.parse(x); return j && typeof j === "object" && j.xulosa; } catch (e) { return false; } };
  async function gem(prompt, onChunk) {
    const cn = await api("/api/aitahlil/ulanish");
    const queue = [...(await gModels(cn))]; if (!queue.length) queue.push(cn.model);
    let last = null;
    for (let k = 0; k < 5 && queue.length; k++) {
      const m = queue.shift();
      try {
        const txt = await gemOnce(cn, m, prompt, onChunk);
        if (okJson(txt)) return { text: txt, model: m.replace(/^models\//, "") };
        last = new Error(TT("AI javobi to‘liq kelmadi")); if (k === 0) queue.unshift(m);  // uzilgan javob: shu modelni yana bir bor
        continue;
      }
      catch (e) {
        last = e;
        if (e.status && ![429, 500, 503, 504, 404].includes(e.status)) break;
        AI.models = (AI.models || []).filter(x => x !== m).concat([m]);
        sessionStorage.setItem("tqGemOrder", JSON.stringify(AI.models));
      }
    }
    throw last || new Error(TT("AI javob bermadi"));
  }
  // Hisobotni AI bilan yakunlash va bazaga yozish
  async function finish(id, prompt, onChunk) {
    try {
      const r = await gem(prompt, onChunk);
      return await api(`/api/aitahlil/${id}/natija`, { method: "PUT", body: { text: r.text, model: r.model } });
    } catch (e) {
      try { await api(`/api/aitahlil/${id}/natija`, { method: "PUT", body: { xato: 1 } }); } catch (x) { }
      throw e;
    }
  }
  // Xodim brauzeri: navbatdagi (talaba yakunlamagan) hisobotlarni jimgina yakunlaydi
  async function drainQueue() {
    if (AI.draining || !AI.cat || !AI.cat.enabled || ST.me.role === "talaba") return;
    AI.draining = true;
    try {
      const q = await api("/api/aitahlil/navbat");
      for (const it of q.items || []) { try { await finish(it.id, it.prompt); } catch (e) { console.warn("AI navbat", it.id, e.message); break; } }
    } catch (e) { } finally { AI.draining = false; }
  }

  /* ---------------------------------------------------------------- sahifa */
  PAGES.aitahlil = async c => {
    AI.c = c; css();
    AI.cat = await api("/api/aitahlil/katalog");
    const q = (location.hash.split("?")[1] || "");
    const rid = (q.match(/(?:^|&)id=(\d+)/) || [])[1];
    if (rid) return view(+rid);
    home(AI.tab || "yangi");
    setTimeout(drainQueue, 1500);
  };

  function shell(tab, inner) {
    const staff = ST.me.role !== "talaba", K = AI.cat;
    const tabs = [["yangi", "✚ " + TT("Yangi tahlil")], ["hisobotlar", "🗂 " + TT("Hisobotlar bazasi")]].concat(staff ? [["stat", "📈 " + TT("Umumiy statistika")]] : []);
    AI.c.innerHTML = `<div class="aix-hero aix-noprint"><h2>🧠 ${TT("AI tahlil markazi")}</h2>
      <p>${staff ? TT("Psixologik holat, raqamli etika va SWOT tahlillarni sun’iy intellekt yordamida o‘tkazing. Har bir natija avtomatik hisobot sifatida bazaga yoziladi.") : TT("Testni topshiring – sun’iy intellekt natijangizni tahlil qilib, shaxsiy hisobot va tavsiyalar tayyorlaydi. Hisobotlaringiz bazada saqlanadi.")}</p>
      <span class="aix-pill">${K.enabled ? "● " + TT("AI ulangan") : "○ " + TT("AI hali ulanmagan – ballar baribir hisoblanadi")}</span></div>
      <div class="aix-tabs aix-noprint">${tabs.map(([k, l]) => `<button data-t="${k}" class="${k === tab ? "on" : ""}">${l}</button>`).join("")}</div><div id="aixBody">${inner || ""}</div>`;
    AI.c.querySelectorAll(".aix-tabs button").forEach(b => b.onclick = () => home(b.dataset.t));
    return AI.c.querySelector("#aixBody");
  }

  async function home(tab) {
    AI.tab = tab;
    if (location.hash.includes("?")) history.replaceState(null, "", "#/aitahlil");
    const b = shell(tab, `<div class="muted">${TT("Yuklanmoqda…")}</div>`);
    if (tab === "hisobotlar") return reports(b);
    if (tab === "stat") return stats(b);
    const K = AI.cat;
    b.innerHTML = `<div class="aix-grid">${Object.entries(K.kinds).map(([k, v]) => `<div class="aix-card" data-k="${k}" tabindex="0" role="button">
      <div class="ic">${v.icon}</div><h4>${E(TT(v.title))}</h4><p>${E(TT(v.desc))}</p></div>`).join("")}</div>
      ${ST.me.role === "admin" ? `<div class="aix-sec" style="margin-top:14px"><label><input type="checkbox" id="aixStu" ${K.ai_talaba ? "checked" : ""}> ${TT("Talabalar AI hisobotni darhol o‘z brauzerida oladi (o‘chirilsa, hisobotni xodim brauzeri avtomatik yakunlaydi)")}</label></div>` : ""}`;
    b.querySelectorAll(".aix-card").forEach(el => { el.onclick = () => form(el.dataset.k); el.onkeydown = e => { if (e.key === "Enter") form(el.dataset.k); }; });
    const s = b.querySelector("#aixStu"); if (s) s.onchange = async () => { await api("/api/aitahlil/sozlama", { method: "PUT", body: { ai_talaba: s.checked } }); toast(TT("Saqlandi"), "ok"); };
  }

  /* ---------------------------------------------------------------- shakllar */
  const scale = (name, opts, base) => `<div class="aix-opts">${opts.map((o, i) => `<label><input type="radio" name="${name}" value="${i + base}">${E(TT(o))}</label>`).join("")}</div>`;
  function block(title, intro, key, ins, base) {
    return `<div class="aix-sec"><h3>${E(TT(title))}</h3><p class="muted">${E(TT(intro))}</p>
      ${ins.items.map((q, i) => `<div class="aix-q" data-q="${key}${i}"><div class="tx">${i + 1}. ${E(TT(q))}</div>${scale(key + i, ins.opts, base)}</div>`).join("")}</div>`;
  }
  const shareBox = (on) => `<div class="aix-sec"><label><input type="checkbox" id="aixShare" ${on ? "checked" : ""}> ${TT("Hisobotimni kuratorim (o‘qituvchi) va rahbariyat ko‘rishiga roziman")}</label>
    <div class="muted" style="font-size:13px;margin-top:4px">${TT("Belgilanmasa, hisobotni faqat siz ko‘rasiz; xodimlar faqat anonim umumiy statistikani ko‘radi. AI’ga ismingiz yuborilmaydi.")}</div></div>`;
  function readScale(b, key, n) {
    const out = []; let miss = null;
    for (let i = 0; i < n; i++) {
      const v = b.querySelector(`input[name="${key}${i}"]:checked`); const q = b.querySelector(`[data-q="${key}${i}"]`);
      q.classList.toggle("miss", !v); if (!v && !miss) miss = q;
      out.push(v ? +v.value : null);
    }
    return [out, miss];
  }

  async function form(kind) {
    const K = AI.cat, I = K.instr, v = K.kinds[kind];
    const b = shell("yangi");
    let html = `<div class="row aix-noprint" style="margin-bottom:10px"><button class="btn ghost" id="aixBack">← ${TT("Orqaga")}</button><h3 style="margin:0 0 0 8px">${v.icon} ${E(TT(v.title))}</h3></div><div class="aix-prog"><i id="aixPr" style="width:0"></i></div>`;
    if (kind === "psix") {
      html += block(I.pss.title, I.pss.intro, "pss", I.pss, 0) + block(I.who5.title, I.who5.intro, "who", I.who5, 0) + block(I.bsmas.title, I.bsmas.intro, "bs", I.bsmas, 1)
        + (ST.me.role === "talaba" ? shareBox(false) : "")
        + `<div class="muted" style="font-size:13px;margin:0 0 10px">${TT("Bu skrining – tibbiy tashxis emas. Manbalar: Cohen va boshq. (1983) PSS-10; WHO-5 (1998); Andreassen va boshq. (2016) BSMAS.")}</div>`;
    } else if (kind === "etika") {
      html += `<div class="aix-sec"><h3>${TT("1-qism. Hayotiy vaziyatlar")}</h3><p class="muted">${TT("Har bir vaziyatda qanday yo‘l tutishingizni va nima uchun shunday qilishingizni 2–5 gap bilan yozing.")}</p>
        ${Object.entries(I.dilemma).map(([k, d]) => `<div class="aix-q" data-q="d${k}"><div class="tx">${k}. <span class="muted">${E(TT(I.principles[k]))}</span><br>${E(TT(d))}</div><textarea id="aixD${k}" maxlength="3000" placeholder="${TT("Javobingiz…")}"></textarea></div>`).join("")}</div>
        <div class="aix-sec"><h3>${TT("2-qism. O‘zini baholash")}</h3>${Object.entries(I.etika_likert).map(([k, its]) => its.map((q, i) => `<div class="aix-q" data-q="l${k}_${i}"><div class="tx">${E(TT(q))}</div>${scale(`l${k}_` + i, I.likert5, 1)}</div>`).join("")).join("")}</div>` + shareBox(false);
    } else if (kind === "swot_shaxsiy") {
      html += `<div class="aix-sec"><p class="muted">${TT("AI sizning platformadagi natijalaringizni (fan testlari, REI, psixologik va etika diagnostikasi) avtomatik oladi. Quyida o‘z fikringizni qo‘shing.")}</p>
        ${I.swot_q.map(([k, q]) => `<div class="aix-q"><div class="tx">${E(TT(q))}</div><textarea id="aixS_${k}" maxlength="2000"></textarea></div>`).join("")}</div>` + shareBox(false);
    } else if (kind === "swot_guruh" || kind === "psix_guruh") {
      html += `<div class="aix-sec"><div class="field"><label>${TT("Tahlil obyekti")}</label><select id="aixG">${ST.me.role !== "oqituvchi" ? `<option value="all">🏛 ${TT("Butun muassasa")}</option>` : ""}${K.groups.map(g => `<option value="${g.id}">${E(g.name)}${g.course ? " (" + g.course + "-kurs)" : ""}</option>`).join("")}</select></div>
        ${kind === "swot_guruh" ? `<div class="field"><label>${TT("Qo‘shimcha kuzatuvlaringiz (ixtiyoriy)")}</label><textarea id="aixN" maxlength="3000"></textarea></div>` : `<p class="muted">${TT("Maxfiylik: kamida")} ${K.min_n} ${TT("talaba diagnostika topshirgan bo‘lishi kerak; shaxsiy natijalar ko‘rsatilmaydi.")}</p>`}</div>`;
      if (ST.me.role === "oqituvchi" && !K.groups.length) html += `<div class="warnbox">${TT("Sizga hali guruh biriktirilmagan.")}</div>`;
    } else if (kind === "swot_sorov") {
      html += `<div class="aix-sec"><div class="field"><label>${TT("So‘rovnoma")}</label><select id="aixSv"><option value="">${TT("Yuklanmoqda…")}</option></select></div></div>`;
    } else if (kind === "etika_matn") {
      html += `<div class="aix-sec"><div class="field"><label>${TT("Nomi")}</label><input id="aixNm" maxlength="120"></div>
        <div class="field"><label>${TT("Matn turi")}</label><select id="aixTy">${["Dars materiali", "Test savollari", "Topshiriq", "E’lon / xabar", "So‘rovnoma savollari", "Boshqa"].map(x => `<option>${TT(x)}</option>`).join("")}</select></div>
        <div class="field"><label>${TT("Matn")}</label><textarea id="aixTx" style="min-height:220px" maxlength="30000"></textarea></div>
        <div class="row"><label class="btn ghost">📄 ${TT("Fayldan (.txt)")}<input type="file" id="aixF" accept=".txt,.md,.csv" hidden></label></div></div>`;
    }
    html += `<div class="row aix-noprint"><span class="spacer"></span><button class="btn" id="aixGo">🤖 ${TT("Yuborish va AI tahlil")}</button></div><div class="err" id="aixE"></div>`;
    b.innerHTML = html;
    b.querySelector("#aixBack").onclick = () => home("yangi");
    const pr = () => { const all = b.querySelectorAll(".aix-q").length || 1; const d = [...b.querySelectorAll(".aix-q")].filter(q => q.querySelector("input:checked") || (q.querySelector("textarea") && q.querySelector("textarea").value.trim().length > 9)).length; b.querySelector("#aixPr").style.width = (100 * d / all) + "%"; };
    b.addEventListener("change", pr); b.addEventListener("input", pr);
    if (kind === "swot_sorov") {
      try { const sv = await api("/api/surveys"); const sel = b.querySelector("#aixSv"); sel.innerHTML = sv.length ? sv.map(s => `<option value="${s.id}">${E(s.title)}${s.responses != null ? " – " + s.responses : ""}</option>`).join("") : `<option value="">${TT("So‘rovnoma yo‘q")}</option>`; } catch (e) { b.querySelector("#aixE").textContent = e.message; }
    }
    const f = b.querySelector("#aixF"); if (f) f.onchange = async () => { const x = f.files[0]; if (x) b.querySelector("#aixTx").value = (await x.text()).slice(0, 30000); if (!b.querySelector("#aixNm").value) b.querySelector("#aixNm").value = x.name; };
    b.querySelector("#aixGo").onclick = () => submit(kind, b);
  }

  async function surveyData(sid) {
    const r = await api(`/api/surveys/${sid}/results`);
    const an = r.analysis || {}, cut = (a, n) => (Array.isArray(a) ? a.slice(0, n) : a);
    const qs = (an.questions || []).slice(0, 60).map(q => { const o = {}; for (const k of ["text", "type", "score", "n", "swot", "section", "counts", "dist", "options", "avg", "mean"]) if (q[k] != null) o[k] = cut(q[k], 12); if (q.texts) o.fikrlar = q.texts.slice(0, 12).map(x => String(x).slice(0, 300)); return o; });
    const sw = {}; for (const k of "SWOT") sw[k] = ((r.swot || {})[k] || []).slice(0, 15).map(x => ({ text: String(x.text).slice(0, 300), score: x.score }));
    return { title: (r.survey || {}).title, maqsad: (r.survey || {}).goal, n: r.done, auditoriya: r.audience, index: an.index, savollar: qs, swot: sw };
  }

  async function submit(kind, b) {
    const err = b.querySelector("#aixE"), I = AI.cat.instr; err.textContent = "";
    let inp = {}, miss = null;
    if (kind === "psix") {
      const [p, m1] = readScale(b, "pss", 10), [w, m2] = readScale(b, "who", 5), [s, m3] = readScale(b, "bs", 6);
      miss = m1 || m2 || m3; inp = { pss: p, who5: w, bsmas: s };
    } else if (kind === "etika") {
      const lk = {}, jv = {};
      for (const k of Object.keys(I.dilemma)) {
        const ta = b.querySelector("#aixD" + k); jv[k] = ta.value.trim();
        const q = ta.closest(".aix-q"); q.classList.toggle("miss", jv[k].length < 10); if (jv[k].length < 10 && !miss) miss = q;
        const [v, m] = readScale(b, `l${k}_`, I.etika_likert[k].length); lk[k] = v; if (m && !miss) miss = m;
      }
      inp = { likert: lk, javob: jv };
    } else if (kind === "swot_shaxsiy") {
      for (const [k] of I.swot_q) inp[k] = b.querySelector("#aixS_" + k).value;
    } else if (kind === "swot_guruh" || kind === "psix_guruh") {
      const g = b.querySelector("#aixG"); if (!g || !g.value) { err.textContent = TT("Guruhni tanlang"); return; }
      inp = { group_id: g.value === "all" ? "all" : +g.value }; const n = b.querySelector("#aixN"); if (n) inp.izoh = n.value;
    } else if (kind === "swot_sorov") {
      const sid = b.querySelector("#aixSv").value; if (!sid) { err.textContent = TT("So‘rovnomani tanlang"); return; }
      try { inp = { survey_id: +sid, sorov: await surveyData(sid) }; } catch (e) { err.textContent = e.message; return; }
    } else if (kind === "etika_matn") {
      inp = { matn: b.querySelector("#aixTx").value, nomi: b.querySelector("#aixNm").value, turi: b.querySelector("#aixTy").value };
    }
    if (miss) { miss.scrollIntoView({ behavior: "smooth", block: "center" }); err.textContent = TT("Barcha savollarga javob bering"); return; }
    const sh = b.querySelector("#aixShare");
    const btn = b.querySelector("#aixGo"); btn.disabled = true; btn.textContent = "⏳ " + TT("Saqlanmoqda…");
    let rep;
    try { rep = await api("/api/aitahlil/boshlash", { method: "POST", body: { kind, inp, share: sh ? sh.checked : false } }); }
    catch (e) { err.textContent = e.message; btn.disabled = false; btn.textContent = "🤖 " + TT("Yuborish va AI tahlil"); return; }
    history.replaceState(null, "", "#/aitahlil?id=" + rep.id);
    run(rep);
  }

  // Natija sahifasi + AI ishga tushirish
  async function run(rep) {
    render(rep, true);
    if (!AI.cat.enabled) return;
    if (!rep.ai_for_me) { const s = AI.c.querySelector("#aixLiveBox"); if (s) s.innerHTML = `<div class="muted">⏳ ${TT("AI hisobot navbatga qo‘yildi – tez orada avtomatik tayyorlanadi.")}</div>`; return; }
    const live = AI.c.querySelector("#aixLive");
    try {
      const done = await finish(rep.id, rep.prompt, txt => { if (live) { live.textContent = txt.slice(-1500); live.scrollTop = live.scrollHeight; } });
      toast(TT("AI hisobot tayyor va bazaga saqlandi"), "ok");
      render(done, false);
    } catch (e) {
      const s = AI.c.querySelector("#aixLiveBox");
      if (s) s.innerHTML = `<div class="warnbox">${E(e.message)}<br>${TT("Ballar saqlandi. AI hisobot keyinroq avtomatik tayyorlanadi yoki «AI qayta» tugmasini bosing.")}</div>`;
    }
  }

  async function view(id) {
    shell("hisobotlar", `<div class="muted">${TT("Yuklanmoqda…")}</div>`);
    try { render(await api("/api/aitahlil/hisobot/" + id), false); } catch (e) { AI.c.querySelector("#aixBody").innerHTML = `<div class="warnbox">${E(e.message)}</div>`; }
  }

  const color = v => v >= 75 ? "#16a34a" : v >= 50 ? "#f59e0b" : "#ef4444";
  const riskCls = r => /yuqori|high|высок/i.test(r || "") ? "aix-r-yuqori" : /o.?rta|medium|сред/i.test(r || "") ? "aix-r-o" : "aix-r-past";
  function scoresHtml(r) {
    const s = r.scores || {};
    if (r.kind === "psix" && s.stress) {
      const card = (nm, x, pct, inv) => `<div class="aix-sc"><small>${TT(nm)}</small><b>${x.ball} <small>/ ${x.max}</small></b><span class="aix-risk ${riskCls(inv ? ({ "yaxshi": "past", "past": "o‘rta", "juda past": "yuqori" }[x.daraja]) : x.daraja.replace("xavf", "").trim())}">${E(TT(x.daraja))}</span><div class="aix-bar"><i style="width:${pct}%;background:${color(inv ? pct : 100 - pct)}"></i></div></div>`;
      return `<div class="aix-score">${card("Stress (PSS-10)", s.stress, 100 * s.stress.ball / 40)}${card("Farovonlik (WHO-5)", s.farovonlik, s.farovonlik.ball, true)}${card("Ijtimoiy tarmoqqa bog‘liqlik (BSMAS)", s.tarmoq, 100 * (s.tarmoq.ball - 6) / 24)}</div>`;
    }
    if (r.kind === "etika" && s.tamoyillar) {
      return `<div class="aix-score">${s.yakuniy != null ? `<div class="aix-sc"><small>${TT("Yakuniy etika indeksi")}</small><b>${s.yakuniy}<small>/100</small></b><div class="aix-bar"><i style="width:${s.yakuniy}%;background:${color(s.yakuniy)}"></i></div></div>` : ""}
        ${Object.values(s.tamoyillar).map(p => { const v = p.yakuniy != null ? p.yakuniy : p.ozbaho; return `<div class="aix-sc"><small>${E(TT(p.nomi))}</small><b>${v}<small>/100</small></b><small>${TT("O‘z bahosi")}: ${p.ozbaho}${p.ai != null ? " · AI: " + p.ai : ""}</small><div class="aix-bar"><i style="width:${v}%;background:${color(v)}"></i></div></div>`; }).join("")}</div>`;
    }
    return "";
  }
  const lst = a => (a && a.length) ? `<ul>${a.map(x => `<li>${E(x)}</li>`).join("")}</ul>` : `<div class="muted">—</div>`;
  function aiHtml(a) {
    if (!a) return "";
    let h = `<div class="aix-sec"><h3>🤖 ${TT("AI xulosasi")} ${a.xavf ? `<span class="aix-risk ${riskCls(a.xavf)}">${TT("Xavf")}: ${E(a.xavf)}</span>` : ""}</h3><p style="white-space:pre-wrap">${E(a.xulosa)}</p></div>`;
    for (const s of a.bolimlar || []) h += `<div class="aix-sec"><h3>${E(s.sarlavha)}</h3><p style="white-space:pre-wrap">${E(s.matn)}</p></div>`;
    const sw = a.swot || {};
    if ("SWOT".split("").some(k => (sw[k] || []).length)) h += `<div class="aix-sec"><h3>SWOT</h3><div class="aix-swot">
      <div class="aix-S"><h4>S – ${TT("Kuchli tomonlar")}</h4>${lst(sw.S)}</div><div class="aix-W"><h4>W – ${TT("Zaif tomonlar")}</h4>${lst(sw.W)}</div>
      <div class="aix-O"><h4>O – ${TT("Imkoniyatlar")}</h4>${lst(sw.O)}</div><div class="aix-T"><h4>T – ${TT("Xavflar")}</h4>${lst(sw.T)}</div></div></div>`;
    if ((a.muammolar || []).length) h += `<div class="aix-sec"><h3>⚠ ${TT("Topilgan muammolar")}</h3><table class="aix-tbl"><tr><th>${TT("Tamoyil")}</th><th>${TT("Iqtibos")}</th><th>${TT("Sabab")}</th><th>${TT("Tuzatish")}</th></tr>${a.muammolar.map(m => `<tr><td>${E(m.tamoyil)}</td><td><i>${E(m.iqtibos)}</i></td><td>${E(m.sabab)}</td><td>${E(m.tuzatish)}</td></tr>`).join("")}</table></div>`;
    if ((a.tavsiyalar || []).length) h += `<div class="aix-sec"><h3>★ ${TT("Tavsiyalar")}</h3>${lst(a.tavsiyalar)}</div>`;
    if ((a.reja || []).length) h += `<div class="aix-sec"><h3>🗓 ${TT("Harakatlar rejasi")}</h3><table class="aix-tbl">${a.reja.map(r => `<tr><td style="width:120px"><b>${E(r.muddat)}</b></td><td>${E(r.harakat)}</td></tr>`).join("")}</table></div>`;
    return h;
  }
  function render(r, running) {
    const b = shell("hisobotlar");
    const mine = r.user_id === ST.me.id || !r.owner;
    const au = r.auto || {};
    b.innerHTML = `<div class="row aix-noprint" style="margin-bottom:10px;flex-wrap:wrap;gap:6px"><button class="btn ghost" id="aixBack">← ${TT("Hisobotlar")}</button><span class="spacer"></span>
        ${r.status === "tayyor" ? `<button class="btn ghost" id="aixPrint">🖨 ${TT("Chop etish / PDF")}</button>` : ""}
        ${!running && AI.cat.enabled && AI.cat.ai_for_me && (mine || ST.me.role === "admin") ? `<button class="btn ghost" id="aixRe">🔄 ${TT("AI qayta")}</button>` : ""}
        ${mine ? `<button class="btn ghost" id="aixDel">🗑</button>` : ""}</div>
      <div class="aix-sec"><h2 style="margin:0">${r.icon || "🧠"} ${E(r.title)}</h2><div class="muted">${E(r.created_at || "").replace("T", " ").slice(0, 16)}${r.owner ? " · " + E(r.owner) : ""} · <span class="aix-st ${r.status}">${r.status === "tayyor" ? TT("AI hisobot tayyor") : TT("AI kutilmoqda")}</span>${r.model ? " · " + E(r.model) : ""}</div>
        ${scoresHtml(r)}
        ${au.xulosa ? `<p><b>${TT("Avtomatik xulosa")}:</b> ${E(au.xulosa)} ${au.xavf ? `<span class="aix-risk ${riskCls(au.xavf)}">${TT("Xavf")}: ${E(au.xavf)}</span>` : ""}</p>` : ""}
        ${!r.ai && (au.tavsiyalar || []).length ? lst(au.tavsiyalar) : ""}
        ${mine && ST.me.role === "talaba" && r.kind !== "swot_guruh" ? `<label class="aix-noprint"><input type="checkbox" id="aixSh" ${r.share ? "checked" : ""}> ${TT("Kuratorim va rahbariyat ko‘rishiga roziman")}</label>` : ""}</div>
      ${running ? `<div class="aix-sec" id="aixLiveBox"><h3>🤖 ${TT("AI tahlil qilmoqda…")}</h3><div class="aix-live" id="aixLive">${TT("Ulanmoqda…")}</div></div>` : ""}
      ${aiHtml(r.ai)}
      ${!running && !r.ai ? `<div class="aix-sec muted">${AI.cat.enabled ? TT("AI hisobot hali tayyor emas – «AI qayta» tugmasini bosing yoki keyinroq qayting.") : TT("AI ulanmagan: administrator Taqdimot konstruktoridagi «⚙ AI sozlamasi» orqali bir marta ulaydi.")}</div>` : ""}`;
    b.querySelector("#aixBack").onclick = () => home("hisobotlar");
    const p = b.querySelector("#aixPrint"); if (p) p.onclick = () => window.print();
    const sh = b.querySelector("#aixSh"); if (sh) sh.onchange = async () => { await api("/api/aitahlil/hisobot/" + r.id, { method: "PATCH", body: { share: sh.checked } }); toast(TT("Saqlandi"), "ok"); };
    const re = b.querySelector("#aixRe"); if (re) re.onclick = async () => { const q = await api(`/api/aitahlil/hisobot/${r.id}/qayta`, { method: "POST" }); run(Object.assign({}, r, { prompt: q.prompt, ai_for_me: true, ai: null })); };
    const d = b.querySelector("#aixDel"); if (d) d.onclick = () => confirmBox(TT("Hisobotni o‘chirish"), TT("Hisobot bazadan o‘chiriladi. Davom etasizmi?"), TT("O‘chirish"), async () => { await api("/api/aitahlil/hisobot/" + r.id, { method: "DELETE" }); toast(TT("O‘chirildi")); home("hisobotlar"); });
  }

  /* ---------------------------------------------------------------- hisobotlar bazasi */
  async function reports(b) {
    const kinds = AI.cat.kinds;
    b.innerHTML = `<div class="row aix-noprint" style="gap:8px;flex-wrap:wrap;margin-bottom:10px"><select id="aixK"><option value="">${TT("Barcha turlar")}</option>${Object.entries(kinds).map(([k, v]) => `<option value="${k}">${v.icon} ${E(TT(v.title))}</option>`).join("")}${ST.me.role !== "talaba" ? `<option value="psix">🧠 ${TT("Psixologik diagnostika")}</option><option value="etika">⚖ ${TT("Raqamli etika tekshiruvi")}</option><option value="swot_shaxsiy">🎯 ${TT("Shaxsiy SWOT tahlil")}</option>` : ""}</select>
      ${ST.me.role !== "talaba" ? `<select id="aixSc"><option value="">${TT("Menga ko‘rinadigan barchasi")}</option><option value="mine">${TT("Faqat menikilar")}</option></select>` : ""}<input id="aixQ" placeholder="🔍 ${TT("Qidirish")}" style="flex:1;min-width:160px"></div><div id="aixL" class="muted">${TT("Yuklanmoqda…")}</div>`;
    const load = async () => {
      const k = b.querySelector("#aixK").value, sc = (b.querySelector("#aixSc") || {}).value || "";
      const r = await api(`/api/aitahlil/hisobotlar?kind=${encodeURIComponent(k)}&scope=${sc}`);
      const q = b.querySelector("#aixQ").value.toLowerCase();
      const it = r.items.filter(x => !q || (x.title + " " + (x.owner || "")).toLowerCase().includes(q));
      b.querySelector("#aixL").innerHTML = it.length ? `<table class="aix-tbl"><tr><th></th><th>${TT("Hisobot")}</th><th>${TT("Natija")}</th><th>${TT("Sana")}</th><th>${TT("Holat")}</th></tr>${it.map(x => `<tr data-id="${x.id}" style="cursor:pointer"><td>${x.icon}</td><td><b>${E(x.title)}</b>${x.owner ? `<br><small class="muted">${E(x.owner)}</small>` : ""}</td><td>${short(x)}</td><td><small>${E(x.created_at).replace("T", " ").slice(0, 16)}</small></td><td><span class="aix-st ${x.status}">${x.status === "tayyor" ? "✓ AI" : "⏳"}</span></td></tr>`).join("")}</table>`
        : `<div class="aix-sec muted">${TT("Hozircha hisobot yo‘q. «Yangi tahlil» bo‘limidan boshlang.")}</div>`;
      b.querySelectorAll("tr[data-id]").forEach(tr => tr.onclick = () => { history.replaceState(null, "", "#/aitahlil?id=" + tr.dataset.id); view(+tr.dataset.id); });
    };
    b.querySelector("#aixK").onchange = load; const sc = b.querySelector("#aixSc"); if (sc) sc.onchange = load;
    b.querySelector("#aixQ").oninput = () => { clearTimeout(AI.qt); AI.qt = setTimeout(load, 250); };
    try { await load(); } catch (e) { b.querySelector("#aixL").innerHTML = `<div class="warnbox">${E(e.message)}</div>`; }
  }
  function short(x) {
    const s = x.scores || {}, a = x.ai || {};
    if (x.kind === "psix" && s.stress) return `${TT("Stress")}: ${E(TT(s.stress.daraja))} · WHO-5: ${s.farovonlik.ball}`;
    if (x.kind === "etika" && s.tamoyillar) return `${TT("Indeks")}: ${s.yakuniy != null ? s.yakuniy : s.ozbaho}/100`;
    if (a.xavf) return `<span class="aix-risk ${riskCls(a.xavf)}">${E(a.xavf)}</span>`;
    return "—";
  }

  /* ---------------------------------------------------------------- statistika (xodimlar) */
  async function stats(b) {
    const s = await api("/api/aitahlil/statistika");
    const pct = o => Object.entries(o || {}).map(([k, v]) => `${E(TT(k))}: <b>${v}%</b>`).join(" · ");
    b.innerHTML = `<div class="aix-score">${Object.values(s.turlar).map(x => `<div class="aix-sc"><small>${E(TT(x.title))}</small><b>${x.jami}</b><small>${TT("AI tayyor")}: ${x.tayyor}</small></div>`).join("") || `<div class="muted">${TT("Hozircha ma’lumot yo‘q")}</div>`}</div>
      ${s.navbat ? `<div class="aix-sec">⏳ ${TT("AI navbatida")}: <b>${s.navbat}</b> ${TT("ta hisobot – ushbu sahifa ochiq turganda avtomatik yakunlanadi.")}</div>` : ""}
      <div class="aix-sec"><h3>🧠 ${TT("Talabalar psixologik holati (anonim)")}</h3>${s.psix && s.psix.stress ? `<p>n = ${s.psix.n}</p>
        <table class="aix-tbl"><tr><td>${TT("Stress (PSS-10)")}</td><td>${TT("o‘rtacha")} ${s.psix.stress.ortacha}/40</td><td>${pct(s.psix.stress.darajalar_foiz)}</td></tr>
        <tr><td>${TT("Farovonlik (WHO-5)")}</td><td>${TT("o‘rtacha")} ${s.psix.farovonlik.ortacha}/100</td><td>${pct(s.psix.farovonlik.darajalar_foiz)}</td></tr>
        <tr><td>${TT("Ijtimoiy tarmoq (BSMAS)")}</td><td>${TT("o‘rtacha")} ${s.psix.tarmoq.ortacha}/30</td><td>${pct(s.psix.tarmoq.darajalar_foiz)}</td></tr></table>`
        : `<p class="muted">${TT("Ma’lumot yetarli emas")} (n = ${(s.psix || {}).n || 0} < ${s.min_n}) – ${TT("maxfiylik uchun yashirilgan")}.</p>`}</div>
      <div class="aix-sec"><h3>⚖ ${TT("Raqamli etika tekshiruvi (anonim)")}</h3>${s.etika ? `<p>n = ${s.etika.n}</p><table class="aix-tbl"><tr><th>${TT("Tamoyil")}</th><th>${TT("O‘z bahosi")}</th><th>${TT("AI bahosi")}</th></tr>${s.etika.tamoyillar.map(p => `<tr><td>${E(TT(p.nomi))}</td><td>${p.ozbaho ?? "—"}</td><td>${p.ai ?? "—"}</td></tr>`).join("")}</table>` : `<p class="muted">${TT("Ma’lumot yetarli emas – maxfiylik uchun yashirilgan.")}</p>`}</div>`;
  }
})();
