/* Kontrakt moduli: talaba – o‘z kontrakti (chegirma, to‘langan, qarz, penya, muddatlar);
   rahbariyat/buxgalteriya – umumiy holat, qarzdorlar, fayl yuklash, qoidalar va narxlar; o‘qituvchi – guruhlaridagi qarzdorlar soni.
   Administratorga to‘lov ma’lumotlari ko‘rsatilmaydi. */
"use strict";
(function () {
  const K = "kontrakt";
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    for (const r of ["talaba", "oqituvchi", "rahbariyat", "admin"]) {
      if (!M[r]) continue;
      const g = M[r][0][1];
      if (!g.some(x => x[0] === K)) g.splice(Math.min(g.length, 2), 0, [K, "💳", r === "talaba" ? t("Mening kontraktim") : r === "admin" ? t("Buxgalteriya roli") : t("Kontrakt")]);
    }
    return M;
  };

  const CSS = `
.kt-hero{border-radius:22px;padding:22px 26px;color:#fff;background:linear-gradient(125deg,#0f766e 0%,#059669 50%,#34d399 100%);margin-bottom:16px;position:relative;overflow:hidden}
.kt-hero.bad{background:linear-gradient(125deg,#9f1239 0%,#e11d48 55%,#fb7185 100%)}
.kt-hero.staff{background:linear-gradient(125deg,#1e3a8a 0%,#2563eb 55%,#60a5fa 100%)}
.kt-hero h2{margin:0 0 4px;font-size:15px;font-weight:600;opacity:.92}
.kt-hero .big{font-size:38px;font-weight:800;letter-spacing:-.5px;line-height:1.15}
.kt-hero .sub{opacity:.95;margin-top:6px}
.kt-hero:after{content:"💳";position:absolute;right:20px;top:4px;font-size:96px;opacity:.16}
.kt-chip{display:inline-block;border-radius:99px;padding:3px 11px;font-size:12px;font-weight:700;background:rgba(255,255,255,.22);margin-right:6px}
.kt-bar{height:10px;border-radius:99px;background:rgba(255,255,255,.28);margin-top:12px;overflow:hidden}.kt-bar i{display:block;height:100%;background:#fff;border-radius:99px}
.kt-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-bottom:14px}
.kt-k{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:12px 14px}
.kt-k .l{font-size:12px;color:var(--ink2)}.kt-k .v{font-size:19px;font-weight:700;margin-top:3px}.kt-k .d{font-size:12px;color:var(--ink2);margin-top:2px}
.kt-k.red .v{color:#e11d48}.kt-k.green .v{color:#059669}.kt-k.blue .v{color:#2563eb}
.kt-tbl{width:100%;border-collapse:collapse;font-size:14px}.kt-tbl td,.kt-tbl th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.kt-tbl th{font-size:12px;color:var(--ink2);font-weight:600}.kt-tbl td.n,.kt-tbl th.n{text-align:right;white-space:nowrap}
.kt-tbl tr.click{cursor:pointer}.kt-tbl tr.click:hover{background:rgba(37,99,235,.06)}
.kt-st{display:inline-block;border-radius:99px;padding:2px 9px;font-size:12px;font-weight:600;white-space:nowrap}
.kt-st.tolandi,.kt-st.toladi{background:#dcfce7;color:#166534}.kt-st.kech_tolandi{background:#fef9c3;color:#854d0e}
.kt-st.kechikdi,.kt-st.qarzdor{background:#ffe4e6;color:#9f1239}.kt-st.qisman,.kt-st.kutilmoqda,.kt-st.muddatida{background:#e0f2fe;color:#075985}
.kt-warn{background:#fff7ed;border:1px solid #fdba74;color:#9a3412;border-radius:14px;padding:10px 14px;margin-bottom:12px}
.kt-next{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.kt-days{font-size:34px;font-weight:800;color:#2563eb;line-height:1}.kt-days small{display:block;font-size:12px;color:var(--ink2);font-weight:500}
.kt-var{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.kt-var>div{border:1px solid var(--line);border-radius:16px;padding:12px 14px;background:var(--surface)}
.kt-var>div.best{border:2px solid #059669;box-shadow:0 6px 18px rgba(5,150,105,.12)}
.kt-var b{display:block;font-size:20px;margin:4px 0}.kt-var .sv{color:#059669;font-weight:700}
.kt-tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}.kt-tabs button{border:1px solid var(--line);background:var(--surface);border-radius:99px;padding:7px 14px;cursor:pointer;font:inherit}
.kt-tabs button.on{background:#2563eb;color:#fff;border-color:#2563eb}
.kt-hbar{display:flex;align-items:flex-end;gap:8px;height:150px;padding-top:10px}.kt-hbar div{flex:1;background:#93c5fd;border-radius:8px 8px 0 0;position:relative;min-width:24px}
.kt-hbar span{position:absolute;bottom:-20px;left:0;right:0;text-align:center;font-size:11px;color:var(--ink2)}
.kt-hbar em{position:absolute;top:-18px;left:0;right:0;text-align:center;font-size:11px;font-style:normal}
.kt-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.kt-form input,.kt-form select,.kt-form textarea{width:100%}
.kt-mini{font-size:12px;color:var(--ink2)}
.kt-alert{border-radius:14px;padding:10px 14px;margin-bottom:10px;background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;font-weight:600}
.kt-alert.hot{background:#fff7ed;border-color:#fdba74;color:#9a3412}.kt-alert.bad{background:#fff1f2;border-color:#fda4af;color:#9f1239}
.kt-att{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;margin-bottom:14px}
.kt-att a,.kt-att div{display:block;border-radius:14px;padding:12px 14px;border:1px solid var(--line);background:var(--surface);text-decoration:none;color:inherit}
.kt-att .r{border-color:#fda4af;background:#fff1f2}.kt-att .y{border-color:#fdba74;background:#fff7ed}.kt-att .b{border-color:#93c5fd;background:#eff6ff}
.kt-lv{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}
.kt-lv button{border:2px solid var(--line);border-radius:16px;padding:12px;background:var(--surface);text-align:left;cursor:pointer;font:inherit}
.kt-lv button.on{border-color:#e11d48}.kt-lv b{display:block;font-size:22px}
.kt-x{display:inline-block;min-width:34px;text-align:center;border-radius:8px;padding:2px 6px;font-weight:700;font-size:12px}
.kt-x.h{background:#ffe4e6;color:#9f1239}.kt-x.m{background:#fef9c3;color:#854d0e}.kt-x.l{background:#dcfce7;color:#166534}
.kt-ck{display:grid;grid-template-columns:110px 1fr auto;gap:12px;align-items:center;border:1px solid var(--line);border-radius:16px;padding:10px;margin-bottom:8px;background:var(--surface)}
.kt-ck img,.kt-ck .pdf{width:110px;height:80px;object-fit:cover;border-radius:10px;background:#f1f5f9;display:flex;align-items:center;justify-content:center;font-size:28px;cursor:pointer}
.kt-ai{background:linear-gradient(120deg,#f5f3ff,#eef2ff);border:1px solid #c4b5fd;border-radius:12px;padding:8px 10px;margin-top:6px;font-size:13px}
.kt-ai.warn{background:#fff7ed;border-color:#fdba74}
@media(max-width:640px){.kt-ck{grid-template-columns:80px 1fr}.kt-ck img,.kt-ck .pdf{width:80px;height:64px}}
@media(max-width:640px){.kt-hero .big{font-size:30px}.kt-tbl{font-size:13px}}`;
  const addCss = () => { if (!document.getElementById("kt-css")) { const s = document.createElement("style"); s.id = "kt-css"; s.textContent = CSS; document.head.appendChild(s); } };
  const som = v => (Math.round(v || 0)).toLocaleString("ru-RU").replace(/[  ,]/g, " ") + " " + t("so‘m");
  const dd = s => s ? String(s).slice(0, 10).split("-").reverse().join(".") : "—";
  const ST_N = () => ({ tolandi: t("To‘landi"), kech_tolandi: t("Kechikib to‘landi"), kechikdi: t("Kechikdi"), qisman: t("Qisman"), kutilmoqda: t("Kutilmoqda"),
    toladi: t("To‘liq to‘lagan"), qarzdor: t("Qarzdor"), muddatida: t("Muddati kelmagan") });
  const st = k => `<span class="kt-st ${k}">${esc(ST_N()[k] || k)}</span>`;
  const REJA = () => ({ toliq: t("To‘liq (bir yo‘la)"), "2": t("Ikkiga bo‘lib"), "4": t("To‘rtga bo‘lib") });
  const kk = (l, v, d, cls) => `<div class="kt-k ${cls || ""}"><div class="l">${l}</div><div class="v">${v}</div>${d ? `<div class="d">${d}</div>` : ""}</div>`;
  const dlBlob = (blob, name) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); };
  const daysTo = s => Math.round((new Date(s + "T00:00:00") - new Date(new Date().toDateString())) / 864e5);

  function penyaText(q) {
    const p = q.penya;
    if (!p.yoqilgan) return t("Penya hisoblanmaydi.");
    return t("Penya = muddati o‘tgan qoldiq × {0}% × kechikkan kunlar soni (to‘lov kuni ham hisobga olinadi). Bir bosqich uchun penya shu bosqich summasining {1}% idan oshmaydi.", p.kunlik_foiz, p.max_foiz)
      + (p.imtiyozli_kun ? " " + t("Muddatdan keyingi {0} kun penyasiz.", p.imtiyozli_kun) : "");
  }
  const grafikTbl = g => `<div style="overflow-x:auto"><table class="kt-tbl"><thead><tr><th>№</th><th>${t("Muddat")}</th><th class="n">${t("Summa")}</th><th class="n">${t("To‘landi")}</th><th class="n">${t("Qoldiq")}</th><th>${t("Holat")}</th><th class="n">${t("Kechikish")}</th><th class="n">${t("Penya")}</th></tr></thead><tbody>
    ${g.map(p => `<tr><td>${p.n}</td><td>${dd(p.muddat)}</td><td class="n">${som(p.summa)}</td><td class="n">${som(p.tolandi)}</td><td class="n">${som(p.qoldiq)}</td><td>${st(p.holat)}</td>
      <td class="n">${p.kechikkan_kun ? p.kechikkan_kun + " " + t("kun") : p.yopildi && p.yopildi > p.muddat ? Math.round((new Date(p.yopildi) - new Date(p.muddat)) / 864e5) + " " + t("kun") : "—"}</td><td class="n">${p.penya ? som(p.penya) : "—"}</td></tr>`).join("")}</tbody></table></div>`;
  const variantsHtml = (vs, title) => vs && vs.length ? `<div class="card"><h3>💡 ${title || t("Tejash maslahatchisi: to‘lov usullari solishtiruvi")}</h3>
    <div class="kt-var">${vs.map((v, i) => `<div class="${i === 0 && v.tejash ? "best" : ""}"><span class="kt-mini">${esc(t(v.nomi))}${v.foiz ? " · " + v.foiz + "%" : ""}</span><b>${som(v.jami)}</b>
      ${v.tejash ? `<span class="sv">−${som(v.tejash)} ${t("tejaysiz")}</span>` : `<span class="kt-mini">${t("chegirmasiz")}</span>`}<div class="kt-mini">${t("muddat")}: ${dd(v.muddat)}</div></div>`).join("")}</div></div>` : "";

  /* ------------------------------------------------------------ talaba */
  const CH_ST = () => ({ yangi: t("Ko‘rib chiqilmoqda"), qabul: t("Qabul qilindi"), rad: t("Rad etildi") });
  const chSt = k => `<span class="kt-st ${k === "qabul" ? "tolandi" : k === "rad" ? "kechikdi" : "kutilmoqda"}">${esc(CH_ST()[k] || k)}</span>`;
  function eslHtml(es) {
    return (es || []).map(e => e.tur === "muddat"
      ? `<div class="kt-alert ${e.kun <= 3 ? "hot" : ""}">⏰ ${e.kun > 0 ? t("{0} gacha {1} to‘lashingiz kerak – {2} kun qoldi.", dd(e.muddat), som(e.summa), e.kun) : t("Bugun oxirgi kun: {0} to‘lashingiz kerak.", som(e.summa))}</div>`
      : `<div class="kt-alert bad">⚠ ${t("To‘lov {0} kun kechikdi: muddati o‘tgan qarz {1}, penya {2}.", e.kun, som(e.summa), som(e.penya || 0))}</div>`).join("");
  }
  /* rasmni yuborishdan oldin siqish (JPEG, eng uzun tomoni 1800 px) – PDF va HEIC o‘zgarmaydi */
  async function prepFile(f) {
    if (!/^image\/(png|jpeg|jpg|webp|gif)$/i.test(f.type) || f.size < 350000) return f;
    try {
      const bmp = await createImageBitmap(f); const k = Math.min(1, 1800 / Math.max(bmp.width, bmp.height));
      const cv = document.createElement("canvas"); cv.width = Math.round(bmp.width * k); cv.height = Math.round(bmp.height * k);
      const x = cv.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, cv.width, cv.height); x.drawImage(bmp, 0, 0, cv.width, cv.height);
      const b = await new Promise(r => cv.toBlob(r, "image/jpeg", .85));
      return b ? new File([b], f.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" }) : f;
    } catch (e) { return f; }
  }
  function chekCard(d) {
    return `<div class="card" id="kchek"><h3>📤 ${t("To‘lov chekini yuborish")}</h3>
      <p class="kt-mini">${t("To‘lov qilgach chek rasmini yoki PDF faylini yuklang (JPG, PNG, WEBP, HEIC, PDF, 8 MB gacha). Buxgalteriya tekshirib tasdiqlaydi va kontraktingiz yangilanadi.")}</p>
      <div class="kt-form"><input type="file" id="kcf" accept="image/*,application/pdf,.pdf,.heic,.heif"><input id="kcs2" type="number" placeholder="${t("To‘lov summasi")}">
        <input id="kcd" type="date" value="${esc(d.bugun || "")}"><input id="kci" placeholder="${t("Izoh (ixtiyoriy)")}"><button class="btn" id="kcsend">📤 ${t("Yuborish")}</button></div>
      <div class="err" id="kcerr"></div>
      ${(d.cheklar || []).length ? `<div style="overflow-x:auto"><table class="kt-tbl"><thead><tr><th>${t("Yuborilgan")}</th><th class="n">${t("Summa")}</th><th>${t("Sana")}</th><th>${t("Holat")}</th><th></th></tr></thead><tbody>
        ${d.cheklar.map(c => `<tr><td>${esc(fdate(c.created_at))}</td><td class="n">${c.summa ? som(c.summa) : "—"}</td><td>${dd(c.sana)}</td><td>${chSt(c.holat)}${c.javob ? `<div class="kt-mini">${esc(c.javob)}</div>` : ""}</td>
          <td><a class="btn ghost small" href="/api/kontrakt/chek/${c.id}/fayl" target="_blank" rel="noopener">${t("Ko‘rish")}</a>${c.holat === "yangi" ? ` <button class="btn ghost small" data-cdel="${c.id}">✕</button>` : ""}</td></tr>`).join("")}</tbody></table></div>` : ""}</div>`;
  }
  function bindChek(c) {
    const b = c.querySelector("#kcsend"); if (!b) return;
    b.onclick = async () => {
      const f = c.querySelector("#kcf").files[0]; const err = c.querySelector("#kcerr");
      if (!f) { err.textContent = t("Chek faylini tanlang"); return; }
      b.disabled = true; b.textContent = t("Yuklanmoqda…");
      try {
        const fd = new FormData(); fd.append("file", await prepFile(f)); fd.append("summa", c.querySelector("#kcs2").value); fd.append("sana", c.querySelector("#kcd").value); fd.append("izoh", c.querySelector("#kci").value);
        await api("/api/kontrakt/chek", { method: "POST", body: fd }); toast(t("Chek yuborildi. Buxgalteriya tekshiradi."), "ok"); PAGES[K](c);
      } catch (e) { err.textContent = e.message; b.disabled = false; b.textContent = "📤 " + t("Yuborish"); }
    };
    c.querySelectorAll("[data-cdel]").forEach(x => x.onclick = async () => { try { await api("/api/kontrakt/chek/" + x.dataset.cdel, { method: "DELETE" }); PAGES[K](c); } catch (e) { toast(e.message, "bad"); } });
  }
  const rekHtml = r => r ? `<div class="card"><h3>🏦 ${t("To‘lov rekvizitlari")}</h3><pre style="white-space:pre-wrap;font:inherit">${esc(r)}</pre>
    <button class="btn ghost small" id="krcopy">📋 ${t("Nusxa olish")}</button></div>` : "";
  const bindRek = (c, r) => { const b = c.querySelector("#krcopy"); if (b) b.onclick = () => navigator.clipboard.writeText(r).then(() => toast(t("Nusxa olindi"), "ok")); };

  async function student(c) {
    const d = await api("/api/kontrakt/me");
    const q = d.qoidalar;
    const warn = !q.namuna_tasdiq ? `<div class="kt-warn">⚠ ${t("Penya va to‘lov muddatlari shartnoma namunasi asosida hali tasdiqlanmagan: hozirgi raqamlar taxminiy.")}</div>` : "";
    if (!d.bor) {
      c.innerHTML = `<div class="kt-hero staff"><h2>${t("Mening kontraktim")} · ${esc(q.yil)}</h2><div class="big">${t("Ma’lumot hali yuklanmagan")}</div>
        <div class="sub">${t("Buxgalteriya kontrakt ma’lumotlarini muntazam (har 2 kunda) yangilaydi. Ma’lumotingiz shu yerda paydo bo‘ladi.")}</div></div>
        ${chekCard(d)}${variantsHtml(d.variantlar, t("Sizning yo‘nalishingiz bo‘yicha to‘lov variantlari"))}
        <div class="card"><h3>🧮 ${t("Kontrakt kalkulyatori")}</h3><div class="kt-form" id="kcal"></div><div id="kcalr"></div></div>${rekHtml(d.rekvizit)}`;
      calculator(c); bindChek(c); bindRek(c, d.rekvizit);
      return;
    }
    const h = d.hisob, s = d.shartnoma;
    const bad = h.holat === "qarzdor";
    const nx = h.keyingi;
    c.innerHTML = `${warn}${eslHtml(d.eslatmalar)}<div class="kt-hero ${bad ? "bad" : ""}"><h2>${t("Jami to‘lanadigan summa")} · ${esc(q.yil)}</h2><div class="big">${som(h.jami)}</div>
      <div class="sub"><span class="kt-chip">${esc(ST_N()[h.holat])}</span>${h.chegirma_foiz ? `<span class="kt-chip">−${h.chegirma_foiz}% ${t("chegirma")}</span>` : ""}<span class="kt-chip">${esc(REJA()[h.reja] || "")}</span></div>
      <div class="kt-bar"><i style="width:${Math.round(h.foiz_tolangan * 100)}%"></i></div>
      <div class="sub">${t("Jami to‘langan")}: <b>${som(h.tolangan)}</b> (${Math.round(h.foiz_tolangan * 100)}%) · ${t("Ma’lumot yangilangan")}: ${esc(fdate(d.yangilangan) || "—")}</div></div>
      <div class="kt-grid">
        ${kk(t("Kontrakt summasi"), som(h.summa), [s.yonalish, s.shakl ? t(s.shakl) : "", s.kurs ? s.kurs + "-" + t("kurs") : ""].filter(Boolean).join(" · "))}
        ${kk(t("Chegirma"), h.chegirma_foiz ? `−${som(h.chegirma_summa)}` : "—", h.chegirma_foiz ? `${h.chegirma_foiz}% · ${esc(t(h.chegirma_nomi || ""))}` : (h.chegirma_mumkin ? t("Chegirma qo‘llanmagan") : t("Bu ta’lim shakli uchun chegirma yo‘q")), "green")}
        ${h.imtiyoz ? kk(t("Imtiyoz"), `−${som(h.imtiyoz)}`, esc(h.imtiyoz_nomi || ""), "green") : ""}
        ${kk(t("To‘lanishi kerak"), som(h.tolanishi_kerak), t("chegirma va imtiyozdan keyin"), "blue")}
        ${kk(t("Jami to‘langan"), som(h.tolangan), d.tolovlar.length + " " + t("ta to‘lov"), "green")}
        ${kk(t("Qoldiq"), som(h.qoldiq), "")}
        ${kk(t("Muddati o‘tgan qarz"), som(h.muddati_otgan), h.kechikkan_kun ? t("{0} kun kechikdi", h.kechikkan_kun) : t("kechikish yo‘q"), h.muddati_otgan ? "red" : "")}
        ${kk(t("Penya"), som(h.penya_qoldiq), h.penya_tolangan ? t("to‘langan penya: {0}", som(h.penya_tolangan)) : "", h.penya_qoldiq ? "red" : "")}
        ${kk(t("Jami to‘lanadigan"), som(h.jami), t("qoldiq + penya"), h.jami ? "red" : "green")}
      </div>
      ${nx ? `<div class="card"><div class="kt-next"><div class="kt-days">${Math.max(0, daysTo(nx.muddat))}<small>${t("kun qoldi")}</small></div>
        <div><b>${t("Keyingi to‘lov")}: ${som(nx.qoldiq)}</b><div class="kt-mini">${t("muddat")}: ${dd(nx.muddat)} · ${nx.n}-${t("bosqich")}</div>
        <div class="kt-mini">${t("Muddatida to‘lasangiz penya hisoblanmaydi.")}</div></div></div></div>` : ""}
      ${chekCard(d)}
      <div class="card"><h3>📅 ${t("To‘lov grafigi")}</h3>${grafikTbl(h.grafik)}</div>
      <div class="card"><h3>⚖ ${t("Penya qanday hisoblanadi")}</h3><p>${esc(penyaText(q))}</p>
        ${h.penya ? `<p class="kt-mini">${t("Hisoblangan penya")}: <b>${som(h.penya)}</b>${h.penya_tolangan ? " · " + t("to‘langan") + ": " + som(h.penya_tolangan) : ""}</p>` : ""}</div>
      <div class="card"><h3>🧾 ${t("To‘lovlar tarixi")}</h3>${d.tolovlar.length ? `<table class="kt-tbl"><thead><tr><th>${t("Sana")}</th><th class="n">${t("Summa")}</th><th>${t("Hujjat")}</th></tr></thead><tbody>
        ${d.tolovlar.map(p => `<tr><td>${dd(p.sana)}</td><td class="n">${som(p.summa)}</td><td>${esc(p.manba === "chek" ? t("chek orqali") : p.hujjat || (p.manba === "yuklash-jami" ? t("buxgalteriya ma’lumoti") : ""))}</td></tr>`).join("")}
        <tr><td><b>${t("Jami")}</b></td><td class="n"><b>${som(h.tolangan)}</b></td><td></td></tr></tbody></table>` : `<p class="muted">${t("Hali to‘lov qayd etilmagan.")}</p>`}</div>
      ${variantsHtml(d.variantlar)}
      <div class="card"><h3>📜 ${t("Shartnoma shartlari")}</h3>
        <p>${t("Shartnoma")}: <b>${esc(s.shartnoma_no || "—")}</b>${s.sana ? " · " + dd(s.sana) : ""} · ${t("To‘lov turi")}: <b>${esc(REJA()[h.reja])}</b></p>
        <ul>${q.chegirmalar.map(x => `<li>${esc(t(x.nomi))}: <b>${x.foiz}%</b> ${t("chegirma")} (${dd(x.muddat)} ${t("gacha")})</li>`).join("")}<li>${t("To‘rtga bo‘lib to‘lashda chegirma yo‘q")}</li>
          ${(q.imtiyozlar || []).map(x => `<li>${esc(x.nomi)}: <b>${x.foiz ? x.foiz + "%" : som(x.summa)}</b></li>`).join("")}</ul>
        ${q.shartlar ? `<pre style="white-space:pre-wrap;font:inherit">${esc(q.shartlar)}</pre>` : ""}</div>
      ${rekHtml(d.rekvizit)}
      <div class="row"><a class="btn ghost" href="#/murojaat">✉ ${t("Kontrakt bo‘yicha savol berish")}</a></div>`;
    bindChek(c); bindRek(c, d.rekvizit);
  }

  /* ------------------------------------------------------------ o‘qituvchi */
  async function teacher(c) {
    const g = await api("/api/kontrakt/guruhlarim");
    c.innerHTML = `<div class="kt-hero staff"><h2>${t("Kontrakt")}</h2><div class="big">${g.reduce((a, x) => a + x.qarzdorlar, 0)} ${t("qarzdor")}</div>
      <div class="sub">${t("Kurator sifatida guruhlaringizdagi qarzdorlar soni. Summalar faqat buxgalteriya va rahbariyatga ko‘rinadi.")}</div></div>
      <div class="card"><table class="kt-tbl"><thead><tr><th>${t("Guruh")}</th><th class="n">${t("Kontrakt bo‘yicha talabalar")}</th><th class="n">${t("Qarzdorlar")}</th></tr></thead><tbody>
      ${g.map(x => `<tr><td>${esc(x.guruh)}</td><td class="n">${x.talabalar}</td><td class="n">${x.qarzdorlar ? `<span class="kt-st qarzdor">${x.qarzdorlar}</span>` : "0"}</td></tr>`).join("") || `<tr><td colspan="3" class="muted">${t("Guruh biriktirilmagan")}</td></tr>`}</tbody></table></div>`;
  }

  /* ------------------------------------------------------------ rahbariyat / buxgalteriya */
  let TAB = "umumiy", FIL = { q: "", holat: "", fakultet: "", kurs: "", yonalish: "", kafedra: "" }, QF = { daraja_: "", xavf_: "" }, CF = { holat: "yangi", kun: "" };
  let BUX = false;
  const xv = v => `<span class="kt-x ${v >= 60 ? "h" : v >= 30 ? "m" : "l"}" title="${t("To‘lov xavfi (0–100)")}">${v}</span>`;
  const roNote = () => BUX ? "" : `<div class="kt-warn">👁 ${t("Siz faqat ko‘rasiz. Yuklash, tahrirlash va cheklarni tasdiqlash – buxgalteriya roli uchun.")}</div>`;
  async function staff(c) {
    try { BUX = (await api("/api/kontrakt/rol")).buxgalter; } catch (e) { BUX = false; }
    const tabs = [["umumiy", "📊 " + t("Umumiy holat")], ["qarzdorlar", "⚠ " + t("Qarzdorlar")], ["cheklar", "🧾 " + t("To‘lov cheklari")], ["talabalar", "👥 " + t("Talabalar")],
      ["yuklash", "⇪ " + t("Buxgalteriya yuklashi")], ["sozlama", "⚙ " + t("Qoidalar va penya")], ["narx", "🏷 " + t("Narxlar")]];
    c.innerHTML = `<div class="kt-tabs">${tabs.map(([k, l]) => `<button data-tab="${k}" class="${TAB === k ? "on" : ""}">${l}<span data-badge="${k}"></span></button>`).join("")}</div><div id="ktb"></div>`;
    c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { TAB = b.dataset.tab; staff(c); });
    const box = c.querySelector("#ktb");
    box.innerHTML = `<p class="muted">${t("Yuklanmoqda…")}</p>`;
    try { await ({ umumiy: overview, qarzdorlar: debtors, cheklar: checks, talabalar: list, yuklash: upload, sozlama: settings, narx: prices })[TAB](box, c); }
    catch (e) { box.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
  }
  const go = (c, tab, f) => { TAB = tab; if (f) Object.assign(tab === "qarzdorlar" ? QF : tab === "cheklar" ? CF : FIL, f); staff(c); };

  async function overview(box, c) {
    const d = await api("/api/kontrakt/royxat");
    const j = d.svod.jami;
    const mx = Math.max(1, ...d.prognoz.map(x => x.summa));
    const brk = (key, title) => d.svod[key] && d.svod[key].length ? `<div class="card"><h3>${title}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${title}</th><th class="n">${t("Talaba")}</th><th class="n">${t("To‘lanishi kerak")}</th><th class="n">${t("To‘langan")}</th><th class="n">%</th><th class="n">${t("Muddati o‘tgan")}</th><th class="n">${t("Penya")}</th><th class="n">${t("Qarzdorlar")}</th></tr></thead><tbody>
      ${d.svod[key].map(r => `<tr><td>${esc(r.nomi)}</td><td class="n">${r.soni}</td><td class="n">${som(r.tolanishi_kerak)}</td><td class="n">${som(r.tolangan)}</td><td class="n">${Math.round(r.yigish_foizi * 100)}%</td><td class="n">${som(r.muddati_otgan)}</td><td class="n">${som(r.penya)}</td><td class="n">${r.qarzdorlar}</td></tr>`).join("")}</tbody></table></div></div>` : "";
    const att = [];
    if (d.eski) att.push(`<div class="y">🕘 <b>${t("Ma’lumot 2 kundan beri yangilanmagan")}</b><div class="kt-mini">${t("Buxgalteriya yangi faylni yuklashi kerak")}</div></div>`);
    if (d.cheklar_yangi) att.push(`<a href="javascript:void 0" class="b" data-go="cheklar">🧾 <b>${t("{0} ta yangi to‘lov cheki", d.cheklar_yangi)}</b><div class="kt-mini">${t("Tekshirish va tasdiqlash kerak")}</div></a>`);
    if (d.svod.xavf.yuqori) att.push(`<a href="javascript:void 0" class="r" data-go="xavf">🔥 <b>${t("{0} talaba yuqori xavf guruhida", d.svod.xavf.yuqori)}</b><div class="kt-mini">${t("Uzoq kechikish yoki katta qarz")}</div></a>`);
    if (d.guruh_past.length) att.push(`<div class="r">📉 <b>${t("To‘lovi eng past guruhlar")}</b><div class="kt-mini">${d.guruh_past.map(g => `${esc(g.nomi)} – ${Math.round(g.yigish_foizi * 100)}%`).join(" · ")}</div></div>`);
    box.innerHTML = `${!d.namuna_tasdiq ? `<div class="kt-warn">⚠ ${t("Penya qoidalari shartnoma namunasi asosida hali tasdiqlanmagan. «Qoidalar va penya» bo‘limida sozlang.")}</div>` : ""}
      <div class="kt-hero staff"><h2>${t("Kontrakt to‘lovlari")} · ${esc(d.yil)}</h2><div class="big">${Math.round(j.yigish_foizi * 100)}% ${t("yig‘ildi")}</div>
        <div class="sub">${som(j.tolangan)} / ${som(j.tolanishi_kerak)} · ${t("Ma’lumot yangilangan")}: ${esc(fdate(d.yangilangan) || "—")}</div>
        <div class="kt-bar"><i style="width:${Math.round(j.yigish_foizi * 100)}%"></i></div></div>
      ${att.length ? `<h3>⚡ ${t("Diqqat talab qiladi")}</h3><div class="kt-att">${att.join("")}</div>` : ""}
      <div class="kt-grid">${kk(t("Talabalar"), j.soni, t("{0} to‘liq to‘lagan", j.toladi))}${kk(t("Kontrakt summasi"), som(j.kontrakt))}${kk(t("Berilgan chegirmalar"), som(j.chegirma), "", "green")}
        ${kk(t("Jami to‘langan"), som(j.tolangan), "", "green")}${kk(t("Qoldiq"), som(j.qoldiq), "", "blue")}${kk(t("Muddati o‘tgan qarz"), som(j.muddati_otgan), t("{0} qarzdor", j.qarzdorlar), "red")}${kk(t("Penya"), som(j.penya), "", "red")}
        ${kk(t("Xavf guruhi"), `${d.svod.xavf.yuqori} / ${d.svod.xavf.orta}`, t("yuqori / o‘rta"), "red")}</div>
      ${d.prognoz.length ? `<div class="card"><h3>📈 ${t("Kutilayotgan tushum (to‘lov grafigi bo‘yicha)")}</h3><p class="kt-mini">${t("Ko‘k – grafik bo‘yicha, quyuq – talabalar xavfini hisobga olgan ehtimoliy tushum")}</p>
        <div class="kt-hbar" style="margin-bottom:24px">${d.prognoz.map(p => `<div style="height:${Math.max(4, p.summa / mx * 100)}%${p.oy[0] === "m" ? ";background:#fda4af" : ""}"><i style="position:absolute;left:0;right:0;bottom:0;height:${Math.round(p.ehtimol / Math.max(1, p.summa) * 100)}%;background:rgba(30,64,175,.45);border-radius:8px 8px 0 0"></i><em>${(p.summa / 1e6).toFixed(1)}M</em><span>${esc(p.oy[0] === "m" ? t("Muddati o‘tgan") : p.oy)}</span></div>`).join("")}</div></div>` : ""}
      ${brk("daraja", t("Qarz darajasi"))}${brk("fakultet", t("Fakultet"))}${brk("kafedra", t("Kafedra"))}${brk("yonalish", t("Yo‘nalish"))}${brk("kurs", t("Kurs"))}${brk("shakl", t("Ta’lim shakli"))}`;
    box.querySelectorAll("[data-go]").forEach(a => a.onclick = () => a.dataset.go === "xavf" ? go(c, "qarzdorlar", { xavf_: "yuqori", daraja_: "" }) : go(c, "cheklar", { holat: "yangi" }));
  }

  const rowTbl = (rows, extra) => `<div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th>${t("Yo‘nalish")}</th><th>${t("Fakultet")} / ${t("Kafedra")}</th><th class="n">${t("To‘lanishi kerak")}</th><th class="n">${t("To‘langan")}</th><th class="n">${t("Muddati o‘tgan")}</th><th class="n">${t("Kun")}</th><th class="n">${t("Penya")}</th><th class="n">${t("Jami")}</th><th>${t("Holat")}</th>${extra ? `<th class="n">${t("Xavf")}</th>` : ""}</tr></thead><tbody>
      ${rows.map(r => `<tr class="click" data-sid="${r.sid}"><td>${esc(r.fio || "—")}<div class="kt-mini">${esc(r.shartnoma_no || "")}${r.kurs ? " · " + r.kurs + "-" + t("kurs") : ""}</div></td><td>${esc(r.guruh || "—")}</td><td>${esc(r.yonalish || "—")}</td><td>${esc(r.fakultet || "—")}<div class="kt-mini">${esc(r.kafedra || "")}</div></td>
        <td class="n">${som(r.tolanishi_kerak)}</td><td class="n">${som(r.tolangan)}<div class="kt-mini">${Math.round(r.foiz_tolangan * 100)}%</div></td>
        <td class="n">${r.muddati_otgan ? som(r.muddati_otgan) : "—"}</td><td class="n">${r.kechikkan_kun || "—"}</td><td class="n">${r.penya_qoldiq ? som(r.penya_qoldiq) : "—"}</td><td class="n"><b>${som(r.jami)}</b></td>
        <td>${st(r.holat)}${r.daraja ? `<div class="kt-mini">${esc(t(r.daraja))}</div>` : ""}</td>${extra ? `<td class="n">${xv(r.xavf)}</td>` : ""}</tr>`).join("") || `<tr><td colspan="12" class="muted">${t("Ma’lumot yo‘q")}</td></tr>`}</tbody></table></div>`;
  const bindRows = (box, after) => box.querySelectorAll("[data-sid]").forEach(tr => tr.onclick = () => detail(+tr.dataset.sid, after));

  async function debtors(box, c) {
    const qs = new URLSearchParams(Object.assign({ holat: "qarzdor" }, Object.fromEntries(Object.entries(QF).filter(([, v]) => v)))).toString();
    const d = await api("/api/kontrakt/royxat?" + qs);
    const lv = d.svod.daraja.filter(x => x.nomi !== "—");
    const order = d.darajalar.map(x => x.nomi).concat(["Penya"]);
    lv.sort((a, b) => order.indexOf(a.nomi) - order.indexOf(b.nomi));
    const sum = d.rows.reduce((a, r) => a + r.jami, 0);
    box.innerHTML = `<div class="kt-hero bad"><h2>${t("Qarzdorlar")} · ${esc(d.yil)}</h2><div class="big">${d.jami_soni} ${t("talaba")}</div><div class="sub">${t("Jami qarz (penya bilan)")}: <b>${som(sum)}</b></div></div>
      <div class="kt-lv"><button data-lv="" class="${!QF.daraja_ ? "on" : ""}"><span class="kt-mini">${t("Barchasi")}</span><b>${d.svod.jami.qarzdorlar}</b></button>
        ${lv.map(x => `<button data-lv="${esc(x.nomi)}" class="${QF.daraja_ === x.nomi ? "on" : ""}"><span class="kt-mini">${esc(t(x.nomi))}${x.nomi !== "Penya" ? ` (${d.darajalar.find(z => z.nomi === x.nomi)?.kun || ""}+ ${t("kun")})` : ""}</span><b>${x.qarzdorlar}</b><span class="kt-mini">${som(x.muddati_otgan + x.penya)}</span></button>`).join("")}</div>
      <div class="card"><div class="kt-form"><select id="kxv"><option value="">${t("Barcha xavf darajalari")}</option>${[["yuqori", t("Yuqori xavf (60+)")], ["orta", t("O‘rta xavf (30–59)")], ["past", t("Past xavf")]].map(([k, l]) => `<option value="${k}" ${QF.xavf_ === k ? "selected" : ""}>${l}</option>`).join("")}</select>
        <button class="btn ghost" id="kdexp">⇩ ${t("Qarzdorlar ro‘yxati (Excel)")}</button>${BUX ? `<button class="btn ghost" id="kdrem">✈ ${t("Telegram eslatmasini hozir yuborish")}</button>` : ""}</div>
        <p class="kt-mini">${t("Xavf balli: kechikkan kunlar, muddati o‘tgan qarz ulushi, avval kechiktirganlar soni va grafikdan orqada qolishdan hisoblanadi.")}</p></div>
      <div class="card">${rowTbl(d.rows, true)}</div>`;
    box.querySelectorAll("[data-lv]").forEach(b => b.onclick = () => { QF.daraja_ = b.dataset.lv; debtors(box, c); });
    box.querySelector("#kxv").onchange = e => { QF.xavf_ = e.target.value; debtors(box, c); };
    box.querySelector("#kdexp").onclick = async () => { try { dlBlob(await api("/api/kontrakt/eksport?holat=qarzdor"), "kontrakt_qarzdorlar.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    const rb = box.querySelector("#kdrem"); if (rb) rb.onclick = async () => { try { const r = await api("/api/kontrakt/eslatma", { method: "POST" }); toast(r.tg === false ? t("Telegram bot ulanmagan") : t("Yuborildi: {0}", r.sent), "ok"); } catch (e) { toast(e.message, "bad"); } };
    bindRows(box, () => debtors(box, c));
  }

  /* ---------- to‘lov cheklari va AI tahlil */
  const GAPI = "https://generativelanguage.googleapis.com/v1beta/";
  function gAuth(cn, url) { const h = {}; if (cn.mode === "q") url += (url.includes("?") ? "&" : "?") + "key=" + encodeURIComponent(cn.key); else if (cn.mode === "b") h.Authorization = "Bearer " + cn.key; else h["x-goog-api-key"] = cn.key; return [url, h]; }
  const b64 = blob => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(",")[1]); r.onerror = rej; r.readAsDataURL(blob); });
  async function aiCheck(ch) {
    const cn = await api("/api/kontrakt/ai-ulanish");
    const blob = await api(`/api/kontrakt/chek/${ch.id}/fayl`);
    const mime = ch.mime === "image/heic" || ch.mime === "image/heif" ? ch.mime : blob.type || ch.mime;
    const prompt = `Siz universitet buxgalteriyasi uchun to‘lov cheki (kvitansiya, bank/Click/Payme/Uzum chek, to‘lov topshirig‘i) tahlilchisisiz.
Rasm yoki PDF dagi chekdan quyidagilarni aniqlang va FAQAT JSON qaytaring:
{"summa": son (so‘m, butun), "sana": "YYYY-MM-DD", "hujjat": "tranzaksiya/chek raqami", "tolovchi": "to‘lovchi F.I.Sh.", "oluvchi": "qabul qiluvchi tashkilot", "hisob": "oluvchi hisob raqami", "bank": "bank yoki to‘lov tizimi", "maqsad": "to‘lov maqsadi matni", "talaba_mos": true/false, "rekvizit_mos": true/false/null, "ishonch": 0..1, "ogohlantirish": "shubhali holatlar (tahrir izlari, summa yoki sana mos emas, boshqa oluvchi, takroriy chek) yoki bo‘sh", "xulosa": "1-2 jumla o‘zbekcha"}
Talaba kiritgan ma’lumot: F.I.Sh.: ${ch.fio || "-"}; summa: ${ch.summa || "-"}; sana: ${ch.sana || "-"}.
Universitet rekvizitlari: ${cn.rekvizit || "kiritilmagan"}.`;
    const models = [cn.model, "models/gemini-2.5-flash", "models/gemini-2.0-flash"].filter((x, i, a) => x && a.indexOf(x) === i);
    let last;
    for (const m of models) {
      try {
        const [u, h] = gAuth(cn, GAPI + m + ":generateContent");
        const r = await fetch(u, { method: "POST", headers: Object.assign({ "Content-Type": "application/json" }, h),
          body: JSON.stringify({ contents: [{ role: "user", parts: [{ text: prompt }, { inline_data: { mime_type: mime, data: await b64(blob) } }] }], generationConfig: { temperature: 0.1, responseMimeType: "application/json" } }) });
        const j = await r.json();
        if (!r.ok) throw new Error("AI: " + ((j.error && j.error.message) || r.status));
        const txt = ((((j.candidates || [])[0] || {}).content || {}).parts || []).map(p => p.text || "").join("").replace(/^\s*```(?:json)?|```\s*$/g, "");
        const out = JSON.parse(txt); out.model = m.replace(/^models\//, ""); out.vaqt = new Date().toISOString();
        await api(`/api/kontrakt/chek/${ch.id}/ai`, { method: "PUT", body: out });
        return out;
      } catch (e) { last = e; }
    }
    throw last || new Error(t("AI javob bermadi"));
  }
  const aiHtml = a => {
    if (!a) return "";
    const warn = a.ogohlantirish || a.talaba_mos === false || a.rekvizit_mos === false;
    return `<div class="kt-ai ${warn ? "warn" : ""}">🤖 <b>AI:</b> ${a.summa ? som(a.summa) : "—"} · ${dd(a.sana)} · ${esc(a.hujjat || "—")} · ${esc(a.bank || "")} · ${t("ishonch")}: ${a.ishonch != null ? Math.round(a.ishonch * 100) + "%" : "—"}
      ${a.xulosa ? `<div>${esc(a.xulosa)}</div>` : ""}${warn ? `<div>⚠ ${esc(a.ogohlantirish || (a.talaba_mos === false ? t("Talaba ma’lumotiga mos emas") : t("Rekvizit mos emas")))}</div>` : ""}</div>`;
  };
  async function checks(box, c) {
    const qs = new URLSearchParams(Object.fromEntries(Object.entries(CF).filter(([, v]) => v))).toString();
    const d = await api("/api/kontrakt/cheklar" + (qs ? "?" + qs : ""));
    const today = new Date(Date.now() + 5 * 36e5).toISOString().slice(0, 10);
    const day = CF.kun || today;
    box.innerHTML = `${roNote()}<div class="card"><h3>🧾 ${t("Talabalarning to‘lov cheklari")}</h3>
      <div class="kt-lv">${[["yangi", t("Yangi")], ["qabul", t("Qabul qilingan")], ["rad", t("Rad etilgan")], ["", t("Barchasi")]].map(([k, l]) => `<button data-ch="${k}" class="${CF.holat === k ? "on" : ""}"><span class="kt-mini">${l}</span><b>${k ? d.soni[k] || 0 : Object.values(d.soni).reduce((a, b) => a + b, 0)}</b></button>`).join("")}</div>
      <div class="kt-form"><select id="kckun"><option value="">${t("Barcha kunlar")}</option>${[...new Set([today].concat(d.kunlar))].map(k => `<option ${CF.kun === k ? "selected" : ""}>${k}</option>`).join("")}</select>
        <input id="kcq" placeholder="${t("F.I.Sh. yoki guruh")}">
        ${BUX ? `<button class="btn ghost" id="kcaiall">🤖 ${t("Yangilarini AI bilan tekshirish")}</button>` : ""}</div>
      <p style="margin-top:10px"><b>${t("Kunlik yuklab olish")} (${esc(day)}):</b> <button class="btn ghost small" data-dl="zip">⇩ ZIP (${t("cheklar + Excel + PDF")})</button> <button class="btn ghost small" data-dl="excel">⇩ Excel</button> <button class="btn ghost small" data-dl="pdf">⇩ PDF</button></p></div>
      <div id="kclist">${d.rows.map(ch => `<div class="kt-ck" data-cid="${ch.id}">
        ${ch.mime.startsWith("image/") && !/heic|heif/.test(ch.mime) ? `<img loading="lazy" src="/api/kontrakt/chek/${ch.id}/fayl" alt="" data-open="${ch.id}">` : `<div class="pdf" data-open="${ch.id}">${ch.mime === "application/pdf" ? "📄" : "🖼"}</div>`}
        <div><b>${esc(ch.fio || "—")}</b> <span class="kt-mini">${esc([ch.guruh, ch.kurs ? ch.kurs + "-" + t("kurs") : "", ch.yonalish, ch.fakultet, ch.kafedra].filter(Boolean).join(" · "))}</span>
          <div class="kt-mini">${t("Talaba kiritgan")}: ${ch.summa ? som(ch.summa) : "—"} · ${dd(ch.sana)} · ${t("yuborilgan")}: ${esc(fdate(ch.created_at))}${ch.izoh ? " · " + esc(ch.izoh) : ""}${ch.yuklandi ? " · ⇩" : ""}</div>
          ${chSt(ch.holat)}${ch.javob ? ` <span class="kt-mini">${esc(ch.javob)}</span>` : ""}${aiHtml(ch.ai ? JSON.parse(ch.ai) : null)}</div>
        <div class="row" style="flex-direction:column;align-items:stretch;gap:6px">
          <a class="btn ghost small" href="/api/kontrakt/chek/${ch.id}/fayl?dl=1">⇩ ${t("Asl fayl")}</a><button class="btn ghost small" data-pdf="${ch.id}">⇩ PDF</button>
          ${BUX && ch.holat === "yangi" ? `<button class="btn ghost small" data-ai="${ch.id}">🤖 AI</button><button class="btn small" data-dec="${ch.id}">✓ ${t("Qaror")}</button>` : ""}</div></div>`).join("") || `<p class="muted">${t("Cheklar yo‘q")}</p>`}</div>`;
    const rows = Object.fromEntries(d.rows.map(r => [r.id, r]));
    box.querySelectorAll("[data-ch]").forEach(b => b.onclick = () => { CF.holat = b.dataset.ch; checks(box, c); });
    box.querySelector("#kckun").onchange = e => { CF.kun = e.target.value; checks(box, c); };
    box.querySelector("#kcq").oninput = e => { const q = e.target.value.toLowerCase(); box.querySelectorAll("[data-cid]").forEach(el => { const r = rows[el.dataset.cid]; el.style.display = !q || ((r.fio || "") + " " + (r.guruh || "")).toLowerCase().includes(q) ? "" : "none"; }); };
    box.querySelectorAll("[data-dl]").forEach(b => b.onclick = async () => { try { const tp = b.dataset.dl; dlBlob(await api(`/api/kontrakt/cheklar/kunlik?kun=${day}&tur=${tp}`), `cheklar_${day}.${tp === "excel" ? "xlsx" : tp}`); } catch (e) { toast(e.message, "bad"); } });
    box.querySelectorAll("[data-pdf]").forEach(b => b.onclick = async () => { try { dlBlob(await api(`/api/kontrakt/chek/${b.dataset.pdf}/pdf`), `chek_${b.dataset.pdf}.pdf`); } catch (e) { toast(e.message, "bad"); } });
    box.querySelectorAll("[data-open]").forEach(el => el.onclick = () => window.open(`/api/kontrakt/chek/${el.dataset.open}/fayl`, "_blank", "noopener"));
    const runAi = async (id, btn) => { if (btn) { btn.disabled = true; btn.textContent = "🤖 …"; } try { await aiCheck(rows[id]); return true; } catch (e) { toast(e.message, "bad"); return false; } };
    box.querySelectorAll("[data-ai]").forEach(b => b.onclick = async () => { if (await runAi(b.dataset.ai, b)) checks(box, c); });
    const all = box.querySelector("#kcaiall");
    if (all) all.onclick = async () => { all.disabled = true; let n = 0; for (const r of d.rows.filter(r => r.holat === "yangi" && !r.ai)) { all.textContent = `🤖 ${++n}…`; await runAi(r.id); } checks(box, c); };
    box.querySelectorAll("[data-dec]").forEach(b => b.onclick = () => decide(rows[b.dataset.dec], () => checks(box, c)));
  }
  function decide(ch, after) {
    const a = ch.ai ? JSON.parse(ch.ai) : {};
    modal(`<h3>✓ ${t("Chek bo‘yicha qaror")}</h3><p><b>${esc(ch.fio || "")}</b> · ${esc(ch.guruh || "")}</p>${aiHtml(ch.ai ? a : null)}
      <div class="kt-form" style="margin-top:10px"><label>${t("To‘lov summasi")}<input type="number" id="kds" value="${a.summa || ch.summa || ""}"></label>
        <label>${t("To‘lov sanasi")}<input type="date" id="kdd" value="${esc(a.sana || ch.sana || "")}"></label>
        <label>${t("Hujjat raqami")}<input id="kdh" value="${esc(a.hujjat || "")}"></label></div>
      <label>${t("Izoh (rad etilsa – sababi)")}<textarea id="kdj" rows="2" style="width:100%"></textarea></label>
      <div class="err" id="kde"></div><div class="row"><button class="btn ghost" data-close>${t("Bekor qilish")}</button><span class="spacer"></span>
      <button class="btn danger" id="kdno">✕ ${t("Rad etish")}</button><button class="btn" id="kdok">✓ ${t("Qabul qilish va to‘lovga qo‘shish")}</button></div>`, bg => {
      const send = async holat => { try { await api(`/api/kontrakt/chek/${ch.id}/qaror`, { method: "POST", body: { holat, summa: +bg.querySelector("#kds").value || null, sana: bg.querySelector("#kdd").value || null, hujjat: bg.querySelector("#kdh").value, javob: bg.querySelector("#kdj").value } }); bg.remove(); toast(holat === "qabul" ? t("To‘lov qo‘shildi, talaba ma’lumoti yangilandi") : t("Rad etildi"), "ok"); after(); } catch (e) { bg.querySelector("#kde").textContent = e.message; } };
      bg.querySelector("#kdok").onclick = () => send("qabul"); bg.querySelector("#kdno").onclick = () => send("rad");
    });
  }

  async function list(box, c) {
    const qs = new URLSearchParams(Object.entries(FIL).filter(([, v]) => v)).toString();
    const d = await api("/api/kontrakt/royxat" + (qs ? "?" + qs : ""));
    const opts = (arr, cur) => arr.map(x => `<option ${x.nomi === cur ? "selected" : ""}>${esc(x.nomi)}</option>`).join("");
    box.innerHTML = `<div class="card"><div class="kt-form">
        <input id="kfq" placeholder="${t("F.I.Sh., guruh yoki shartnoma raqami")}" value="${esc(FIL.q)}">
        <select id="kfh"><option value="">${t("Barcha holatlar")}</option>${["qarzdor", "muddatida", "toladi"].map(k => `<option value="${k}" ${FIL.holat === k ? "selected" : ""}>${esc(ST_N()[k])}</option>`).join("")}</select>
        <select id="kff"><option value="">${t("Barcha fakultetlar")}</option>${opts(d.svod.fakultet, FIL.fakultet)}</select>
        <select id="kfkf"><option value="">${t("Barcha kafedralar")}</option>${opts(d.svod.kafedra, FIL.kafedra)}</select>
        <select id="kfy"><option value="">${t("Barcha yo‘nalishlar")}</option>${opts(d.svod.yonalish, FIL.yonalish)}</select>
        <select id="kfk"><option value="">${t("Barcha kurslar")}</option>${opts(d.svod.kurs, FIL.kurs)}</select>
        <button class="btn ghost" id="kexp">⇩ Excel</button></div></div>
      <div class="card"><p class="kt-mini">${t("Topildi")}: ${d.jami_soni}</p>${rowTbl(d.rows, true)}</div>`;
    let tm;
    box.querySelector("#kfq").oninput = e => { clearTimeout(tm); tm = setTimeout(() => { FIL.q = e.target.value; list(box, c).then(() => { const i = box.querySelector("#kfq"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }); }, 350); };
    [["#kfh", "holat"], ["#kff", "fakultet"], ["#kfkf", "kafedra"], ["#kfy", "yonalish"], ["#kfk", "kurs"]].forEach(([id, k]) => box.querySelector(id).onchange = e => { FIL[k] = e.target.value; list(box, c); });
    box.querySelector("#kexp").onclick = async () => { try { dlBlob(await api("/api/kontrakt/eksport"), "kontrakt_holati.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    bindRows(box, () => list(box, c));
  }

  async function detail(sid, after) {
    const d = await api("/api/kontrakt/talaba/" + sid);
    const h = d.hisob, s = d.shartnoma, tl = d.talaba;
    const W = d.buxgalter;
    modal(`<h3>${esc(tl.full_name || s.fio || "")} ${xv(d.xavf)}</h3><p class="kt-mini">${esc([tl.grp || s.guruh, s.kurs || tl.course ? (s.kurs || tl.course) + "-" + t("kurs") : "", s.yonalish || tl.direction, tl.faculty || s.fakultet, s.kafedra, s.shakl ? t(s.shakl) : "", s.shartnoma_no].filter(Boolean).join(" · "))}</p>
      <div class="kt-grid">${kk(t("To‘lanishi kerak"), som(h.tolanishi_kerak), h.chegirma_foiz ? `−${h.chegirma_foiz}%` : "")}${kk(t("Jami to‘langan"), som(h.tolangan), "", "green")}${kk(t("Muddati o‘tgan qarz"), som(h.muddati_otgan), d.daraja ? t(d.daraja) : "", "red")}${kk(t("Penya"), som(h.penya_qoldiq), "", "red")}${kk(t("Jami"), som(h.jami), "", "blue")}</div>
      ${grafikTbl(h.grafik)}
      <h4>${t("To‘lovlar")}</h4><table class="kt-tbl"><tbody>${d.tolovlar.map(p => `<tr><td>${dd(p.sana)}</td><td class="n">${som(p.summa)}</td><td>${esc(p.hujjat || p.manba)}</td><td>${W ? `<button class="btn ghost small" data-del="${p.id}">✕</button>` : ""}</td></tr>`).join("") || `<tr><td class="muted">—</td></tr>`}</tbody></table>
      ${d.cheklar.length ? `<h4>${t("Cheklar")}</h4><table class="kt-tbl"><tbody>${d.cheklar.map(x => `<tr><td>${esc(fdate(x.created_at))}</td><td class="n">${x.summa ? som(x.summa) : "—"}</td><td>${chSt(x.holat)}</td><td><a class="btn ghost small" href="/api/kontrakt/chek/${x.id}/fayl" target="_blank" rel="noopener">${t("Ko‘rish")}</a></td></tr>`).join("")}</tbody></table>` : ""}
      ${W ? `<h4>${t("To‘lov qo‘shish")}</h4><div class="kt-form"><input type="date" id="kps"><input type="number" id="kpa" placeholder="${t("Summa")}"><input id="kph" placeholder="${t("Hujjat raqami")}"><button class="btn" id="kpadd">${t("Qo‘shish")}</button></div>
      <h4>${t("Shartnomani tahrirlash")}</h4><div class="kt-form">
        <label>${t("Kontrakt summasi")}<input type="number" id="kes" value="${s.summa || ""}"></label>
        <label>${t("To‘lov turi")}<select id="ker"><option value="">${t("avtomatik")}</option>${Object.entries(REJA()).map(([k, v]) => `<option value="${k}" ${s.reja === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>
        <label>${t("Chegirma %")} <span class="kt-mini">(${t("bo‘sh = avtomatik")})</span><input type="number" id="kec" value="${s.chegirma_foiz ?? ""}"></label>
        <label>${t("Imtiyoz turi")}<select id="ket"><option value="">—</option>${(d.qoidalar.imtiyozlar || []).map(x => `<option ${s.imtiyoz_turi === x.nomi ? "selected" : ""}>${esc(x.nomi)}</option>`).join("")}</select></label>
        <label>${t("Imtiyoz summa")}<input type="number" id="kei" value="${s.imtiyoz || 0}"></label></div>` : ""}
      <div class="err" id="kerr"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button>${W ? `<button class="btn" id="kesave">${t("Saqlash")}</button>` : ""}</div>`, bg => {
      if (!W) return;
      const err = m => bg.querySelector("#kerr").textContent = m;
      const reload = () => { bg.remove(); after && after(); detail(sid, after); };
      bg.querySelector("#kpadd").onclick = async () => { try { await api(`/api/kontrakt/talaba/${sid}/tolov`, { method: "POST", body: { sana: bg.querySelector("#kps").value, summa: +bg.querySelector("#kpa").value, hujjat: bg.querySelector("#kph").value } }); toast(t("Saqlandi"), "ok"); reload(); } catch (e) { err(e.message); } };
      bg.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => { if (!window.confirm(t("To‘lov o‘chirilsinmi?"))) return; try { await api("/api/kontrakt/tolov/" + b.dataset.del, { method: "DELETE" }); reload(); } catch (e) { err(e.message); } });
      bg.querySelector("#kesave").onclick = async () => {
        const cv = bg.querySelector("#kec").value;
        const body = { summa: +bg.querySelector("#kes").value || null, reja: bg.querySelector("#ker").value || null, imtiyoz: +bg.querySelector("#kei").value || 0, imtiyoz_turi: bg.querySelector("#ket").value || null };
        if (cv === "") body.chegirma_auto = true; else body.chegirma_foiz = +cv;
        try { await api("/api/kontrakt/talaba/" + sid, { method: "PATCH", body }); toast(t("Saqlandi"), "ok"); reload(); } catch (e) { err(e.message); }
      };
    });
  }

  async function upload(box) {
    const ys = await api("/api/kontrakt/yuklashlar");
    box.innerHTML = `${roNote()}<div class="card"><h3>⇪ ${t("Buxgalteriya ma’lumotini yuklash")}</h3>
      <p>${t("Har 2 kunda Excel (.xlsx) yoki CSV fayl yuklang. Talabalar «Talaba ID» bo‘yicha topiladi. Takrorlangan to‘lovlar qayta qo‘shilmaydi.")}</p>
      <ul class="kt-mini"><li>${t("Kontraktlar fayli: Talaba ID, F.I.Sh., Fakultet, Kafedra, Yo‘nalish, Ta’lim shakli, Kurs, Shartnoma raqami, Shartnoma summasi, To‘lov turi, Chegirma %, Imtiyoz turi, Imtiyoz, To‘langan (jami), Oxirgi to‘lov sanasi")}</li>
        <li>${t("To‘lovlar fayli (penya aniq bo‘lishi uchun tavsiya): Talaba ID, To‘lov sanasi, To‘lov summasi, Hujjat raqami")}</li>
        <li>${t("Chek orqali qabul qilingan to‘lov bank faylida yana kelsa (sana va summa bir xil), ikki marta qo‘shilmaydi.")}</li></ul>
      ${BUX ? `<div class="kt-form"><select id="kut"><option value="auto">${t("Fayl turini o‘zi aniqlasin")}</option><option value="shartnoma">${t("Kontraktlar fayli")}</option><option value="tolov">${t("To‘lovlar fayli")}</option></select>
        <input type="file" id="kuf" accept=".xlsx,.xlsm,.csv,.txt"><button class="btn ghost" id="kush">⇩ ${t("Shablonni yuklab olish")}</button></div>` : `<button class="btn ghost" id="kush">⇩ ${t("Shablonni yuklab olish")}</button>`}<div id="kur"></div></div>
      <div class="card"><h3>🕘 ${t("Yuklashlar tarixi")}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("Vaqt")}</th><th>${t("Kim")}</th><th>${t("Fayl")}</th><th class="n">${t("Qator")}</th><th class="n">${t("Topildi")}</th><th class="n">${t("Yangi")}</th><th class="n">${t("To‘lovlar")}</th><th class="n">${t("Topilmadi")}</th></tr></thead><tbody>
      ${ys.map(y => `<tr><td>${esc(fdate(y.at))}</td><td>${esc(y.by_name || "")}</td><td>${esc(y.fname || "")} <span class="kt-mini">${esc(y.turi)}</span></td><td class="n">${y.qator}</td><td class="n">${y.topildi}</td><td class="n">${y.yangi}</td><td class="n">${y.tolovlar}</td><td class="n">${y.topilmadi.length}</td></tr>`).join("") || `<tr><td colspan="8" class="muted">${t("Hali yuklanmagan")}</td></tr>`}</tbody></table></div></div>`;
    box.querySelector("#kush").onclick = async () => { try { dlBlob(await api("/api/kontrakt/shablon"), "kontrakt_shablon.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    const fi = box.querySelector("#kuf");
    if (fi) fi.onchange = async e => {
      const f = e.target.files[0]; if (!f) return;
      const fd = new FormData(); fd.append("file", f);
      const out = box.querySelector("#kur"); out.innerHTML = `<p class="muted">${t("Yuklanmoqda…")}</p>`;
      try {
        const r = await api("/api/kontrakt/yuklash?turi=" + box.querySelector("#kut").value, { method: "POST", body: fd });
        out.innerHTML = `<div class="kt-grid">${kk(t("Qatorlar"), r.qator)}${kk(t("Topildi"), r.topildi, "", "green")}${kk(t("Yangi kontrakt"), r.yangi, "", "blue")}${kk(t("Yangilandi"), r.yangilandi)}${kk(t("To‘lovlar"), r.tolovlar, "", "green")}${kk(t("Topilmadi"), r.topilmadi_soni, "", r.topilmadi_soni ? "red" : "")}</div>
          <p class="kt-mini">${t("Ishlatilgan ustunlar")}: ${esc(r.ustunlar.join(", "))}</p>
          ${r.topilmadi.length ? `<details><summary>${t("Topilmagan qatorlar")}</summary><ul>${r.topilmadi.map(x => `<li>${x.qator}: ${esc(x.fio)} (${esc(x.id)})</li>`).join("")}</ul></details>` : ""}`;
        toast(t("Yuklandi"), "ok");
      } catch (er) { out.innerHTML = `<p class="err">${esc(er.message)}</p>`; }
    };
  }

  async function buxCard(box) {
    const el = box.querySelector("#kbux"); if (!el) return;
    const us = await api("/api/kontrakt/buxgalterlar");
    el.innerHTML = `<h3>🧮 ${t("Buxgalteriya xodimlari")}</h3><p class="kt-mini">${t("Buxgalterlar kontrakt fayllarini yuklaydi, cheklarni tasdiqlaydi va qoidalarni o‘zgartiradi. Rahbariyat faqat ko‘radi. Buxgalter belgilanmaguncha barcha rahbariyat yoza oladi.")}</p>
      <table class="kt-tbl"><tbody>${us.map(x => `<tr><td>${esc(x.full_name || "")}</td><td class="kt-mini">${esc(x.login)}</td><td>${x.bux ? `<span class="kt-st tolandi">${t("Buxgalter")}</span>` : ""}</td>
        <td>${x.bux ? `<button class="btn ghost small" data-bdel="${x.id}">${t("Olib tashlash")}</button>` : `<button class="btn ghost small" data-badd="${x.id}">${t("Buxgalter qilish")}</button>`}</td></tr>`).join("")}</tbody></table>
      <h4>${t("Yangi buxgalter hisobi")}</h4><div class="kt-form"><input id="kbn" placeholder="${t("F.I.Sh.")}"><input id="kbl" placeholder="${t("Login")}"><input id="kbp" type="password" placeholder="${t("Parol")}"><button class="btn" id="kbadd">${t("Yaratish")}</button></div><div class="err" id="kbe"></div>`;
    el.querySelectorAll("[data-badd]").forEach(b => b.onclick = async () => { try { await api("/api/kontrakt/buxgalterlar", { method: "POST", body: { user_id: +b.dataset.badd } }); buxCard(box); } catch (e) { toast(e.message, "bad"); } });
    el.querySelectorAll("[data-bdel]").forEach(b => b.onclick = async () => { try { await api("/api/kontrakt/buxgalterlar/" + b.dataset.bdel, { method: "DELETE" }); buxCard(box); } catch (e) { toast(e.message, "bad"); } });
    el.querySelector("#kbadd").onclick = async () => { try { await api("/api/kontrakt/buxgalterlar", { method: "POST", body: { full_name: el.querySelector("#kbn").value, login: el.querySelector("#kbl").value.trim(), password: el.querySelector("#kbp").value } }); toast(t("Saqlandi"), "ok"); buxCard(box); } catch (e) { el.querySelector("#kbe").textContent = e.message; } };
  }

  async function settings(box) {
    const d = await api("/api/kontrakt/qoidalar");
    const q = d.qoidalar, p = q.penya;
    const plan = k => q.rejalar[k].map((x, i) => `<input type="date" data-plan="${k}" data-i="${i}" value="${esc(x.muddat)}"> <span class="kt-mini">${x.ulush}%</span>`).join(" ");
    const imt = () => (q.imtiyozlar || []).concat([{ nomi: "", foiz: "", summa: "" }]).map((x, i) => `<div class="kt-form" style="margin-bottom:6px"><input data-in="${i}" placeholder="${t("Imtiyoz nomi (masalan: oilaviy, a’lochi)")}" value="${esc(x.nomi)}"><input type="number" data-if="${i}" placeholder="%" value="${x.foiz || ""}"><input type="number" data-is="${i}" placeholder="${t("yoki summa")}" value="${x.summa || ""}"></div>`).join("");
    box.innerHTML = `${roNote()}<div class="card"><h3>⚖ ${t("Penya qoidalari")}</h3>
      <p class="kt-mini">${t("Shartnoma namunasidagi bandlarga moslang. Tasdiqlanmaguncha talabalarga «taxminiy» belgisi ko‘rinadi.")}</p>
      <div class="kt-form"><label><input type="checkbox" id="kpy" ${p.yoqilgan ? "checked" : ""}> ${t("Penya hisoblansin")}</label>
        <label>${t("Kunlik foiz (%)")}<input type="number" step="0.01" id="kpk" value="${p.kunlik_foiz}"></label>
        <label>${t("Eng ko‘p (bosqich summasidan, %)")}<input type="number" step="0.1" id="kpm" value="${p.max_foiz}"></label>
        <label>${t("Imtiyozli kunlar")}<input type="number" id="kpi" value="${p.imtiyozli_kun}"></label>
        <label><input type="checkbox" id="kpt" ${q.namuna_tasdiq ? "checked" : ""}> ${t("Shartnoma namunasi bilan tasdiqlangan")}</label></div></div>
      <div class="card"><h3>📅 ${t("To‘lov muddatlari")}</h3>
        <p>${t("To‘liq")}: ${plan("toliq")}</p><p>${t("Ikkiga bo‘lib")}: ${plan("2")}</p><p>${t("To‘rtga bo‘lib")}: ${plan("4")}</p></div>
      <div class="card"><h3>🏷 ${t("Chegirmalar")}</h3>${q.chegirmalar.map((c, i) => `<div class="kt-form"><input data-cn="${i}" value="${esc(c.nomi)}"><input type="number" data-cf="${i}" value="${c.foiz}"><input type="date" data-cm="${i}" value="${esc(c.muddat)}"></div>`).join("")}
        <p class="kt-mini">${t("Chegirma qo‘llanadigan ta’lim shakllari")}: ${["kunduzgi", "kechki", "sirtqi", "part-time"].map(s => `<label><input type="checkbox" data-cs="${s}" ${q.chegirma_shakllar.includes(s) ? "checked" : ""}> ${esc(t(s))}</label>`).join(" ")}</p>
        <h4>${t("Boshqa chegirmalar va imtiyozlar")}</h4><p class="kt-mini">${t("Talabaga «Imtiyoz turi» ustuni yoki talaba kartasi orqali biriktiriladi.")}</p><div id="kimt">${imt()}</div></div>
      <div class="card"><h3>⚠ ${t("Qarzdorlik darajalari")}</h3><p class="kt-mini">${t("Kechikkan kunlar soniga qarab (shu kundan boshlab)")}</p>
        ${q.qarz_darajalari.map((x, i) => `<div class="kt-form" style="margin-bottom:6px"><input data-dn="${i}" value="${esc(x.nomi)}"><input type="number" data-dk="${i}" value="${x.kun}"></div>`).join("")}</div>
      <div class="card"><h3>✈ ${t("Eslatmalar")}</h3><label><input type="checkbox" id="kteg" ${q.tg_eslatma ? "checked" : ""}> ${t("Telegram botga ulangan talabalarga muddatdan 7, 3, 1 kun oldin va kechikkanda eslatma yuborilsin (har kuni 09:00 dan keyin)")}</label></div>
      <div class="card"><h3>📜 ${t("Shartnoma shartlari (talabaga ko‘rinadi)")}</h3><textarea id="ksh" rows="6" style="width:100%">${esc(q.shartlar || "")}</textarea>
        <h3>🏦 ${t("To‘lov rekvizitlari")}</h3><textarea id="krk" rows="4" style="width:100%">${esc(d.rekvizit || "")}</textarea></div>
      <div class="card" id="kbux"></div>
      <div class="err" id="kse"></div>${BUX ? `<div class="row"><button class="btn" id="ksave">${t("Saqlash")}</button></div>` : ""}`;
    buxCard(box);
    const sv = box.querySelector("#ksave"); if (!sv) return;
    sv.onclick = async () => {
      const $$ = s => box.querySelectorAll(s);
      q.penya = { ...p, yoqilgan: box.querySelector("#kpy").checked, kunlik_foiz: +box.querySelector("#kpk").value, max_foiz: +box.querySelector("#kpm").value, imtiyozli_kun: +box.querySelector("#kpi").value };
      q.namuna_tasdiq = box.querySelector("#kpt").checked;
      $$("[data-plan]").forEach(i => q.rejalar[i.dataset.plan][+i.dataset.i].muddat = i.value);
      q.chegirmalar.forEach((c, i) => { c.nomi = box.querySelector(`[data-cn="${i}"]`).value; c.foiz = +box.querySelector(`[data-cf="${i}"]`).value; c.muddat = box.querySelector(`[data-cm="${i}"]`).value; });
      q.chegirma_shakllar = [...$$("[data-cs]")].filter(x => x.checked).map(x => x.dataset.cs);
      q.imtiyozlar = [...$$("[data-in]")].map(x => ({ nomi: x.value.trim(), foiz: +box.querySelector(`[data-if="${x.dataset.in}"]`).value || 0, summa: +box.querySelector(`[data-is="${x.dataset.in}"]`).value || 0 })).filter(x => x.nomi);
      q.qarz_darajalari = [...$$("[data-dn]")].map(x => ({ nomi: x.value.trim(), kun: +box.querySelector(`[data-dk="${x.dataset.dn}"]`).value || 1 })).filter(x => x.nomi);
      q.tg_eslatma = box.querySelector("#kteg").checked;
      q.shartlar = box.querySelector("#ksh").value;
      try { await api("/api/kontrakt/qoidalar", { method: "PUT", body: { qoidalar: { ...q, rekvizit: box.querySelector("#krk").value } } }); toast(t("Saqlandi"), "ok"); settings(box); }
      catch (e) { box.querySelector("#kse").textContent = e.message; }
    };
  }

  async function prices(box) {
    const d = await api("/api/kontrakt/narxlar");
    box.innerHTML = `${roNote()}<div class="card"><h3>🏷 ${t("Kontrakt narxlari")} · ${esc(d.yil)} <span class="kt-mini">(${t("chegirmasiz")})</span></h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("Yo‘nalish")}</th>${d.shakllar.map(s => `<th class="n">${esc(t(s))}</th>`).join("")}</tr></thead><tbody>
      ${d.jadval.map(r => `<tr><td>${esc(r.yonalish)}</td>${d.shakllar.map(s => `<td class="n"><input type="number" style="width:120px;text-align:right" data-y="${esc(r.yonalish)}" data-s="${s}" value="${r[s] || ""}" placeholder="—" ${BUX ? "" : "disabled"}></td>`).join("")}</tr>`).join("")}</tbody></table></div>
      <p class="kt-mini">${t("Bo‘sh katak = bu shaklda yo‘nalish mavjud emas. O‘zgartirish darhol saqlanadi.")}</p>
      ${BUX ? `<div class="kt-form"><input id="kny" placeholder="${t("Yangi yo‘nalish")}"><select id="kns">${d.shakllar.map(s => `<option value="${s}">${esc(t(s))}</option>`).join("")}</select><input type="number" id="kna" placeholder="${t("Summa")}"><button class="btn ghost" id="knadd">${t("Qo‘shish")}</button></div>` : ""}</div>`;
    if (!BUX) return;
    box.querySelectorAll("[data-y]").forEach(i => i.onchange = async () => {
      try { await api("/api/kontrakt/narxlar", { method: "PUT", body: { yil: d.yil, yonalish: i.dataset.y, shakl: i.dataset.s, summa: +i.value || null } }); toast(t("Saqlandi"), "ok"); } catch (e) { toast(e.message, "bad"); }
    });
    box.querySelector("#knadd").onclick = async () => {
      try { await api("/api/kontrakt/narxlar", { method: "PUT", body: { yil: d.yil, yonalish: box.querySelector("#kny").value, shakl: box.querySelector("#kns").value, summa: +box.querySelector("#kna").value } }); prices(box); } catch (e) { toast(e.message, "bad"); }
    };
  }

  /* administrator: faqat buxgalterlarni belgilaydi (to‘lov ma’lumotlarini ko‘rmaydi) */
  async function admin(c) {
    c.innerHTML = `<div class="kt-hero staff"><h2>${t("Kontrakt")}</h2><div class="big">${t("Buxgalteriya roli")}</div><div class="sub">${t("To‘lov ma’lumotlari administratorga ko‘rinmaydi. Bu yerda faqat buxgalter hisoblarini belgilaysiz.")}</div></div><div class="card" id="kbux"></div>`;
    await buxCard(c);
  }

  /* buxgalter: rol yorlig‘i va menyu nomi */
  const prevShell = window.shell;
  if (typeof prevShell === "function") {
    window.shell = function () {
      const r = prevShell.apply(this, arguments);
      try {
        if (ST.me && ST.me.role === "rahbariyat") {
          const k = "kt_bux_" + ST.me.id; const set = v => { if (v === "1") { const tg = document.querySelector(".role-tag"); if (tg) tg.textContent = t("Buxgalteriya"); const a = document.querySelector('a[data-k="kontrakt"]'); if (a && a.lastChild) a.lastChild.textContent = t("Buxgalteriya (kontrakt)"); } };
          const v = sessionStorage.getItem(k); if (v != null) set(v);
          else api("/api/kontrakt/rol").then(x => { const s = x.buxgalter && x.belgilangan ? "1" : "0"; sessionStorage.setItem(k, s); set(s); }).catch(() => { });
        }
      } catch (e) { }
      return r;
    };
  }
  /* talaba ish stolida kontrakt eslatmasi */
  const addHomeAlert = async c => {
    try {
      if (!ST.me || ST.me.role !== "talaba" || !c) return;
      const d = await api("/api/kontrakt/me"); if (!d.bor || !(d.eslatmalar || []).length) return;
      const div = document.createElement("div"); div.innerHTML = `<a href="#/kontrakt" style="text-decoration:none">${eslHtml(d.eslatmalar)}</a>`; c.prepend(div);
    } catch (e) { }
  };
  setTimeout(() => {
    for (const home of ["ishstol", "kabinet"]) {
      const f = PAGES[home]; if (typeof f !== "function" || f.__kt) continue;
      PAGES[home] = async function (c) { const r = await f.apply(this, arguments); addHomeAlert(c); return r; }; PAGES[home].__kt = 1;
    }
  }, 0);

  PAGES[K] = async c => {
    addCss();
    const r = ST.me.role;
    if (r === "talaba") return student(c);
    if (r === "oqituvchi") return teacher(c);
    if (r === "rahbariyat") return staff(c);
    if (r === "admin") return admin(c);
    c.innerHTML = `<div class="card"><p>${t("Kontrakt ma’lumotlari faqat buxgalteriya va rahbariyatga ko‘rinadi.")}</p></div>`;
  };
})();
