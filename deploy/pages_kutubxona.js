/* Kutubxona moduli.
   Kutubxonachi – katalog, inventar nusxalari, band qilish so‘rovlari, elektron ijara shartnomasi (rasmlar, imzolangan PDF),
   talaba qabul qilgach faol, qaytarishda rasmlar solishtiriladi va «Kitobni qabul qildim».
   Talaba – elektron kitoblar, havolalar, qidiruv, ijaradagi kitoblari va shartnomalari.
   O‘qituvchi – dars ishlanmalari / resurslar kutubxonasi (kafedra ichida). Rahbariyat – statistika (faqat ko‘rish). */
"use strict";
(function () {
  const K = "kutubxona";
  const ck = () => ST.me ? "kb_men_" + ST.me.id : "";
  const kbMe = () => { try { return JSON.parse(sessionStorage.getItem(ck()) || "null"); } catch (e) { return null; } };

  /* ------------------------------------------------------------ menyu */
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    const me = kbMe();
    const label = { talaba: t("Kutubxona"), oqituvchi: me && me.kutubxonachi ? t("Kutubxona (kutubxonachi)") : t("Resurslar kutubxonasi"),
      rahbariyat: me && me.kutubxonachi ? t("Kutubxona (kutubxonachi)") : t("Kutubxona"), admin: t("Kutubxona") };
    for (const r of ["talaba", "oqituvchi", "rahbariyat", "admin"]) {
      if (!M[r]) continue;
      const g = M[r][0][1];
      if (!g.some(x => x[0] === K)) g.splice(Math.min(g.length, 2), 0, [K, "📚", label[r]]);
    }
    if (me && me.faqat && ST.me && M[ST.me.role]) {  // faqat kutubxonachi hisobi: ortiqcha menyular yo‘q
      const first = M[ST.me.role][0][1].find(x => x[0] === "ishstol");
      M[ST.me.role] = [[t("Kutubxona"), (first ? [first] : []).concat([[K, "📚", t("Kutubxonachi paneli")]])]];
    }
    return M;
  };
  const prevShell = window.shell;
  if (typeof prevShell === "function") {
    window.shell = function () {
      const r = prevShell.apply(this, arguments);
      try {
        if (ST.me && ST.me.role !== "talaba") {
          const me = kbMe();
          const tag = () => { const m = kbMe(); const el = document.querySelector(".role-tag"); if (m && m.faqat && el) el.textContent = t("Kutubxonachi"); };
          if (me) tag();
          else api("/api/kutubxona/men").then(x => {
            sessionStorage.setItem(ck(), JSON.stringify({ kutubxonachi: x.kutubxonachi, faqat: x.faqat }));
            if (x.kutubxonachi && ST.me.role !== "admin") { window.shell(); if (typeof route === "function") route(); }
          }).catch(() => { });
        }
      } catch (e) { }
      return r;
    };
  }

  /* ------------------------------------------------------------ uslub */
  const CSS = `
.kb-hero{border-radius:22px;padding:22px 26px;color:#fff;background:linear-gradient(125deg,#134e4a 0%,#0f766e 45%,#14b8a6 100%);margin-bottom:16px;position:relative;overflow:hidden}
.kb-hero.lib{background:linear-gradient(125deg,#312e81 0%,#4338ca 50%,#6366f1 100%)}
.kb-hero.tch{background:linear-gradient(125deg,#581c87 0%,#7c3aed 55%,#a78bfa 100%)}
.kb-hero h2{margin:0 0 4px;font-size:22px;font-weight:800;letter-spacing:-.3px}.kb-hero p{margin:0;opacity:.92}
.kb-hero:after{content:"📚";position:absolute;right:22px;top:2px;font-size:100px;opacity:.15}
.kb-hero .kb-hs{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.kb-hero .kb-hs span{background:rgba(255,255,255,.18);border-radius:12px;padding:7px 12px;font-size:13px}
.kb-hero .kb-hs b{font-size:18px;margin-right:4px}
.kb-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px;position:sticky;top:58px;z-index:3;background:var(--bg);padding:6px 0}
.kb-tabs button{border:1px solid var(--line);background:var(--surface);border-radius:99px;padding:8px 15px;cursor:pointer;font:inherit;font-weight:600;color:var(--ink);display:inline-flex;gap:6px;align-items:center}
.kb-tabs button.on{background:#0f766e;color:#fff;border-color:#0f766e}.kb-lib .kb-tabs button.on{background:#4338ca;border-color:#4338ca}.kb-tch .kb-tabs button.on{background:#7c3aed;border-color:#7c3aed}
.kb-tabs i{font-style:normal;background:#e11d48;color:#fff;border-radius:99px;font-size:11px;padding:1px 7px}
.kb-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:14px}
.kb-k{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:12px 14px;cursor:default}
.kb-k[data-go]{cursor:pointer}.kb-k[data-go]:hover{border-color:#6366f1;box-shadow:0 6px 16px rgba(67,56,202,.1)}
.kb-k .l{font-size:12px;color:var(--ink2)}.kb-k .v{font-size:24px;font-weight:800;margin-top:2px}.kb-k .d{font-size:12px;color:var(--ink2)}
.kb-k.red .v{color:#e11d48}.kb-k.green .v{color:#059669}.kb-k.blue .v{color:#2563eb}.kb-k.amber .v{color:#d97706}.kb-k.ind .v{color:#4338ca}
.kb-books{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px}
.kb-book{background:var(--surface);border:1px solid var(--line);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;transition:.15s}
.kb-book:hover{transform:translateY(-2px);box-shadow:0 10px 24px rgba(15,23,42,.08)}
.kb-cov{height:150px;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:34px;position:relative;background-size:contain;background-repeat:no-repeat;background-position:center;background-color:#e2e8f0}
.kb-cov small{position:absolute;bottom:8px;left:10px;right:10px;font-size:11px;font-weight:600;opacity:.9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kb-book .b{padding:10px 12px 12px;display:flex;flex-direction:column;gap:6px;flex:1}
.kb-book h4{margin:0;font-size:15px;line-height:1.3}.kb-book .a{font-size:12.5px;color:var(--ink2)}
.kb-book .act{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto}
.kb-badge{display:inline-flex;align-items:center;gap:4px;border-radius:99px;padding:2px 9px;font-size:11.5px;font-weight:700;white-space:nowrap}
.kb-badge.e{background:#e0f2fe;color:#075985}.kb-badge.h{background:#f3e8ff;color:#6b21a8}.kb-badge.p{background:#dcfce7;color:#166534}.kb-badge.x{background:#f1f5f9;color:#475569}
.kb-st{display:inline-block;border-radius:99px;padding:3px 10px;font-size:12px;font-weight:700;white-space:nowrap}
.kb-st.imzolash{background:#fef9c3;color:#854d0e}.kb-st.tasdiqlash{background:#ffedd5;color:#9a3412}.kb-st.faol{background:#dbeafe;color:#1e40af}
.kb-st.qaytarildi{background:#dcfce7;color:#166534}.kb-st.bekor{background:#f1f5f9;color:#64748b}.kb-st.kech{background:#ffe4e6;color:#9f1239}
.kb-tbl{width:100%;border-collapse:collapse;font-size:14px}.kb-tbl td,.kb-tbl th{padding:9px 7px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.kb-tbl th{font-size:12px;color:var(--ink2);font-weight:600}.kb-tbl tr.click{cursor:pointer}.kb-tbl tr.click:hover{background:rgba(67,56,202,.05)}
.kb-chips{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 10px}.kb-chips button{border:1px solid var(--line);background:var(--surface);border-radius:99px;padding:5px 12px;cursor:pointer;font:inherit;font-size:13px;color:var(--ink)}
.kb-chips button.on{background:#eef2ff;border-color:#6366f1;color:#3730a3;font-weight:700}
.kb-bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}.kb-bar input[type=search],.kb-bar .grow{flex:1;min-width:200px}
.kb-steps{display:flex;gap:0;margin:6px 0 16px;overflow-x:auto}
.kb-steps div{flex:1;min-width:110px;text-align:center;position:relative;font-size:12px;color:var(--ink2);padding-top:34px}
.kb-steps div:before{content:attr(data-n);position:absolute;top:0;left:50%;transform:translateX(-50%);width:28px;height:28px;border-radius:50%;background:var(--surface);border:2px solid var(--line);display:flex;align-items:center;justify-content:center;font-weight:800;color:var(--ink2);z-index:1}
.kb-steps div:after{content:"";position:absolute;top:13px;left:-50%;width:100%;height:2px;background:var(--line)}.kb-steps div:first-child:after{display:none}
.kb-steps div.ok{color:#047857;font-weight:600}.kb-steps div.ok:before{content:"✓";background:#059669;border-color:#059669;color:#fff}.kb-steps div.ok:after{background:#059669}
.kb-steps div.cur{color:#4338ca;font-weight:700}.kb-steps div.cur:before{border-color:#4338ca;color:#4338ca;box-shadow:0 0 0 4px rgba(99,102,241,.18)}
.kb-steps small{display:block;font-weight:500;color:var(--ink2);font-size:11px}
.kb-ph{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px}
.kb-ph figure{margin:0;position:relative;border-radius:12px;overflow:hidden;border:1px solid var(--line);background:#f1f5f9;aspect-ratio:4/3}
.kb-ph img{width:100%;height:100%;object-fit:cover;cursor:zoom-in;display:block}
.kb-ph figcaption{position:absolute;left:0;right:0;bottom:0;background:linear-gradient(transparent,rgba(0,0,0,.6));color:#fff;font-size:10.5px;padding:10px 6px 4px}
.kb-ph button{position:absolute;top:4px;right:4px;border:0;border-radius:99px;background:rgba(0,0,0,.55);color:#fff;width:24px;height:24px;cursor:pointer}
.kb-add{border:2px dashed #a5b4fc;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;cursor:pointer;color:#4338ca;font-weight:700;font-size:13px;aspect-ratio:4/3;background:#eef2ff}
.kb-add input{display:none}.kb-add:hover{background:#e0e7ff}
.kb-cmp{display:grid;grid-template-columns:1fr 1fr;gap:14px}.kb-cmp>div{border:1px solid var(--line);border-radius:14px;padding:10px;background:var(--surface2)}
.kb-cmp h5{margin:0 0 8px;font-size:13px}
.kb-doc{white-space:pre-wrap;font-family:"Times New Roman",Georgia,serif;font-size:14.5px;line-height:1.55;background:#fff;color:#111;border:1px solid var(--line);border-radius:14px;padding:22px 26px;max-height:480px;overflow:auto;box-shadow:inset 0 2px 6px rgba(0,0,0,.03)}
.kb-alert{border-radius:14px;padding:11px 14px;margin-bottom:10px;background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;font-weight:600;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.kb-alert.hot{background:#fff7ed;border-color:#fdba74;color:#9a3412}.kb-alert.bad{background:#fff1f2;border-color:#fda4af;color:#9f1239}.kb-alert.ok{background:#ecfdf5;border-color:#6ee7b7;color:#065f46}
.kb-alert .spacer{flex:1}
.kb-loan{display:grid;grid-template-columns:76px 1fr auto;gap:14px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:12px;margin-bottom:10px}
.kb-loan.need{border:2px solid #fb923c;box-shadow:0 8px 20px rgba(251,146,60,.15)}.kb-loan.done{opacity:.85}
.kb-loan .kb-cov{height:100px;border-radius:12px;font-size:24px}
.kb-loan h4{margin:0 0 4px;font-size:15.5px}.kb-loan .m{font-size:12.5px;color:var(--ink2)}
.kb-days{text-align:center;min-width:86px}.kb-days b{display:block;font-size:30px;line-height:1;color:#2563eb}.kb-days.red b{color:#e11d48}.kb-days.green b{color:#059669;font-size:26px}
.kb-days small{font-size:11.5px;color:var(--ink2)}
.kb-prog{height:7px;border-radius:99px;background:#e2e8f0;overflow:hidden;margin-top:8px}.kb-prog i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#14b8a6,#2563eb)}
.kb-prog.red i{background:linear-gradient(90deg,#fb7185,#e11d48)}
.kb-done{display:inline-flex;align-items:center;gap:6px;background:#059669;color:#fff;border-radius:99px;padding:5px 12px;font-weight:700;font-size:13px}
.kb-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}.kb-form label{font-size:12.5px;font-weight:600;color:var(--ink2);display:flex;flex-direction:column;gap:4px}
.kb-form input,.kb-form select,.kb-form textarea{width:100%}.kb-form .full{grid-column:1/-1}
.kb-pick{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px;margin-top:8px}
.kb-pick button{text-align:left;border:1.5px solid var(--line);border-radius:14px;padding:10px 12px;background:var(--surface);cursor:pointer;font:inherit;color:var(--ink)}
.kb-pick button:hover{border-color:#6366f1}.kb-pick button.on{border-color:#4338ca;background:#eef2ff;box-shadow:0 0 0 3px rgba(99,102,241,.15)}
.kb-pick button:disabled{opacity:.5;cursor:not-allowed}.kb-pick b{display:block}.kb-pick small{color:var(--ink2)}
.kb-wiz{display:grid;gap:14px}.kb-wiz .card h3 .n{display:inline-flex;width:26px;height:26px;border-radius:50%;background:#4338ca;color:#fff;align-items:center;justify-content:center;font-size:13px;margin-right:6px}
.kb-sel{background:#eef2ff;border:1px solid #c7d2fe;border-radius:12px;padding:8px 12px;margin-top:8px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.kb-ph-cnt{font-size:12px;color:var(--ink2)}
.kb-vbars{display:flex;align-items:flex-end;gap:10px;height:150px;padding:18px 4px 22px}
.kb-vbars .c{flex:1;display:flex;gap:3px;align-items:flex-end;height:100%;position:relative}
.kb-vbars .c i{flex:1;border-radius:6px 6px 0 0;min-height:2px;background:#818cf8}.kb-vbars .c i.r{background:#34d399}
.kb-vbars .c span{position:absolute;bottom:-20px;left:0;right:0;text-align:center;font-size:11px;color:var(--ink2)}
.kb-hb{display:grid;grid-template-columns:minmax(120px,1fr) 2fr 40px;gap:8px;align-items:center;font-size:13px;margin:6px 0}.kb-hb div{height:10px;background:#e0e7ff;border-radius:99px;overflow:hidden}.kb-hb i{display:block;height:100%;background:#6366f1;border-radius:99px}
.kb-two{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.kb-ph-big{max-width:92vw;max-height:80vh;border-radius:12px;display:block;margin:auto}
.kb-chipin{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}.kb-chipin button{border:1px dashed #6366f1;background:#eef2ff;color:#3730a3;border-radius:8px;padding:3px 8px;font-size:12px;cursor:pointer;font-family:ui-monospace,monospace}
.kb-res{display:grid;grid-template-columns:46px 1fr auto;gap:12px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:12px;margin-bottom:8px}
.kb-res .ic{width:46px;height:46px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;background:#f3e8ff}
.kb-res h4{margin:0;font-size:15px}.kb-res .m{font-size:12.5px;color:var(--ink2)}
.kb-empty{text-align:center;padding:34px 10px;color:var(--ink2)}.kb-empty b{display:block;font-size:40px;margin-bottom:6px}
.kb-note{background:#fffbeb;border:1px dashed #f59e0b;color:#92400e;border-radius:12px;padding:9px 12px;font-size:13px;margin-bottom:10px}
.kb-mini{font-size:12px;color:var(--ink2)}
@media(max-width:760px){.kb-two,.kb-cmp{grid-template-columns:1fr}.kb-loan{grid-template-columns:60px 1fr}.kb-loan .kb-days{grid-column:1/-1;text-align:left;display:flex;gap:8px;align-items:baseline}
 .kb-loan .kb-cov{height:80px}.kb-steps div{min-width:74px;font-size:10.5px}.kb-steps small{display:none}.kb-k .v{font-size:19px}.kb-hero h2{font-size:19px}.kb-tabs{top:52px}.kb-books{grid-template-columns:repeat(auto-fill,minmax(160px,1fr))}.kb-cov{height:120px}}`;
  const addCss = () => { if (!document.getElementById("kb-css")) { const s = document.createElement("style"); s.id = "kb-css"; s.textContent = CSS; document.head.appendChild(s); } };

  /* ------------------------------------------------------------ yordamchilar */
  const dd = s => s ? String(s).slice(0, 10).split("-").reverse().join(".") : "—";
  const todayIso = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); };
  const addDays = (iso, n) => { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const HOLAT = () => ({ imzolash: t("Imzolash bosqichida"), tasdiqlash: t("Talaba tasdig‘i kutilmoqda"), faol: t("Faol"), qaytarildi: t("Kitob topshirildi"), bekor: t("Bekor qilindi") });
  const KH = () => ({ yangi: t("Yangi"), yaxshi: t("Yaxshi"), qoniqarli: t("Qoniqarli (eskirgan)"), shikastlangan: t("Shikastlangan"), yoqolgan: t("Yo‘qolgan") });
  const st = i => i.holat === "faol" && i.kechikkan ? `<span class="kb-st kech">⚠ ${t("Kechikdi")}: ${i.kechikkan} ${t("kun")}</span>` : `<span class="kb-st ${i.holat}">${esc(HOLAT()[i.holat] || i.holat)}</span>`;
  const PAL = ["#0f766e", "#4338ca", "#be123c", "#b45309", "#7c3aed", "#0369a1", "#15803d", "#9d174d", "#334155"];
  const hue = s => { let h = 0; for (const c of String(s || "")) h = (h * 31 + c.charCodeAt(0)) >>> 0; return PAL[h % PAL.length]; };
  const initials = s => String(s || "?").split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join("").toUpperCase();
  const cover = (b, small) => b.muqova ? `<div class="kb-cov" style="background-image:url('/api/kutubxona/kitob/${b.id}/muqova')"></div>`
    : `<div class="kb-cov" style="background:linear-gradient(135deg,${hue(b.nomi)},${hue((b.nomi || "") + "x")})">${esc(initials(b.nomi))}${small ? "" : `<small>${esc(b.muallif || "")}</small>`}</div>`;
  const kpi = (l, v, d, cls, go) => `<div class="kb-k ${cls || ""}" ${go ? `data-go="${go}"` : ""}><div class="l">${l}</div><div class="v">${v}</div>${d ? `<div class="d">${d}</div>` : ""}</div>`;
  const empty = (ic, tx) => `<div class="kb-empty"><b>${ic}</b>${tx}</div>`;
  const size = n => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round((n || 0) / 1024)) + " KB";
  const debounce = (f, ms) => { let h; return (...a) => { clearTimeout(h); h = setTimeout(() => f(...a), ms); }; };
  function zoom(src) { modal(`<img class="kb-ph-big" src="${src}" alt=""><div class="row" style="margin-top:10px"><a class="btn ghost small" href="${src}" target="_blank" rel="noopener">${t("Asl o‘lchamda ochish")}</a><span class="spacer"></span><button class="btn small" data-close>${t("Yopish")}</button></div>`); }
  const bindZoom = el => el.querySelectorAll(".kb-ph img").forEach(i => i.onclick = () => zoom(i.src));
  async function prepPhoto(f) {  // telefon rasmlarini siqish (eng uzun tomoni 1800 px, JPEG)
    if (!/^image\/(png|jpeg|jpg|webp)$/i.test(f.type) || f.size < 400000) return f;
    try {
      const bmp = await createImageBitmap(f); const k = Math.min(1, 1800 / Math.max(bmp.width, bmp.height));
      const cv = document.createElement("canvas"); cv.width = Math.round(bmp.width * k); cv.height = Math.round(bmp.height * k);
      const x = cv.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, cv.width, cv.height); x.drawImage(bmp, 0, 0, cv.width, cv.height);
      const b = await new Promise(r => cv.toBlob(r, "image/jpeg", .86));
      return b ? new File([b], f.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" }) : f;
    } catch (e) { return f; }
  }
  const tabs = (list, cur) => `<div class="kb-tabs">${list.map(([k, ic, l, n]) => `<button data-tab="${k}" class="${k === cur ? "on" : ""}">${ic} ${l}${n ? ` <i>${n}</i>` : ""}</button>`).join("")}</div>`;
  const qp = () => new URLSearchParams(location.hash.split("?")[1] || "");
  const setQ = obj => { const p = qp(); for (const [k, v] of Object.entries(obj)) { if (v == null || v === "") p.delete(k); else p.set(k, v); } history.replaceState(null, "", "#/" + K + (p.toString() ? "?" + p : "")); };
  const steps = i => {
    const S = [["1", t("Shartnoma tuzildi"), i.created_at], ["2", t("Kitob holati rasmga olindi"), null], ["3", t("Imzolangan PDF yuklandi"), i.imzo_at], ["4", t("Talaba qabul qildi"), i.qabul_at], ["5", t("Kitob topshirildi"), i.qaytdi_at]];
    const nph = i.rasmlar ? i.rasmlar.filter(r => r.bosqich === "berish").length : i.rasm_soni;
    const done = [true, nph > 0, !!i.imzo_at && i.holat !== "imzolash", !!i.qabul_at, i.holat === "qaytarildi"];
    const cur = done.indexOf(false);
    if (i.holat === "bekor") return `<div class="kb-alert bad">✕ ${t("Shartnoma bekor qilingan")}: ${esc(i.bekor_sabab || "")}</div>`;
    return `<div class="kb-steps">${S.map(([n, l, at], k) => `<div data-n="${n}" class="${done[k] ? "ok" : k === cur ? "cur" : ""}">${l}${done[k] && at ? `<small>${fdate(at)}</small>` : ""}</div>`).join("")}</div>`;
  };
  const photos = (list, del) => list.length ? `<div class="kb-ph">${list.map(r => `<figure><img loading="lazy" src="/api/kutubxona/rasm/${r.id}" alt="${t("Kitob holati")}"><figcaption>${fdate(r.at)}</figcaption>${del ? `<button data-pdel="${r.id}" title="${t("O‘chirish")}">✕</button>` : ""}</figure>`).join("")}</div>`
    : `<p class="kb-mini">${t("Rasm yo‘q")}</p>`;

  /* chop etiladigan shartnoma (QR bilan) */
  async function printContract(i) {
    const w = window.open("", "_blank");
    if (!w) { toast(t("Brauzer yangi oynani to‘sib qo‘ydi – ruxsat bering"), "bad"); return; }
    w.document.write(`<p style="font-family:sans-serif">${t("Tayyorlanmoqda…")}</p>`);
    let q = null;
    try { q = await api(`/api/kutubxona/ijara/${i.id}/qr?base=${encodeURIComponent(location.origin + location.pathname)}`, { method: "POST" }); } catch (e) { }
    const ph = (i.rasmlar || []).filter(r => r.bosqich === "berish");
    const qr = q && q.matrix && typeof qrSvg === "function" ? `<div style="display:flex;gap:14px;align-items:center;margin-top:24px;border-top:1px solid #999;padding-top:10px;font-family:Arial,sans-serif;font-size:11px">${qrSvg(q.matrix, 110)}
      <div><b>${t("Hujjatni tekshirish (QR)")}</b><br>${t("Tekshirish kodi")}: <b>${esc(q.code)}</b><br>${t("Chiqarilgan sana")}: ${fdate(q.created_at)}<br><span style="color:#555">${t("Telefon kamerasi bilan skanerlang: platformadagi asl ma’lumotlar ko‘rinadi.")}</span></div></div>` : "";
    w.document.open();
    w.document.write(`<!DOCTYPE html><html><head><meta charset="utf-8"><title>${esc(i.raqam)}</title><style>
      @page{size:A4;margin:18mm 16mm}body{font-family:"Times New Roman",serif;font-size:13pt;line-height:1.45;color:#000;margin:0}
      .doc{white-space:pre-wrap}.ph{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px}.ph img{width:100%;height:150px;object-fit:cover;border:1px solid #999}
      h3{font-family:Arial,sans-serif;font-size:12pt;margin:18px 0 6px}.np{page-break-before:always}@media screen{body{max-width:800px;margin:20px auto;padding:0 20px}}</style></head>
      <body><div class="doc">${esc(i.matn)}</div>${qr}
      ${ph.length ? `<div class="np"><h3>${t("Ilova: kitobning berilgan paytdagi holati")} (${esc(i.raqam)})</h3><div class="ph">${ph.map(r => `<img src="/api/kutubxona/rasm/${r.id}">`).join("")}</div></div>` : ""}
      <script>window.onload=()=>setTimeout(()=>window.print(),400)<\/script></body></html>`);
    w.document.close();
  }

  /* ============================================================ KUTUBXONACHI */
  async function librarian(c, me) {
    c.classList.add("kb-lib");
    const tab = qp().get("t") || "bosh";
    let S = {};
    try { S = await api("/api/kutubxona/statistika"); } catch (e) { }
    const attn = (S.tasdiqlash || 0) + (S.imzolash || 0);
    c.innerHTML = `<div class="kb-hero lib"><h2>${t("Kutubxonachi paneli")}</h2><p>${t("Katalog, ijara shartnomalari, kitob holati rasmlari va qaytarishlar bir joyda.")}</p>
      <div class="kb-hs"><span><b>${S.faol || 0}</b>${t("faol ijara")}</span><span><b>${S.kechikkan || 0}</b>${t("kechikkan")}</span><span><b>${S.sorov || 0}</b>${t("yangi so‘rov")}</span><span><b>${S.nusxa || 0}</b>${t("bosma nusxa")}</span></div></div>
      ${tabs([["bosh", "🏠", t("Bosh sahifa")], ["yangi", "➕", t("Yangi shartnoma")], ["ijara", "📄", t("Shartnomalar"), attn], ["katalog", "📚", t("Katalog")],
        ["sorov", "🔖", t("So‘rovlar"), (S.sorov || 0) + (S.uzaytir || 0)], ["soz", "⚙", t("Sozlamalar")], ["jurnal", "≣", t("Jurnal")]].concat(me.rol === "oqituvchi" && !me.faqat ? [["resurs", "🗂", t("Resurslar")]] : []), tab)}
      <div id="kbb"></div>`;
    c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { setQ({ t: b.dataset.tab, id: null, s: null, k: null }); librarian(c, me); });
    const box = c.querySelector("#kbb");
    const go = (tb, extra) => { setQ(Object.assign({ t: tb, id: null }, extra || {})); librarian(c, me); };
    const id = +qp().get("id");
    try {
      if (tab === "ijara" && id) return await loanDetail(box, id, go);
      ({ bosh: () => dashboard(box, S, go), yangi: () => wizard(box, go), ijara: () => loans(box, go), katalog: () => catalogLib(box), sorov: () => requests(box, S, go),
        soz: () => settings(box, me), jurnal: () => journal(box), resurs: () => resources(box, me) }[tab] || (() => dashboard(box, S, go)))();
    } catch (e) { box.innerHTML = `<div class="warnbox">${esc(e.message)}</div>`; }
  }

  function loanRows(list, go, short) {
    if (!list.length) return empty("📭", t("Shartnoma yo‘q"));
    return `<div style="overflow-x:auto"><table class="kb-tbl"><thead><tr><th>${t("Raqam")}</th><th>${t("Talaba")}</th><th>${t("Kitob")}</th>${short ? "" : `<th>${t("Inventar")}</th><th>${t("Berilgan")}</th>`}<th>${t("Qaytarish")}</th><th>${t("Holat")}</th></tr></thead><tbody>
      ${list.map(i => `<tr class="click" data-id="${i.id}"><td><b>${esc(i.raqam)}</b></td><td>${esc(i.fio)}<div class="kb-mini">${esc(i.guruh || "")}</div></td><td>${esc(i.kitob.nomi || "")}</td>
        ${short ? "" : `<td>${esc(i.inv_no || "")}</td><td>${dd(i.berish)}</td>`}<td>${dd(i.qaytarish)}${i.uzaytir_kutilmoqda ? ` <span class="kb-badge h">⏳ ${t("uzaytirish")}</span>` : ""}</td><td>${st(i)}</td></tr>`).join("")}</tbody></table></div>`;
  }
  const bindRows = (el, go) => el.querySelectorAll("tr[data-id]").forEach(r => r.onclick = () => go("ijara", { id: r.dataset.id }));

  function dashboard(box, S, go) {
    const al = [];
    if (S.tasdiqlash) al.push(`<div class="kb-alert hot">📝 ${t("{0} ta shartnoma talaba tasdig‘ini kutmoqda", S.tasdiqlash)}<span class="spacer"></span><button class="btn small ghost" data-f="tasdiqlash">${t("Ko‘rish")}</button></div>`);
    if (S.imzolash) al.push(`<div class="kb-alert">✍ ${t("{0} ta shartnoma imzolash bosqichida: rasmlar va imzolangan PDF yuklang", S.imzolash)}<span class="spacer"></span><button class="btn small ghost" data-f="imzolash">${t("Ko‘rish")}</button></div>`);
    if (S.kechikkan) al.push(`<div class="kb-alert bad">⚠ ${t("{0} ta kitobning qaytarish muddati o‘tgan", S.kechikkan)}<span class="spacer"></span><button class="btn small ghost" data-f="kechikkan">${t("Ko‘rish")}</button><button class="btn small" id="kbrem">✈ ${t("Telegram eslatma")}</button></div>`);
    if (S.uzaytir) al.push(`<div class="kb-alert">⏳ ${t("{0} ta muddatni uzaytirish so‘rovi", S.uzaytir)}<span class="spacer"></span><button class="btn small ghost" id="kbgoreq">${t("Ko‘rish")}</button></div>`);
    const mx = Math.max(1, ...(S.oylar || []).map(o => Math.max(o.berildi, o.qaytdi)));
    const tmx = Math.max(1, ...(S.top || []).map(x => x.n));
    box.innerHTML = `${al.join("") || `<div class="kb-alert ok">✓ ${t("Hozircha shoshilinch ish yo‘q")}</div>`}
      <div class="kb-grid">${kpi(t("Kitoblar (nomlar)"), S.kitob || 0, `${S.elektron || 0} ${t("elektron")} · ${S.havola || 0} ${t("havola")}`, "ind", "katalog")}
        ${kpi(t("Bosma nusxalar"), S.nusxa || 0, t("inventar raqamlari"), "")}${kpi(t("Faol ijaralar"), S.faol || 0, `${S.talaba || 0} ${t("talabada")}`, "blue", "ijara:faol")}
        ${kpi(t("Kechikkan"), S.kechikkan || 0, t("muddati o‘tgan"), S.kechikkan ? "red" : "green", "ijara:kechikkan")}${kpi(t("Topshirilgan"), S.qaytarildi || 0, `${S.shikast || 0} ${t("shikast/yo‘qotish")}`, "green", "ijara:qaytarildi")}
        ${kpi(t("E-kitob o‘qilgan"), S.oqildi || 0, t("marta ochilgan"), "amber")}</div>
      <div class="kb-two"><div class="card"><h3>📅 ${t("Bugun va 3 kun ichida qaytishi kerak")}</h3><div id="kby">${loanRows(S.yaqin || [], go, true)}</div></div>
        <div class="card"><h3>⚠ ${t("Kechikkanlar")}</h3><div id="kbk">${loanRows(S.kechikkanlar || [], go, true)}</div></div></div>
      <div class="kb-two" style="margin-top:14px"><div class="card"><h3>📈 ${t("Oylar kesimida")}</h3><div class="kb-vbars">${(S.oylar || []).map(o => `<div class="c" title="${o.oy}: ${o.berildi} / ${o.qaytdi}"><i style="height:${o.berildi / mx * 100}%"></i><i class="r" style="height:${o.qaytdi / mx * 100}%"></i><span>${o.oy.slice(5)}.${o.oy.slice(2, 4)}</span></div>`).join("")}</div>
        <div class="kb-mini"><span class="kb-badge" style="background:#818cf8;color:#fff">${t("berildi")}</span> <span class="kb-badge" style="background:#34d399;color:#fff">${t("qaytarildi")}</span></div></div>
        <div class="card"><h3>🏆 ${t("Eng ko‘p olingan kitoblar")}</h3>${(S.top || []).length ? S.top.map(x => `<div class="kb-hb"><span>${esc(x.nomi)}</span><div><i style="width:${x.n / tmx * 100}%"></i></div><b>${x.n}</b></div>`).join("") : `<p class="kb-mini">${t("Hali ma’lumot yo‘q")}</p>`}
          ${(S.fakultet || []).length ? `<h3 style="margin-top:14px">🏛 ${t("Fakultetlar kesimida (hozir)")}</h3>${S.fakultet.map(x => `<div class="kb-hb"><span>${esc(x.fakultet)}</span><div><i style="width:${x.n / Math.max(...S.fakultet.map(y => y.n)) * 100}%"></i></div><b>${x.n}${x.kech ? ` <span style="color:#e11d48">(${x.kech})</span>` : ""}</b></div>`).join("")}` : ""}</div></div>`;
    bindRows(box, go);
    box.querySelectorAll("[data-f]").forEach(b => b.onclick = () => go("ijara", { s: b.dataset.f }));
    box.querySelectorAll("[data-go]").forEach(b => b.onclick = () => { const [tb, s] = b.dataset.go.split(":"); go(tb, s ? { s } : {}); });
    const rq = box.querySelector("#kbgoreq"); if (rq) rq.onclick = () => go("sorov");
    const rm = box.querySelector("#kbrem"); if (rm) rm.onclick = async () => { try { const r = await api("/api/kutubxona/eslatma", { method: "POST" }); toast(t("Eslatma yuborildi: {0}", r.sent || 0), "ok"); } catch (e) { toast(e.message, "bad"); } };
  }

  /* --- yangi shartnoma: talaba → kitob/nusxa → sanalar → tuzish */
  async function wizard(box, go, pre) {
    pre = pre || {};
    let R = {}; try { R = (await api("/api/kutubxona/men")).qoidalar; } catch (e) { }
    const sel = { student: pre.student || null, book: null, copy: null, sorov_id: pre.sorov_id || null };
    const bugun = todayIso();
    box.innerHTML = `<div class="kb-wiz">
      <div class="card"><h3><span class="n">1</span>${t("Talaba")}</h3><input type="search" id="kbsq" placeholder="${t("F.I.Sh., guruh yoki Talaba ID (HEMIS)")}" style="width:100%"><div id="kbsr"></div></div>
      <div class="card"><h3><span class="n">2</span>${t("Kitob va inventar nusxasi")}</h3><input type="search" id="kbbq" placeholder="${t("Kitob nomi, muallif, ISBN yoki inventar raqami")}" style="width:100%"><div id="kbbr"></div></div>
      <div class="card"><h3><span class="n">3</span>${t("Muddat va kitob holati")}</h3>
        <div class="kb-form"><label>${t("Berilgan sana")}<input type="date" id="kbd1" value="${bugun}" max="${bugun}"></label>
          <label>${t("Qaytarish sanasi")}<input type="date" id="kbd2" value="${addDays(bugun, R.muddat_kun || 14)}"></label>
          <label>${t("Tez tanlash")}<span class="kb-chips" style="margin:0">${[7, 14, 30, 90].map(n => `<button type="button" data-dn="${n}">${n} ${t("kun")}</button>`).join("")}</span></label>
          <label>${t("Kitobning hozirgi holati")}<select id="kbh">${["yangi", "yaxshi", "qoniqarli", "shikastlangan"].map(k => `<option value="${k}" ${k === "yaxshi" ? "selected" : ""}>${KH()[k]}</option>`).join("")}</select></label>
          <label class="full">${t("Holat izohi (masalan: muqova burchagi bukilgan, 34-bet yirtilgan)")}<input id="kbhi" maxlength="500"></label></div>
        <p class="kb-mini">${t("Keyingi bosqichda kitob holati rasmga olinadi (kamida {0} ta) va shartnoma chop etiladi.", R.min_rasm ?? 1)}</p></div>
      <div class="card"><div class="err" id="kbwe"></div><div class="row"><span class="spacer"></span><button class="btn" id="kbmk" disabled>📄 ${t("Shartnomani tuzish")}</button></div></div></div>`;
    const ok = () => { box.querySelector("#kbmk").disabled = !(sel.student && sel.copy); };
    const showStudent = () => {
      const s = sel.student;
      box.querySelector("#kbsr").innerHTML = s ? `<div class="kb-sel">👤 <b>${esc(s.fio)}</b> <span class="kb-mini">${esc(s.guruh || "")} · ${esc(s.fakultet || "")}</span>
        <span class="kb-badge ${s.faol >= s.limit ? "x" : "p"}">${t("Kitoblari")}: ${s.faol}/${s.limit}</span>${s.kechikkan ? `<span class="kb-st kech">⚠ ${t("kechiktirgan")}: ${s.kechikkan}</span>` : ""}
        ${s.hisob ? "" : `<span class="kb-badge x">${t("platformada hisobi yo‘q – tasdiqlay olmaydi")}</span>`}<span class="spacer"></span><button class="btn ghost small" id="kbsx">${t("O‘zgartirish")}</button></div>` : "";
      const x = box.querySelector("#kbsx"); if (x) x.onclick = () => { sel.student = null; showStudent(); ok(); box.querySelector("#kbsq").focus(); };
    };
    box.querySelector("#kbsq").oninput = debounce(async e => {
      const q = e.target.value.trim(); const r = box.querySelector("#kbsr");
      if (q.length < 2) { showStudent(); return; }
      try {
        const L = (await api("/api/kutubxona/talabalar?q=" + encodeURIComponent(q))).talabalar;
        r.innerHTML = L.length ? `<div class="kb-pick">${L.map((s, k) => `<button data-k="${k}" ${s.faol >= s.limit ? "disabled" : ""}><b>${esc(s.fio)}</b><small>${esc(s.guruh || "—")} · ${esc(s.fakultet || "")}</small><br>
          <small>${t("Kitoblari")}: ${s.faol}/${s.limit}${s.kechikkan ? ` · ⚠ ${t("kechiktirgan")} ${s.kechikkan}` : ""}${s.hisob ? "" : " · " + t("hisobi yo‘q")}</small></button>`).join("")}</div>` : `<p class="kb-mini">${t("Talaba topilmadi")}</p>`;
        r.querySelectorAll("[data-k]").forEach(b => b.onclick = () => { sel.student = L[+b.dataset.k]; e.target.value = ""; showStudent(); ok(); });
      } catch (x) { r.innerHTML = `<div class="err">${esc(x.message)}</div>`; }
    }, 300);
    const showBook = async () => {
      const r = box.querySelector("#kbbr");
      if (!sel.book) { r.innerHTML = ""; return; }
      const b = await api(`/api/kutubxona/kitob/${sel.book.id}`);
      const cp = (b.nusxalar || []).filter(n => n.faol);
      r.innerHTML = `<div class="kb-sel">📗 <b>${esc(b.nomi)}</b> <span class="kb-mini">${esc(b.muallif || "")} ${b.yil || ""}</span><span class="spacer"></span><button class="btn ghost small" id="kbbx">${t("O‘zgartirish")}</button></div>
        <p class="kb-mini" style="margin:10px 0 4px">${t("Inventar nusxasini tanlang")}:</p>
        <div class="kb-pick">${cp.map(n => `<button data-n="${n.id}" ${n.ijara || n.holat === "yoqolgan" ? "disabled" : ""} class="${sel.copy === n.id ? "on" : ""}"><b>${esc(n.inv_no)}</b><small>${esc(n.joy || "")} · ${esc(KH()[n.holat] || n.holat)}</small>
          ${n.ijara ? `<br><small>🔒 ${esc(n.ijara.fio)} – ${dd(n.ijara.qaytarish)}</small>` : `<br><small style="color:#059669">● ${t("bo‘sh")}</small>`}</button>`).join("") || `<p class="kb-mini">${t("Bu kitobning bosma nusxasi yo‘q. Katalogda nusxa qo‘shing.")}</p>`}</div>`;
      r.querySelector("#kbbx").onclick = () => { sel.book = sel.copy = null; showBook(); ok(); };
      r.querySelectorAll("[data-n]").forEach(x => x.onclick = () => { sel.copy = +x.dataset.n; const n = cp.find(y => y.id === sel.copy); if (n) box.querySelector("#kbh").value = n.holat === "yangi" ? "yangi" : ["yaxshi", "qoniqarli", "shikastlangan"].includes(n.holat) ? n.holat : "yaxshi"; showBook(); ok(); });
    };
    box.querySelector("#kbbq").oninput = debounce(async e => {
      const q = e.target.value.trim(); const r = box.querySelector("#kbbr");
      if (q.length < 2) { showBook(); return; }
      const L = (await api("/api/kutubxona/kitoblar?tur=bosma&q=" + encodeURIComponent(q))).kitoblar;
      r.innerHTML = L.length ? `<div class="kb-pick">${L.slice(0, 30).map((b, k) => `<button data-k="${k}" ${b.bosh ? "" : "disabled"}><b>${esc(b.nomi)}</b><small>${esc(b.muallif || "")} ${b.yil || ""}</small><br><small>${t("Bo‘sh")}: ${b.bosh}/${b.jami}</small></button>`).join("")}</div>` : `<p class="kb-mini">${t("Kitob topilmadi")}</p>`;
      r.querySelectorAll("[data-k]").forEach(b => b.onclick = () => { sel.book = L[+b.dataset.k]; sel.copy = null; e.target.value = ""; showBook(); ok(); });
    }, 300);
    box.querySelectorAll("[data-dn]").forEach(b => b.onclick = () => { box.querySelector("#kbd2").value = addDays(box.querySelector("#kbd1").value || bugun, +b.dataset.dn); });
    box.querySelector("#kbmk").onclick = async () => {
      const b = box.querySelector("#kbmk"); b.disabled = true;
      try {
        const r = await api("/api/kutubxona/ijara", { method: "POST", body: { student_id: sel.student.id, nusxa_id: sel.copy, berish: box.querySelector("#kbd1").value, qaytarish: box.querySelector("#kbd2").value,
          kitob_holat: box.querySelector("#kbh").value, holat_izoh: box.querySelector("#kbhi").value, sorov_id: sel.sorov_id } });
        toast(t("Shartnoma tuzildi: {0}. Endi kitob holatini rasmga oling.", r.raqam), "ok"); go("ijara", { id: r.id });
      } catch (e) { box.querySelector("#kbwe").textContent = e.message; b.disabled = false; }
    };
    if (pre.student) showStudent();
    if (pre.book) { sel.book = pre.book; showBook(); }
    ok();
  }

  /* --- shartnomalar ro‘yxati */
  async function loans(box, go) {
    const s = qp().get("s") || "ochiq";
    const F = [["ochiq", t("Ochiq")], ["imzolash", t("Imzolash")], ["tasdiqlash", t("Talaba tasdig‘i")], ["faol", t("Faol")], ["kechikkan", t("Kechikkan")], ["qaytarildi", t("Topshirilgan")], ["bekor", t("Bekor")], ["", t("Hammasi")]];
    box.innerHTML = `<div class="card"><div class="kb-chips">${F.map(([k, l]) => `<button data-s="${k}" class="${k === s ? "on" : ""}">${l}</button>`).join("")}</div>
      <div class="kb-bar"><input type="search" id="kblq" placeholder="${t("Talaba, raqam, kitob, guruh yoki inventar")}"><a class="btn ghost small" id="kbx" href="#">⬇ Excel</a><button class="btn small" id="kbnew">➕ ${t("Yangi shartnoma")}</button></div><div id="kbl"></div></div>`;
    const load = async () => {
      const L = (await api(`/api/kutubxona/ijaralar?holat=${s}&q=${encodeURIComponent(box.querySelector("#kblq").value)}`)).ijaralar;
      box.querySelector("#kbl").innerHTML = loanRows(L, go) + `<p class="kb-mini">${t("Jami")}: ${L.length}</p>`; bindRows(box, go);
    };
    box.querySelectorAll("[data-s]").forEach(b => b.onclick = () => go("ijara", { s: b.dataset.s }));
    box.querySelector("#kblq").oninput = debounce(load, 300);
    box.querySelector("#kbnew").onclick = () => go("yangi");
    box.querySelector("#kbx").href = `/api/kutubxona/ijaralar.xlsx?holat=${s}&base=${encodeURIComponent(location.origin + location.pathname)}`;
    await load();
  }

  /* --- bitta shartnoma (kutubxonachi) */
  async function loanDetail(box, id, go) {
    const i = await api(`/api/kutubxona/ijara/${id}`);
    const ber = i.rasmlar.filter(r => r.bosqich === "berish"), qay = i.rasmlar.filter(r => r.bosqich === "qaytarish");
    const uz = (i.uzaytirish || []).find(x => x.holat === "yangi");
    const edit = i.holat === "imzolash";
    box.innerHTML = `<div class="row" style="margin-bottom:10px"><button class="btn ghost small" id="kbback">← ${t("Shartnomalar")}</button><span class="spacer"></span>${st(i)}</div>
      <div class="card"><h3 style="margin-top:0">📄 ${esc(i.raqam)} · ${esc(i.kitob.nomi || "")}</h3>
        <div class="kb-mini">👤 <b>${esc(i.fio)}</b> · ${esc(i.guruh || "")} · ${esc(i.talaba.fakultet || "")} &nbsp;|&nbsp; 🏷 ${t("Inventar")}: <b>${esc(i.inv_no)}</b> ${i.joy ? "· " + esc(i.joy) : ""} &nbsp;|&nbsp;
          📅 ${dd(i.berish)} → <b>${dd(i.qaytarish)}</b>${i.uzaytirildi ? ` (${t("uzaytirilgan")})` : ""} &nbsp;|&nbsp; ${t("Holat")}: ${esc(KH()[i.kitob_holat] || "")}${i.holat_izoh ? " – " + esc(i.holat_izoh) : ""}</div>
        ${steps(i)}
        ${i.etiroz && i.holat === "imzolash" ? `<div class="kb-alert bad">💬 ${t("Talaba e’tirozi")} (${fdate(i.etiroz_at)}): ${esc(i.etiroz)}</div>` : ""}
        ${!i.namuna_tasdiq && i.holat === "imzolash" ? `<div class="kb-note">ⓘ ${t("Shartnoma matni hozircha standart shablon asosida. Universitetning rasmiy namunasi «Sozlamalar»da kiritilgach, yangi shartnomalar shu namuna bo‘yicha chiqadi.")}</div>` : ""}
        <div id="kbact"></div></div>
      <div class="kb-two" style="margin-top:14px">
        <div class="card"><h3>📷 ${t("Berilgan paytdagi holat")} <span class="kb-ph-cnt">(${ber.length})</span></h3><p class="kb-mini">${t("Muqova, umumiy ko‘rinish, ichki betlar va mavjud shikastlarni suratga oling. Bu rasmlar talabaga ko‘rinadi va qaytarishda solishtiriladi.")}</p>
          ${photos(ber, edit)}${edit ? `<label class="kb-add" style="margin-top:8px;aspect-ratio:auto;padding:14px">📷 ${t("Rasm qo‘shish / suratga olish")}<input type="file" id="kbpf" accept="image/*" capture="environment" multiple></label>` : ""}</div>
        <div class="card"><h3>🧾 ${t("Shartnoma")}</h3><div class="kb-doc">${esc(i.matn)}</div>
          <div class="row" style="margin-top:10px;flex-wrap:wrap;gap:8px"><button class="btn ghost small" id="kbpr">🖨 ${t("Chop etish (QR bilan)")}</button>
            ${i.imzo_bor ? `<a class="btn ghost small" href="/api/kutubxona/ijara/${i.id}/imzo" target="_blank" rel="noopener">📎 ${t("Imzolangan PDF")}</a>` : ""}</div></div></div>`;
    box.querySelector("#kbback").onclick = () => go("ijara");
    box.querySelector("#kbpr").onclick = () => printContract(i);
    bindZoom(box);
    box.querySelectorAll("[data-pdel]").forEach(b => b.onclick = () => confirmBox(t("Rasmni o‘chirish"), t("Bu rasm o‘chiriladi."), t("O‘chirish"), async () => { await api(`/api/kutubxona/rasm/${b.dataset.pdel}`, { method: "DELETE" }); loanDetail(box, id, go); }));
    const upPhotos = async (inp, bosqich) => {
      const fs = [...inp.files]; if (!fs.length) return;
      let n = 0;
      for (const f of fs) {
        try { const fd = new FormData(); fd.append("file", await prepPhoto(f)); fd.append("bosqich", bosqich); await api(`/api/kutubxona/ijara/${id}/rasm`, { method: "POST", body: fd }); n++; }
        catch (e) { toast(e.message, "bad"); }
      }
      if (n) toast(t("{0} ta rasm yuklandi", n), "ok");
      loanDetail(box, id, go);
    };
    const pf = box.querySelector("#kbpf"); if (pf) pf.onchange = () => upPhotos(pf, "berish");
    const A = box.querySelector("#kbact");
    if (i.holat === "imzolash" || i.holat === "tasdiqlash") {
      A.innerHTML = `<div class="kb-two" style="margin-top:4px"><div><h4 style="margin:0 0 6px">✍ ${i.holat === "tasdiqlash" ? t("Imzolangan PDF yuklangan – talaba tasdig‘i kutilmoqda") : t("Imzolangan shartnoma (PDF)")}</h4>
          <p class="kb-mini">${t("1) Shartnomani chop eting  2) talaba va siz imzolaysiz  3) skanerlab PDF yuklang. Shundan so‘ng talaba o‘z kabinetida «Shartnomani qabul qildim» tugmasini bosadi.")}</p>
          <div class="row" style="gap:8px;flex-wrap:wrap"><input type="file" id="kbsf" accept="application/pdf,.pdf"><button class="btn small" id="kbsu">⬆ ${i.holat === "tasdiqlash" ? t("PDF ni almashtirish") : t("PDF ni yuklash")}</button></div>
          ${ber.length ? "" : `<div class="err">${t("Avval kitob holati rasmlarini yuklang.")}</div>`}</div>
        <div><h4 style="margin:0 0 6px">✕ ${t("Bekor qilish")}</h4><p class="kb-mini">${t("Talaba qabul qilmaguncha shartnomani bekor qilish mumkin; nusxa bo‘shaydi.")}</p><button class="btn ghost small" id="kbcn" style="color:#e11d48">${t("Shartnomani bekor qilish")}</button></div></div>`;
      A.querySelector("#kbsu").onclick = async () => {
        const f = A.querySelector("#kbsf").files[0]; if (!f) { toast(t("PDF faylni tanlang"), "bad"); return; }
        try { const fd = new FormData(); fd.append("file", f); await api(`/api/kutubxona/ijara/${id}/imzo`, { method: "POST", body: fd }); toast(t("Yuklandi. Talabaga xabar yuborildi."), "ok"); loanDetail(box, id, go); } catch (e) { toast(e.message, "bad"); }
      };
      A.querySelector("#kbcn").onclick = () => modal(`<h3>${t("Shartnomani bekor qilish")}</h3><textarea id="kbcr" rows="3" style="width:100%" placeholder="${t("Sabab")}"></textarea><div class="err" id="kbce"></div>
        <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn danger" id="kbco">${t("Bekor qilish")}</button></div>`, bg => {
        bg.querySelector("#kbco").onclick = async () => { try { await api(`/api/kutubxona/ijara/${id}/bekor`, { method: "POST", body: { matn: bg.querySelector("#kbcr").value } }); bg.remove(); loanDetail(box, id, go); } catch (e) { bg.querySelector("#kbce").textContent = e.message; } };
      });
    } else if (i.holat === "faol") {
      A.innerHTML = `${uz ? `<div class="kb-alert">⏳ ${t("Talaba muddatni {0} kunga uzaytirishni so‘radi", uz.kun)}${uz.sabab ? ": " + esc(uz.sabab) : ""}<span class="spacer"></span>
          <button class="btn small" id="kbuy">${t("Rozi")}</button><button class="btn ghost small" id="kbun">${t("Rad")}</button></div>` : ""}
        <div class="row" style="gap:8px;flex-wrap:wrap;margin-bottom:10px"><button class="btn ghost small" id="kbext">⏳ ${t("Muddatni uzaytirish")}</button><button class="btn ghost small" id="kbtg">✈ ${t("Telegram eslatma")}</button></div>
        <div class="card" style="background:var(--surface2);box-shadow:none;border:1px solid var(--line)"><h3 style="margin-top:0">📥 ${t("Kitobni qabul qilish")}</h3>
          <p class="kb-mini">${t("Kitobni berilgan paytdagi rasmlar bilan solishtiring. Xohlasangiz qaytarish paytidagi rasmlarni ham qo‘shing (dalil sifatida saqlanadi).")}</p>
          <div class="kb-cmp"><div><h5>📷 ${t("Berilganda")} (${dd(i.berish)})</h5>${photos(ber)}</div><div><h5>📷 ${t("Hozir (qaytarishda)")}</h5>${photos(qay, true)}
            <label class="kb-add" style="margin-top:8px;aspect-ratio:auto;padding:12px">📷 ${t("Rasm qo‘shish")}<input type="file" id="kbqf" accept="image/*" capture="environment" multiple></label></div></div>
          <div class="kb-form" style="margin-top:12px"><label>${t("Qaytarilgan sana")}<input type="date" id="kbqd" value="${todayIso()}" max="${todayIso()}" min="${i.berish}"></label>
            <label>${t("Qaytishdagi holat")}<select id="kbqh">${Object.entries(KH()).map(([k, v]) => `<option value="${k}" ${k === (i.kitob_holat || "yaxshi") ? "selected" : ""}>${v}</option>`).join("")}</select></label>
            <label class="full">${t("Izoh (shikast yoki yo‘qotishda majburiy)")}<input id="kbqi" maxlength="1000"></label>
            <label class="full" style="flex-direction:row;align-items:center;gap:8px;color:var(--ink)"><input type="checkbox" id="kbqc" style="width:auto"> ${t("Kitob holatini berilgan paytdagi rasmlar bilan solishtirdim")}</label></div>
          <div class="err" id="kbqe"></div><div class="row"><span class="spacer"></span><button class="btn" id="kbqok" style="background:#059669">✓ ${t("Kitobni qabul qildim")}</button></div></div>`;
      const qf = A.querySelector("#kbqf"); qf.onchange = () => upPhotos(qf, "qaytarish");
      bindZoom(A);
      A.querySelectorAll("[data-pdel]").forEach(b => b.onclick = () => confirmBox(t("Rasmni o‘chirish"), t("Bu rasm o‘chiriladi."), t("O‘chirish"), async () => { await api(`/api/kutubxona/rasm/${b.dataset.pdel}`, { method: "DELETE" }); loanDetail(box, id, go); }));
      A.querySelector("#kbqok").onclick = async () => {
        const b = A.querySelector("#kbqok"); b.disabled = true;
        try {
          const r = await api(`/api/kutubxona/ijara/${id}/qaytar`, { method: "POST", body: { sana: A.querySelector("#kbqd").value, holat: A.querySelector("#kbqh").value, izoh: A.querySelector("#kbqi").value, tasdiq: A.querySelector("#kbqc").checked } });
          toast(t("Kitob qabul qilindi. Talabada «Kitob topshirildi» belgisi chiqdi.") + (r.kechikish ? " " + t("Kechikish: {0} kun", r.kechikish) : ""), "ok"); loanDetail(box, id, go);
        } catch (e) { A.querySelector("#kbqe").textContent = e.message; b.disabled = false; }
      };
      const ans = async (qabul, kun) => { try { await api(`/api/kutubxona/ijara/${id}/uzaytir`, { method: "POST", body: { qabul, kun } }); toast(t("Saqlandi"), "ok"); loanDetail(box, id, go); } catch (e) { toast(e.message, "bad"); } };
      if (uz) { A.querySelector("#kbuy").onclick = () => ans(true, uz.kun); A.querySelector("#kbun").onclick = () => ans(false); }
      A.querySelector("#kbext").onclick = () => modal(`<h3>${t("Muddatni uzaytirish")}</h3><label>${t("Necha kunga")}<input type="number" id="kbek" value="7" min="1" max="180"></label><div class="err" id="kbee"></div>
        <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kbeo">${t("Uzaytirish")}</button></div>`, bg => {
        bg.querySelector("#kbeo").onclick = async () => { try { await api(`/api/kutubxona/ijara/${id}/uzaytir`, { method: "POST", body: { qabul: true, kun: +bg.querySelector("#kbek").value } }); bg.remove(); loanDetail(box, id, go); } catch (e) { bg.querySelector("#kbee").textContent = e.message; } };
      });
      A.querySelector("#kbtg").onclick = async () => { try { const r = await api(`/api/kutubxona/eslatma?iid=${id}`, { method: "POST" }); toast(r.sent ? t("Eslatma yuborildi") : t("Talaba Telegram botga ulanmagan"), r.sent ? "ok" : "bad"); } catch (e) { toast(e.message, "bad"); } };
    } else if (i.holat === "qaytarildi") {
      A.innerHTML = `<div class="kb-alert ok">✓ ${t("Kitob {0} da qabul qilingan", dd(i.qaytdi_sana))} · ${t("Holat")}: ${esc(KH()[i.qaytish_holat] || "")}${i.kechikkan ? ` · ⚠ ${t("Kechikish: {0} kun", i.kechikkan)}` : ""}${i.qaytish_izoh ? " · " + esc(i.qaytish_izoh) : ""}</div>
        ${qay.length ? `<h4>📷 ${t("Qaytarishdagi rasmlar")}</h4>${photos(qay)}` : ""}`;
      bindZoom(A);
    }
  }

  /* --- katalog (kutubxonachi) */
  async function catalogLib(box) {
    box.innerHTML = `<div class="card"><div class="kb-bar"><input type="search" id="kbcq" placeholder="${t("Nomi, muallif, ISBN, fan yoki inventar")}">
        <select id="kbct"><option value="">${t("Barchasi")}</option><option value="bosma">${t("Bosma")}</option><option value="elektron">${t("Elektron")}</option><option value="havola">${t("Havola")}</option></select>
        <button class="btn small" id="kbca">➕ ${t("Kitob qo‘shish")}</button><button class="btn ghost small" id="kbci">⇪ ${t("Excel import")}</button></div><div id="kbcl"></div></div>`;
    const load = async () => {
      const d = await api(`/api/kutubxona/kitoblar?q=${encodeURIComponent(box.querySelector("#kbcq").value)}&tur=${box.querySelector("#kbct").value}`);
      const L = d.kitoblar;
      box.querySelector("#kbcl").innerHTML = L.length ? `<div style="overflow-x:auto"><table class="kb-tbl"><thead><tr><th></th><th>${t("Kitob")}</th><th>${t("Fan")}</th><th>${t("Turi")}</th><th>${t("Nusxalar (bo‘sh/jami)")}</th><th>${t("O‘qilgan")}</th></tr></thead><tbody>
        ${L.map(b => `<tr class="click" data-b="${b.id}"><td style="width:46px"><div style="width:40px;height:52px;border-radius:6px;overflow:hidden;font-size:14px;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;${b.muqova ? `background:#e2e8f0 url('/api/kutubxona/kitob/${b.id}/muqova') center/cover` : `background:linear-gradient(135deg,${hue(b.nomi)},${hue((b.nomi || "") + "x")})`}">${b.muqova ? "" : esc(initials(b.nomi))}</div></td>
          <td><b>${esc(b.nomi)}</b><div class="kb-mini">${esc(b.muallif || "")} ${b.yil || ""} ${b.isbn ? "· ISBN " + esc(b.isbn) : ""}</div></td><td>${esc(b.fan || "")}</td>
          <td>${b.elektron ? `<span class="kb-badge e">📱 PDF</span> ` : ""}${b.havola ? `<span class="kb-badge h">🔗</span> ` : ""}${b.jami ? `<span class="kb-badge p">📗</span>` : ""}</td>
          <td>${b.jami ? `<b style="color:${b.bosh ? "#059669" : "#e11d48"}">${b.bosh}</b>/${b.jami}` : "—"}</td><td>${b.oqildi || 0}</td></tr>`).join("")}</tbody></table></div><p class="kb-mini">${t("Jami")}: ${L.length}</p>`
        : empty("📚", t("Katalog bo‘sh. «Kitob qo‘shish» yoki Excel import orqali to‘ldiring."));
      box.querySelectorAll("[data-b]").forEach(r => r.onclick = () => bookModal(+r.dataset.b, load));
    };
    box.querySelector("#kbcq").oninput = debounce(load, 300); box.querySelector("#kbct").onchange = load;
    box.querySelector("#kbca").onclick = () => bookForm(null, load);
    box.querySelector("#kbci").onclick = () => modal(`<h3>⇪ ${t("Katalogni Excel/CSV dan yuklash")}</h3><p class="kb-mini">${t("Ustunlar: Nomi, Muallif, Yil, Nashriyot, ISBN, Til, Fan, UDK, Nusxa soni, Inventar raqami (bir nechta – «;» bilan), Joy, Havola, Tavsif. Mavjud kitob (nomi+muallif) yangilanadi, inventar raqamlari takrorlanmaydi.")}</p>
      <a class="btn ghost small" href="/api/kutubxona/import/shablon">⬇ ${t("Shablonni yuklab olish")}</a><p><input type="file" id="kbif" accept=".xlsx,.csv"></p><div class="err" id="kbie"></div>
      <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kbio">${t("Yuklash")}</button></div>`, bg => {
      bg.querySelector("#kbio").onclick = async () => {
        const f = bg.querySelector("#kbif").files[0]; if (!f) return;
        try { const fd = new FormData(); fd.append("file", f); const r = await api("/api/kutubxona/import", { method: "POST", body: fd });
          bg.remove(); toast(t("Qo‘shildi: {0}, yangilandi: {1}, nusxalar: {2}", r.qoshildi, r.yangilandi, r.nusxa), "ok"); load(); } catch (e) { bg.querySelector("#kbie").textContent = e.message; }
      };
    });
    await load();
  }

  function bookForm(b, done) {
    b = b || {};
    modal(`<h3>${b.id ? t("Kitobni tahrirlash") : t("Yangi kitob")}</h3><form id="kbf" class="kb-form">
      <label class="full">${t("Nomi")} *<input name="nomi" required maxlength="300" value="${esc(b.nomi || "")}"></label>
      <label>${t("Muallif")}<input name="muallif" value="${esc(b.muallif || "")}"></label><label>${t("Nashr yili")}<input name="yil" inputmode="numeric" value="${esc(b.yil || "")}"></label>
      <label>${t("Nashriyot")}<input name="nashriyot" value="${esc(b.nashriyot || "")}"></label><label>ISBN<input name="isbn" value="${esc(b.isbn || "")}"></label>
      <label>${t("Fan / soha")}<input name="fan" value="${esc(b.fan || "")}"></label><label>${t("Til")}<input name="til" value="${esc(b.til || "")}"></label>
      <label>UDK/BBK<input name="udk" value="${esc(b.udk || "")}"></label><label>${t("Havola (onlayn manba)")}<input name="havola" type="url" placeholder="https://" value="${esc(b.havola || "")}"></label>
      <label class="full">${t("Tavsif")}<textarea name="tavsif" rows="2">${esc(b.tavsif || "")}</textarea></label>
      <label>${t("Elektron nusxa (PDF, EPUB, DJVU, DOCX)")}<input type="file" name="fayl" accept=".pdf,.epub,.djvu,.doc,.docx">${b.elektron ? `<span class="kb-mini">${t("Hozirgi")}: ${esc(b.fayl_nomi || "")} <label style="display:inline-flex;flex-direction:row;gap:4px"><input type="checkbox" name="fayl_ochir" value="1" style="width:auto">${t("o‘chirish")}</label></span>` : ""}</label>
      <label>${t("Muqova rasmi")}<input type="file" name="muqova" accept="image/*"></label>
      ${b.id ? "" : `<label>${t("Inventar raqamlari (bir nechta – ; bilan)")}<input name="inv" placeholder="INV-0001; INV-0002"></label><label>${t("Joy (javon)")}<input name="joy"></label>`}
      </form><div class="err" id="kbfe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kbfs">${t("Saqlash")}</button></div>`, bg => {
      bg.querySelector("#kbfs").onclick = async () => {
        const btn = bg.querySelector("#kbfs"); btn.disabled = true; btn.textContent = t("Yuklanmoqda…");
        try {
          const fd = new FormData(bg.querySelector("#kbf"));
          const m = fd.get("muqova"); if (m && m.size) fd.set("muqova", await prepPhoto(m));
          await api(b.id ? `/api/kutubxona/kitob/${b.id}` : "/api/kutubxona/kitob", { method: b.id ? "PUT" : "POST", body: fd });
          bg.remove(); toast(t("Saqlandi"), "ok"); done && done();
        } catch (e) { bg.querySelector("#kbfe").textContent = e.message; btn.disabled = false; btn.textContent = t("Saqlash"); }
      };
    });
  }

  async function bookModal(kid, done) {
    const b = await api(`/api/kutubxona/kitob/${kid}`);
    const bg = modal(`<div style="display:grid;grid-template-columns:120px 1fr;gap:14px"><div style="border-radius:12px;overflow:hidden">${cover(b)}</div>
      <div><h3 style="margin:0">${esc(b.nomi)}</h3><div class="kb-mini">${esc(b.muallif || "")} ${b.yil || ""} ${b.nashriyot ? "· " + esc(b.nashriyot) : ""} ${b.isbn ? "· ISBN " + esc(b.isbn) : ""}</div>
        <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap">${b.elektron ? `<a class="btn ghost small" href="/api/kutubxona/kitob/${kid}/fayl" target="_blank" rel="noopener">📱 ${t("Elektron nusxa")}</a>` : ""}${b.havola ? `<a class="btn ghost small" href="${esc(b.havola)}" target="_blank" rel="noopener">🔗 ${t("Havola")}</a>` : ""}
          <button class="btn ghost small" id="kbme">✎ ${t("Tahrirlash")}</button><button class="btn ghost small" id="kbmd" style="color:#e11d48">🗑 ${t("O‘chirish")}</button></div></div></div>
      <h4>📗 ${t("Inventar nusxalari")} (${b.bosh}/${b.jami} ${t("bo‘sh")})</h4>
      <div style="overflow-x:auto;max-height:300px"><table class="kb-tbl"><thead><tr><th>${t("Inventar")}</th><th>${t("Joy")}</th><th>${t("Holat")}</th><th>${t("Hozir")}</th><th></th></tr></thead><tbody>
        ${(b.nusxalar || []).map(n => `<tr style="${n.faol ? "" : "opacity:.5"}"><td><b>${esc(n.inv_no)}</b></td><td>${esc(n.joy || "")}</td><td>${esc(KH()[n.holat] || n.holat)}</td>
          <td>${n.ijara ? `🔒 ${esc(n.ijara.fio)} · ${dd(n.ijara.qaytarish)}` : n.faol ? `<span style="color:#059669">● ${t("bo‘sh")}</span>` : t("hisobdan chiqarilgan")}</td>
          <td>${n.faol ? `<button class="btn ghost small" data-ne="${n.id}">✎</button> <button class="btn ghost small" data-nd="${n.id}">✕</button>` : ""}</td></tr>`).join("")}</tbody></table></div>
      <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><input id="kbni" placeholder="${t("Inventar raqami")}" style="max-width:170px"><input id="kbnj" placeholder="${t("Joy")}" style="max-width:120px">
        <select id="kbnh">${["yangi", "yaxshi", "qoniqarli", "shikastlangan"].map(k => `<option value="${k}">${KH()[k]}</option>`).join("")}</select><button class="btn small" id="kbna">➕ ${t("Nusxa")}</button></div>
      <div class="err" id="kbne"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`);
    const re = () => { bg.remove(); bookModal(kid, done); done && done(); };
    bg.querySelector("#kbme").onclick = () => { bg.remove(); bookForm(b, done); };
    bg.querySelector("#kbmd").onclick = () => confirmBox(t("Kitobni o‘chirish"), t("Ijaralar tarixi bo‘lsa, kitob arxivlanadi (tarix saqlanadi)."), t("O‘chirish"), async () => { await api(`/api/kutubxona/kitob/${kid}`, { method: "DELETE" }); bg.remove(); done && done(); });
    bg.querySelector("#kbna").onclick = async () => {
      try { await api(`/api/kutubxona/kitob/${kid}/nusxa`, { method: "POST", body: { inv_no: bg.querySelector("#kbni").value, joy: bg.querySelector("#kbnj").value, holat: bg.querySelector("#kbnh").value } }); re(); }
      catch (e) { bg.querySelector("#kbne").textContent = e.message; }
    };
    bg.querySelectorAll("[data-nd]").forEach(x => x.onclick = async () => { try { await api(`/api/kutubxona/nusxa/${x.dataset.nd}`, { method: "DELETE" }); re(); } catch (e) { bg.querySelector("#kbne").textContent = e.message; } });
    bg.querySelectorAll("[data-ne]").forEach(x => x.onclick = () => {
      const n = b.nusxalar.find(y => y.id === +x.dataset.ne);
      modal(`<h3>${t("Nusxa")} ${esc(n.inv_no)}</h3><div class="kb-form"><label>${t("Inventar raqami")}<input id="e1" value="${esc(n.inv_no)}"></label><label>${t("Joy")}<input id="e2" value="${esc(n.joy || "")}"></label>
        <label>${t("Holat")}<select id="e3">${Object.entries(KH()).map(([k, v]) => `<option value="${k}" ${k === n.holat ? "selected" : ""}>${v}</option>`).join("")}</select></label><label class="full">${t("Izoh")}<input id="e4" value="${esc(n.izoh || "")}"></label></div>
        <div class="err" id="e5"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="e6">${t("Saqlash")}</button></div>`, m => {
        m.querySelector("#e6").onclick = async () => { try { await api(`/api/kutubxona/nusxa/${n.id}`, { method: "PATCH", body: { inv_no: m.querySelector("#e1").value, joy: m.querySelector("#e2").value, holat: m.querySelector("#e3").value, izoh: m.querySelector("#e4").value } }); m.remove(); re(); } catch (e) { m.querySelector("#e5").textContent = e.message; } };
      });
    });
  }

  /* --- so‘rovlar (band qilish + uzaytirish) */
  async function requests(box, S, go) {
    const d = await api("/api/kutubxona/sorovlar?holat=yangi");
    const uz = S.uzaytir_sorovlar || [];
    box.innerHTML = `${uz.length ? `<div class="card" style="margin-bottom:14px"><h3>⏳ ${t("Muddatni uzaytirish so‘rovlari")}</h3>${uz.map(u => `<div class="kb-alert"><b>${esc(u.ijara.fio)}</b> · ${esc(u.ijara.kitob.nomi || "")} · ${t("{0} kun", u.kun)}${u.sabab ? " – " + esc(u.sabab) : ""}<span class="spacer"></span><button class="btn small ghost" data-open="${u.ijara_id}">${t("Ochish")}</button></div>`).join("")}</div>` : ""}
      <div class="card"><h3>🔖 ${t("Band qilish so‘rovlari")}</h3>${d.sorovlar.length ? `<div style="overflow-x:auto"><table class="kb-tbl"><thead><tr><th>${t("Sana")}</th><th>${t("Talaba")}</th><th>${t("Kitob")}</th><th>${t("Bo‘sh nusxa")}</th><th></th></tr></thead><tbody>
        ${d.sorovlar.map((r, k) => `<tr><td>${fdate(r.at)}</td><td><b>${esc(r.fio)}</b><div class="kb-mini">${esc(r.guruh || "")} · ${t("Kitoblari")}: ${r.faol}</div></td><td>${esc(r.nomi)}<div class="kb-mini">${esc(r.izoh || "")}</div></td>
          <td>${r.bosh}/${r.jami}</td><td style="white-space:nowrap"><button class="btn small" data-mk="${k}" ${r.bosh ? "" : "disabled"}>📄 ${t("Shartnoma")}</button> <button class="btn ghost small" data-ready="${r.id}">✓ ${t("Tayyor")}</button> <button class="btn ghost small" data-rej="${r.id}">✕</button></td></tr>`).join("")}</tbody></table></div>`
        : empty("🔖", t("Yangi so‘rov yo‘q"))}</div>`;
    box.querySelectorAll("[data-open]").forEach(b => b.onclick = () => go("ijara", { id: b.dataset.open }));
    box.querySelectorAll("[data-mk]").forEach(b => b.onclick = async () => {
      const r = d.sorovlar[+b.dataset.mk];
      const s = (await api("/api/kutubxona/talabalar?q=" + encodeURIComponent(r.fio))).talabalar.find(x => x.id === r.student_id) || { id: r.student_id, fio: r.fio, guruh: r.guruh, faol: r.faol, limit: 99, hisob: true };
      setQ({ t: "yangi" }); document.querySelectorAll(".kb-tabs button").forEach(x => x.classList.toggle("on", x.dataset.tab === "yangi"));
      wizard(box, go, { student: s, sorov_id: r.id, book: { id: r.kitob_id } });
    });
    const ans = (id, holat) => modal(`<h3>${holat === "tayyor" ? t("Talabaga «kitob tayyor» xabari") : t("So‘rovni rad etish")}</h3><textarea id="kbra" rows="3" style="width:100%" placeholder="${t("Izoh (ixtiyoriy)")}"></textarea>
      <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kbro">${t("Yuborish")}</button></div>`, bg => {
      bg.querySelector("#kbro").onclick = async () => { try { await api(`/api/kutubxona/sorov/${id}`, { method: "PATCH", body: { holat, javob: bg.querySelector("#kbra").value } }); bg.remove(); toast(t("Saqlandi"), "ok"); requests(box, S, go); } catch (e) { toast(e.message, "bad"); } };
    });
    box.querySelectorAll("[data-ready]").forEach(b => b.onclick = () => ans(b.dataset.ready, "tayyor"));
    box.querySelectorAll("[data-rej]").forEach(b => b.onclick = () => ans(b.dataset.rej, "rad"));
  }

  /* --- sozlamalar: shablon, qoidalar, kutubxonachilar */
  async function settings(box, me) {
    const d = await api("/api/kutubxona/sozlamalar");
    const R = d.qoidalar, T = d.shablon;
    box.innerHTML = `<div class="card"><h3>🧾 ${t("Shartnoma shabloni")}</h3>
        ${T.namuna_tasdiq ? `<div class="kb-alert ok">✓ ${t("Universitet namunasi asosida tasdiqlangan")}</div>` : `<div class="kb-note">ⓘ ${t("Hozir standart shablon ishlatilmoqda. Universitetning rasmiy shartnoma namunasini shu yerga joylang va «Namuna tasdiqlandi» belgisini qo‘ying.")}</div>`}
        <div class="kb-form"><label>${t("Shahar")}<input id="kbtc" value="${esc(T.shahar)}"></label><label style="flex-direction:row;align-items:center;gap:8px;color:var(--ink)"><input type="checkbox" id="kbtn" style="width:auto" ${T.namuna_tasdiq ? "checked" : ""}> ${t("Namuna tasdiqlandi")}</label></div>
        <p class="kb-mini" style="margin:10px 0 2px">${t("Maydonlar (bosing – kursor joyiga qo‘shiladi)")}:</p>
        <div class="kb-chipin">${Object.entries(d.maydonlar).map(([k, v]) => `<button type="button" data-ph="${k}" title="${esc(v)}">{${k}}</button>`).join("")}</div>
        <div class="kb-two"><textarea id="kbtt" rows="22" style="width:100%;font-family:ui-monospace,monospace;font-size:12.5px">${esc(T.matn)}</textarea><div class="kb-doc" id="kbtp" style="max-height:none"></div></div>
        <div class="err" id="kbte"></div><div class="row" style="gap:8px"><button class="btn ghost small" id="kbtd">↺ ${t("Standart shablonga qaytarish")}</button><span class="spacer"></span><button class="btn" id="kbts">${t("Shablonni saqlash")}</button></div></div>
      <div class="card" style="margin-top:14px"><h3>⚙ ${t("Qoidalar")}</h3><div class="kb-form">
        <label>${t("Standart ijara muddati (kun)")}<input type="number" id="r1" min="1" max="365" value="${R.muddat_kun}"></label>
        <label>${t("Bir talabaga ko‘pi bilan (kitob)")}<input type="number" id="r2" min="1" max="50" value="${R.max_kitob}"></label>
        <label>${t("Uzaytirish soni")}<input type="number" id="r3" min="0" max="10" value="${R.uzaytirish_soni}"></label>
        <label>${t("Bir uzaytirish (kun)")}<input type="number" id="r4" min="1" max="180" value="${R.uzaytirish_kun}"></label>
        <label>${t("Kamida nechta holat rasmi")}<input type="number" id="r5" min="0" max="12" value="${R.min_rasm}"></label>
        <label>${t("Eslatma: muddatdan necha kun oldin")}<input id="r6" value="${(R.eslatma_kunlar || []).join(", ")}"></label>
        <label style="flex-direction:row;align-items:center;gap:8px;color:var(--ink)"><input type="checkbox" id="r7" style="width:auto" ${R.tg ? "checked" : ""}> ${t("Telegram xabarlari")}</label>
        <label class="full">${t("Jarima / cheklov sharti (shartnomadagi {jarima} maydoni)")}<input id="r8" value="${esc(R.jarima_matn || "")}"></label></div>
        <div class="err" id="kbre"></div><div class="row"><span class="spacer"></span><button class="btn" id="kbrs">${t("Saqlash")}</button></div></div>
      ${d.admin ? `<div class="card" style="margin-top:14px"><h3>👥 ${t("Kutubxonachilar")}</h3>
        <table class="kb-tbl"><tbody>${d.kutubxonachilar.map(l => `<tr><td><b>${esc(l.full_name || l.login)}</b><div class="kb-mini">${esc(l.login)} · ${l.faqat ? t("faqat kutubxonachi hisobi") : esc(l.role)}</div></td><td>${fdate(l.at)}</td><td><button class="btn ghost small" data-ld="${l.id}">${t("Rolni olish")}</button></td></tr>`).join("") || `<tr><td class="kb-mini">${t("Hali kutubxonachi yo‘q – hozircha Super admin ishlaydi")}</td></tr>`}</tbody></table>
        <div class="kb-two" style="margin-top:12px"><div><h4>${t("Mavjud xodimga rol berish")}</h4><input type="search" id="kbls" placeholder="${t("Xodim F.I.Sh. yoki login")}" style="width:100%"><div id="kblr"></div></div>
          <div><h4>${t("Yangi kutubxonachi hisobi")}</h4><div class="kb-form"><label>${t("F.I.Sh.")}<input id="n1"></label><label>${t("Login")}<input id="n2" autocomplete="off"></label><label>${t("Parol")}<input id="n3" type="password" autocomplete="new-password"></label></div>
            <div class="err" id="kbne2"></div><button class="btn small" id="kbnc">➕ ${t("Yaratish")}</button><p class="kb-mini">${t("Bunday hisob faqat kutubxona menyusini ko‘radi.")}</p></div></div></div>` : ""}`;
    const ta = box.querySelector("#kbtt"), pv = box.querySelector("#kbtp");
    const SAMPLE = { raqam: "KB-2026-00012", sana: dd(todayIso()), shahar: box.querySelector("#kbtc").value, muassasa: (ST.meta && ST.meta.institution) || "", kutubxonachi: ST.me.full_name || ST.me.login, talaba: "Aliyev Vali", talaba_id: "5082•••502",
      guruh: "IQ-21", fakultet: "Iqtisodiyot", kitob: "Raqamli etika asoslari", muallif: "A. Muallif", yil: "2024", isbn: "978-9943-0-0000-0", inv: "INV-0001", berish: dd(todayIso()), qaytarish: dd(addDays(todayIso(), 14)), kun: 14,
      holat: t("Yaxshi"), holat_izoh: "", rasm_soni: 3, jarima: box.querySelector("#r8").value };
    const prevw = () => { pv.textContent = ta.value.replace(/\{(\w+)\}/g, (m, k) => SAMPLE[k] != null ? SAMPLE[k] : m); };
    ta.oninput = prevw; prevw();
    box.querySelectorAll("[data-ph]").forEach(b => b.onclick = () => { const s = ta.selectionStart, e = ta.selectionEnd; ta.value = ta.value.slice(0, s) + "{" + b.dataset.ph + "}" + ta.value.slice(e); ta.focus(); ta.selectionStart = ta.selectionEnd = s + b.dataset.ph.length + 2; prevw(); });
    box.querySelector("#kbtd").onclick = () => { ta.value = d.standart_shablon; prevw(); };
    box.querySelector("#kbts").onclick = async () => {
      try { await api("/api/kutubxona/shablon", { method: "PUT", body: { matn: ta.value.trim() === d.standart_shablon.trim() ? null : ta.value, standart: ta.value.trim() === d.standart_shablon.trim(), shahar: box.querySelector("#kbtc").value, namuna_tasdiq: box.querySelector("#kbtn").checked } }); toast(t("Shablon saqlandi"), "ok"); settings(box, me); }
      catch (e) { box.querySelector("#kbte").textContent = e.message; }
    };
    box.querySelector("#kbrs").onclick = async () => {
      try { await api("/api/kutubxona/qoidalar", { method: "PUT", body: { muddat_kun: +box.querySelector("#r1").value, max_kitob: +box.querySelector("#r2").value, uzaytirish_soni: +box.querySelector("#r3").value, uzaytirish_kun: +box.querySelector("#r4").value,
        min_rasm: +box.querySelector("#r5").value, eslatma_kunlar: box.querySelector("#r6").value.split(/[,\s]+/).filter(Boolean).map(Number), tg: box.querySelector("#r7").checked, jarima_matn: box.querySelector("#r8").value } }); toast(t("Saqlandi"), "ok"); }
      catch (e) { box.querySelector("#kbre").textContent = e.message; }
    };
    if (!d.admin) return;
    box.querySelectorAll("[data-ld]").forEach(b => b.onclick = () => confirmBox(t("Rolni olish"), t("Bu xodim endi kutubxonachi bo‘lmaydi."), t("Olish"), async () => { await api(`/api/kutubxona/kutubxonachi/${b.dataset.ld}`, { method: "DELETE" }); settings(box, me); }));
    box.querySelector("#kbls").oninput = debounce(async e => {
      const L = (await api("/api/kutubxona/xodimlar?q=" + encodeURIComponent(e.target.value))).xodimlar;
      const r = box.querySelector("#kblr");
      r.innerHTML = `<div class="kb-pick">${L.map(x => `<button data-u="${x.id}"><b>${esc(x.full_name || x.login)}</b><small>${esc(x.login)} · ${esc(x.role)}</small></button>`).join("")}</div>`;
      r.querySelectorAll("[data-u]").forEach(b => b.onclick = async () => { try { await api("/api/kutubxona/kutubxonachi", { method: "POST", body: { user_id: +b.dataset.u } }); toast(t("Rol berildi"), "ok"); settings(box, me); } catch (x) { toast(x.message, "bad"); } });
    }, 300);
    box.querySelector("#kbnc").onclick = async () => {
      try { await api("/api/kutubxona/kutubxonachi", { method: "POST", body: { yangi_fio: box.querySelector("#n1").value, yangi_login: box.querySelector("#n2").value, yangi_parol: box.querySelector("#n3").value } }); toast(t("Hisob yaratildi"), "ok"); settings(box, me); }
      catch (e) { box.querySelector("#kbne2").textContent = e.message; }
    };
  }

  async function journal(box) {
    const L = (await api("/api/kutubxona/jurnal")).jurnal;
    const N = { kutubxona_kitob: "Kitob qo‘shildi", kutubxona_kitob_tahrir: "Kitob tahrirlandi", kutubxona_kitob_ochirildi: "Kitob o‘chirildi", kutubxona_nusxa: "Nusxa qo‘shildi", kutubxona_nusxa_tahrir: "Nusxa tahrirlandi",
      kutubxona_nusxa_ochirildi: "Nusxa o‘chirildi", kutubxona_import: "Katalog importi", kutubxona_sorov: "Band qilish so‘rovi", kutubxona_sorov_javob: "So‘rovga javob", kutubxona_ijara: "Shartnoma tuzildi",
      kutubxona_rasm: "Rasm yuklandi", kutubxona_rasm_ochirildi: "Rasm o‘chirildi", kutubxona_imzo: "Imzolangan PDF", kutubxona_talaba_qabul: "Talaba qabul qildi", kutubxona_etiroz: "Talaba e’tirozi",
      kutubxona_qaytarildi: "Kitob qaytarildi", kutubxona_bekor: "Shartnoma bekor qilindi", kutubxona_uzaytir_sorov: "Uzaytirish so‘rovi", kutubxona_uzaytirildi: "Muddat uzaytirildi", kutubxona_shablon: "Shablon o‘zgardi",
      kutubxona_qoidalar: "Qoidalar o‘zgardi", kutubxona_rol_berildi: "Kutubxonachi roli berildi", kutubxona_rol_olindi: "Kutubxonachi roli olindi", kutubxona_resurs: "Resurs yuklandi", kutubxona_resurs_ochirildi: "Resurs o‘chirildi" };
    box.innerHTML = `<div class="card"><h3>≣ ${t("Harakatlar jurnali")}</h3>${L.length ? `<div style="overflow-x:auto"><table class="kb-tbl"><thead><tr><th>${t("Vaqt")}</th><th>${t("Kim")}</th><th>${t("Amal")}</th><th>${t("Tafsilot")}</th></tr></thead><tbody>
      ${L.map(r => { let d = {}; try { d = JSON.parse(r.details || "{}"); } catch (e) { } return `<tr><td>${fdate(r.ts)}</td><td>${esc(r.login || "")}</td><td>${esc(t(N[r.action] || r.action))}</td><td class="kb-mini">${esc(Object.entries(d).filter(([k]) => k !== "sha256").map(([k, v]) => k + ": " + (typeof v === "object" ? JSON.stringify(v) : v)).join(" · ").slice(0, 160))}</td></tr>`; }).join("")}</tbody></table></div>` : empty("≣", t("Jurnal bo‘sh"))}</div>`;
  }

  /* ============================================================ TALABA */
  async function student(c) {
    const d = await api("/api/kutubxona/mening");
    const need = d.ijaralar.filter(i => i.holat === "tasdiqlash").length;
    const faol = d.ijaralar.filter(i => i.holat === "faol");
    const kech = faol.filter(i => i.kechikkan).length;
    const tab = qp().get("t") || (need || faol.length ? "ijara" : "elektron");
    c.innerHTML = `<div class="kb-hero"><h2>${t("Kutubxona")}</h2><p>${t("Elektron kitoblar, onlayn manbalar va kutubxonadan olgan kitoblaringiz.")}</p>
      <div class="kb-hs"><span><b>${faol.length}</b>${t("qo‘limdagi kitob")}</span>${need ? `<span style="background:#fb923c"><b>${need}</b>${t("tasdiqlash kerak")}</span>` : ""}${kech ? `<span style="background:#e11d48"><b>${kech}</b>${t("kechikkan")}</span>` : ""}<span><b>${d.qoidalar.max_kitob}</b>${t("tagacha olish mumkin")}</span></div></div>
      ${tabs([["elektron", "📱", t("Elektron kitoblar")], ["havola", "🔗", t("Havolalar")], ["qidiruv", "🔍", t("Kitob izlash")], ["ijara", "📗", t("Ijaradagi kitoblarim"), need]], tab)}<div id="kbb"></div>`;
    c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { setQ({ t: b.dataset.tab, id: null }); student(c); });
    const box = c.querySelector("#kbb");
    const id = +qp().get("id");
    if (tab === "ijara" && id) return studentLoan(box, id, () => { setQ({ id: null }); student(c); });
    if (tab === "ijara") return myLoans(box, d, c);
    return catalogView(box, tab, true);
  }

  function myLoans(box, d, c) {
    const L = d.ijaralar;
    const open = i => { setQ({ t: "ijara", id: i }); student(c); };
    const card = i => {
      const total = Math.max(1, (new Date(i.qaytarish) - new Date(i.berish)) / 864e5), left = i.qoldi;
      const pct = i.holat === "faol" ? Math.min(100, Math.max(4, (total - left) / total * 100)) : 0;
      const right = i.holat === "faol" ? (i.kechikkan ? `<div class="kb-days red"><b>${i.kechikkan}</b><small>${t("kun kechikdi")}</small></div>` : `<div class="kb-days"><b>${left}</b><small>${t("kun qoldi")}</small></div>`)
        : i.holat === "qaytarildi" ? `<div class="kb-days green"><b>✓</b><small>${t("topshirildi")}</small></div>` : i.holat === "tasdiqlash" ? `<button class="btn small" style="background:#ea580c">${t("Ko‘rib chiqish")}</button>` : `<div class="kb-days"><b style="font-size:22px">✍</b><small>${t("tayyorlanmoqda")}</small></div>`;
      return `<div class="kb-loan ${i.holat === "tasdiqlash" ? "need" : i.holat === "qaytarildi" ? "done" : ""}" data-open="${i.id}" style="cursor:pointer">${cover(Object.assign({ id: i.kitob_id }, i.kitob), true)}
        <div><h4>${esc(i.kitob.nomi || "")}</h4><div class="m">${esc(i.kitob.muallif || "")} · ${t("Inventar")}: ${esc(i.inv_no || "")} · №${esc(i.raqam)}</div>
          <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap;align-items:center">${i.holat === "qaytarildi" ? `<span class="kb-done">✓ ${t("Kitob topshirildi")}</span>` : st(i)}<span class="kb-mini">📅 ${dd(i.berish)} → ${dd(i.qaytarish)}</span></div>
          ${i.holat === "faol" ? `<div class="kb-prog ${i.kechikkan ? "red" : ""}"><i style="width:${i.kechikkan ? 100 : pct}%"></i></div>` : ""}</div>${right}</div>`;
    };
    const g = (title, arr) => arr.length ? `<h3 style="margin:16px 0 8px">${title}</h3>${arr.map(card).join("")}` : "";
    box.innerHTML = (L.length ? g(t("Tasdiqlashingiz kerak"), L.filter(i => i.holat === "tasdiqlash")) + g(t("Qo‘limdagi kitoblar"), L.filter(i => i.holat === "faol"))
      + g(t("Tayyorlanayotgan shartnomalar"), L.filter(i => i.holat === "imzolash")) + g(t("Topshirilgan kitoblar"), L.filter(i => i.holat === "qaytarildi"))
      : `<div class="card">${empty("📗", t("Sizda kutubxonadan olingan kitob yo‘q. «Kitob izlash» bo‘limida kitobni topib band qilishingiz mumkin."))}</div>`)
      + ((d.sorovlar || []).length ? `<div class="card" style="margin-top:14px"><h3>🔖 ${t("Band qilish so‘rovlarim")}</h3><table class="kb-tbl"><tbody>${d.sorovlar.map(s => `<tr><td>${esc(s.nomi)}</td><td>${fdate(s.at)}</td>
        <td>${s.holat === "yangi" ? `<span class="kb-st imzolash">${t("Kutilmoqda")}</span>` : s.holat === "tayyor" ? `<span class="kb-st faol">${t("Kitob tayyor – kutubxonaga boring")}</span>` : s.holat === "bajarildi" ? `<span class="kb-st qaytarildi">${t("Shartnoma tuzildi")}</span>` : `<span class="kb-st bekor">${t("Rad etildi")}</span>`}${s.javob ? `<div class="kb-mini">${esc(s.javob)}</div>` : ""}</td>
        <td>${s.holat === "yangi" ? `<button class="btn ghost small" data-sd="${s.id}">${t("Bekor qilish")}</button>` : ""}</td></tr>`).join("")}</tbody></table></div>` : "");
    box.querySelectorAll("[data-open]").forEach(x => x.onclick = () => open(x.dataset.open));
    box.querySelectorAll("[data-sd]").forEach(x => x.onclick = async () => { try { await api(`/api/kutubxona/sorov/${x.dataset.sd}`, { method: "DELETE" }); student(c); } catch (e) { toast(e.message, "bad"); } });
  }

  async function studentLoan(box, id, back) {
    const i = await api(`/api/kutubxona/ijara/${id}`);
    const ber = i.rasmlar.filter(r => r.bosqich === "berish"), qay = i.rasmlar.filter(r => r.bosqich === "qaytarish");
    const uz = (i.uzaytirish || [])[0];
    box.innerHTML = `<div class="row" style="margin-bottom:10px"><button class="btn ghost small" id="kbback">← ${t("Ijaradagi kitoblarim")}</button><span class="spacer"></span>${i.holat === "qaytarildi" ? `<span class="kb-done">✓ ${t("Kitob topshirildi")}</span>` : st(i)}</div>
      <div class="card"><h3 style="margin-top:0">📗 ${esc(i.kitob.nomi || "")}</h3><div class="kb-mini">№ <b>${esc(i.raqam)}</b> · ${t("Inventar")}: <b>${esc(i.inv_no)}</b> · ${t("Kutubxonachi")}: ${esc(i.kutubxonachi || "")}</div>
        ${steps(i)}
        <div class="kb-grid">${kpi(t("Olingan sana"), dd(i.berish), "", "")}${kpi(t("Topshirish sanasi"), dd(i.qaytarish), i.uzaytirildi ? t("uzaytirilgan") : "", i.kechikkan && i.holat === "faol" ? "red" : "blue")}
          ${i.holat === "faol" ? kpi(i.kechikkan ? t("Kechikdi") : t("Qoldi"), (i.kechikkan || i.qoldi) + " " + t("kun"), "", i.kechikkan ? "red" : "green") : ""}${kpi(t("Kitob holati"), esc(KH()[i.kitob_holat] || ""), esc(i.holat_izoh || ""), "")}</div>
        <div id="kbsa"></div></div>
      <div class="kb-two" style="margin-top:14px"><div class="card"><h3>📷 ${t("Kitobning umumiy holati (berilganda)")}</h3><p class="kb-mini">${t("Kitobni topshirishda kutubxonachi uning holatini shu rasmlar bilan solishtiradi.")}</p>${photos(ber)}
          ${qay.length ? `<h3 style="margin-top:14px">📷 ${t("Qaytarishdagi holat")}</h3>${photos(qay)}` : ""}</div>
        <div class="card"><h3>🧾 ${t("Shartnoma")}</h3><div class="kb-doc">${esc(i.matn)}</div>
          <div class="row" style="margin-top:10px;gap:8px;flex-wrap:wrap">${i.imzo_bor ? `<a class="btn ghost small" href="/api/kutubxona/ijara/${i.id}/imzo" target="_blank" rel="noopener">📎 ${t("Imzolangan shartnoma (PDF)")}</a>` : `<span class="kb-mini">${t("Imzolangan PDF hali yuklanmagan")}</span>`}
            <button class="btn ghost small" id="kbpr">🖨 ${t("Chop etish")}</button></div></div></div>`;
    box.querySelector("#kbback").onclick = back;
    box.querySelector("#kbpr").onclick = () => printContract(i);
    bindZoom(box);
    const A = box.querySelector("#kbsa");
    if (i.holat === "tasdiqlash") {
      A.innerHTML = `<div class="kb-alert hot" style="display:block">📝 ${t("Kutubxonachi imzolangan shartnomani yukladi. Shartnoma matni, PDF va kitob rasmlarini tekshiring, so‘ng tasdiqlang.")}
        <label style="display:flex;gap:8px;align-items:center;margin:10px 0;font-weight:500"><input type="checkbox" id="kbck"> ${t("Shartnoma shartlari va kitob holati rasmlari bilan tanishdim")}</label>
        <div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn" id="kbok" style="background:#059669" disabled>✓ ${t("Shartnomani qabul qildim")}</button><button class="btn ghost" id="kbobj">💬 ${t("E’tiroz bildirish")}</button></div></div>`;
      A.querySelector("#kbck").onchange = e => { A.querySelector("#kbok").disabled = !e.target.checked; };
      A.querySelector("#kbok").onclick = async () => { try { await api(`/api/kutubxona/ijara/${id}/qabul`, { method: "POST" }); toast(t("Shartnoma faol. Kitobni o‘z vaqtida topshirishni unutmang!"), "ok"); studentLoan(box, id, back); } catch (e) { toast(e.message, "bad"); } };
      A.querySelector("#kbobj").onclick = () => modal(`<h3>${t("E’tiroz bildirish")}</h3><p class="kb-mini">${t("Masalan: inventar raqami, sana yoki kitob holati noto‘g‘ri yozilgan.")}</p><textarea id="kbot" rows="4" style="width:100%"></textarea><div class="err" id="kboe"></div>
        <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kboo">${t("Yuborish")}</button></div>`, bg => {
        bg.querySelector("#kboo").onclick = async () => { try { await api(`/api/kutubxona/ijara/${id}/etiroz`, { method: "POST", body: { matn: bg.querySelector("#kbot").value } }); bg.remove(); toast(t("E’tiroz kutubxonachiga yuborildi"), "ok"); studentLoan(box, id, back); } catch (e) { bg.querySelector("#kboe").textContent = e.message; } };
      });
    } else if (i.holat === "imzolash") {
      A.innerHTML = `<div class="kb-alert">✍ ${t("Shartnoma tayyorlanmoqda: kutubxonachi kitob rasmlarini va imzolangan shartnomani yuklagach, shu yerda «Shartnomani qabul qildim» tugmasi chiqadi.")}</div>${i.etiroz ? `<div class="kb-mini">💬 ${t("Sizning e’tirozingiz")}: ${esc(i.etiroz)}</div>` : ""}`;
    } else if (i.holat === "faol") {
      A.innerHTML = `${i.kechikkan ? `<div class="kb-alert bad">⚠ ${t("Qaytarish muddati {0} kun o‘tdi. Iltimos, kitobni kutubxonaga topshiring.", i.kechikkan)}</div>` : ""}
        ${uz && uz.holat === "yangi" ? `<div class="kb-alert">⏳ ${t("Uzaytirish so‘rovingiz ko‘rib chiqilmoqda ({0} kun)", uz.kun)}</div>` : uz && uz.holat === "rad" ? `<div class="kb-alert bad">${t("Uzaytirish rad etildi")}${uz.javob ? ": " + esc(uz.javob) : ""}</div>` : ""}
        ${(!uz || uz.holat !== "yangi") ? `<button class="btn ghost small" id="kbuz">⏳ ${t("Muddatni uzaytirishni so‘rash")}</button>` : ""}
        <p class="kb-mini">${t("Kitobni topshirganingizda kutubxonachi «Kitobni qabul qildim» tugmasini bosadi va bu yerda avtomatik «Kitob topshirildi» belgisi chiqadi.")}</p>`;
      const b = A.querySelector("#kbuz");
      if (b) b.onclick = () => modal(`<h3>${t("Muddatni uzaytirish")}</h3><label>${t("Necha kunga")}<input type="number" id="kbuk" value="7" min="1" max="30"></label><label>${t("Sabab")}<textarea id="kbus" rows="2" style="width:100%"></textarea></label><div class="err" id="kbue"></div>
        <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kbuo">${t("Yuborish")}</button></div>`, bg => {
        bg.querySelector("#kbuo").onclick = async () => { try { await api(`/api/kutubxona/ijara/${id}/uzaytir-sorov`, { method: "POST", body: { kun: +bg.querySelector("#kbuk").value, sabab: bg.querySelector("#kbus").value } }); bg.remove(); toast(t("So‘rov yuborildi"), "ok"); studentLoan(box, id, back); } catch (e) { bg.querySelector("#kbue").textContent = e.message; } };
      });
    } else if (i.holat === "qaytarildi") {
      A.innerHTML = `<div class="kb-alert ok">✓ ${t("Kitob {0} da topshirildi. Shartnoma yopildi.", dd(i.qaytdi_sana))}${i.kechikkan ? " " + t("Kechikish: {0} kun", i.kechikkan) : ""}</div>`;
    }
  }

  /* --- katalog ko‘rinishi (talaba, o‘qituvchi, rahbariyat) */
  async function catalogView(box, tur, canReserve) {
    const tq = tur === "qidiruv" ? "" : tur;
    box.innerHTML = `<div class="kb-bar"><input type="search" id="kbq" placeholder="${tur === "qidiruv" ? t("Kitob nomi, muallif, ISBN yoki fan bo‘yicha izlang") : t("Izlash")}"><select id="kbfan"><option value="">${t("Barcha fanlar")}</option></select></div><div id="kbl"></div>`;
    let fanSet = false;
    const load = async () => {
      const d = await api(`/api/kutubxona/kitoblar?tur=${tq}&q=${encodeURIComponent(box.querySelector("#kbq").value)}&fan=${encodeURIComponent(box.querySelector("#kbfan").value)}`);
      if (!fanSet) { box.querySelector("#kbfan").innerHTML += d.fanlar.map(f => `<option>${esc(f)}</option>`).join(""); fanSet = true; }
      const L = d.kitoblar;
      box.querySelector("#kbl").innerHTML = L.length ? `<div class="kb-books">${L.map(b => `<div class="kb-book">${cover(b)}<div class="b"><h4>${esc(b.nomi)}</h4><div class="a">${esc(b.muallif || "")} ${b.yil ? "· " + b.yil : ""}${b.fan ? " · " + esc(b.fan) : ""}</div>
          <div style="display:flex;gap:4px;flex-wrap:wrap">${b.elektron ? `<span class="kb-badge e">📱 ${t("Elektron")}</span>` : ""}${b.havola ? `<span class="kb-badge h">🔗 ${t("Havola")}</span>` : ""}${b.jami ? `<span class="kb-badge ${b.bosh ? "p" : "x"}">📗 ${b.bosh ? t("{0} ta bo‘sh", b.bosh) : t("hammasi band")}</span>` : ""}</div>
          ${b.tavsif ? `<div class="kb-mini" style="display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">${esc(b.tavsif)}</div>` : ""}
          <div class="act">${b.elektron ? `<a class="btn small" href="/api/kutubxona/kitob/${b.id}/fayl" target="_blank" rel="noopener">📖 ${t("O‘qish")}</a><a class="btn ghost small" href="/api/kutubxona/kitob/${b.id}/fayl?yuklab=1" title="${t("Yuklab olish")}">⬇ ${b.fayl_hajm ? size(b.fayl_hajm) : ""}</a>` : ""}
            ${b.havola ? `<a class="btn ghost small" href="${esc(b.havola)}" target="_blank" rel="noopener">🔗 ${t("Ochish")}</a>` : ""}${canReserve && b.jami ? `<button class="btn ghost small" data-r="${b.id}">🔖 ${t("Band qilish")}</button>` : ""}</div></div></div>`).join("")}</div>`
        : `<div class="card">${empty(tur === "elektron" ? "📱" : tur === "havola" ? "🔗" : "🔍", tur === "elektron" ? t("Elektron kitoblar hali qo‘shilmagan") : tur === "havola" ? t("Havolalar hali qo‘shilmagan") : t("Hech narsa topilmadi"))}</div>`;
      box.querySelectorAll("[data-r]").forEach(x => x.onclick = () => modal(`<h3>🔖 ${t("Kitobni band qilish")}</h3><p class="kb-mini">${t("Kutubxonachi so‘rovingizni ko‘radi va kitob tayyor bo‘lganda xabar beradi. Kitobni olishda elektron shartnoma tuziladi.")}</p>
        <textarea id="kbri" rows="2" style="width:100%" placeholder="${t("Izoh (ixtiyoriy)")}"></textarea><div class="err" id="kbre"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn" id="kbro">${t("Band qilish")}</button></div>`, bg => {
        bg.querySelector("#kbro").onclick = async () => { try { await api("/api/kutubxona/sorov", { method: "POST", body: { kitob_id: +x.dataset.r, izoh: bg.querySelector("#kbri").value } }); bg.remove(); toast(t("So‘rov yuborildi"), "ok"); } catch (e) { bg.querySelector("#kbre").textContent = e.message; } };
      }));
    };
    box.querySelector("#kbq").oninput = debounce(load, 300); box.querySelector("#kbfan").onchange = load;
    await load();
  }

  /* ============================================================ O‘QITUVCHI / RAHBARIYAT */
  const RIC = { dars_ishlanma: "📝", taqdimot: "📊", uslubiy: "📘", maruza: "📄", topshiriq: "🧩", boshqa: "📁" };
  async function resources(box, me) {
    const sub = qp().get("r") || "kafedra";
    const lead = ["rahbariyat", "admin"].includes(ST.me.role);
    box.innerHTML = `<div class="kb-chips">${[["kafedra", lead ? t("Barcha resurslar") : t("Kafedra resurslari")], ["mening", t("Mening resurslarim")], ["yukla", "⬆ " + t("Resurs yuklash")], ["ilmiy", "🔬 " + t("Ilmiy faoliyat")]].map(([k, l]) => `<button data-r="${k}" class="${k === sub ? "on" : ""}">${l}</button>`).join("")}</div><div id="kbrb"></div>`;
    box.querySelectorAll("[data-r]").forEach(b => b.onclick = () => { setQ({ r: b.dataset.r }); resources(box, me); });
    const rb = box.querySelector("#kbrb");
    if (sub === "ilmiy") {
      rb.innerHTML = `<div class="card">${empty("🔬", t("Ilmiy faoliyat natijalarini (maqola, tezis, monografiya, patent, DGU) yuklash bo‘limi HEMIS namunasi asosida tayyorlanmoqda. Namuna kelgach shu yerda ochiladi."))}</div>`; return;
    }
    if (sub === "yukla") {
      let TT = {}; try { TT = (await api("/api/kutubxona/resurslar?mening=1")).turlar; } catch (e) { }
      rb.innerHTML = `<div class="card"><h3>⬆ ${t("Resurs yuklash")}</h3>${me.kafedra ? `<p class="kb-mini">${t("Kafedra")}: <b>${esc(me.kafedra)}</b> – ${t("resurs kafedradoshlaringizga ko‘rinadi.")}</p>` : `<div class="kb-note">${t("Profilingizda kafedra ko‘rsatilmagan: resurs faqat sizga va rahbariyatga ko‘rinadi (yoki «Barcha o‘qituvchilar» ni tanlang).")}</div>`}
        <form id="kbrf" class="kb-form"><label class="full">${t("Nomi")} *<input name="nomi" required maxlength="300" placeholder="${t("Masalan: 3-mavzu. Axborot xavfsizligi – dars ishlanmasi")}"></label>
          <label>${t("Turi")}<select name="tur">${Object.entries(TT).map(([k, v]) => `<option value="${k}">${RIC[k] || ""} ${esc(t(v))}</option>`).join("")}</select></label>
          <label>${t("Fan")}<input name="fan"></label><label>${t("Kurs")}<select name="kurs"><option value="">—</option>${[1, 2, 3, 4, 5, 6].map(k => `<option>${k}</option>`).join("")}</select></label>
          <label>${t("Kim ko‘radi")}<select name="korinish"><option value="kafedra">${t("Kafedram")}</option><option value="hamma">${t("Barcha o‘qituvchilar")}</option></select></label>
          <label class="full">${t("Qisqacha tavsif")}<textarea name="tavsif" rows="2"></textarea></label>
          <label>${t("Fayl (PDF, Word, PowerPoint, Excel, ZIP, MP4 – 40 MB gacha)")}<input type="file" name="fayl"></label><label>${t("yoki havola")}<input name="havola" type="url" placeholder="https://"></label></form>
        <div class="err" id="kbrfe"></div><div class="row"><span class="spacer"></span><button class="btn" id="kbrfs">⬆ ${t("Yuklash")}</button></div></div>`;
      rb.querySelector("#kbrfs").onclick = async () => {
        const b = rb.querySelector("#kbrfs"); b.disabled = true;
        try { await api("/api/kutubxona/resurs", { method: "POST", body: new FormData(rb.querySelector("#kbrf")) }); toast(t("Resurs yuklandi"), "ok"); setQ({ r: "mening" }); resources(box, me); }
        catch (e) { rb.querySelector("#kbrfe").textContent = e.message; b.disabled = false; }
      };
      return;
    }
    rb.innerHTML = `<div class="kb-bar"><input type="search" id="kbrq" placeholder="${t("Nomi, fan yoki muallif")}"><select id="kbrt"><option value="">${t("Barcha turlar")}</option></select></div><div id="kbrl"></div>`;
    let tset = false;
    const load = async () => {
      const d = await api(`/api/kutubxona/resurslar?mening=${sub === "mening" ? 1 : 0}&tur=${rb.querySelector("#kbrt").value}&q=${encodeURIComponent(rb.querySelector("#kbrq").value)}`);
      if (!tset) { rb.querySelector("#kbrt").innerHTML += Object.entries(d.turlar).map(([k, v]) => `<option value="${k}">${esc(t(v))}</option>`).join(""); tset = true; }
      rb.querySelector("#kbrl").innerHTML = d.resurslar.length ? d.resurslar.map(r => `<div class="kb-res"><div class="ic">${RIC[r.tur] || "📁"}</div>
          <div><h4>${esc(r.nomi)}</h4><div class="m">${esc(t(r.tur_nomi))}${r.fan ? " · " + esc(r.fan) : ""}${r.kurs ? " · " + r.kurs + "-" + t("kurs") : ""} · ${esc(r.egasi || "")}${r.kafedra ? " · " + esc(r.kafedra) : ""} · ${fdate(r.created_at)}${r.korinish === "hamma" ? " · 🌐" : ""}</div>
            ${r.tavsif ? `<div class="m">${esc(r.tavsif)}</div>` : ""}</div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end">${r.bor_fayl ? `<a class="btn small" href="/api/kutubxona/resurs/${r.id}/fayl" target="_blank" rel="noopener">⬇ ${size(r.fayl_hajm)}</a>` : ""}${r.havola ? `<a class="btn ghost small" href="${esc(r.havola)}" target="_blank" rel="noopener">🔗</a>` : ""}
            <span class="kb-mini" title="${t("Yuklab olingan")}">⬇${r.yuklab}</span>${r.meniki || ST.me.role === "admin" ? `<button class="btn ghost small" data-del="${r.id}">🗑</button>` : ""}</div></div>`).join("")
        : `<div class="card">${empty("🗂", sub === "mening" ? t("Siz hali resurs yuklamagansiz") : t("Kafedrada hali resurs yo‘q – birinchi bo‘lib ulashing!"))}</div>`;
      rb.querySelectorAll("[data-del]").forEach(b => b.onclick = () => confirmBox(t("Resursni o‘chirish"), t("Fayl butunlay o‘chiriladi."), t("O‘chirish"), async () => { await api(`/api/kutubxona/resurs/${b.dataset.del}`, { method: "DELETE" }); load(); }));
    };
    rb.querySelector("#kbrq").oninput = debounce(load, 300); rb.querySelector("#kbrt").onchange = load;
    await load();
  }

  async function staffView(c, me) {
    const lead = ST.me.role === "rahbariyat";
    c.classList.add("kb-tch");
    const tab = qp().get("t") || (lead ? "stat" : "resurs");
    c.innerHTML = `<div class="kb-hero ${lead ? "lib" : "tch"}"><h2>${lead ? t("Kutubxona") : t("Resurslar kutubxonasi")}</h2><p>${lead ? t("Kutubxona faoliyati statistikasi va o‘qituvchilar resurslari (faqat ko‘rish).") : t("Dars ishlanmalari, taqdimotlar va uslubiy materiallarni kafedra ichida ulashing.")}</p></div>
      ${tabs((lead ? [["stat", "📊", t("Statistika")], ["ijara", "📄", t("Shartnomalar")]] : []).concat([["resurs", "🗂", t("Resurslar")], ["elektron", "📱", t("Elektron kutubxona")], ["havola", "🔗", t("Havolalar")]]), tab)}<div id="kbb"></div>`;
    c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { setQ({ t: b.dataset.tab, r: null, s: null }); staffView(c, me); });
    const box = c.querySelector("#kbb");
    if (tab === "resurs") return resources(box, me);
    if (tab === "stat") {
      const S = await api("/api/kutubxona/statistika");
      dashboard(box, S, () => { }); box.querySelectorAll("button").forEach(b => { if (b.dataset.f || b.id === "kbrem" || b.id === "kbgoreq") b.remove(); }); box.querySelectorAll("[data-go]").forEach(b => b.removeAttribute("data-go"));
      box.querySelectorAll("tr[data-id]").forEach(r => { r.classList.remove("click"); r.onclick = null; });
      return;
    }
    if (tab === "ijara") {
      const L = (await api("/api/kutubxona/ijaralar?holat=")).ijaralar;
      box.innerHTML = `<div class="card"><div class="kb-bar"><span class="grow kb-mini">${t("Jami")}: ${L.length}</span><a class="btn ghost small" href="/api/kutubxona/ijaralar.xlsx?base=${encodeURIComponent(location.origin + location.pathname)}">⬇ Excel</a></div>${loanRows(L, () => { })}</div>`;
      box.querySelectorAll("tr[data-id]").forEach(r => r.classList.remove("click"));
      return;
    }
    return catalogView(box, tab, false);
  }

  /* ============================================================ sahifa */
  PAGES[K] = async c => {
    addCss();
    const r = ST.me.role;
    if (r === "talaba") return student(c);
    const me = await api("/api/kutubxona/men");
    sessionStorage.setItem(ck(), JSON.stringify({ kutubxonachi: me.kutubxonachi, faqat: me.faqat }));
    if (me.kutubxonachi) return librarian(c, me);
    return staffView(c, me);
  };
  /* talaba ish stolida: tasdiqlash kerak bo‘lgan shartnoma va kechikish eslatmasi */
  setTimeout(() => {
    for (const home of ["ishstol", "kabinet"]) {
      const f = PAGES[home]; if (typeof f !== "function" || f.__kb) continue;
      PAGES[home] = async function (c) {
        const res = await f.apply(this, arguments);
        try {
          if (ST.me && ST.me.role === "talaba" && c) {
            const d = await api("/api/kutubxona/mening");
            const n = d.ijaralar.filter(i => i.holat === "tasdiqlash").length, k = d.ijaralar.filter(i => i.holat === "faol" && i.kechikkan).length;
            const soon = d.ijaralar.filter(i => i.holat === "faol" && !i.kechikkan && i.qoldi <= 3);
            const html = (n ? `<div class="kt-alert hot" style="border-radius:14px;padding:10px 14px;margin-bottom:10px;background:#fff7ed;border:1px solid #fdba74;color:#9a3412;font-weight:600">📚 ${t("Kutubxona: {0} ta shartnomani tasdiqlashingiz kerak", n)}</div>` : "")
              + (k ? `<div style="border-radius:14px;padding:10px 14px;margin-bottom:10px;background:#fff1f2;border:1px solid #fda4af;color:#9f1239;font-weight:600">📚 ${t("Kutubxona: {0} ta kitobni qaytarish muddati o‘tgan", k)}</div>` : "")
              + soon.map(i => `<div style="border-radius:14px;padding:10px 14px;margin-bottom:10px;background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;font-weight:600">📚 ${t("«{0}» kitobini {1} gacha topshiring", esc(i.kitob.nomi || ""), dd(i.qaytarish))}</div>`).join("");
            if (html) { const a = document.createElement("a"); a.href = "#/kutubxona?t=ijara"; a.style.textDecoration = "none"; a.innerHTML = html; c.prepend(a); }
          }
        } catch (e) { }
        return res;
      };
      PAGES[home].__kb = 1;
    }
  }, 0);
})();
