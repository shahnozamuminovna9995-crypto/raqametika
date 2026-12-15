/* Registrator ofisi va akademik qarzdorlik moduli.
   Talaba: «Mening kalendarim» (darslar, imtihonlar, davomat, baholar, fan kesimida qarzlar, qayta o‘zlashtirish – audio javob bilan)
           va «Ma’lumotnoma» (onlayn buyurtma, holat Telegram botga boradi).
   O‘qituvchi: «Jurnal va qayta topshirish» (davomat/baho, so‘rovlar, topshiriq berish, audio tinglab baholash).
   Rahbariyat (registrator ofisi, dekanlar – faqat o‘z fakulteti) va super admin: «Registrator ofisi». */
"use strict";
(function () {
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    const add = (r, items) => {
      if (!M[r]) return;
      const g = M[r][0][1];
      for (const it of items.reverse()) if (!g.some(x => x[0] === it[0])) g.splice(Math.min(g.length, 1), 0, it);
    };
    add("talaba", [["akkalendar", "📅", t("Mening kalendarim")], ["malumotnoma", "📄", t("Ma’lumotnoma")]]);
    add("oqituvchi", [["akjurnal", "📒", t("Jurnal va qayta topshirish")]]);
    add("rahbariyat", [["registrator", "🏛", t("Registrator ofisi")]]);
    add("admin", [["registrator", "🏛", t("Registrator ofisi")]]);
    return M;
  };

  const CSS = `
.ak-hero{border-radius:22px;padding:20px 24px;color:#fff;margin-bottom:16px;position:relative;overflow:hidden;background:linear-gradient(125deg,#4338ca 0%,#6366f1 55%,#a5b4fc 100%)}
.ak-hero.g{background:linear-gradient(125deg,#047857 0%,#10b981 55%,#6ee7b7 100%)}.ak-hero.v{background:linear-gradient(125deg,#6d28d9 0%,#8b5cf6 55%,#c4b5fd 100%)}
.ak-hero.b{background:linear-gradient(125deg,#1e3a8a 0%,#2563eb 55%,#60a5fa 100%)}
.ak-hero h2{margin:0 0 4px;font-size:22px;font-weight:800}.ak-hero p{margin:0;opacity:.95}
.ak-hero:after{content:attr(data-ic);position:absolute;right:18px;top:0;font-size:92px;opacity:.17}
.ak-chip{display:inline-block;border-radius:99px;padding:3px 11px;font-size:12px;font-weight:700;background:rgba(255,255,255,.22);margin:8px 6px 0 0}
.ak-kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}
.ak-k{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:12px 14px;cursor:default}
.ak-k.click{cursor:pointer}.ak-k.click:hover{border-color:#6366f1}
.ak-k .l{font-size:12px;color:var(--ink2)}.ak-k .v{font-size:24px;font-weight:800;margin-top:2px}
.ak-k.red .v{color:#e11d48}.ak-k.green .v{color:#059669}.ak-k.amber .v{color:#d97706}.ak-k.blue .v{color:#2563eb}
.ak-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}
.ak-tabs button{border:1px solid var(--line);background:var(--surface);border-radius:99px;padding:8px 15px;cursor:pointer;font:inherit;color:var(--ink)}
.ak-tabs button.on{background:#4f46e5;color:#fff;border-color:#4f46e5}
.ak-tabs .n{display:inline-block;min-width:18px;border-radius:99px;background:#e11d48;color:#fff;font-size:11px;font-weight:700;padding:1px 5px;margin-left:5px}
.ak-tbl{width:100%;border-collapse:collapse;font-size:14px}.ak-tbl td,.ak-tbl th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.ak-tbl th{font-size:12px;color:var(--ink2);font-weight:600}.ak-tbl tr.click{cursor:pointer}.ak-tbl tr.click:hover{background:rgba(99,102,241,.07)}
.ak-st{display:inline-block;border-radius:99px;padding:2px 10px;font-size:12px;font-weight:700;white-space:nowrap;background:#e0e7ff;color:#3730a3}
.ak-st.yangi{background:#fef3c7;color:#92400e}.ak-st.qabul,.ak-st.topshiriq{background:#e0f2fe;color:#075985}.ak-st.tayyorlanmoqda,.ak-st.topshirildi{background:#ede9fe;color:#5b21b6}
.ak-st.tayyor,.ak-st.baholandi,.ak-st.topshirdi,.ak-st.yopildi{background:#dcfce7;color:#166534}.ak-st.berildi{background:#d1fae5;color:#065f46}
.ak-st.rad,.ak-st.otmadi,.ak-st.late{background:#ffe4e6;color:#9f1239}.ak-st.bekor{background:#f1f5f9;color:#64748b}.ak-st.qaytarildi{background:#ffedd5;color:#9a3412}.ak-st.ochiq{background:#fef3c7;color:#92400e}
.ak-cal{display:grid;grid-template-columns:repeat(7,1fr);gap:6px}
.ak-cal .h{font-size:12px;color:var(--ink2);text-align:center;font-weight:700;padding:4px 0}
.ak-day{min-height:92px;border:1px solid var(--line);border-radius:12px;padding:6px;background:var(--surface);cursor:pointer;display:flex;flex-direction:column;gap:3px;overflow:hidden}
.ak-day:hover{border-color:#6366f1}.ak-day.out{opacity:.35;cursor:default}.ak-day.today{border:2px solid #4f46e5}.ak-day.debt{background:linear-gradient(180deg,#fff1f2,var(--surface))}
.ak-day .d{font-weight:800;font-size:13px}.ak-day.sun .d{color:#e11d48}
.ak-ev{font-size:11px;border-radius:6px;padding:1px 5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;background:#eef2ff;color:#3730a3}
.ak-ev.j{background:#dcfce7;color:#166534}.ak-ev.nb{background:#ffe4e6;color:#9f1239;font-weight:700}.ak-ev.ex{background:#f3e8ff;color:#6b21a8;font-weight:700}
.ak-ev.qm{background:#ffedd5;color:#9a3412;font-weight:700}.ak-ev.tp{background:#fef9c3;color:#854d0e}
.ak-legend{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;margin:10px 0}.ak-legend span{display:inline-flex;align-items:center;gap:4px}
.ak-legend i{width:12px;height:12px;border-radius:4px;display:inline-block}
.ak-subj{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}
.ak-sc{border:1px solid var(--line);border-radius:18px;padding:14px 16px;background:var(--surface)}
.ak-sc h4{margin:0 0 8px;font-size:16px}.ak-sc .m{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--ink2)}.ak-sc .m b{color:var(--ink);font-size:18px;display:block}
.ak-bar{height:8px;border-radius:99px;background:#e5e7eb;overflow:hidden;margin:8px 0}.ak-bar i{display:block;height:100%;border-radius:99px;background:#10b981}
.ak-kinds{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.ak-kinds span{font-size:12px;border-radius:8px;padding:3px 8px;background:#f1f5f9}
.ak-kinds span.bad{background:#ffe4e6;color:#9f1239;font-weight:700}
.ak-debt{display:flex;justify-content:space-between;gap:8px;align-items:center;border-top:1px dashed var(--line);padding:8px 0;font-size:13px}
.ak-card{border:1px solid var(--line);border-radius:16px;padding:12px 14px;margin-bottom:10px;background:var(--surface)}
.ak-card .top{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:center}
.ak-steps{display:flex;gap:4px;margin:10px 0 4px}.ak-steps div{flex:1;text-align:center;font-size:11px;color:var(--ink2)}
.ak-steps div i{display:block;height:6px;border-radius:99px;background:#e5e7eb;margin-bottom:4px}.ak-steps div.on i{background:#4f46e5}.ak-steps div.on{color:var(--ink);font-weight:700}
.ak-types{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px;margin-bottom:12px}
.ak-types label{border:2px solid var(--line);border-radius:14px;padding:10px 12px;cursor:pointer;display:flex;gap:8px;align-items:flex-start;font-size:13.5px}
.ak-types label.on{border-color:#4f46e5;background:rgba(79,70,229,.06)}.ak-types input{margin-top:3px}
.ak-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.ak-form label{font-size:12.5px;color:var(--ink2);font-weight:600;display:block;margin-bottom:4px}.ak-form input,.ak-form select,.ak-form textarea{width:100%}
.ak-q{border:1px solid var(--line);border-radius:16px;padding:14px;margin-bottom:12px;background:var(--surface)}
.ak-q .qn{font-size:12px;color:var(--ink2);font-weight:700}.ak-q .qt{font-size:16px;font-weight:600;margin:4px 0 10px;white-space:pre-wrap}
.ak-rec{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.ak-mic{width:58px;height:58px;border-radius:50%;border:0;background:#e11d48;color:#fff;font-size:24px;cursor:pointer;box-shadow:0 6px 16px rgba(225,29,72,.35)}
.ak-mic.on{animation:akp 1.2s infinite;background:#be123c}.ak-mic:disabled{opacity:.5}
@keyframes akp{0%{box-shadow:0 0 0 0 rgba(225,29,72,.55)}70%{box-shadow:0 0 0 16px rgba(225,29,72,0)}100%{box-shadow:0 0 0 0 rgba(225,29,72,0)}}
.ak-time{font-variant-numeric:tabular-nums;font-weight:800;font-size:18px}
.ak-timer{position:sticky;top:0;z-index:5;background:#1e1b4b;color:#fff;border-radius:14px;padding:10px 14px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center}
.ak-timer.low{background:#be123c}
.ak-opt{display:flex;gap:8px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:8px 10px;margin:5px 0;cursor:pointer}
.ak-opt.ok{border-color:#10b981;background:#ecfdf5}.ak-opt.no{border-color:#f43f5e;background:#fff1f2}
.ak-grade{display:flex;gap:8px;flex-wrap:wrap}.ak-grade button{width:52px;height:52px;border-radius:14px;border:2px solid var(--line);background:var(--surface);font-size:20px;font-weight:800;cursor:pointer}
.ak-grade button.on{border-color:#4f46e5;background:#4f46e5;color:#fff}
.ak-grid{overflow-x:auto}.ak-grid table{border-collapse:collapse;font-size:13px}.ak-grid td,.ak-grid th{border:1px solid var(--line);padding:5px 6px;text-align:center;min-width:44px}
.ak-grid th{font-size:11px;cursor:pointer;background:var(--surface)}.ak-grid th:hover{background:rgba(99,102,241,.08)}.ak-grid td.n{text-align:left;white-space:nowrap;min-width:180px;position:sticky;left:0;background:var(--surface)}
.ak-grid .nb{color:#e11d48;font-weight:800}.ak-grid .sb{color:#d97706;font-weight:700}.ak-grid .q{color:#4f46e5;font-weight:800}.ak-grid .b2{color:#e11d48;font-weight:800}
.ak-mark{display:grid;grid-template-columns:1fr auto auto;gap:8px;align-items:center;border-bottom:1px solid var(--line);padding:7px 0}
.ak-seg{display:inline-flex;border:1px solid var(--line);border-radius:10px;overflow:hidden}.ak-seg button{border:0;background:var(--surface);padding:6px 9px;cursor:pointer;font:inherit;font-size:12.5px;color:var(--ink)}
.ak-seg button.on{background:#4f46e5;color:#fff}.ak-seg button.on.r{background:#e11d48}.ak-seg button.on.y{background:#d97706}
.ak-note{background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;border-radius:14px;padding:10px 14px;margin-bottom:12px;font-size:13.5px}
.ak-note.warn{background:#fff7ed;border-color:#fdba74;color:#9a3412}.ak-note.bad{background:#fff1f2;border-color:#fda4af;color:#9f1239}
.ak-stars button{border:0;background:none;font-size:26px;cursor:pointer;color:#d1d5db;padding:0 2px}.ak-stars button.on{color:#f59e0b}
.ak-sv{border:1px dashed var(--line);border-radius:12px;padding:10px;margin-bottom:8px}
.ak-big .modal{width:min(820px,96vw)}
.ak-mini{font-size:12px;color:var(--ink2)}
.ak-bars{display:flex;flex-direction:column;gap:6px}.ak-bars div{display:grid;grid-template-columns:160px 1fr 40px;gap:8px;align-items:center;font-size:13px}
.ak-bars i{display:block;height:12px;border-radius:99px;background:linear-gradient(90deg,#6366f1,#a5b4fc)}
@media(max-width:700px){.ak-hero:after{font-size:56px;opacity:.12}.ak-day{min-height:64px}.ak-ev{font-size:9.5px;padding:0 3px}.ak-cal{gap:3px}.ak-hero h2{font-size:19px}.ak-bars div{grid-template-columns:110px 1fr 34px}}`;
  const addCss = () => { if (!document.getElementById("ak-css")) { const s = document.createElement("style"); s.id = "ak-css"; s.textContent = CSS; document.head.appendChild(s); } };
  const dd = s => s ? String(s).slice(0, 10).split("-").reverse().join(".") : "—";
  const st = (k, label) => `<span class="ak-st ${esc(k)}">${esc(label || k)}</span>`;
  const KIND = () => ({ maruza: t("Ma’ruza"), amaliy: t("Amaliy"), seminar: t("Seminar"), laboratoriya: t("Laboratoriya"), mustaqil: t("Mustaqil ta’lim") });
  const DV = () => ({ bor: t("Bor"), yoq: t("Yo‘q (NB)"), sababli: t("Sababli"), kech: t("Kechikdi") });
  const QH = () => ({ yangi: t("So‘rov yuborildi"), topshiriq: t("Topshiriq berildi"), topshirildi: t("Tekshirilmoqda"), baholandi: t("Baholandi"), qaytarildi: t("Qayta bajarish"), rad: t("Rad etildi"), bekor: t("Bekor qilindi") });
  const MH = () => ({ yangi: t("Yangi"), qabul: t("Qabul qilindi"), tayyorlanmoqda: t("Tayyorlanmoqda"), tayyor: t("Tayyor"), berildi: t("Berildi"), rad: t("Rad etildi"), bekor: t("Bekor qilindi") });
  const kk = (l, v, cls, data) => `<div class="ak-k ${cls || ""}" ${data || ""}><div class="l">${l}</div><div class="v">${v}</div></div>`;
  const dlBlob = (blob, name) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); };
  const bigModal = (html, fn) => { const bg = modal(html, fn); bg.classList.add("ak-big"); return bg; };
  const tabs = (box, list, cur, on) => {
    box.innerHTML = list.map(([k, l, n]) => `<button data-t="${k}" class="${k === cur ? "on" : ""}">${l}${n ? `<span class="n">${n}</span>` : ""}</button>`).join("");
    box.querySelectorAll("button").forEach(b => b.onclick = () => { box.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); on(b.dataset.t); });
  };
  const fmtSec = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
  const todayIso = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };

  /* QR matritsasidan SVG */
  const qrSvg = (m, size = 120) => {
    if (!m) return ""; const n = m.length, q = size / (n + 8); let p = "";
    m.forEach((row, y) => row.forEach((v, x) => { if (v) p += `M${((x + 4) * q).toFixed(2)} ${((y + 4) * q).toFixed(2)}h${q.toFixed(2)}v${q.toFixed(2)}h-${q.toFixed(2)}z`; }));
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><rect width="100%" height="100%" fill="#fff"/><path d="${p}" fill="#000"/></svg>`;
  };
  function printDoc(d) {
    const w = window.open("", "_blank");
    if (!w) { toast(t("Brauzer yangi oynani to‘sdi – ruxsat bering"), "bad"); return; }
    const copies = Math.max(1, d.nusxa || 1);
    const page = `<div class="pg"><div class="hd"><b>${esc(d.muassasa || "")}</b><br>${esc(d.fakultet || "")} ${t("fakulteti")}</div>
      <h1>${t("MA’LUMOTNOMA")}</h1><div class="no">№ ${esc(d.no)} &nbsp;·&nbsp; ${esc(d.sana)}</div><div class="tp">${esc(d.turi)}</div>
      <div class="tx">${esc(d.matn).replace(/\n/g, "<br>")}</div>
      <div class="sg"><span>${esc(d.imzo)}</span><span>______________</span></div><div class="mp">${t("M.O‘.")}</div>
      ${d.qr ? `<div class="qr">${qrSvg(d.qr.matrix, 110)}<div>${t("Hujjat haqiqiyligini tekshirish uchun QR kodni skanerlang.")}<br>${t("Kod")}: <b>${esc(d.qr.code)}</b></div></div>` : ""}</div>`;
    w.document.write(`<!doctype html><html><head><meta charset="utf-8"><title>${esc(d.no)}</title><style>
      body{font-family:"Times New Roman",serif;margin:0;color:#000}.pg{width:180mm;min-height:250mm;margin:10mm auto;page-break-after:always;position:relative}
      .hd{text-align:center;font-size:15px;line-height:1.5;border-bottom:2px solid #000;padding-bottom:8px}h1{text-align:center;letter-spacing:4px;margin:28px 0 6px;font-size:24px}
      .no{text-align:center;font-size:14px}.tp{text-align:center;font-style:italic;margin:4px 0 26px}.tx{font-size:16px;line-height:1.8;text-align:justify;text-indent:12mm}
      .sg{display:flex;justify-content:space-between;margin-top:60px;font-size:16px;font-weight:bold}.mp{margin-top:10px;font-size:14px}
      .qr{display:flex;gap:12px;align-items:center;font-size:11px;position:absolute;bottom:0;left:0}@media print{.pg{margin:0 auto}}</style></head>
      <body>${Array(copies).fill(page).join("")}</body></html>`);
    w.document.close(); setTimeout(() => { try { w.focus(); w.print(); } catch (e) { } }, 400);
  }

  /* ================================================================ AUDIO YOZUVCHI */
  function recorder(el, opts) {
    // opts: {upload: async (blob, sec) => {id}, existing: {id, sekund}, max: 300}
    const max = opts.max || 300;
    let rec = null, chunks = [], t0 = 0, tick = null, stream = null;
    const render = (a, msg) => {
      el.innerHTML = `<div class="ak-rec"><button class="ak-mic" type="button" title="${t("Yozishni boshlash")}">🎙</button>
        <div><div class="ak-time">0:00</div><div class="ak-mini">${msg || (a ? t("Javob yozib olindi ({0}). Qayta yozish uchun mikrofonni bosing.", fmtSec(a.sekund || 0)) : t("Mikrofonni bosing va javobingizni ovoz chiqarib ayting (5 daqiqagacha)."))}</div></div>
        ${a ? `<audio controls preload="none" src="/api/akademik/audio/${a.id}?v=${Date.now()}"></audio>` : ""}</div>`;
      el.querySelector(".ak-mic").onclick = toggle;
    };
    const stopAll = () => { clearInterval(tick); if (stream) stream.getTracks().forEach(x => x.stop()); stream = null; };
    async function toggle() {
      const btn = el.querySelector(".ak-mic");
      if (rec && rec.state === "recording") { rec.stop(); return; }
      if (!navigator.mediaDevices || !window.MediaRecorder) { toast(t("Brauzeringiz audio yozishni qo‘llamaydi. Chrome yoki Safari’ning yangi versiyasidan foydalaning."), "bad"); return; }
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
      catch (e) { toast(t("Mikrofonga ruxsat berilmadi. Brauzer sozlamalarida mikrofonni yoqing."), "bad"); return; }
      const mt = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"].find(x => MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(x)) || "";
      rec = new MediaRecorder(stream, mt ? { mimeType: mt, audioBitsPerSecond: 48000 } : undefined); chunks = [];
      rec.ondataavailable = e => e.data && e.data.size && chunks.push(e.data);
      rec.onstop = async () => {
        const sec = (Date.now() - t0) / 1000; stopAll();
        const blob = new Blob(chunks, { type: (rec.mimeType || "audio/webm").split(";")[0] });
        render(null, t("Yuklanmoqda…"));
        try { const r = await opts.upload(blob, sec); render({ id: r.id, sekund: r.sekund }); opts.onDone && opts.onDone(r); }
        catch (e) { toast(e.message, "bad"); render(opts.existing); }
      };
      rec.start(1000); t0 = Date.now(); btn.classList.add("on"); btn.textContent = "■";
      el.querySelector(".ak-mini").textContent = t("Yozilmoqda… To‘xtatish uchun yana bosing.");
      tick = setInterval(() => { const s = (Date.now() - t0) / 1000; const tm = el.querySelector(".ak-time"); if (tm) tm.textContent = fmtSec(s); if (s >= max) rec.stop(); }, 250);
    }
    render(opts.existing);
    return { stop: () => { if (rec && rec.state === "recording") rec.stop(); stopAll(); } };
  }

  /* ================================================================ TALABA: KALENDAR */
  let CAL_MONTH = null;
  async function studentCal(c) {
    const d = await api("/api/akademik/talaba" + (CAL_MONTH ? "?oy=" + CAL_MONTH : ""));
    let myq = { items: [] }; try { myq = await api("/api/akademik/qayta/mening"); } catch (e) { }
    const active = myq.items.filter(q => ["topshiriq", "qaytarildi"].includes(q.holat)).length;
    const openDebts = d.qarzlar.filter(q => !q.qayta).length;
    const rq = d.rasmiy_qarzlar.filter(q => q.holat === "ochiq");
    const allB = d.fanlar.flatMap(f => f.baholar);
    const avg = allB.length ? (allB.reduce((a, b) => a + b, 0) / allB.length).toFixed(2) : "—";
    const att = d.fanlar.reduce((a, f) => [a[0] + f.bor, a[1] + f.darslar], [0, 0]);
    c.innerHTML = `<div class="ak-hero g" data-ic="📅"><h2>${esc(d.talaba.fio || "")}</h2><p>${esc([d.talaba.guruh, d.talaba.yonalish, d.talaba.kurs ? d.talaba.kurs + "-" + t("kurs") : ""].filter(Boolean).join(" · "))}</p>
      <span class="ak-chip">⭐ ${t("O‘rtacha baho")}: ${avg}</span><span class="ak-chip">✅ ${t("Davomat")}: ${att[1] ? Math.round(100 * att[0] / att[1]) + "%" : "—"}</span>
      <span class="ak-chip">⚠ ${t("Joriy qarzlar")}: ${d.qarzlar.length}</span>${rq.length ? `<span class="ak-chip">📘 ${t("Akademik qarzlar")}: ${rq.length}</span>` : ""}</div>
      ${active ? `<div class="ak-note warn">📚 ${t("Sizga {0} ta qayta o‘zlashtirish topshirig‘i berilgan. «Qayta topshirish» bo‘limida bajaring.", active)}</div>` : ""}
      ${openDebts ? `<div class="ak-note bad">⚠ ${t("{0} ta mashg‘ulotdan baho olmagansiz. O‘qituvchini izlash shart emas – «Fanlar» bo‘limida qarz yonidagi «Qayta topshirish» tugmasini bosing.", openDebts)}</div>` : ""}
      <div class="ak-tabs" id="akt"></div><div id="akb"></div>`;
    const box = c.querySelector("#akb");
    const show = k => k === "cal" ? calTab(box, d) : k === "fan" ? fanTab(box, d, c) : k === "qayta" ? myReqTab(box, myq, c) : debtTab(box, d);
    const start = location.hash.includes("tab=qayta") ? "qayta" : "cal";
    tabs(c.querySelector("#akt"), [["cal", "📅 " + t("Kalendar")], ["fan", "📚 " + t("Fanlar"), openDebts || ""], ["qayta", "🔁 " + t("Qayta topshirish"), active || ""], ["qarz", "📘 " + t("Akademik qarzlar"), rq.length || ""]], start, show);
    show(start);
  }
  function calTab(box, d) {
    const [y, m] = d.oy.split("-").map(Number);
    const first = new Date(y, m - 1, 1), days = new Date(y, m, 0).getDate(), lead = (first.getDay() + 6) % 7;
    const WD = [t("Du"), t("Se"), t("Ch"), t("Pa"), t("Ju"), t("Sh"), t("Ya")];
    const MN = [t("Yanvar"), t("Fevral"), t("Mart"), t("Aprel"), t("May"), t("Iyun"), t("Iyul"), t("Avgust"), t("Sentabr"), t("Oktabr"), t("Noyabr"), t("Dekabr")];
    let cells = WD.map(w => `<div class="h">${w}</div>`).join("");
    for (let i = 0; i < lead; i++) cells += `<div class="ak-day out"></div>`;
    for (let i = 1; i <= days; i++) {
      const iso = `${d.oy}-${String(i).padStart(2, "0")}`, ev = d.kunlar[iso] || [], dow = (lead + i - 1) % 7;
      const jr = ev.filter(e => e.t === "jurnal"), debt = jr.some(e => e.qarz);
      const chips = [];
      ev.filter(e => e.t === "imtihon").forEach(e => chips.push(`<div class="ak-ev ex">📝 ${esc(e.subject || "")}</div>`));
      ev.filter(e => e.t === "qarz_muddat" || e.t === "qarz_imtihon").forEach(e => chips.push(`<div class="ak-ev qm">⏰ ${esc(e.subject)}</div>`));
      ev.filter(e => e.t === "topshiriq").forEach(e => chips.push(`<div class="ak-ev tp">🔁 ${esc(e.subject)}</div>`));
      jr.forEach(e => chips.push(`<div class="ak-ev ${e.davomat === "yoq" || e.qarz ? "nb" : "j"}">${e.davomat === "yoq" ? "NB" : e.baho != null ? e.baho : e.qarz ? "!" : "✓"} ${esc(e.subject)}</div>`));
      const lessons = ev.filter(e => e.t === "dars");
      if (lessons.length && !jr.length) chips.push(`<div class="ak-ev">${lessons.length} ${t("dars")}</div>`);
      cells += `<div class="ak-day ${iso === d.bugun ? "today" : ""} ${debt ? "debt" : ""} ${dow === 6 ? "sun" : ""}" data-d="${iso}"><div class="d">${i}</div>${chips.slice(0, 4).join("")}${chips.length > 4 ? `<div class="ak-mini">+${chips.length - 4}</div>` : ""}</div>`;
    }
    box.innerHTML = `<div class="card"><div class="row" style="margin-bottom:10px"><button class="btn ghost small" id="akp">‹</button><h3 style="margin:0;min-width:150px;text-align:center">${MN[m - 1]} ${y}</h3>
      <button class="btn ghost small" id="akn">›</button><button class="btn ghost small" id="akto">${t("Bugun")}</button></div>
      <div class="ak-cal">${cells}</div>
      <div class="ak-legend"><span><i style="background:#eef2ff"></i>${t("Dars jadvali")}</span><span><i style="background:#dcfce7"></i>${t("Baho / qatnashdi")}</span>
      <span><i style="background:#ffe4e6"></i>${t("NB yoki baho yo‘q (qarz)")}</span><span><i style="background:#f3e8ff"></i>${t("Imtihon")}</span>
      <span><i style="background:#ffedd5"></i>${t("Qayta topshirish muddati")}</span><span><i style="background:#fef9c3"></i>${t("Topshiriq muddati")}</span></div></div>`;
    const go = k => { const dt = new Date(y, m - 1 + k, 1); CAL_MONTH = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}`; PAGES.akkalendar($("#c")); };
    box.querySelector("#akp").onclick = () => go(-1); box.querySelector("#akn").onclick = () => go(1);
    box.querySelector("#akto").onclick = () => { CAL_MONTH = null; PAGES.akkalendar($("#c")); };
    box.querySelectorAll(".ak-day[data-d]").forEach(x => x.onclick = () => dayModal(x.dataset.d, d));
  }
  function dayModal(iso, d) {
    const ev = d.kunlar[iso] || [];
    const row = e => {
      if (e.t === "dars") return `<tr><td>${e.pair || ""}</td><td>${esc(e.time || "")}</td><td><b>${esc(e.subject)}</b> <span class="ak-mini">${esc(e.kind || "")}</span></td><td>${esc(e.room || "")}</td></tr>`;
      if (e.t === "jurnal") {
        const debt = d.qarzlar.find(q => q.dars_id === e.dars_id);
        return `<tr><td colspan="2">${KIND()[e.kind] || e.kind}</td><td><b>${esc(e.subject)}</b>${e.mavzu ? `<div class="ak-mini">${esc(e.mavzu)}</div>` : ""}</td>
          <td>${e.davomat ? `<span class="ak-st ${e.davomat === "yoq" ? "rad" : "tayyor"}">${DV()[e.davomat] || e.davomat}</span>` : ""} ${e.baho != null ? `<b>${e.baho}</b>${e.qayta ? ` <span class="ak-mini">(${t("qayta")})</span>` : ""}` : ""}
          ${debt && !debt.qayta ? `<button class="btn small" data-req="${e.dars_id}">🔁 ${t("Qayta topshirish")}</button>` : debt && debt.qayta ? st(debt.qayta.holat, QH()[debt.qayta.holat]) : ""}</td></tr>`;
      }
      const lab = { imtihon: "📝 " + t("Imtihon"), qarz_muddat: "⏰ " + t("Qayta topshirish muddati"), qarz_imtihon: "📘 " + t("Qayta topshirish imtihoni"), topshiriq: "🔁 " + t("Topshiriq muddati") }[e.t];
      return `<tr><td colspan="2">${lab}</td><td><b>${esc(e.subject || "")}</b></td><td>${esc(e.time || "")} ${esc(e.room || "")}</td></tr>`;
    };
    modal(`<h3>${dd(iso)}</h3>${ev.length ? `<table class="ak-tbl">${ev.map(row).join("")}</table>` : `<p class="muted">${t("Bu kunda ma’lumot yo‘q.")}</p>`}
      <div class="row" style="margin-top:12px"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      bg.querySelectorAll("[data-req]").forEach(b => b.onclick = () => { bg.remove(); reqModal(d.qarzlar.find(q => q.dars_id === +b.dataset.req)); });
    });
  }
  function fanTab(box, d, c) {
    if (!d.fanlar.length) { box.innerHTML = `<div class="card"><p class="muted">${t("O‘qituvchilar jurnalga hali davomat va baho kiritmagan.")}</p>${d.jadval.length ? `<p>${t("Dars jadvalingizdagi fanlar")}: ${[...new Set(d.jadval.map(x => x.subject))].map(esc).join(", ")}</p>` : ""}</div>`; return; }
    box.innerHTML = `<div class="ak-subj">${d.fanlar.map(f => {
      const debts = d.qarzlar.filter(q => q.subject === f.subject);
      return `<div class="ak-sc"><h4>${esc(f.subject)}</h4>
        <div class="m"><div><b>${f.ortacha ?? "—"}</b>${t("o‘rtacha baho")}</div><div><b>${f.davomat_foiz != null ? f.davomat_foiz + "%" : "—"}</b>${t("davomat")}</div><div><b>${f.yoq}</b>NB</div><div><b style="color:${f.qarzlar ? "#e11d48" : "#059669"}">${f.qarzlar}</b>${t("qarz")}</div></div>
        <div class="ak-bar"><i style="width:${f.davomat_foiz || 0}%"></i></div>
        <div class="ak-kinds">${Object.entries(f.turlar).filter(([, v]) => v.jami).map(([k, v]) => `<span class="${v.qarz ? "bad" : ""}">${KIND()[k]}: ${v.jami}${v.qarz ? " · " + v.qarz + " " + t("qarz") : ""}</span>`).join("")}</div>
        ${debts.map(q => `<div class="ak-debt"><div><b>${KIND()[q.kind]}</b> · ${dd(q.sana)}${q.mavzu ? `<div class="ak-mini">${esc(q.mavzu)}</div>` : ""}<div class="ak-mini">${q.davomat === "yoq" ? t("Darsda bo‘lmagan (NB)") : q.baho === 2 ? t("Baho: 2") : q.kind === "mustaqil" ? t("Topshirilmagan, muddat {0}", dd(q.muddat)) : t("Baho qo‘yilmagan")}</div></div>
          ${q.qayta ? st(q.qayta.holat, QH()[q.qayta.holat]) : `<button class="btn small" data-req="${q.dars_id}">🔁 ${t("Qayta topshirish")}</button>`}</div>`).join("")}
        ${f.baholar.length ? `<div class="ak-mini" style="margin-top:6px">${t("Baholar")}: ${f.baholar.join(", ")}</div>` : ""}</div>`;
    }).join("")}</div>`;
    box.querySelectorAll("[data-req]").forEach(b => b.onclick = () => reqModal(d.qarzlar.find(q => q.dars_id === +b.dataset.req)));
  }
  function reqModal(q) {
    if (!q) return;
    const mv = q.mavzular && q.mavzular.length ? q.mavzular : q.mavzu ? [q.mavzu] : [];
    modal(`<h3>🔁 ${t("Qayta o‘zlashtirish so‘rovi")}</h3>
      <div class="ak-note">${esc(q.subject)} · <b>${KIND()[q.kind]}</b> · ${dd(q.sana)}</div>
      <div class="field"><label>${q.kind === "mustaqil" ? t("Mustaqil ish mavzusi") : t("Qaysi mavzu bo‘yicha topshirasiz")}</label>
        ${mv.length ? `<select id="rqm">${mv.map(x => `<option>${esc(x)}</option>`).join("")}<option value="">${t("Boshqa mavzu (o‘zim yozaman)")}</option></select>` : ""}
        <input id="rqw" placeholder="${t("Mavzuni yozing")}" style="${mv.length ? "display:none;margin-top:6px" : ""}"></div>
      <div class="field"><label>${t("Tayyorligingiz")}</label><div class="ak-seg" id="rqt"><button data-v="tayyor" class="on">✅ ${t("Tayyorman")}</button><button data-v="muddat">⏳ ${t("Tayyorlanish uchun muddat kerak")}</button></div></div>
      <div class="field" id="rqdw" style="display:none"><label>${t("Qaysi sanagacha tayyorlanasiz")}</label><input type="date" id="rqd" min="${todayIso()}"></div>
      <div class="field"><label>${t("Izoh (ixtiyoriy)")}</label><textarea id="rqi" rows="2" placeholder="${t("Masalan: kasal bo‘lganim sababli darsda qatnasha olmadim")}"></textarea></div>
      <div class="err" id="rqe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="rqs">${t("O‘qituvchiga yuborish")}</button></div>`, bg => {
      let tay = "tayyor";
      const sel = bg.querySelector("#rqm"), w = bg.querySelector("#rqw");
      if (sel) sel.onchange = () => { w.style.display = sel.value ? "none" : "block"; };
      bg.querySelectorAll("#rqt button").forEach(b => b.onclick = () => { tay = b.dataset.v; bg.querySelectorAll("#rqt button").forEach(x => x.classList.toggle("on", x === b)); bg.querySelector("#rqdw").style.display = tay === "muddat" ? "" : "none"; });
      bg.querySelector("#rqs").onclick = async () => {
        const mavzu = sel && sel.value ? sel.value : w.value;
        if (tay === "muddat" && !bg.querySelector("#rqd").value) { bg.querySelector("#rqe").textContent = t("Sanani tanlang"); return; }
        try {
          await api("/api/akademik/qayta", { method: "POST", body: { dars_id: q.dars_id, mavzu, tayyorlik: tay, sorov_muddat: tay === "muddat" ? bg.querySelector("#rqd").value : null, izoh: bg.querySelector("#rqi").value } });
          bg.remove(); toast(t("So‘rov o‘qituvchiga yuborildi"), "ok"); PAGES.akkalendar($("#c"));
        } catch (e) { bg.querySelector("#rqe").textContent = e.message; }
      };
    });
  }
  function myReqTab(box, myq, c) {
    if (!myq.items.length) { box.innerHTML = `<div class="card"><p class="muted">${t("Hali qayta o‘zlashtirish so‘rovi yubormagansiz. Qarzlar «Fanlar» bo‘limida ko‘rinadi.")}</p></div>`; return; }
    const STEPS = ["yangi", "topshiriq", "topshirildi", "baholandi"];
    box.innerHTML = myq.items.map(q => {
      const si = STEPS.indexOf(q.holat === "qaytarildi" ? "topshiriq" : q.holat);
      return `<div class="ak-card"><div class="top"><div><b>${esc(q.dars.subject)}</b> · ${KIND()[q.dars.kind]} · ${dd(q.dars.sana)}<div class="ak-mini">${t("Mavzu")}: ${esc(q.mavzu || "")}${q.oqituvchi ? " · " + esc(q.oqituvchi) : ""}</div></div>${st(q.holat, QH()[q.holat])}</div>
      ${si >= 0 ? `<div class="ak-steps">${[t("So‘rov"), t("Topshiriq"), t("Tekshiruv"), t("Baho")].map((l, i) => `<div class="${i <= si ? "on" : ""}"><i></i>${l}</div>`).join("")}</div>` : ""}
      ${q.oqituvchi_izoh ? `<div class="ak-note ${q.holat === "rad" || q.holat === "qaytarildi" ? "warn" : ""}">💬 ${esc(q.oqituvchi_izoh)}</div>` : ""}
      <div class="row">${q.muddat && ["topshiriq", "qaytarildi"].includes(q.holat) ? `<span class="ak-mini">⏰ ${t("Bajarish muddati")}: <b>${dd(q.muddat)}</b> · ${q.vaqt_daq} ${t("daqiqa")}</span>` : ""}
        ${q.baho != null ? `<span>${t("Baho")}: <b style="font-size:20px">${q.baho}</b></span>` : ""}<span class="spacer"></span>
        ${["topshiriq", "qaytarildi"].includes(q.holat) ? `<button class="btn" data-go="${q.id}">▶ ${q.boshlandi ? t("Davom etish") : t("Topshiriqni boshlash")}</button>` : ""}
        ${q.holat === "yangi" ? `<button class="btn ghost small" data-cancel="${q.id}">${t("Bekor qilish")}</button>` : ""}</div></div>`;
    }).join("");
    box.querySelectorAll("[data-go]").forEach(b => b.onclick = () => doTask(+b.dataset.go, c));
    box.querySelectorAll("[data-cancel]").forEach(b => b.onclick = () => confirmBox(t("So‘rovni bekor qilish"), t("So‘rov bekor qilinsinmi?"), t("Bekor qilish"), async () => { await api("/api/akademik/qayta/" + b.dataset.cancel, { method: "DELETE" }); PAGES.akkalendar(c); }));
  }
  async function doTask(qid, c) {
    let q = await api("/api/akademik/qayta/" + qid);
    if (!q.boshlandi) {
      const ok = await new Promise(res => modal(`<h3>▶ ${t("Topshiriqni boshlash")}</h3><p><b>${esc(q.dars.subject)}</b> – ${esc(q.mavzu || "")}</p>
        <div class="ak-note">${t("Savollar: {0} ta. Vaqt: {1} daqiqa. Boshlaganingizdan keyin vaqt to‘xtamaydi.", q.topshiriq.soni, q.vaqt_daq)}</div>
        <div class="ak-note warn">🎙 ${t("Og‘zaki savollarga mikrofon orqali javob berasiz. Matnni o‘qib bermang – o‘qituvchi buni sezadi va baho qo‘ymaydi. Mavzuni o‘zingiz tushungan holda, o‘z so‘zingiz bilan tushuntiring.")}</div>
        ${q.topshiriq.izoh ? `<p class="ak-mini">${esc(q.topshiriq.izoh)}</p>` : ""}
        <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Keyinroq")}</button><button class="btn" id="tgo">${t("Boshlash")}</button></div>`, bg => {
        bg.querySelector("#tgo").onclick = () => { bg.remove(); res(true); };
        bg.addEventListener("click", e => { if (e.target === bg || e.target.closest("[data-close]")) res(false); });
      }));
      if (!ok) return;
      try { q = await api(`/api/akademik/qayta/${qid}/boshlash`, { method: "POST" }); } catch (e) { toast(e.message, "bad"); return; }
    }
    const sv = q.topshiriq.savollar, ans = sv.map(() => ({ matn: "", tanlov: null }));
    const aud = {}; (q.audio || []).forEach(a => aud[a.idx] = a);
    const recs = [];
    c.innerHTML = `<div class="ak-timer" id="tmr"><span>⏱ ${esc(q.dars.subject)} – ${esc(q.mavzu || "")}</span><span class="ak-time" id="tml"></span></div>
      ${sv.map((s, i) => `<div class="ak-q"><div class="qn">${t("Savol")} ${i + 1} / ${sv.length} · ${s.tur === "test" ? t("Test") : s.audio ? "🎙 " + t("Og‘zaki javob") : "✍ " + t("Yozma javob")}</div>
        <div class="qt">${esc(s.matn)}</div>
        ${s.tur === "test" ? s.variantlar.map((v, j) => `<label class="ak-opt"><input type="radio" name="tq${i}" value="${j}"> ${esc(v)}</label>`).join("")
          : `${s.audio ? `<div id="rec${i}"></div>` : ""}<textarea id="tx${i}" rows="${s.audio ? 2 : 4}" style="width:100%;margin-top:8px" placeholder="${s.audio ? t("Qo‘shimcha yozma izoh (ixtiyoriy)") : t("Javobingizni yozing")}"></textarea>`}</div>`).join("")}
      <div class="err" id="tse"></div><div class="row"><span class="spacer"></span><button class="btn" id="tsub">📤 ${t("Topshirish")}</button></div>`;
    sv.forEach((s, i) => {
      if (s.tur === "test") c.querySelectorAll(`[name=tq${i}]`).forEach(r => r.onchange = () => { ans[i].tanlov = +r.value; });
      else {
        c.querySelector("#tx" + i).oninput = e => { ans[i].matn = e.target.value; };
        if (s.audio) recs.push(recorder(c.querySelector("#rec" + i), {
          existing: aud[i], upload: (blob, sec) => { const fd = new FormData(); fd.append("idx", i); fd.append("sekund", sec.toFixed(1)); fd.append("file", blob, "javob" + i + (blob.type.includes("mp4") ? ".m4a" : ".webm")); return api(`/api/akademik/qayta/${qid}/audio`, { method: "POST", body: fd }); },
          onDone: r => { aud[i] = r; }
        }));
      }
    });
    const end = q.tugash ? new Date(q.tugash).getTime() : null;
    const tm = setInterval(() => {
      if (!document.body.contains(c.querySelector("#tml"))) { clearInterval(tm); recs.forEach(r => r.stop()); return; }
      if (!end) return; const left = (end - Date.now()) / 1000;
      c.querySelector("#tml").textContent = fmtSec(left); c.querySelector("#tmr").classList.toggle("low", left < 120);
      if (left <= 0) { clearInterval(tm); recs.forEach(r => r.stop()); setTimeout(submit, 1500); }
    }, 500);
    async function submit() {
      try { const r = await api(`/api/akademik/qayta/${qid}/topshirish`, { method: "POST", body: { javoblar: ans } }); clearInterval(tm); toast(t("Topshirildi! O‘qituvchi tekshirib baho qo‘yadi."), "ok"); location.hash = "#/akkalendar?tab=qayta"; PAGES.akkalendar(c); }
      catch (e) { c.querySelector("#tse").textContent = e.message; }
    }
    c.querySelector("#tsub").onclick = () => confirmBox(t("Topshirish"), t("Javoblaringiz o‘qituvchiga yuboriladi. Davom etasizmi?"), t("Topshirish"), submit, false);
  }
  function debtTab(box, d) {
    const r = d.rasmiy_qarzlar;
    box.innerHTML = r.length ? `<div class="card"><div style="overflow-x:auto"><table class="ak-tbl"><thead><tr><th>${t("Fan")}</th><th>${t("Turi")}</th><th>${t("Semestr")}</th><th>${t("Muddat")}</th><th>${t("Imtihon")}</th><th>${t("Holat")}</th></tr></thead><tbody>
      ${r.map(q => { const late = q.holat === "ochiq" && q.muddat && q.muddat < d.bugun; return `<tr><td><b>${esc(q.fan)}</b>${q.sabab ? `<div class="ak-mini">${esc(q.sabab)}</div>` : ""}</td><td>${esc(q.turi)}</td><td>${esc(q.semestr || "")}</td>
        <td>${q.muddat ? `<span class="ak-st ${late ? "late" : "qabul"}">${dd(q.muddat)}</span>` : "—"}</td><td>${dd(q.imtihon_sana)} ${esc(q.joy || "")}</td><td>${st(q.holat, ({ ochiq: t("Ochiq"), topshirdi: t("Topshirdi"), otmadi: t("O‘tmadi"), yopildi: t("Yopildi") })[q.holat])}${q.baho ? ` <b>${esc(q.baho)}</b>` : ""}</td></tr>`; }).join("")}
      </tbody></table></div><p class="ak-mini">${t("Muddat yaqinlashganda Telegram bot orqali eslatma keladi.")}</p></div>` : `<div class="card"><p>🎉 ${t("Akademik qarzingiz yo‘q.")}</p></div>`;
  }

  /* ================================================================ TALABA: MA’LUMOTNOMA */
  async function studentMal(c) {
    const d = await api("/api/akademik/malumotnoma");
    const TT = { oqish: "🎓", harbiy: "🪖", ijtimoiy: "🤝", stipendiya: "💰", kontrakt: "💳", transkript: "📊", viza: "✈", boshqa: "📝" };
    const STEPS = ["yangi", "qabul", "tayyorlanmoqda", "tayyor", "berildi"];
    c.innerHTML = `<div class="ak-hero" data-ic="📄"><h2>${t("Ma’lumotnoma buyurtma qilish")}</h2><p>${t("Dekanatga bormasdan onlayn so‘rang. Tayyor bo‘lgach, Telegram bot xabar beradi.")}</p>
      <span class="ak-chip">⏱ ${t("Odatiy muddat: {0} ish kuni", d.sla_kun)}</span><span class="ak-chip">📍 ${esc(d.joy)}</span></div>
      ${d.telegram ? "" : `<div class="ak-note">✈ ${t("Holat xabarlarini Telegramda olish uchun hisobingizni @raqametika_navoiy_bot ga ulang (Ish stoli → Telegram).")}</div>`}
      <div class="card" style="margin-bottom:14px"><h3>➕ ${t("Yangi buyurtma")}</h3>
        <div class="ak-types">${Object.entries(d.turlar).map(([k, v], i) => `<label class="${i === 0 ? "on" : ""}"><input type="radio" name="mt" value="${k}" ${i === 0 ? "checked" : ""}><span>${TT[k] || "📄"} ${esc(t(v))}</span></label>`).join("")}</div>
        <div class="ak-form"><div><label>${t("Qayerga taqdim etiladi")}</label><input id="mq" placeholder="${t("Masalan: ish joyiga, mahallaga, bankka")}"></div>
          <div><label>${t("Nusxa soni")}</label><select id="mn">${[1, 2, 3, 4, 5].map(n => `<option>${n}</option>`).join("")}</select></div>
          <div><label>${t("Til")}</label><select id="ml"><option value="uz">O‘zbekcha</option><option value="ru">Русский</option><option value="en">English</option></select></div>
          <div><label>${t("Olish usuli")}</label><select id="mu"><option value="qogoz">${t("Qog‘oz (dekanatdan olaman)")}</option><option value="elektron">${t("Elektron (QR kodli PDF)")}</option></select></div></div>
        <div class="field" style="margin-top:10px"><label>${t("Izoh (ixtiyoriy)")}</label><textarea id="mi" rows="2"></textarea></div>
        <div class="err" id="me"></div><button class="btn" id="ms">📨 ${t("Buyurtma berish")}</button></div>
      <h3>${t("Mening buyurtmalarim")}</h3><div id="ml2"></div>`;
    c.querySelectorAll("[name=mt]").forEach(r => r.onchange = () => c.querySelectorAll(".ak-types label").forEach(l => l.classList.toggle("on", l.contains(r) && r.checked)));
    c.querySelector("#ms").onclick = async () => {
      try {
        const r = await api("/api/akademik/malumotnoma", { method: "POST", body: { turi: c.querySelector("[name=mt]:checked").value, qayerga: c.querySelector("#mq").value, nusxa: +c.querySelector("#mn").value, til: c.querySelector("#ml").value, usul: c.querySelector("#mu").value, izoh: c.querySelector("#mi").value } });
        toast(t("Buyurtma qabul qilindi: {0}", r.no), "ok"); studentMal(c);
      } catch (e) { c.querySelector("#me").textContent = e.message; }
    };
    const box = c.querySelector("#ml2");
    box.innerHTML = d.items.length ? d.items.map(m => {
      const si = STEPS.indexOf(m.holat);
      return `<div class="ak-card"><div class="top"><div><b>${esc(m.no || "")}</b> · ${esc(t(m.turi_nomi))}<div class="ak-mini">${dd(m.created_at)} · ${esc(m.qayerga || "")} · ${m.nusxa} ${t("nusxa")}</div></div>${st(m.holat, MH()[m.holat])}</div>
        ${si >= 0 ? `<div class="ak-steps">${STEPS.map((s, i) => `<div class="${i <= si ? "on" : ""}"><i></i>${MH()[s]}</div>`).join("")}</div>` : ""}
        ${m.javob ? `<div class="ak-note ${m.holat === "rad" ? "bad" : ""}">💬 ${t("Dekanat")}: ${esc(m.javob)}</div>` : ""}
        <div class="row">${["yangi", "qabul", "tayyorlanmoqda"].includes(m.holat) ? `<span class="ak-mini">⏱ ${t("Taxminiy tayyor bo‘lish sanasi")}: <b>${dd(m.muddat)}</b></span>` : ""}
          ${m.holat === "tayyor" ? `<span class="ak-mini">📍 ${esc(m.olish_joyi || d.joy)}</span>` : ""}<span class="spacer"></span>
          ${["tayyor", "berildi"].includes(m.holat) && m.fayl ? `<button class="btn small" data-f="${m.id}">⬇ PDF</button>` : ""}
          ${["tayyor", "berildi"].includes(m.holat) && m.verify_code ? `<button class="btn ghost small" data-p="${m.id}">🖨 ${t("Elektron nusxa")}</button>` : ""}
          ${m.holat === "yangi" ? `<button class="btn ghost small" data-x="${m.id}">${t("Bekor qilish")}</button>` : ""}</div>
        ${["tayyor", "berildi"].includes(m.holat) ? `<div class="row" style="margin-top:8px"><span class="ak-mini">${m.baho ? t("Bahoingiz uchun rahmat!") : t("Xizmatni baholang")}:</span><span class="ak-stars" data-r="${m.id}">${[1, 2, 3, 4, 5].map(n => `<button data-v="${n}" class="${m.baho >= n ? "on" : ""}">★</button>`).join("")}</span></div>` : ""}</div>`;
    }).join("") : `<div class="card"><p class="muted">${t("Hali buyurtma bermagansiz.")}</p></div>`;
    box.querySelectorAll("[data-f]").forEach(b => b.onclick = async () => { try { dlBlob(await api(`/api/akademik/malumotnoma/${b.dataset.f}/fayl`), "malumotnoma.pdf"); } catch (e) { toast(e.message, "bad"); } });
    box.querySelectorAll("[data-p]").forEach(b => b.onclick = async () => { try { printDoc(await api(`/api/akademik/malumotnoma/${b.dataset.p}/hujjat`)); } catch (e) { toast(e.message, "bad"); } });
    box.querySelectorAll("[data-x]").forEach(b => b.onclick = () => confirmBox(t("Buyurtmani bekor qilish"), t("Buyurtma bekor qilinsinmi?"), t("Bekor qilish"), async () => { await api("/api/akademik/malumotnoma/" + b.dataset.x, { method: "DELETE" }); studentMal(c); }));
    box.querySelectorAll("[data-r] button").forEach(b => b.onclick = async () => { try { await api(`/api/akademik/malumotnoma/${b.parentElement.dataset.r}/baho`, { method: "POST", body: { baho: +b.dataset.v } }); toast(t("Rahmat!"), "ok"); studentMal(c); } catch (e) { toast(e.message, "bad"); } });
  }

  /* ================================================================ O‘QITUVCHI */
  let TJ = { g: null, s: null };
  async function teacher(c) {
    const h = await api("/api/akademik/oqituvchi");
    const n = h.sorovlar || {};
    c.innerHTML = `<div class="ak-hero v" data-ic="📒"><h2>${t("Jurnal va qayta topshirish")}</h2><p>${t("Davomat va baholarni kiriting. Baho olmagan talabalar sizga qayta o‘zlashtirish so‘rovini yuboradi.")}</p>
      <span class="ak-chip">🆕 ${t("Yangi so‘rovlar")}: ${n.yangi || 0}</span><span class="ak-chip">🎧 ${t("Tekshirish kerak")}: ${n.topshirildi || 0}</span><span class="ak-chip">✅ ${t("Baholangan")}: ${n.baholandi || 0}</span></div>
      <div class="ak-tabs" id="akt"></div><div id="akb"></div>`;
    const box = c.querySelector("#akb");
    const show = k => k === "jurnal" ? journal(box, h) : requests(box, k);
    const start = (n.yangi || n.topshirildi) ? "sorov" : "jurnal";
    tabs(c.querySelector("#akt"), [["sorov", "📨 " + t("So‘rovlar"), (n.yangi || 0) + (n.topshirildi || 0) || ""], ["jurnal", "📒 " + t("Jurnal")]], start, show);
    show(start);
  }
  async function journal(box, h) {
    if (!h.guruhlar.length) { box.innerHTML = `<div class="card"><p class="muted">${t("Sizga guruh biriktirilmagan. Administratorga murojaat qiling.")}</p></div>`; return; }
    if (!TJ.g || !h.guruhlar.find(g => g.id === TJ.g)) TJ.g = h.guruhlar[0].id;
    const g = h.guruhlar.find(x => x.id === TJ.g);
    if (!TJ.s || !g.fanlar.includes(TJ.s)) TJ.s = g.fanlar[0] || null;
    box.innerHTML = `<div class="card" style="margin-bottom:12px"><div class="ak-form">
      <div><label>${t("Guruh")}</label><select id="jg">${h.guruhlar.map(x => `<option value="${x.id}" ${x.id === TJ.g ? "selected" : ""}>${esc(x.name)} (${x.talabalar})</option>`).join("")}</select></div>
      <div><label>${t("Fan")}</label><select id="js">${g.fanlar.map(s => `<option ${s === TJ.s ? "selected" : ""}>${esc(s)}</option>`).join("")}<option value="__new">➕ ${t("Boshqa fan qo‘shish")}</option></select></div>
      <div style="display:flex;align-items:flex-end"><button class="btn" id="jnew">➕ ${t("Yangi mashg‘ulot")}</button></div></div></div><div id="jgrid"></div>`;
    box.querySelector("#jg").onchange = e => { TJ.g = +e.target.value; TJ.s = null; journal(box, h); };
    box.querySelector("#js").onchange = e => {
      if (e.target.value === "__new") { const v = (window.prompt(t("Fan nomi")) || "").trim(); if (v) { g.fanlar.push(v); TJ.s = v; } journal(box, h); return; }
      TJ.s = e.target.value; journal(box, h);
    };
    box.querySelector("#jnew").onclick = () => { if (!TJ.s) { toast(t("Avval fanni tanlang yoki qo‘shing"), "bad"); return; } lessonModal(null, () => journal(box, h)); };
    if (!TJ.s) { box.querySelector("#jgrid").innerHTML = `<div class="card"><p class="muted">${t("Bu guruh uchun fan yo‘q. «Boshqa fan qo‘shish» orqali kiriting.")}</p></div>`; return; }
    const j = await api(`/api/akademik/jurnal?group_id=${TJ.g}&subject=${encodeURIComponent(TJ.s)}`);
    const cell = (d, s) => { const x = j.katak[d.id + ":" + s.id]; if (!x) return d.belgilandi ? `<span class="ak-mini">·</span>` : ""; return x.d === "yoq" && x.b == null ? `<span class="nb">NB</span>` : x.b != null ? `<span class="${x.q ? "q" : x.b < 3 ? "b2" : ""}">${x.b}${x.q ? "ᴿ" : ""}</span>` : x.d === "sababli" ? `<span class="sb">S</span>` : x.d === "kech" ? "K" : "✓"; };
    const KS = { maruza: "M", amaliy: "A", seminar: "S", laboratoriya: "L", mustaqil: "MT" };
    box.querySelector("#jgrid").innerHTML = j.darslar.length ? `<div class="card"><div class="ak-mini" style="margin-bottom:8px">${t("Ustun sarlavhasini bosing – davomat va baho qo‘yish oynasi ochiladi. ᴿ – qayta o‘zlashtirish bahosi.")}</div>
      <div class="ak-grid"><table><thead><tr><th style="cursor:default">${t("Talaba")}</th>${j.darslar.map(d => `<th data-d="${d.id}" title="${esc(KIND()[d.kind] + " · " + (d.mavzu || ""))}">${dd(d.sana).slice(0, 5)}<br><b>${KS[d.kind]}</b>${d.belgilandi ? "" : " ✎"}</th>`).join("")}</tr></thead>
      <tbody>${j.talabalar.map(s => `<tr><td class="n">${esc(s.fio)}</td>${j.darslar.map(d => `<td>${cell(d, s)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
      <div class="ak-legend"><span>M – ${t("Ma’ruza")}</span><span>A – ${t("Amaliy")}</span><span>S – ${t("Seminar")}</span><span>L – ${t("Laboratoriya")}</span><span>MT – ${t("Mustaqil ta’lim")}</span><span>✎ – ${t("belgilanmagan")}</span></div></div>`
      : `<div class="card"><p class="muted">${t("Hali mashg‘ulot kiritilmagan. «Yangi mashg‘ulot» tugmasini bosing.")}</p></div>`;
    box.querySelectorAll("th[data-d]").forEach(th => th.onclick = () => markModal(j, j.darslar.find(d => d.id === +th.dataset.d), () => journal(box, h)));
  }
  function lessonModal(d, after) {
    const e = d || { kind: "amaliy", sana: todayIso(), mavzu: "", mavzular: [], muddat: "" };
    modal(`<h3>${d ? t("Mashg‘ulotni tahrirlash") : t("Yangi mashg‘ulot")}</h3><div class="ak-mini" style="margin-bottom:8px">${esc(TJ.s)}</div>
      <div class="ak-form"><div><label>${t("Turi")}</label><select id="lk">${Object.entries(KIND()).map(([k, v]) => `<option value="${k}" ${k === e.kind ? "selected" : ""}>${v}</option>`).join("")}</select></div>
      <div><label>${t("Sana")}</label><input type="date" id="ls" value="${e.sana}"></div><div><label>${t("Juftlik")}</label><input type="number" id="lp" min="1" max="8" value="${e.para || ""}"></div></div>
      <div class="field" style="margin-top:10px"><label>${t("Mavzu")}</label><input id="lm" value="${esc(e.mavzu || "")}"></div>
      <div id="lmt"><div class="field"><label>${t("Mustaqil ish mavzulari (har biri yangi qatorda)")}</label><textarea id="lms" rows="4">${esc((e.mavzular || []).join("\n"))}</textarea></div>
        <div class="field"><label>${t("Topshirish muddati")}</label><input type="date" id="lmd" value="${e.muddat || ""}"></div></div>
      <div class="err" id="le"></div><div class="row">${d ? `<button class="btn danger" id="ldel">🗑</button>` : ""}<span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="lsv">${t("Saqlash")}</button></div>`, bg => {
      const sync = () => bg.querySelector("#lmt").style.display = bg.querySelector("#lk").value === "mustaqil" ? "" : "none"; sync();
      bg.querySelector("#lk").onchange = sync;
      bg.querySelector("#lsv").onclick = async () => {
        const body = { group_id: TJ.g, subject: TJ.s, kind: bg.querySelector("#lk").value, sana: bg.querySelector("#ls").value, para: +bg.querySelector("#lp").value || null, mavzu: bg.querySelector("#lm").value,
          mavzular: bg.querySelector("#lms").value.split("\n"), muddat: bg.querySelector("#lmd").value || null };
        try { await api("/api/akademik/dars" + (d ? "/" + d.id : ""), { method: d ? "PATCH" : "POST", body }); bg.remove(); after(); } catch (x) { bg.querySelector("#le").textContent = x.message; }
      };
      const del = bg.querySelector("#ldel"); if (del) del.onclick = async () => { if (!window.confirm(t("Mashg‘ulot o‘chirilsinmi?"))) return; try { await api("/api/akademik/dars/" + d.id, { method: "DELETE" }); bg.remove(); after(); } catch (x) { bg.querySelector("#le").textContent = x.message; } };
    });
  }
  function markModal(j, d, after) {
    const rows = {}; j.talabalar.forEach(s => { const x = j.katak[d.id + ":" + s.id] || {}; rows[s.id] = { student_id: s.id, davomat: x.d || (d.kind === "mustaqil" ? null : "bor"), baho: x.b ?? null, q: x.q }; });
    const seg = (sid, k, v, lab, cls) => `<button data-s="${sid}" data-k="${k}" data-v="${v}" class="${cls || ""} ${rows[sid][k] === v ? "on" : ""}">${lab}</button>`;
    const bg = bigModal(`<h3>${KIND()[d.kind]} · ${dd(d.sana)}</h3><div class="ak-mini">${esc(TJ.s)}${d.mavzu ? " · " + esc(d.mavzu) : ""}${d.kind === "mustaqil" && d.muddat ? " · " + t("muddat") + " " + dd(d.muddat) : ""}</div>
      <div class="row" style="margin:10px 0"><button class="btn ghost small" id="mall">✓ ${t("Hammasi bor")}</button><button class="btn ghost small" id="med">✎ ${t("Mashg‘ulotni tahrirlash")}</button></div>
      <div>${j.talabalar.map(s => `<div class="ak-mark"><div>${esc(s.fio)}${rows[s.id].q ? ` <span class="ak-mini">(${t("qayta o‘zlashtirgan")})</span>` : ""}</div>
        ${d.kind === "mustaqil" ? "<span></span>" : `<div class="ak-seg">${seg(s.id, "davomat", "bor", "✓")}${seg(s.id, "davomat", "yoq", "NB", "r")}${seg(s.id, "davomat", "sababli", "S", "y")}${seg(s.id, "davomat", "kech", "K", "y")}</div>`}
        <div class="ak-seg">${[2, 3, 4, 5].map(n => seg(s.id, "baho", n, n, n === 2 ? "r" : "")).join("")}${seg(s.id, "baho", null, "–")}</div></div>`).join("")}</div>
      <div class="err" id="mke"></div><div class="row" style="margin-top:12px"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="mks">💾 ${t("Saqlash")}</button></div>`, bg => {
      bg.querySelectorAll(".ak-seg button").forEach(b => b.onclick = () => {
        const r = rows[+b.dataset.s]; if (r.q) return;
        r[b.dataset.k] = b.dataset.v === "null" ? null : b.dataset.k === "baho" ? +b.dataset.v : b.dataset.v;
        b.parentElement.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
      });
      bg.querySelector("#mall").onclick = () => bg.querySelectorAll(`.ak-seg button[data-k=davomat][data-v=bor]`).forEach(b => b.click());
      bg.querySelector("#med").onclick = () => { bg.remove(); lessonModal(d, after); };
      bg.querySelector("#mks").onclick = async () => { try { await api(`/api/akademik/dars/${d.id}/baholar`, { method: "PUT", body: { rows: Object.values(rows) } }); bg.remove(); toast(t("Saqlandi"), "ok"); after(); } catch (e) { bg.querySelector("#mke").textContent = e.message; } };
    });
  }
  async function requests(box, k) {
    const d = await api("/api/akademik/oqituvchi/sorovlar");
    const order = { topshirildi: 0, yangi: 1, qaytarildi: 2, topshiriq: 3, baholandi: 4, rad: 5, bekor: 6 };
    const items = d.items.sort((a, b) => (order[a.holat] ?? 9) - (order[b.holat] ?? 9));
    box.innerHTML = items.length ? items.map(q => `<div class="ak-card"><div class="top"><div><b>${esc(q.talaba.fio)}</b> <span class="ak-mini">${esc(q.talaba.guruh || "")}</span>
        <div>${esc(q.dars.subject)} · ${KIND()[q.dars.kind]} · ${dd(q.dars.sana)}</div><div class="ak-mini">${t("Mavzu")}: ${esc(q.mavzu || "")} · ${q.tayyorlik === "muddat" ? "⏳ " + t("muddat so‘radi: {0}", dd(q.sorov_muddat)) : "✅ " + t("tayyor")}</div>
        ${q.izoh ? `<div class="ak-mini">💬 ${esc(q.izoh)}</div>` : ""}</div>${st(q.holat, QH()[q.holat])}</div>
      <div class="row" style="margin-top:8px"><span class="ak-mini">${fdate(q.updated_at)}</span><span class="spacer"></span>
        ${q.holat === "yangi" ? `<button class="btn ghost small" data-rad="${q.id}">${t("Rad etish")}</button><button class="btn small" data-task="${q.id}">📝 ${t("Topshiriq berish")}</button>` : ""}
        ${q.holat === "topshirildi" ? `<button class="btn small" data-chk="${q.id}">🎧 ${t("Tinglash va baholash")}</button>` : ""}
        ${["topshiriq", "qaytarildi"].includes(q.holat) ? `<button class="btn ghost small" data-task="${q.id}">✎ ${t("Topshiriqni o‘zgartirish")}</button>` : ""}
        ${q.holat === "baholandi" ? `<b>${t("Baho")}: ${q.baho}</b> <button class="btn ghost small" data-chk="${q.id}">${t("Ko‘rish")}</button>` : ""}</div></div>`).join("")
      : `<div class="card"><p class="muted">${t("Hozircha so‘rov yo‘q.")}</p></div>`;
    const again = () => PAGES.akjurnal($("#c"));
    box.querySelectorAll("[data-task]").forEach(b => b.onclick = () => taskModal(+b.dataset.task, again));
    box.querySelectorAll("[data-chk]").forEach(b => b.onclick = () => checkModal(+b.dataset.chk, again));
    box.querySelectorAll("[data-rad]").forEach(b => b.onclick = () => modal(`<h3>${t("Rad etish")}</h3><div class="field"><label>${t("Sabab")}</label><textarea id="rz" rows="3"></textarea></div><div class="err" id="rze"></div>
      <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn danger" id="rzs">${t("Rad etish")}</button></div>`, bg => {
      bg.querySelector("#rzs").onclick = async () => { try { await api(`/api/akademik/qayta/${b.dataset.rad}/rad`, { method: "POST", body: { izoh: bg.querySelector("#rz").value } }); bg.remove(); again(); } catch (e) { bg.querySelector("#rze").textContent = e.message; } };
    }));
  }
  async function taskModal(qid, after) {
    const q = await api("/api/akademik/qayta/" + qid);
    const sv = (q.topshiriq && q.topshiriq.savollar) ? JSON.parse(JSON.stringify(q.topshiriq.savollar)) : [{ tur: "savol", matn: "", audio: true }];
    const def = q.sorov_muddat || new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10);
    const bg = bigModal(`<h3>📝 ${t("Topshiriq berish")}</h3><div class="ak-note">${esc(q.talaba.fio)} · ${esc(q.dars.subject)} · ${KIND()[q.dars.kind]} · ${t("Mavzu")}: <b>${esc(q.mavzu || "")}</b></div>
      <div id="svs"></div><div class="row" style="margin-bottom:12px"><button class="btn ghost small" id="adds">➕ 🎙 ${t("Og‘zaki savol")}</button><button class="btn ghost small" id="addw">➕ ✍ ${t("Yozma savol")}</button><button class="btn ghost small" id="addt">➕ ☑ ${t("Test savoli")}</button></div>
      <div class="ak-form"><div><label>${t("Bajarish muddati")}</label><input type="date" id="tmd" value="${(q.muddat || def).slice(0, 10)}" min="${todayIso()}"></div>
        <div><label>${t("Vaqt (daqiqa)")}</label><input type="number" id="tvd" min="5" max="180" value="${q.vaqt_daq || 30}"></div></div>
      <div class="field" style="margin-top:10px"><label>${t("Talabaga ko‘rsatma")}</label><textarea id="tiz" rows="2" placeholder="${t("Masalan: har bir savolga 1–2 daqiqa og‘zaki javob bering")}">${esc((q.topshiriq && q.topshiriq.izoh) || "")}</textarea></div>
      <div class="err" id="tke"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="tks">📨 ${t("Talabaga yuborish")}</button></div>`);
    const draw = () => {
      bg.querySelector("#svs").innerHTML = sv.map((s, i) => `<div class="ak-sv"><div class="row"><b>${i + 1}.</b><span class="ak-mini">${s.tur === "test" ? "☑ " + t("Test") : s.audio ? "🎙 " + t("Og‘zaki (audio) javob") : "✍ " + t("Yozma javob")}</span><span class="spacer"></span><button class="btn ghost small" data-rm="${i}">✕</button></div>
        <textarea data-m="${i}" rows="2" style="width:100%" placeholder="${t("Savol matni")}">${esc(s.matn || "")}</textarea>
        ${s.tur === "test" ? (s.variantlar || ["", "", ""]).map((v, j) => `<label class="ak-opt"><input type="radio" name="tg${i}" data-tg="${i}" value="${j}" ${s.togri === j ? "checked" : ""}><input data-v="${i}:${j}" value="${esc(v)}" placeholder="${t("Variant")} ${j + 1}" style="flex:1"></label>`).join("") + `<button class="btn ghost small" data-addv="${i}">+ ${t("variant")}</button> <span class="ak-mini">${t("To‘g‘ri javobni belgilang")}</span>` : ""}</div>`).join("");
      bg.querySelectorAll("[data-m]").forEach(x => x.oninput = () => sv[+x.dataset.m].matn = x.value);
      bg.querySelectorAll("[data-v]").forEach(x => x.oninput = () => { const [i, j] = x.dataset.v.split(":").map(Number); sv[i].variantlar[j] = x.value; });
      bg.querySelectorAll("[data-tg]").forEach(x => x.onchange = () => sv[+x.dataset.tg].togri = +x.value);
      bg.querySelectorAll("[data-rm]").forEach(x => x.onclick = () => { sv.splice(+x.dataset.rm, 1); draw(); });
      bg.querySelectorAll("[data-addv]").forEach(x => x.onclick = () => { const s = sv[+x.dataset.addv]; if (s.variantlar.length < 6) s.variantlar.push(""); draw(); });
    };
    draw();
    bg.querySelector("#adds").onclick = () => { sv.push({ tur: "savol", matn: "", audio: true }); draw(); };
    bg.querySelector("#addw").onclick = () => { sv.push({ tur: "savol", matn: "", audio: false }); draw(); };
    bg.querySelector("#addt").onclick = () => { sv.push({ tur: "test", matn: "", variantlar: ["", "", ""], togri: null }); draw(); };
    bg.querySelector("#tks").onclick = async () => {
      try { await api(`/api/akademik/qayta/${qid}/topshiriq`, { method: "POST", body: { savollar: sv, muddat: bg.querySelector("#tmd").value, vaqt_daq: +bg.querySelector("#tvd").value, izoh: bg.querySelector("#tiz").value } }); bg.remove(); toast(t("Topshiriq talabaga yuborildi"), "ok"); after(); }
      catch (e) { bg.querySelector("#tke").textContent = e.message; }
    };
  }
  async function checkModal(qid, after) {
    const q = await api("/api/akademik/qayta/" + qid);
    const sv = (q.topshiriq && q.topshiriq.savollar) || [], js = (q.javob && q.javob.javoblar) || [];
    const aud = {}; (q.audio || []).forEach(a => aud[a.idx] = a);
    let baho = q.baho;
    const done = q.holat === "baholandi";
    bigModal(`<h3>🎧 ${t("Tinglash va baholash")}</h3><div class="ak-note">${esc(q.talaba.fio)} · ${esc(q.dars.subject)} · ${t("Mavzu")}: <b>${esc(q.mavzu || "")}</b>${q.auto_ball != null ? ` · ${t("Test natijasi")}: <b>${q.auto_ball}%</b>` : ""}${q.javob && q.javob.kech ? ` · <b style="color:#e11d48">${t("vaqt tugagach topshirildi")}</b>` : ""}</div>
      ${sv.map((s, i) => { const j = js[i] || {}; return `<div class="ak-q"><div class="qn">${t("Savol")} ${i + 1}</div><div class="qt">${esc(s.matn)}</div>
        ${s.tur === "test" ? s.variantlar.map((v, k) => `<div class="ak-opt ${k === s.togri ? "ok" : k === j.tanlov ? "no" : ""}">${k === j.tanlov ? "●" : "○"} ${esc(v)}</div>`).join("")
          : `${aud[i] ? `<audio controls preload="none" src="/api/akademik/audio/${aud[i].id}" style="width:100%"></audio><div class="ak-mini">${t("Davomiyligi")}: ${fmtSec(aud[i].sekund || 0)}</div>` : s.audio ? `<div class="ak-note warn">${t("Audio javob yo‘q")}</div>` : ""}
             ${j.matn ? `<div class="ak-note">${esc(j.matn)}</div>` : ""}`}</div>`; }).join("")}
      ${done ? `<p>${t("Baho")}: <b style="font-size:22px">${q.baho}</b></p>` : `<div class="ak-note">💡 ${t("Talaba javobni o‘qib bergan bo‘lsa (bir xil ohang, qog‘ozdan o‘qish), baho qo‘ymang – «O‘qib berilgan» tugmasini bosing. O‘z so‘zi bilan tushuntirgan bo‘lsa, savolga mosligi va tushunish darajasiga qarab baholang.")}</div>
      <div class="field"><label>${t("Baho")}</label><div class="ak-grade">${[2, 3, 4, 5].map(n => `<button data-b="${n}">${n}</button>`).join("")}</div></div>
      <div class="field"><label>${t("Izoh talabaga")}</label><textarea id="ciz" rows="2"></textarea></div>
      <div class="err" id="cke"></div><div class="row"><button class="btn ghost" id="cread">📖 ${t("O‘qib berilgan")}</button><button class="btn ghost" id="cret">↩ ${t("Qayta bajarishga qaytarish")}</button><span class="spacer"></span><button class="btn" id="cok">✅ ${t("Baholash")}</button></div>`}
      <div class="row" style="margin-top:8px"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      if (done) return;
      bg.querySelectorAll("[data-b]").forEach(b => b.onclick = () => { baho = +b.dataset.b; bg.querySelectorAll("[data-b]").forEach(x => x.classList.toggle("on", x === b)); });
      const send = async body => { try { await api(`/api/akademik/qayta/${qid}/baholash`, { method: "POST", body: { izoh: bg.querySelector("#ciz").value, ...body } }); bg.remove(); toast(t("Saqlandi"), "ok"); after(); } catch (e) { bg.querySelector("#cke").textContent = e.message; } };
      bg.querySelector("#cok").onclick = () => baho ? send({ baho }) : (bg.querySelector("#cke").textContent = t("Bahoni tanlang"));
      bg.querySelector("#cread").onclick = () => send({ oqib_berilgan: true });
      bg.querySelector("#cret").onclick = () => send({ qaytarish: true });
    });
  }

  /* ================================================================ REGISTRATOR OFISI */
  let REG = null;
  async function registrar(c) {
    REG = await api("/api/akademik/rol");
    const mal = await api("/api/akademik/reg/malumotnomalar?holat=ochiq");
    const q = await api("/api/akademik/reg/qarzlar");
    c.innerHTML = `<div class="ak-hero b" data-ic="🏛"><h2>${t("Registrator ofisi")}</h2><p>${esc(t(REG.nom || ""))}${REG.fakultet ? " · " + esc(REG.fakultet) + " " + t("fakulteti") : REG.scope ? "" : " · " + t("barcha fakultetlar")}${REG.ish ? "" : " · " + t("faqat ko‘rish")}</p>
      <span class="ak-chip">📄 ${t("Ochiq buyurtmalar")}: ${mal.items.length}</span><span class="ak-chip">⏰ ${t("Kechikkan")}: ${mal.kechikkan}</span><span class="ak-chip">📘 ${t("Akademik qarzdorlar")}: ${q.kpi.talaba}</span>
      ${mal.reyting.ortacha ? `<span class="ak-chip">★ ${t("Xizmat bahosi")}: ${mal.reyting.ortacha} (${mal.reyting.n})</span>` : ""}</div>
      ${REG.scope === -1 ? `<div class="ak-note warn">${t("Sizga fakultet biriktirilmagan. Registrator ofisi rahbari yoki super admin fakultetni belgilashi kerak.")}</div>` : ""}
      <div class="ak-tabs" id="akt"></div><div id="akb"></div>`;
    const box = c.querySelector("#akb");
    const show = k => k === "mal" ? malTab(box) : k === "qarz" ? qarzTab(box, {}) : k === "joriy" ? joriyTab(box) : setTab(box);
    tabs(c.querySelector("#akt"), [["mal", "📄 " + t("Ma’lumotnomalar"), mal.soni.yangi || ""], ["qarz", "📘 " + t("Akademik qarzdorlar"), q.kpi.muddati_otgan || ""], ["joriy", "📒 " + t("Joriy qarzlar (jurnal)")], ["soz", "⚙ " + t("Sozlamalar va dekanlar")]], "mal", show);
    show("mal");
  }
  let MF = "ochiq";
  async function malTab(box) {
    const d = await api("/api/akademik/reg/malumotnomalar?holat=" + MF);
    const s = d.soni, open = (s.yangi || 0) + (s.qabul || 0) + (s.tayyorlanmoqda || 0);
    box.innerHTML = `<div class="ak-kpi">${kk(t("Ochiq"), open, "amber click", 'data-f="ochiq"')}${kk(t("Yangi"), s.yangi || 0, "red click", 'data-f="yangi"')}${kk(t("Tayyor"), s.tayyor || 0, "green click", 'data-f="tayyor"')}
      ${kk(t("Berildi"), s.berildi || 0, "blue click", 'data-f="berildi"')}${kk(t("Kechikkan"), d.kechikkan, d.kechikkan ? "red" : "")}${kk(t("Xizmat bahosi"), d.reyting.ortacha ? "★ " + d.reyting.ortacha : "—")}</div>
      <div class="card"><div class="row" style="margin-bottom:10px"><input id="mfq" placeholder="🔎 ${t("F.I.O, guruh yoki raqam")}" style="flex:1;min-width:180px">
        <select id="mff"><option value="">${t("Barchasi")}</option>${Object.entries(MH()).map(([k, v]) => `<option value="${k}" ${k === MF ? "selected" : ""}>${v}</option>`).join("")}<option value="ochiq" ${MF === "ochiq" ? "selected" : ""}>${t("Ochiq")}</option></select>
        <button class="btn ghost small" id="mfx">⬇ Excel</button></div>
      <div style="overflow-x:auto"><table class="ak-tbl"><thead><tr><th>№</th><th>${t("Talaba")}</th><th>${t("Turi")}</th><th>${t("Qayerga")}</th><th>${t("Muddat")}</th><th>${t("Holat")}</th></tr></thead><tbody id="mfb"></tbody></table></div></div>`;
    const draw = q => {
      const ql = (q || "").toLowerCase();
      const rows = d.items.filter(m => !ql || (m.talaba.fio || "").toLowerCase().includes(ql) || (m.no || "").toLowerCase().includes(ql) || (m.talaba.guruh || "").toLowerCase().includes(ql));
      box.querySelector("#mfb").innerHTML = rows.length ? rows.map(m => `<tr class="click" data-id="${m.id}"><td><b>${esc(m.no || "")}</b><div class="ak-mini">${dd(m.created_at)}</div></td>
        <td>${esc(m.talaba.fio)}<div class="ak-mini">${esc(m.talaba.guruh || "")} · ${esc(m.talaba.fakultet || "")}</div></td><td>${esc(t(m.turi_nomi))}${m.usul === "elektron" ? " <span class='ak-mini'>(PDF)</span>" : ""}</td>
        <td>${esc(m.qayerga || "")}<div class="ak-mini">${m.nusxa} ${t("nusxa")} · ${m.til}</div></td><td>${m.kechikdi ? `<span class="ak-st late">${dd(m.muddat)}</span>` : dd(m.muddat)}</td><td>${st(m.holat, MH()[m.holat])}${m.baho ? ` <span class="ak-mini">★${m.baho}</span>` : ""}</td></tr>`).join("")
        : `<tr><td colspan="6" class="muted">${t("Buyurtma yo‘q")}</td></tr>`;
      box.querySelectorAll("tr[data-id]").forEach(tr => tr.onclick = () => malModal(d.items.find(m => m.id === +tr.dataset.id), d.ish, () => malTab(box)));
    };
    draw("");
    box.querySelector("#mfq").oninput = e => draw(e.target.value);
    box.querySelector("#mff").onchange = e => { MF = e.target.value; malTab(box); };
    box.querySelectorAll("[data-f]").forEach(x => x.onclick = () => { MF = x.dataset.f; malTab(box); });
    box.querySelector("#mfx").onclick = async () => { try { dlBlob(await api("/api/akademik/reg/malumotnoma/eksport"), "malumotnomalar.xlsx"); } catch (e) { toast(e.message, "bad"); } };
  }
  function malModal(m, ish, after) {
    const next = { yangi: ["qabul", "tayyorlanmoqda", "tayyor"], qabul: ["tayyorlanmoqda", "tayyor"], tayyorlanmoqda: ["tayyor"], tayyor: ["berildi"] }[m.holat] || [];
    bigModal(`<h3>📄 ${esc(m.no || "")} – ${esc(t(m.turi_nomi))}</h3>
      <table class="ak-tbl"><tr><td>${t("Talaba")}</td><td><b>${esc(m.talaba.fio)}</b> ${m.telegram ? "✈" : `<span class="ak-mini">(${t("Telegram ulanmagan")})</span>`}</td></tr>
      <tr><td>${t("Guruh / fakultet")}</td><td>${esc(m.talaba.guruh || "")} · ${esc(m.talaba.fakultet || "")} · ${m.talaba.kurs || "?"}-${t("kurs")}</td></tr>
      <tr><td>${t("Qayerga")}</td><td>${esc(m.qayerga || "—")} · ${m.nusxa} ${t("nusxa")} · ${m.til} · ${m.usul === "elektron" ? t("Elektron (QR kodli PDF)") : t("Qog‘oz")}</td></tr>
      ${m.izoh ? `<tr><td>${t("Izoh")}</td><td>${esc(m.izoh)}</td></tr>` : ""}<tr><td>${t("Holat")}</td><td>${st(m.holat, MH()[m.holat])} · ${t("muddat")} ${dd(m.muddat)}</td></tr></table>
      <div class="ak-mini" style="margin:8px 0">${m.tarix.map(x => `${fdate(x.at)} – ${MH()[x.holat] || x.holat} (${esc(x.kim || "")})${x.izoh ? ": " + esc(x.izoh) : ""}`).join("<br>")}</div>
      ${ish ? `<div class="row" style="margin:10px 0"><button class="btn ghost" id="mdp">🖨 ${t("Ma’lumotnomani chop etish (QR)")}</button><label class="btn ghost" style="cursor:pointer">⬆ ${t("Imzolangan PDF yuklash")}<input type="file" id="mdf" accept="application/pdf" hidden></label>${m.fayl ? `<button class="btn ghost small" id="mdd">⬇ PDF</button>` : ""}</div>
        ${["berildi", "rad", "bekor"].includes(m.holat) ? "" : `<div class="ak-form"><div><label>${t("Izoh talabaga")}</label><input id="mdj" value="${esc(m.javob || "")}"></div><div><label>${t("Olish joyi")}</label><input id="mdo" value="${esc(m.olish_joyi || "")}" placeholder="${t("Masalan: 2-bino, 105-xona")}"></div>
        <div><label>${t("Yangi muddat")}</label><input type="date" id="mdm" value="${m.muddat || ""}"></div></div>
        <div class="err" id="mde"></div><div class="row" style="margin-top:12px"><button class="btn danger" id="mdr">❌ ${t("Rad etish")}</button><span class="spacer"></span>${next.map(s => `<button class="btn ${s === "tayyor" || s === "berildi" ? "" : "ghost"}" data-h="${s}">${{ qabul: "📥", tayyorlanmoqda: "🛠", tayyor: "✅", berildi: "📄" }[s]} ${MH()[s]}</button>`).join("")}</div>`}`
        : `<div class="row">${m.fayl ? `<button class="btn ghost small" id="mdd">⬇ PDF</button>` : ""}</div>`}
      <div class="row" style="margin-top:10px"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      const send = async h => { try { const r = await api(`/api/akademik/reg/malumotnoma/${m.id}/holat`, { method: "POST", body: { holat: h, javob: bg.querySelector("#mdj").value, olish_joyi: bg.querySelector("#mdo").value, muddat: bg.querySelector("#mdm").value || null } }); bg.remove(); toast(r.telegram ? t("Saqlandi, talabaga Telegram xabar yuborildi") : t("Saqlandi"), "ok"); after(); } catch (e) { bg.querySelector("#mde").textContent = e.message; } };
      bg.querySelectorAll("[data-h]").forEach(b => b.onclick = () => send(b.dataset.h));
      const rr = bg.querySelector("#mdr"); if (rr) rr.onclick = () => { if (!bg.querySelector("#mdj").value.trim()) { bg.querySelector("#mde").textContent = t("Rad etish sababini «Izoh talabaga» maydoniga yozing"); return; } send("rad"); };
      const pp = bg.querySelector("#mdp"); if (pp) pp.onclick = async () => { try { printDoc(await api(`/api/akademik/malumotnoma/${m.id}/hujjat`)); } catch (e) { toast(e.message, "bad"); } };
      const ff = bg.querySelector("#mdf"); if (ff) ff.onchange = async () => { const fd = new FormData(); fd.append("file", ff.files[0]); try { await api(`/api/akademik/reg/malumotnoma/${m.id}/fayl`, { method: "POST", body: fd }); toast(t("PDF yuklandi"), "ok"); bg.remove(); after(); } catch (e) { toast(e.message, "bad"); } };
      const dl = bg.querySelector("#mdd"); if (dl) dl.onclick = async () => { try { dlBlob(await api(`/api/akademik/malumotnoma/${m.id}/fayl`), `malumotnoma_${m.no}.pdf`); } catch (e) { toast(e.message, "bad"); } };
    });
  }
  let QF = { holat: "", fakultet: "", guruh: "", q: "" };
  async function qarzTab(box) {
    const qs = new URLSearchParams(Object.entries(QF).filter(([, v]) => v)).toString();
    const d = await api("/api/akademik/reg/qarzlar" + (qs ? "?" + qs : ""));
    const k = d.kpi, maxF = Math.max(1, ...d.fakultet_kesimi.map(x => x[1])), maxS = Math.max(1, ...d.fan_kesimi.map(x => x[1]));
    box.innerHTML = `<div class="ak-kpi">${kk(t("Ochiq qarzlar"), k.ochiq, "amber click", 'data-h=""')}${kk(t("Qarzdor talabalar"), k.talaba, "blue")}${kk(t("Muddati o‘tgan"), k.muddati_otgan, k.muddati_otgan ? "red click" : "click", 'data-h="muddati_otgan"')}
      ${kk(t("7 kun ichida"), k.yaqin, "amber click", 'data-h="yaqin"')}${kk(t("Yopilgan"), k.yopildi, "green click", 'data-h="topshirdi"')}</div>
      ${d.fakultet_kesimi.length > 1 || d.fan_kesimi.length ? `<div class="grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-bottom:12px">
        ${d.fakultet_kesimi.length > 1 ? `<div class="card"><h3>${t("Fakultetlar kesimida")}</h3><div class="ak-bars">${d.fakultet_kesimi.map(([n, v]) => `<div><span>${esc(n)}</span><i style="width:${100 * v / maxF}%"></i><b>${v}</b></div>`).join("")}</div></div>` : ""}
        ${d.fan_kesimi.length ? `<div class="card"><h3>${t("Ko‘p qarz bo‘lgan fanlar")}</h3><div class="ak-bars">${d.fan_kesimi.map(([n, v]) => `<div><span>${esc(n)}</span><i style="width:${100 * v / maxS}%"></i><b>${v}</b></div>`).join("")}</div></div>` : ""}</div>` : ""}
      <div class="card"><div class="row" style="margin-bottom:10px">
        <input id="qq" placeholder="🔎 ${t("F.I.O, fan yoki guruh")}" value="${esc(QF.q)}" style="flex:1;min-width:160px">
        ${d.fakultetlar.length > 1 ? `<select id="qf"><option value="">${t("Barcha fakultetlar")}</option>${d.fakultetlar.map(f => `<option value="${f.id}" ${String(f.id) === QF.fakultet ? "selected" : ""}>${esc(f.name)}</option>`).join("")}</select>` : ""}
        <select id="qg"><option value="">${t("Barcha guruhlar")}</option>${d.guruhlar.filter(g => !QF.fakultet || String(g.faculty_id) === QF.fakultet).map(g => `<option value="${g.id}" ${String(g.id) === QF.guruh ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select>
        <select id="qh"><option value="">${t("Barcha holatlar")}</option>${[["ochiq", t("Ochiq")], ["muddati_otgan", t("Muddati o‘tgan")], ["yaqin", t("7 kun ichida")], ["topshirdi", t("Topshirdi")], ["otmadi", t("O‘tmadi")], ["yopildi", t("Yopildi")]].map(([v, l]) => `<option value="${v}" ${v === QF.holat ? "selected" : ""}>${l}</option>`).join("")}</select></div>
      <div class="row" style="margin-bottom:10px">${d.ish ? `<button class="btn small" id="qadd">➕ ${t("Qarz qo‘shish")}</button><label class="btn ghost small" style="cursor:pointer">⬆ ${t("Excel/CSV yuklash")}<input type="file" id="qup" accept=".xlsx,.xls,.csv" hidden></label>
        <button class="btn ghost small" id="qtpl">${t("Shablon")}</button><button class="btn ghost small" id="qtest">📝 ${t("Imtihondan o‘tolmaganlarni qo‘shish")}</button><button class="btn ghost small" id="qrem">✈ ${t("Eslatma yuborish")}</button>` : ""}
        <span class="spacer"></span><button class="btn ghost small" id="qx">⬇ Excel</button></div>
      <div style="overflow-x:auto"><table class="ak-tbl"><thead><tr><th>${t("Talaba")}</th><th>${t("Fan")}</th><th>${t("Turi")}</th><th>${t("Muddat")}</th><th>${t("Imtihon")}</th><th>${t("Holat")}</th></tr></thead><tbody>
      ${d.items.length ? d.items.map(r => `<tr class="click" data-id="${r.id}"><td><b>${esc(r.fio || "—")}</b><div class="ak-mini">${esc(r.guruh || "")} · ${esc(r.fakultet || "")}</div></td>
        <td>${esc(r.fan)}<div class="ak-mini">${r.semestr ? esc(r.semestr) + "-" + t("semestr") : ""}${r.kredit ? " · " + r.kredit + " " + t("kredit") : ""}${r.manba === "test" ? " · " + t("imtihon natijasi") : ""}</div></td><td>${esc(t(r.turi_nomi))}</td>
        <td>${r.muddat ? `<span class="ak-st ${r.qoldi == null ? "" : r.qoldi < 0 ? "late" : r.qoldi <= 7 ? "yangi" : "qabul"}">${dd(r.muddat)}</span><div class="ak-mini">${r.qoldi == null ? "" : r.qoldi < 0 ? t("{0} kun o‘tdi", -r.qoldi) : t("{0} kun qoldi", r.qoldi)}</div>` : "—"}</td>
        <td>${dd(r.imtihon_sana)}<div class="ak-mini">${esc(r.joy || "")}</div></td><td>${st(r.holat, t(r.holat_nomi))}${r.baho ? ` <b>${esc(r.baho)}</b>` : ""}</td></tr>`).join("") : `<tr><td colspan="6" class="muted">${t("Qarzdorlar yo‘q")}</td></tr>`}</tbody></table></div></div>`;
    const re = () => qarzTab(box);
    box.querySelectorAll("[data-h]").forEach(x => x.onclick = () => { QF.holat = x.dataset.h; re(); });
    let tmo; box.querySelector("#qq").oninput = e => { clearTimeout(tmo); tmo = setTimeout(() => { QF.q = e.target.value; re(); }, 400); };
    const qf = box.querySelector("#qf"); if (qf) qf.onchange = e => { QF.fakultet = e.target.value; QF.guruh = ""; re(); };
    box.querySelector("#qg").onchange = e => { QF.guruh = e.target.value; re(); };
    box.querySelector("#qh").onchange = e => { QF.holat = e.target.value; re(); };
    box.querySelector("#qx").onclick = async () => { try { dlBlob(await api("/api/akademik/reg/qarz/eksport" + (qs ? "?" + qs : "")), "akademik_qarzdorlar.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    box.querySelectorAll("tr[data-id]").forEach(tr => tr.onclick = () => qarzModal(d.items.find(r => r.id === +tr.dataset.id), d, re));
    if (!d.ish) return;
    box.querySelector("#qadd").onclick = () => qarzModal(null, d, re);
    box.querySelector("#qtpl").onclick = async () => dlBlob(await api("/api/akademik/reg/qarz/shablon"), "qarzdorlar_shablon.xlsx");
    box.querySelector("#qtest").onclick = async () => { try { const r = await api("/api/akademik/reg/qarz/testdan", { method: "POST" }); toast(t("Qo‘shildi: {0}", r.qoshildi), "ok"); re(); } catch (e) { toast(e.message, "bad"); } };
    box.querySelector("#qrem").onclick = async () => { try { const r = await api("/api/akademik/reg/eslatma", { method: "POST" }); toast(t("Eslatma yuborildi: {0}", r.yuborildi), "ok"); } catch (e) { toast(e.message, "bad"); } };
    box.querySelector("#qup").onchange = async e => {
      const fd = new FormData(); fd.append("file", e.target.files[0]);
      try { const r = await api("/api/akademik/reg/qarz/yuklash", { method: "POST", body: fd });
        modal(`<h3>⬆ ${t("Yuklash natijasi")}</h3><p>${t("Qo‘shildi")}: <b>${r.qoshildi}</b> · ${t("Takror (o‘tkazib yuborildi)")}: ${r.takror}${r.boshqa_fakultet ? " · " + t("Boshqa fakultet") + ": " + r.boshqa_fakultet : ""}</p>
          ${r.topilmadi_soni ? `<div class="ak-note warn">${t("Topilmadi")}: ${r.topilmadi_soni}<br>${r.topilmadi.map(x => `${x.qator}-${t("qator")}: ${esc(x.fio || "")}`).join("<br>")}</div>` : ""}
          <div class="row"><span class="spacer"></span><button class="btn" data-close>OK</button></div>`); re();
      } catch (x) { toast(x.message, "bad"); }
    };
  }
  function qarzModal(r, d, after) {
    const e = r || { turi: "yakuniy", holat: "ochiq" };
    let sid = r ? r.student_id : null;
    bigModal(`<h3>${r ? "📘 " + esc(r.fio || "") : "➕ " + t("Akademik qarz qo‘shish")}</h3>
      ${r ? "" : `<div class="field"><label>${t("Talaba (F.I.O yoki guruh bo‘yicha qidiring)")}</label><input id="qs" autocomplete="off"><div id="qsr"></div></div>`}
      <div class="ak-form"><div><label>${t("Fan")}</label><input id="qfn" value="${esc(e.fan || "")}"></div><div><label>${t("Semestr")}</label><input id="qsm" value="${esc(e.semestr || "")}"></div>
        <div><label>${t("Kredit")}</label><input type="number" step="0.5" id="qkr" value="${e.kredit ?? ""}"></div>
        <div><label>${t("Nazorat turi")}</label><select id="qtr">${Object.entries(d.turlar).map(([k, v]) => `<option value="${k}" ${k === e.turi ? "selected" : ""}>${esc(t(v))}</option>`).join("")}</select></div>
        <div><label>${t("Qayta topshirish muddati")}</label><input type="date" id="qmd" value="${e.muddat || ""}"></div><div><label>${t("Imtihon sanasi")}</label><input type="date" id="qis" value="${e.imtihon_sana || ""}"></div>
        <div><label>${t("Xona / joy")}</label><input id="qjy" value="${esc(e.joy || "")}"></div>
        ${r ? `<div><label>${t("Holat")}</label><select id="qho">${Object.entries(d.holatlar).map(([k, v]) => `<option value="${k}" ${k === e.holat ? "selected" : ""}>${esc(t(v))}</option>`).join("")}</select></div><div><label>${t("Baho")}</label><input id="qbh" value="${esc(e.baho || "")}"></div>` : ""}</div>
      <div class="field" style="margin-top:10px"><label>${t("Sabab / izoh")}</label><input id="qsb" value="${esc(e.sabab || "")}"></div>
      <div class="err" id="qe"></div><div class="row">${r && d.ish ? `<button class="btn danger" id="qdl">🗑</button>` : ""}<span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button>${d.ish ? `<button class="btn" id="qsv">${t("Saqlash")}</button>` : ""}</div>`, bg => {
      const s = bg.querySelector("#qs");
      if (s) { let tm; s.oninput = () => { clearTimeout(tm); tm = setTimeout(async () => { const x = await api("/api/akademik/reg/talabalar?q=" + encodeURIComponent(s.value)); bg.querySelector("#qsr").innerHTML = x.items.map(i => `<div class="ak-opt" data-s="${i.id}">${esc(i.fio)} <span class="ak-mini">${esc(i.guruh || "")}</span></div>`).join(""); bg.querySelectorAll("[data-s]").forEach(o => o.onclick = () => { sid = +o.dataset.s; s.value = o.textContent; bg.querySelector("#qsr").innerHTML = ""; }); }, 300); }; }
      const sv = bg.querySelector("#qsv"); if (!sv) return;
      sv.onclick = async () => {
        const body = { student_id: sid, fan: bg.querySelector("#qfn").value, semestr: bg.querySelector("#qsm").value, kredit: bg.querySelector("#qkr").value ? +bg.querySelector("#qkr").value : null, turi: bg.querySelector("#qtr").value,
          muddat: bg.querySelector("#qmd").value, imtihon_sana: bg.querySelector("#qis").value, joy: bg.querySelector("#qjy").value, sabab: bg.querySelector("#qsb").value };
        if (r) { body.holat = bg.querySelector("#qho").value; body.baho = bg.querySelector("#qbh").value; delete body.student_id; }
        try { await api("/api/akademik/reg/qarz" + (r ? "/" + r.id : ""), { method: r ? "PATCH" : "POST", body }); bg.remove(); toast(t("Saqlandi"), "ok"); after(); } catch (x) { bg.querySelector("#qe").textContent = x.message; }
      };
      const dl = bg.querySelector("#qdl"); if (dl) dl.onclick = async () => { if (!window.confirm(t("Qarz yozuvi o‘chirilsinmi?"))) return; await api("/api/akademik/reg/qarz/" + r.id, { method: "DELETE" }); bg.remove(); after(); };
    });
  }
  async function joriyTab(box) {
    const d = await api("/api/akademik/reg/joriy");
    box.innerHTML = `<div class="card"><p class="ak-mini">${t("O‘qituvchilar jurnali bo‘yicha baho olinmagan amaliy, seminar, laboratoriya va mustaqil ta’lim mashg‘ulotlari. Talabalar bularni platforma orqali qayta o‘zlashtiradi.")}</p>
      <div style="overflow-x:auto"><table class="ak-tbl"><thead><tr><th>${t("Talaba")}</th><th>${t("Jami")}</th><th>${t("Amaliy")}</th><th>${t("Seminar")}</th><th>${t("Laboratoriya")}</th><th>${t("Mustaqil ta’lim")}</th><th>${t("Fanlar")}</th><th>${t("Jarayonda")}</th></tr></thead><tbody>
      ${d.items.length ? d.items.map(r => `<tr><td><b>${esc(r.fio)}</b><div class="ak-mini">${esc(r.guruh)} · ${esc(r.fakultet || "")}</div></td><td><b style="color:#e11d48">${r.jami}</b></td><td>${r.amaliy || ""}</td><td>${r.seminar || ""}</td><td>${r.laboratoriya || ""}</td><td>${r.mustaqil || ""}</td>
        <td class="ak-mini">${r.fanlar.map(esc).join(", ")}</td><td>${r.jarayonda ? `<span class="ak-st topshiriq">${r.jarayonda}</span>` : ""}</td></tr>`).join("") : `<tr><td colspan="8" class="muted">${t("Joriy qarzlar yo‘q")}</td></tr>`}</tbody></table></div></div>`;
  }
  async function setTab(box) {
    const [s, r] = await Promise.all([api("/api/akademik/reg/sozlamalar"), api("/api/akademik/reg/rollar")]);
    const can = r.boshqarish;
    box.innerHTML = `<div class="card" style="margin-bottom:12px"><h3>👥 ${t("Registrator ofisi va dekanlar")}</h3>
      <p class="ak-mini">${t("Dekan registrator ofisida faqat o‘z fakultetining talabalarini ko‘radi. Registrator ofisi rahbari barcha fakultetlarni ko‘radi.")}</p>
      <table class="ak-tbl">${r.rollar.length ? r.rollar.map(x => `<tr><td><b>${esc(x.full_name || x.login)}</b></td><td>${x.rol === "dekan" ? t("Dekan") : t("Registrator ofisi rahbari")}</td><td>${esc(x.fakultet || (x.rol === "dekan" ? "—" : t("barcha fakultetlar")))}</td>
        <td>${can ? `<button class="btn ghost small" data-del="${x.user_id}:${x.rol}">✕</button>` : ""}</td></tr>`).join("") : `<tr><td class="muted">${t("Hali hech kim belgilanmagan – hozir barcha rahbariyat xodimlari ishlay oladi.")}</td></tr>`}</table>
      ${can ? `<div class="ak-form" style="margin-top:10px"><div><label>${t("Xodim (rahbariyat)")}</label><select id="ru">${r.rahbariyat.map(u => `<option value="${u.id}">${esc(u.full_name || u.login)}</option>`).join("")}</select></div>
        <div><label>${t("Rol")}</label><select id="rr"><option value="dekan">${t("Dekan")}</option><option value="registrator">${t("Registrator ofisi rahbari")}</option></select></div>
        <div><label>${t("Fakultet")}</label><select id="rf">${r.fakultetlar.map(f => `<option value="${f.id}">${esc(f.name)}</option>`).join("")}</select></div>
        <div style="display:flex;align-items:flex-end"><button class="btn" id="radd">➕ ${t("Belgilash")}</button></div></div>` : ""}</div>
      <div class="card"><h3>⚙ ${t("Ma’lumotnoma sozlamalari")}</h3><div class="ak-form">
        <div><label>${t("Tayyorlash muddati (ish kuni)")}</label><input type="number" id="ss" min="1" max="30" value="${s.sla_kun}"></div>
        <div><label>${t("Olish joyi")}</label><input id="sj" value="${esc(s.joy)}"></div><div><label>${t("Imzo (lavozim)")}</label><input id="si" value="${esc(s.imzo || "")}"></div>
        <div><label>${t("Qarz eslatmasi (kun oldin, vergul bilan)")}</label><input id="se" value="${(s.eslatma_kunlar || []).join(", ")}"></div>
        <div><label><input type="checkbox" id="st" ${s.tg ? "checked" : ""}> ${t("Telegram xabarlari yoqilgan")}</label></div></div>
        <div class="field" style="margin-top:10px"><label>${t("Ma’lumotnoma matni shabloni")}</label><textarea id="sh" rows="6">${esc(s.shablon)}</textarea>
        <span class="ak-mini">{fio} {muassasa} {fakultet} {yonalish} {kurs} {shakl} {guruh} {yil} {qayerga}</span></div>
        <div class="err" id="sse"></div>${can ? `<button class="btn" id="ssv">💾 ${t("Saqlash")}</button>` : ""}</div>`;
    if (!can) return;
    box.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => { const [u, rl] = b.dataset.del.split(":"); await api(`/api/akademik/reg/rollar/${u}/${rl}`, { method: "DELETE" }); setTab(box); });
    const rr = box.querySelector("#rr"); rr.onchange = () => box.querySelector("#rf").disabled = rr.value !== "dekan";
    box.querySelector("#radd").onclick = async () => { try { await api("/api/akademik/reg/rollar", { method: "POST", body: { user_id: +box.querySelector("#ru").value, rol: rr.value, faculty_id: rr.value === "dekan" ? +box.querySelector("#rf").value : null } }); toast(t("Saqlandi"), "ok"); setTab(box); } catch (e) { toast(e.message, "bad"); } };
    box.querySelector("#ssv").onclick = async () => {
      try { await api("/api/akademik/reg/sozlamalar", { method: "PUT", body: { sla_kun: +box.querySelector("#ss").value, joy: box.querySelector("#sj").value, imzo: box.querySelector("#si").value, tg: box.querySelector("#st").checked,
        eslatma_kunlar: box.querySelector("#se").value.split(/[ ,;]+/).filter(Boolean).map(Number), shablon: box.querySelector("#sh").value } }); toast(t("Saqlandi"), "ok"); }
      catch (e) { box.querySelector("#sse").textContent = e.message; }
    };
  }

  /* ================================================================ sahifalar */
  const guard = (roles, fn) => async c => { addCss(); if (!roles.includes(ST.me.role)) { c.innerHTML = `<div class="card"><p>${t("Bu bo‘lim sizning rolingiz uchun emas.")}</p></div>`; return; } try { await fn(c); } catch (e) { c.innerHTML = `<div class="card"><p class="err">${esc(e.message)}</p></div>`; } };
  PAGES.akkalendar = guard(["talaba"], studentCal);
  PAGES.malumotnoma = guard(["talaba"], studentMal);
  PAGES.akjurnal = guard(["oqituvchi"], teacher);
  PAGES.registrator = guard(["rahbariyat", "admin"], registrar);
})();
