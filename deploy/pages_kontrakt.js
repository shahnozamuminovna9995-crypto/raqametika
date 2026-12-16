/* Kontrakt moduli: talaba – o‘z kontrakti (chegirma, to‘langan, qarz, penya, muddatlar);
   rahbariyat/buxgalteriya – umumiy holat, qarzdorlar, fayl yuklash, qoidalar va narxlar; o‘qituvchi – guruhlaridagi qarzdorlar soni.
   Administrator barcha statistikani ko‘radi va yuklab oladi (o‘zgartirmaydi); registrator ofisi – to‘liq ko‘rish va dekanlarni belgilash;
   dekan – faqat o‘z fakulteti; kurator – guruhlaridagi qarzdorlar summalari bilan. */
"use strict";
(function () {
  const K = "kontrakt";
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    for (const r of ["talaba", "oqituvchi", "rahbariyat", "admin"]) {
      if (!M[r]) continue;
      const g = M[r][0][1];
      if (!g.some(x => x[0] === K)) g.splice(Math.min(g.length, 2), 0, [K, "💳", r === "talaba" ? t("Mening kontraktim") : t("Kontrakt")]);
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
.kt-dl{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0}
.kt-spark{display:flex;align-items:flex-end;gap:3px;height:90px;margin:10px 0 4px}.kt-spark i{flex:1;background:#86efac;border-radius:4px 4px 0 0;min-height:2px}.kt-spark i.on{background:#059669}
.kt-letter{white-space:pre-wrap;background:#f8fafc;border:1px dashed #94a3b8;border-radius:14px;padding:14px;font:inherit;width:100%;min-height:180px}
.kt-role{display:inline-block;border-radius:99px;padding:2px 9px;font-size:12px;font-weight:600;margin:1px;background:#e0e7ff;color:#3730a3}
.kt-role.buxgalter{background:#dcfce7;color:#166534}.kt-role.dekan{background:#fef9c3;color:#854d0e}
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
  const STIP = () => ({ oddiy: "Oddiy (bazaviy)", oshirilgan: "Oshirilgan", nomli: "Nomli / Prezident", ijtimoiy: "Ijtimoiy" });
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
        let ah = ""; try { ah = [...new Uint8Array(await crypto.subtle.digest("SHA-256", await f.arrayBuffer()))].map(x => x.toString(16).padStart(2, "0")).join(""); } catch (x) { }
        const fd = new FormData(); fd.append("file", await prepFile(f)); fd.append("asl_hash", ah); fd.append("summa", c.querySelector("#kcs2").value); fd.append("sana", c.querySelector("#kcd").value); fd.append("izoh", c.querySelector("#kci").value);
        await api("/api/kontrakt/chek", { method: "POST", body: fd }); toast(t("Chek yuborildi. Buxgalteriya tekshiradi."), "ok"); PAGES[K](c);
      } catch (e) {
        const m = e.message || "";
        err.textContent = /buxgalteriya/i.test(m) ? m : /internal|error|gateway|aloqa|failed|timeout|unavailable|too large|entity/i.test(m)
          ? t("Yuklashda texnik xatolik yuz berdi. Iltimos, buxgalteriyaga uchrashing.") : m + " " + t("Muammo takrorlansa, buxgalteriyaga uchrashing.");
        b.disabled = false; b.textContent = "📤 " + t("Yuborish");
      }
    };
    c.querySelectorAll("[data-cdel]").forEach(x => x.onclick = async () => { try { await api("/api/kontrakt/chek/" + x.dataset.cdel, { method: "DELETE" }); PAGES[K](c); } catch (e) { toast(e.message, "bad"); } });
  }
  const rekHtml = r => r ? `<div class="card"><h3>🏦 ${t("To‘lov rekvizitlari")}</h3><pre style="white-space:pre-wrap;font:inherit">${esc(r)}</pre>
    <button class="btn ghost small" id="krcopy">📋 ${t("Nusxa olish")}</button></div>` : "";
  const bindRek = (c, r) => { const b = c.querySelector("#krcopy"); if (b) b.onclick = () => navigator.clipboard.writeText(r).then(() => toast(t("Nusxa olindi"), "ok")); };

  /* talaba kalkulyatori: yo‘nalish + ta’lim shakli → summa va to‘lov variantlari */
  async function calculator(c) {
    const box = c.querySelector("#kcal"), out = c.querySelector("#kcalr");
    if (!box) return;
    let d;
    try { d = await api("/api/kontrakt/narxlar"); } catch (e) { box.innerHTML = `<div class="kt-mini">${esc(e.message)}</div>`; return; }
    const ys = (d.jadval || []).map(r => r.yonalish);
    if (!ys.length) { box.innerHTML = `<div class="kt-mini">${t("Narxlar hali kiritilmagan")}</div>`; return; }
    box.innerHTML = `<label>${t("Yo‘nalish")}<select id="kcy">${ys.map(y => `<option>${esc(y)}</option>`).join("")}</select></label>
      <label>${t("Ta’lim shakli")}<select id="kcs">${(d.shakllar || []).map(s => `<option value="${esc(s)}">${esc(t(s))}</option>`).join("")}</select></label>
      <button class="btn" id="kcb">${t("Hisoblash")}</button>`;
    box.querySelector("#kcb").onclick = async () => {
      const y = box.querySelector("#kcy").value, s = box.querySelector("#kcs").value;
      try {
        const r = await api(`/api/kontrakt/hisobla?yonalish=${encodeURIComponent(y)}&shakl=${encodeURIComponent(s)}`);
        out.innerHTML = `<div class="kt-hero staff"><div class="big">${som(r.summa)}</div></div>${variantsHtml(r.variantlar)}`;
      } catch (e) { out.innerHTML = `<div class="kt-mini">${esc(e.message)}</div>`; }
    };
  }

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
      <div class="card"><h3>📑 ${t("Akt sverka (o‘zaro hisob-kitob dalolatnomasi)")}</h3><p class="kt-mini">${t("Barcha hisoblangan summalar, chegirmalar, to‘lovlar va qoldiq bitta hujjatda.")}</p>
        <div class="kt-dl"><button class="btn ghost" data-akt="pdf">⇩ PDF</button><button class="btn ghost" data-akt="excel">⇩ Excel</button></div></div>
      ${h.ortiqcha > 0 ? `<div class="card"><h3>↩ ${t("Ortiqcha to‘lov")}: ${som(h.ortiqcha)}</h3><p class="kt-mini">${t("Ortiqcha summa keyingi yilga o‘tkazilishi yoki qaytarilishi mumkin. Qaytarish so‘rovini yuboring – buxgalteriya siz bilan bog‘lanadi. Karta raqamingizni bu yerga yozmang.")}</p>
        <div class="kt-form"><input type="number" id="kqs" value="${h.ortiqcha}" max="${h.ortiqcha}"><input id="kqi" placeholder="${t("Izoh (ixtiyoriy)")}"><button class="btn" id="kqb">${t("Qaytarishni so‘rash")}</button></div></div>` : ""}
      ${rekHtml(d.rekvizit)}
      <div class="row"><a class="btn ghost" href="#/murojaat">✉ ${t("Kontrakt bo‘yicha savol berish")}</a></div>`;
    bindChek(c); bindRek(c, d.rekvizit);
    c.querySelectorAll("[data-akt]").forEach(b => b.onclick = async () => { try { dlBlob(await api("/api/kontrakt/me/akt?tur=" + b.dataset.akt), "akt_sverka." + (b.dataset.akt === "pdf" ? "pdf" : "xlsx")); } catch (e) { toast(e.message, "bad"); } });
    const qb = c.querySelector("#kqb"); if (qb) qb.onclick = async () => { try { await api("/api/kontrakt/qaytarish", { method: "POST", body: { summa: +c.querySelector("#kqs").value, izoh: c.querySelector("#kqi").value } }); toast(t("So‘rov yuborildi"), "ok"); } catch (e) { toast(e.message, "bad"); } };
  }

  /* ------------------------------------------------------------ o‘qituvchi */
  async function teacher(c) {
    const g = await api("/api/kontrakt/guruhlarim");
    const n = g.reduce((a, x) => a + x.qarzdorlar, 0), sm = g.reduce((a, x) => a + x.summa, 0);
    c.innerHTML = `<div class="kt-hero ${n ? "bad" : ""}"><h2>${t("Kurator: guruhlarim bo‘yicha kontrakt")}</h2><div class="big">${n} ${t("qarzdor")}</div>
      <div class="sub">${t("Jami qarz (penya bilan)")}: <b>${som(sm)}</b> · ${t("Har dushanba ro‘yxat Telegram botga ham keladi.")}</div></div>
      ${g.map(x => `<div class="card"><h3>👥 ${esc(x.guruh)} <span class="kt-mini">· ${x.talabalar} ${t("talaba")} · ${t("to‘langan")} ${Math.round(x.tolangan_foiz * 100)}%</span></h3>
        ${x.rows.length ? `<div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th class="n">${t("To‘lanishi kerak")}</th><th class="n">${t("To‘langan")}</th><th class="n">${t("Muddati o‘tgan")}</th><th class="n">${t("Kun")}</th><th class="n">${t("Penya")}</th><th class="n">${t("Jami")}</th><th>${t("Keyingi muddat")}</th></tr></thead><tbody>
        ${x.rows.map(r => `<tr><td>${esc(r.fio || "—")}<div class="kt-mini">${esc(r.shartnoma_no || "")} ${r.daraja ? "· " + esc(t(r.daraja)) : ""}</div></td><td class="n">${som(r.tolanishi_kerak)}</td><td class="n">${som(r.tolangan)}</td><td class="n">${som(r.muddati_otgan)}</td><td class="n">${r.kechikkan_kun}</td><td class="n">${som(r.penya_qoldiq)}</td><td class="n"><b>${som(r.jami)}</b></td><td>${dd(r.keyingi)}</td></tr>`).join("")}
        <tr><td><b>${t("Jami")}</b></td><td colspan="5"></td><td class="n"><b>${som(x.summa)}</b></td><td></td></tr></tbody></table></div>` : `<p class="muted">✅ ${t("Bu guruhda qarzdor yo‘q")}</p>`}</div>`).join("") || `<div class="card"><p class="muted">${t("Guruh biriktirilmagan")}</p></div>`}`;
  }

  /* ------------------------------------------------------------ rahbariyat / buxgalteriya */
  let TAB = "umumiy", FIL = { q: "", holat: "", fakultet: "", kurs: "", yonalish: "", kafedra: "" }, QF = { daraja_: "", xavf_: "" }, CF = { holat: "yangi", kun: "" };
  let BUX = false, ROL = {};
  const xv = v => `<span class="kt-x ${v >= 60 ? "h" : v >= 30 ? "m" : "l"}" title="${t("To‘lov xavfi (0–100)")}">${v}</span>`;
  const roNote = () => BUX ? "" : `<div class="kt-warn">👁 ${t("Siz faqat ko‘rasiz. Yuklash, tahrirlash va cheklarni tasdiqlash – buxgalteriya roli uchun.")}</div>`;
  async function staff(c) {
    try { ROL = await api("/api/kontrakt/rol"); BUX = ROL.buxgalter; } catch (e) { BUX = false; ROL = {}; }
    const dek = ROL.rol === "dekan";
    const tabs = [["umumiy", "📊 " + t("Umumiy holat")], ["qarzdorlar", "⚠ " + t("Qarzdorlar")], ["cheklar", "🧾 " + t("To‘lov cheklari")], ["talabalar", "👥 " + t("Talabalar")],
      ["kassa", "💵 " + t("Kunlik kassa")], ["ortiqcha", "↩ " + t("Ortiqcha va qaytarish")], ["grant", "🎓 " + t("Grant va stipendiya")], ["haftalik", "📬 " + t("Haftalik hisobot")],
      ...(BUX || ROL.rol === "registrator" ? [["xat", "✉ " + t("Guruhlarga xat")]] : []), ["imtihon", "📚 " + t("Imtihon oldidan xat")],
      ...(dek ? [] : [["hisobot", "📊 " + t("Rektor hisobotlari")], ["jurnal", "📜 " + t("O‘zgarishlar jurnali")]]),
      ["yuklash", "⇪ " + t("Buxgalteriya yuklashi")], ["sozlama", "⚙ " + t("Qoidalar va penya")], ["narx", "🏷 " + t("Narxlar")], ...(ROL.rol_boshqaruv ? [["rollar", "🔑 " + t("Rollar")]] : [])];
    if (!tabs.some(x => x[0] === TAB)) TAB = "umumiy";
    const head = ROL.rol_nomi || ST.me.role === "admin" ? `<div class="kt-mini" style="margin-bottom:8px">${ST.me.role === "admin" ? "🛡 " + t("Administrator: barcha to‘lov statistikasini ko‘rasiz va yuklab olasiz") : "🔑 " + esc(t(ROL.rol_nomi))}${ROL.fakultet ? " · " + esc(ROL.fakultet) : ""}</div>` : "";
    c.innerHTML = `${head}<div class="kt-tabs">${tabs.map(([k, l]) => `<button data-tab="${k}" class="${TAB === k ? "on" : ""}">${l}<span data-badge="${k}"></span></button>`).join("")}</div><div id="ktb"></div>`;
    c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { TAB = b.dataset.tab; staff(c); });
    const box = c.querySelector("#ktb");
    box.innerHTML = `<p class="muted">${t("Yuklanmoqda…")}</p>`;
    try { await ({ umumiy: overview, qarzdorlar: debtors, cheklar: checks, talabalar: list, yuklash: upload, sozlama: settings, narx: prices,
      kassa: kassaTab, ortiqcha: overTab, grant: grantTab, haftalik: weekTab, xat: letterTab, jurnal: journalTab, imtihon: examTab, hisobot: reportsTab, rollar: rolesTab })[TAB](box, c); }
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
      <div class="kt-dl"><button class="btn ghost" id="kstat">⇩ ${t("To‘liq statistika (Excel)")}</button><button class="btn ghost" id="kall">⇩ ${t("Barcha talabalar (Excel)")}</button></div>
      ${att.length ? `<h3>⚡ ${t("Diqqat talab qiladi")}</h3><div class="kt-att">${att.join("")}</div>` : ""}
      <div class="kt-grid">${kk(t("Talabalar"), j.soni, t("{0} to‘liq to‘lagan", j.toladi))}${kk(t("Kontrakt summasi"), som(j.kontrakt))}${kk(t("Berilgan chegirmalar"), som(j.chegirma), "", "green")}
        ${kk(t("Jami to‘langan"), som(j.tolangan), "", "green")}${kk(t("Qoldiq"), som(j.qoldiq), "", "blue")}${kk(t("Muddati o‘tgan qarz"), som(j.muddati_otgan), t("{0} qarzdor", j.qarzdorlar), "red")}${kk(t("Penya"), som(j.penya), "", "red")}
        ${kk(t("Xavf guruhi"), `${d.svod.xavf.yuqori} / ${d.svod.xavf.orta}`, t("yuqori / o‘rta"), "red")}</div>
      ${d.prognoz.length ? `<div class="card"><h3>📈 ${t("Kutilayotgan tushum (to‘lov grafigi bo‘yicha)")}</h3><p class="kt-mini">${t("Ko‘k – grafik bo‘yicha, quyuq – talabalar xavfini hisobga olgan ehtimoliy tushum")}</p>
        <div class="kt-hbar" style="margin-bottom:24px">${d.prognoz.map(p => `<div style="height:${Math.max(4, p.summa / mx * 100)}%${p.oy[0] === "m" ? ";background:#fda4af" : ""}"><i style="position:absolute;left:0;right:0;bottom:0;height:${Math.round(p.ehtimol / Math.max(1, p.summa) * 100)}%;background:rgba(30,64,175,.45);border-radius:8px 8px 0 0"></i><em>${(p.summa / 1e6).toFixed(1)}M</em><span>${esc(p.oy[0] === "m" ? t("Muddati o‘tgan") : p.oy)}</span></div>`).join("")}</div></div>` : ""}
      ${brk("daraja", t("Qarz darajasi"))}${brk("fakultet", t("Fakultet"))}${brk("kafedra", t("Kafedra"))}${brk("yonalish", t("Yo‘nalish"))}${brk("kurs", t("Kurs"))}${brk("shakl", t("Ta’lim shakli"))}`;
    box.querySelector("#kstat").onclick = async () => { try { dlBlob(await api("/api/kontrakt/statistika"), "kontrakt_statistika.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    box.querySelector("#kall").onclick = async () => { try { dlBlob(await api("/api/kontrakt/eksport"), "kontrakt_holati.xlsx"); } catch (e) { toast(e.message, "bad"); } };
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
      <div class="kt-dl"><span class="kt-mini">📑 ${t("Akt sverka")}:</span><button class="btn ghost small" data-akt="pdf">PDF</button><button class="btn ghost small" data-akt="excel">Excel</button>
        ${s.toifa === "grant" ? `<span class="kt-role">🎓 ${t("Grant")}</span>` : ""}${s.stipendiya ? `<span class="kt-role">🏅 ${esc(s.stipendiya)}</span>` : ""}
        ${h.ortiqcha > 0 ? `<span class="kt-st muddatida">↩ ${t("Ortiqcha")}: ${som(h.ortiqcha)}</span>${W ? `<button class="btn ghost small" id="kqadd">${t("Qaytarishga")}</button>` : ""}` : ""}</div>
      ${grafikTbl(h.grafik)}
      <h4>${t("To‘lovlar")}</h4><table class="kt-tbl"><tbody>${d.tolovlar.map(p => `<tr><td>${dd(p.sana)}</td><td class="n">${som(p.summa)}</td><td>${esc(p.hujjat || p.manba)}</td><td>${W ? `<button class="btn ghost small" data-del="${p.id}">✕</button>` : ""}</td></tr>`).join("") || `<tr><td class="muted">—</td></tr>`}</tbody></table>
      ${d.cheklar.length ? `<h4>${t("Cheklar")}</h4><table class="kt-tbl"><tbody>${d.cheklar.map(x => `<tr><td>${esc(fdate(x.created_at))}</td><td class="n">${x.summa ? som(x.summa) : "—"}</td><td>${chSt(x.holat)}</td><td><a class="btn ghost small" href="/api/kontrakt/chek/${x.id}/fayl" target="_blank" rel="noopener">${t("Ko‘rish")}</a></td></tr>`).join("")}</tbody></table>` : ""}
      ${W ? `<h4>${t("To‘lov qo‘shish")}</h4><div class="kt-form"><input type="date" id="kps"><input type="number" id="kpa" placeholder="${t("Summa")}"><input id="kph" placeholder="${t("Hujjat raqami")}"><button class="btn" id="kpadd">${t("Qo‘shish")}</button></div>
      <h4>${t("Shartnomani tahrirlash")}</h4><div class="kt-form">
        <label>${t("Kontrakt summasi")}<input type="number" id="kes" value="${s.summa || ""}"></label>
        <label>${t("To‘lov turi")}<select id="ker"><option value="">${t("avtomatik")}</option>${Object.entries(REJA()).map(([k, v]) => `<option value="${k}" ${s.reja === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>
        <label>${t("Chegirma %")} <span class="kt-mini">(${t("bo‘sh = avtomatik")})</span><input type="number" id="kec" value="${s.chegirma_foiz ?? ""}"></label>
        <label>${t("Imtiyoz turi")}<select id="ket"><option value="">—</option>${(d.qoidalar.imtiyozlar || []).map(x => `<option ${s.imtiyoz_turi === x.nomi ? "selected" : ""}>${esc(x.nomi)}</option>`).join("")}</select></label>
        <label>${t("Imtiyoz summa")}<input type="number" id="kei" value="${s.imtiyoz || 0}"></label>
        <label>${t("To‘lov asosi")}<select id="kett"><option value="kontrakt">${t("Kontrakt")}</option><option value="grant" ${s.toifa === "grant" ? "selected" : ""}>${t("Davlat granti")}</option></select></label>
        <label>${t("Stipendiya")}<select id="kest"><option value="">—</option>${["oddiy", "oshirilgan", "nomli", "ijtimoiy"].map(k => `<option value="${k}" ${s.stipendiya === k ? "selected" : ""}>${esc(t(STIP()[k]))}</option>`).join("")}${s.stipendiya && !STIP()[s.stipendiya] ? `<option selected>${esc(s.stipendiya)}</option>` : ""}</select></label></div>` : ""}
      <div class="err" id="kerr"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button>${W ? `<button class="btn" id="kesave">${t("Saqlash")}</button>` : ""}</div>`, bg => {
      bg.querySelectorAll("[data-akt]").forEach(b => b.onclick = async () => { try { dlBlob(await api(`/api/kontrakt/akt/${sid}?tur=${b.dataset.akt}`), `akt_sverka_${sid}.${b.dataset.akt === "pdf" ? "pdf" : "xlsx"}`); } catch (e) { toast(e.message, "bad"); } });
      if (!W) return;
      const qa = bg.querySelector("#kqadd"); if (qa) qa.onclick = async () => { const v = window.prompt(t("Qaytariladigan summa"), h.ortiqcha); if (!v) return; try { await api(`/api/kontrakt/talaba/${sid}/qaytarish`, { method: "POST", body: { summa: +v, izoh: t("Buxgalteriya yaratdi") } }); toast(t("Saqlandi"), "ok"); } catch (e) { err(e.message); } };
      const err = m => bg.querySelector("#kerr").textContent = m;
      const reload = () => { bg.remove(); after && after(); detail(sid, after); };
      bg.querySelector("#kpadd").onclick = async () => { try { await api(`/api/kontrakt/talaba/${sid}/tolov`, { method: "POST", body: { sana: bg.querySelector("#kps").value, summa: +bg.querySelector("#kpa").value, hujjat: bg.querySelector("#kph").value } }); toast(t("Saqlandi"), "ok"); reload(); } catch (e) { err(e.message); } };
      bg.querySelectorAll("[data-del]").forEach(b => b.onclick = async () => { if (!window.confirm(t("To‘lov o‘chirilsinmi?"))) return; try { await api("/api/kontrakt/tolov/" + b.dataset.del, { method: "DELETE" }); reload(); } catch (e) { err(e.message); } });
      bg.querySelector("#kesave").onclick = async () => {
        const cv = bg.querySelector("#kec").value;
        const body = { summa: +bg.querySelector("#kes").value || null, reja: bg.querySelector("#ker").value || null, imtiyoz: +bg.querySelector("#kei").value || 0, imtiyoz_turi: bg.querySelector("#ket").value || null,
          toifa: bg.querySelector("#kett").value, stipendiya: bg.querySelector("#kest").value || null };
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

  /* ---------- yakuniy imtihon oldidan ogohlantirish */
  async function examTab(box) {
    const d = await api("/api/kontrakt/imtihon");
    const s = d.sozlama, W = d.yozish;
    box.innerHTML = `<div class="kt-hero staff"><h2>📚 ${t("Yakuniy imtihon oldidan ogohlantirish")}</h2><div class="big">${d.imtihonlar.filter(x => x.qarzdorlar).length} ${t("guruh")}</div>
        <div class="sub">${t("Imtihon jadvalga qo‘yilishi bilan dastur qarzdori bor guruhlarni topadi va bot guruh chatiga shablon xatni yuboradi (har guruhga bir marta).")}</div></div>
      <div class="card"><h3>⚙ ${t("Sozlama")}</h3><div class="kt-form">
        <label><input type="checkbox" id="kiy" ${s.yoqilgan ? "checked" : ""} ${W ? "" : "disabled"}> ${t("Avtomatik yuborish yoqilgan")}</label>
        <label>${t("Imtihondan necha kun oldin")}<input type="number" id="kik" min="1" max="30" value="${s.kun_oldin}" ${W ? "" : "disabled"}></label>
        <label>${t("Faqat nomida shu so‘z bor testlar (bo‘sh = barcha imtihonlar)")}<input id="kif" value="${esc(s.filtr || "")}" placeholder="yakuniy" ${W ? "" : "disabled"}></label>
        <label><input type="checkbox" id="kis" ${s.shaxsiy ? "checked" : ""} ${W ? "" : "disabled"}> ${t("Qarzdor talabaning o‘ziga ham shaxsiy xabar (summasi bilan)")}</label></div></div>
      <div class="card"><h3>🤖 ${t("Xat shabloni")}</h3><p class="kt-mini">${t("O‘rinbosarlar: {guruh}, {sana}, {fan}, {soni}. Ismlar yozilmaydi, ranjituvchi so‘zlar tekshiriladi.")}</p>
        ${W ? `<div class="kt-dl"><button class="btn ghost" id="kiai">🤖 ${t("AI bilan shablon tayyorlash")}</button><button class="btn ghost" id="kistd">${t("Standart shablon")}</button></div>` : ""}
        <textarea class="kt-letter" id="kish" ${W ? "" : "readonly"}>${esc(s.shablon)}</textarea>
        <div class="err" id="kie"></div>${W ? `<div class="row"><span class="spacer"></span><button class="btn ghost" id="kisend">✈ ${t("Hozir tekshirib yuborish")}</button><button class="btn" id="kisave">${t("Saqlash")}</button></div>` : ""}</div>
      <div class="card"><h3>🗓 ${t("Yaqin 30 kundagi imtihonlar")}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("Sana")}</th><th>${t("Fan")}</th><th>${t("Guruh")}</th><th class="n">${t("Qarzdorlar")}</th><th class="n">${t("Summa")}</th><th>${t("Guruh chati")}</th><th>${t("Holat")}</th></tr></thead><tbody>
        ${d.imtihonlar.map(x => `<tr><td>${esc(x.sana)}</td><td>${esc(x.fan)}<div class="kt-mini">${esc(x.test)}</div></td><td>${esc(x.guruh)}</td><td class="n">${x.qarzdorlar}</td><td class="n">${som(x.summa)}</td>
          <td>${x.chat ? "✅" : `<span class="kt-mini">${t("ulanmagan")}</span>`}</td><td>${x.yuborildi ? `<span class="kt-st tolandi">${t("Yuborildi")}</span>` : x.qarzdorlar ? `<span class="kt-st kutilmoqda">${t("Kutilmoqda")}</span>` : `<span class="kt-mini">${t("qarzdor yo‘q")}</span>`}</td></tr>`).join("") || `<tr><td colspan="7" class="muted">${t("Yaqin kunlarda imtihon belgilanmagan")}</td></tr>`}</tbody></table></div></div>`;
    if (!W) return;
    const err = m => box.querySelector("#kie").textContent = m;
    box.querySelector("#kiai").onclick = async e => { e.target.disabled = true; try { const r = await api("/api/kontrakt/imtihon/shablon-ai", { method: "POST" }); box.querySelector("#kish").value = r.shablon; toast(r.ai ? t("AI xat tayyorladi") : t("AI javob bermadi – tayyor shablon qo‘yildi"), "ok"); } catch (x) { err(x.message); } e.target.disabled = false; };
    box.querySelector("#kistd").onclick = () => { box.querySelector("#kish").value = d.standart; };
    box.querySelector("#kisave").onclick = async () => { try { await api("/api/kontrakt/imtihon", { method: "PUT", body: { yoqilgan: box.querySelector("#kiy").checked, kun_oldin: +box.querySelector("#kik").value, filtr: box.querySelector("#kif").value, shaxsiy: box.querySelector("#kis").checked, shablon: box.querySelector("#kish").value } }); toast(t("Saqlandi"), "ok"); err(""); } catch (x) { err(x.message); } };
    box.querySelector("#kisend").onclick = async () => { try { const r = await api("/api/kontrakt/imtihon/yubor", { method: "POST" }); toast(t("Yuborildi: {0}", r.sent), "ok"); examTab(box); } catch (x) { err(x.message); } };
  }

  /* ---------- rektor va yordamchisi (super admin) hisobotlari */
  async function reportsTab(box) {
    const d = await api("/api/kontrakt/hisobotlar");
    const can = ST.me.role === "admin" || BUX;
    const TN = { kunlik: t("Kunlik"), haftalik: t("Haftalik"), oylik: t("Oylik") };
    box.innerHTML = `<div class="kt-hero staff"><h2>📊 ${t("Rektor uchun avtomatik hisobotlar")}</h2><div class="big">${d.rows.length} ${t("ta hisobot")}</div>
        <div class="sub">${t("Har kuni 08:00 dan keyin – kunlik, dushanba – haftalik, oyning 1-kuni – oylik hisobot super adminlarga (rektor va yordamchisi) Telegram botga boradi va shu yerda saqlanadi.")}</div></div>
      <div class="card"><h3>👤 ${t("Qabul qiluvchilar")}</h3>${d.oluvchilar.map(o => `<span class="kt-role">${esc(o.full_name || o.login)} ${o.telegram ? "✈" : `<span class="kt-mini">(${t("bot ulanmagan")})</span>`}</span>`).join(" ")}
        <p class="kt-mini">${t("Bot ulanmagan bo‘lsa, hisobot faqat shu sahifada ko‘rinadi. Ulash: «Telegram bot» sahifasidagi havola.")}</p>
        ${can ? `<div class="kt-dl">${["kunlik", "haftalik", "oylik"].map(k => `<button class="btn ghost" data-hr="${k}">+ ${TN[k]}</button>`).join("")}<button class="btn ghost" id="khx">⇩ ${t("To‘liq statistika (Excel)")}</button></div>` : ""}</div>
      ${d.rows.map(r => `<div class="card"><div class="kt-mini">${esc(TN[r.tur] || r.tur)} · ${esc(r.davr)} · ${esc(fdate(r.at))}${r.yuborildi ? " · ✈ " + r.yuborildi : ""}</div>
        <div style="white-space:pre-wrap;margin-top:6px">${esc(r.matn).replace(/&lt;(\/?)b&gt;/g, "<$1b>")}</div></div>`).join("") || `<div class="card"><p class="muted">${t("Hali hisobot yo‘q")}</p></div>`}`;
    box.querySelectorAll("[data-hr]").forEach(b => b.onclick = async () => { try { await api("/api/kontrakt/hisobotlar", { method: "POST", body: { tur: b.dataset.hr } }); reportsTab(box); } catch (e) { toast(e.message, "bad"); } });
    const x = box.querySelector("#khx"); if (x) x.onclick = async () => { try { dlBlob(await api("/api/kontrakt/statistika"), "kontrakt_statistika.xlsx"); } catch (e) { toast(e.message, "bad"); } };
  }

  /* ---------- kunlik kassa */
  let KUN = "";
  async function kassaTab(box) {
    const k = await api("/api/kontrakt/kassa" + (KUN ? "?kun=" + KUN : ""));
    KUN = k.kun;
    const mx = Math.max(1, ...k.qator.map(x => x.summa));
    const diff = k.oldingi_kun ? Math.round((k.kirim - k.oldingi_kun) / k.oldingi_kun * 100) : null;
    box.innerHTML = `<div class="kt-hero"><h2>💵 ${t("Kunlik kassa hisoboti")} · ${dd(k.kun)}</h2><div class="big">${som(k.kirim)}</div>
        <div class="sub">${k.soni} ${t("ta to‘lov")}${diff != null ? ` · ${t("oldingi kunga nisbatan")} ${diff >= 0 ? "+" : ""}${diff}%` : ""}${k.qaytarildi ? ` · ${t("qaytarildi")}: ${som(k.qaytarildi)}` : ""}</div></div>
      <div class="card"><div class="kt-dl"><input type="date" id="kkun" value="${k.kun}"><button class="btn ghost" data-kd="pdf">⇩ PDF</button><button class="btn ghost" data-kd="excel">⇩ Excel</button></div>
        <div class="kt-grid">${kk(t("Bugungi kirim"), som(k.kirim), k.soni + " " + t("ta to‘lov"), "green")}${kk(t("Oldingi kun"), som(k.oldingi_kun))}${kk(t("Oy boshidan"), som(k.oy_jami), "", "blue")}${kk(t("O‘quv yili boshidan"), som(k.yil_jami), "", "blue")}</div>
        <h4>${t("So‘nggi 30 kun")}</h4><div class="kt-spark">${k.qator.map(x => `<i class="${x.kun === k.kun ? "on" : ""}" style="height:${Math.max(2, x.summa / mx * 100)}%" title="${dd(x.kun)}: ${som(x.summa)}"></i>`).join("")}</div>
        ${k.manbalar.length ? `<h4>${t("Manbalar")}</h4><div class="kt-grid">${k.manbalar.map(m => kk(esc(t(m.nomi)), som(m.summa), m.soni + " " + t("ta"))).join("")}</div>` : ""}</div>
      <div class="card"><h3>${t("To‘lovlar ro‘yxati")}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th>${t("Fakultet")}</th><th class="n">${t("Summa")}</th><th>${t("Manba")}</th><th>${t("Hujjat")}</th></tr></thead><tbody>
        ${k.tolovlar.map(p => `<tr class="click" data-sid="${p.sid}"><td>${esc(p.fio || "—")}</td><td>${esc(p.guruh || "—")}</td><td>${esc(p.fakultet || "—")}</td><td class="n" style="${p.summa < 0 ? "color:#e11d48" : ""}">${som(p.summa)}</td><td>${esc(t(({ qolda: "Buxgalteriya kiritdi", fayl: "Bank ko‘chirmasi", chek: "Talaba cheki", qaytarish: "Qaytarildi" })[p.manba] || p.manba))}</td><td>${esc(p.hujjat || "")}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">${t("Bu kunda to‘lov yo‘q")}</td></tr>`}</tbody></table></div></div>`;
    box.querySelector("#kkun").onchange = e => { KUN = e.target.value; kassaTab(box); };
    box.querySelectorAll("[data-kd]").forEach(b => b.onclick = async () => { try { dlBlob(await api(`/api/kontrakt/kassa?kun=${k.kun}&tur=${b.dataset.kd}`), `kassa_${k.kun}.${b.dataset.kd === "pdf" ? "pdf" : "xlsx"}`); } catch (e) { toast(e.message, "bad"); } });
    bindRows(box, () => kassaTab(box));
  }

  /* ---------- ortiqcha to‘lov va qaytarish */
  const Q_ST = () => ({ yangi: t("Yangi so‘rov"), qaytarildi: t("Qaytarildi"), rad: t("Rad etildi") });
  async function overTab(box) {
    const d = await api("/api/kontrakt/ortiqcha");
    const yangi = d.sorovlar.filter(x => x.holat === "yangi");
    box.innerHTML = `${roNote()}<div class="kt-hero staff"><h2>↩ ${t("Ortiqcha to‘lovlar")}</h2><div class="big">${som(d.jami)}</div><div class="sub">${d.soni} ${t("talaba")} · ${t("qaytarilgan")}: ${som(d.qaytarilgan)} · ${t("yangi so‘rovlar")}: ${yangi.length}</div></div>
      <div class="card"><h3>📨 ${t("Qaytarish so‘rovlari")}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("Sana")}</th><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th class="n">${t("Summa")}</th><th>${t("Izoh")}</th><th>${t("Holat")}</th><th></th></tr></thead><tbody>
        ${d.sorovlar.map(x => `<tr><td>${esc(fdate(x.created_at))}</td><td>${esc(x.fio || "—")}</td><td>${esc(x.guruh || "—")}</td><td class="n">${som(x.summa)}</td><td>${esc(x.izoh || "")}${x.javob ? `<div class="kt-mini">${esc(x.javob)}</div>` : ""}</td>
          <td><span class="kt-st ${x.holat === "qaytarildi" ? "tolandi" : x.holat === "rad" ? "kechikdi" : "kutilmoqda"}">${esc(Q_ST()[x.holat] || x.holat)}</span></td>
          <td>${d.buxgalter && x.holat === "yangi" ? `<button class="btn small" data-qok="${x.id}">✓ ${t("Qaytarildi")}</button> <button class="btn ghost small" data-qno="${x.id}">✕</button>` : ""}</td></tr>`).join("") || `<tr><td colspan="7" class="muted">${t("So‘rovlar yo‘q")}</td></tr>`}</tbody></table></div></div>
      <div class="card"><h3>💰 ${t("Ortiqcha to‘lagan talabalar")}</h3><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th>${t("Fakultet")}</th><th class="n">${t("To‘lanishi kerak")}</th><th class="n">${t("To‘langan")}</th><th class="n">${t("Ortiqcha")}</th></tr></thead><tbody>
        ${d.rows.map(r => `<tr class="click" data-sid="${r.sid}"><td>${esc(r.fio || "—")}</td><td>${esc(r.guruh || "—")}</td><td>${esc(r.fakultet || "—")}</td><td class="n">${som(r.tolanishi_kerak)}</td><td class="n">${som(r.tolangan)}</td><td class="n"><b>${som(r.ortiqcha)}</b></td></tr>`).join("") || `<tr><td colspan="6" class="muted">${t("Ortiqcha to‘lov yo‘q")}</td></tr>`}</tbody></table></div></div>`;
    box.querySelectorAll("[data-qok]").forEach(b => b.onclick = () => modal(`<h3>✓ ${t("Pul qaytarildi")}</h3><div class="kt-form"><label>${t("Sana")}<input type="date" id="qs" value="${new Date().toISOString().slice(0, 10)}"></label><label>${t("Hujjat raqami")}<input id="qh"></label></div>
        <div class="err" id="qe"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="qgo">${t("Tasdiqlash")}</button></div>`, bg => {
      bg.querySelector("#qgo").onclick = async () => { try { await api(`/api/kontrakt/qaytarish/${b.dataset.qok}/qaror`, { method: "POST", body: { holat: "qaytarildi", sana: bg.querySelector("#qs").value, hujjat: bg.querySelector("#qh").value } }); bg.remove(); toast(t("Saqlandi"), "ok"); overTab(box); } catch (e) { bg.querySelector("#qe").textContent = e.message; } };
    }));
    box.querySelectorAll("[data-qno]").forEach(b => b.onclick = async () => { const j = window.prompt(t("Rad etish sababi")); if (!j) return; try { await api(`/api/kontrakt/qaytarish/${b.dataset.qno}/qaror`, { method: "POST", body: { holat: "rad", javob: j } }); overTab(box); } catch (e) { toast(e.message, "bad"); } });
    bindRows(box, () => overTab(box));
  }

  /* ---------- grant va stipendiya */
  let GT = "grant";
  async function grantTab(box) {
    const d = await api("/api/kontrakt/grantlar");
    const rows = GT === "grant" ? d.grant : d.stipendiya;
    const chips = xs => xs.map(x => `<span class="kt-role">${esc(t(d.stip_nomlari[x.nomi] || x.nomi))}: ${x.soni}</span>`).join(" ");
    box.innerHTML = `<div class="kt-grid">${kk("🎓 " + t("Davlat granti"), d.grant_soni, t("talaba"), "green")}${kk("💳 " + t("Kontrakt"), d.kontrakt_soni, t("talaba"), "blue")}${kk("🏅 " + t("Stipendiyatlar"), d.stip_soni, d.stip_qarzdor ? t("{0} tasi kontrakt bo‘yicha qarzdor", d.stip_qarzdor) : "", "green")}</div>
      <div class="card"><div class="kt-tabs"><button data-gt="grant" class="${GT === "grant" ? "on" : ""}">🎓 ${t("Grant hisoboti")}</button><button data-gt="stip" class="${GT === "stip" ? "on" : ""}">🏅 ${t("Stipendiyatlar ro‘yxati")}</button>
        <button class="btn ghost" id="kgx">⇩ Excel</button></div>
        <p class="kt-mini">${GT === "grant" ? t("Fakultetlar") + ": " + chips(d.grant_fakultet) : t("Stipendiya turlari") + ": " + chips(d.stip_turi)}</p>
        <p class="kt-mini">${t("Grant va stipendiya buxgalteriya faylidagi «To‘lov asosi» va «Stipendiya» ustunlaridan yoki talaba kartasidan olinadi.")}</p>
        <div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th>${t("Guruh")}</th><th>${t("Kurs")}</th><th>${t("Yo‘nalish")}</th><th>${t("Fakultet")}</th><th>${t("Stipendiya")}</th>${GT === "stip" ? `<th>${t("Toifa")}</th><th class="n">${t("Kontrakt qarzi")}</th>` : ""}</tr></thead><tbody>
        ${rows.map(r => `<tr class="click" data-sid="${r.sid}"><td>${esc(r.fio || "—")}</td><td>${esc(r.guruh || "—")}</td><td>${r.kurs || "—"}</td><td>${esc(r.yonalish || "—")}</td><td>${esc(r.fakultet || "—")}</td><td>${esc(t(d.stip_nomlari[r.stipendiya] || r.stipendiya || "—"))}</td>
          ${GT === "stip" ? `<td>${r.toifa === "grant" ? t("Grant") : t("Kontrakt")}</td><td class="n">${r.jami ? som(r.jami) : "—"}</td>` : ""}</tr>`).join("") || `<tr><td colspan="8" class="muted">${t("Ma’lumot yo‘q")}</td></tr>`}</tbody></table></div></div>`;
    box.querySelectorAll("[data-gt]").forEach(b => b.onclick = () => { GT = b.dataset.gt; grantTab(box); });
    box.querySelector("#kgx").onclick = async () => { try { dlBlob(await api("/api/kontrakt/grantlar?tur=excel"), "grant_stipendiya.xlsx"); } catch (e) { toast(e.message, "bad"); } };
    bindRows(box, () => grantTab(box));
  }

  /* ---------- haftalik hisobot (dekan, registrator, rahbariyat) */
  async function weekTab(box) {
    const d = await api("/api/kontrakt/haftalik");
    box.innerHTML = `<div class="kt-hero bad"><h2>📬 ${t("Haftalik qarzdorlar hisoboti")}${ROL.fakultet ? " · " + esc(ROL.fakultet) : ""}</h2><div class="big">${d.soni} ${t("qarzdor")}</div><div class="sub">${t("Jami qarz (penya bilan)")}: <b>${som(d.summa)}</b></div></div>
      <div class="card"><p class="kt-mini">${t("Har dushanba 09:00 dan keyin kuratorlarga – o‘z guruhlari, dekanlarga – o‘z fakulteti bo‘yicha qarzdorlar ro‘yxati va summalari yuboriladi (platformada shu yerda, Telegram botga ulangan bo‘lsa – botga ham).")}</p>
        ${(BUX || ROL.rol === "registrator") ? `<button class="btn ghost" id="kwsend">✈ ${t("Hozir yuborish")}</button>` : ""}
        ${d.oldingi.length ? `<h4>${t("Oldingi haftalar")}</h4><div class="kt-grid">${d.oldingi.map(x => kk(esc(x.hafta), x.soni + " " + t("qarzdor"), som(x.summa))).join("")}</div>` : ""}</div>
      <div class="card">${rowTbl(d.rows, true)}</div>`;
    const b = box.querySelector("#kwsend"); if (b) b.onclick = async () => { try { const r = await api("/api/kontrakt/haftalik/yubor", { method: "POST" }); toast(t("Yuborildi: {0}", r.sent), "ok"); } catch (e) { toast(e.message, "bad"); } };
    bindRows(box, () => weekTab(box));
  }

  /* ---------- guruh chatlariga AI yozgan xushmuomala xat */
  async function letterTab(box) {
    const d = await api("/api/kontrakt/ogohlantirish");
    const gs = d.guruhlar.filter(g => g.qarzdorlar);
    box.innerHTML = `<div class="kt-hero staff"><h2>✉ ${t("Guruhlarga rasmiy, xushmuomala xat")}</h2><div class="big">${gs.length} ${t("guruh")}</div><div class="sub">${t("Bot har bir guruh chatiga alohida xat yuboradi: ismlar yozilmaydi, faqat qarzdorlar soni va buxgalteriyaga taklif.")}</div></div>
      <div class="card"><h3>${t("Telegram chatiga ulangan guruhlar")}</h3>${d.guruhlar.length ? `<table class="kt-tbl"><thead><tr><th></th><th>${t("Guruh")}</th><th class="n">${t("Qarzdorlar")}</th><th class="n">${t("Summa")}</th></tr></thead><tbody>
        ${d.guruhlar.map(g => `<tr><td><input type="checkbox" data-g="${g.group_id}" ${g.qarzdorlar ? "checked" : "disabled"}></td><td>${esc(g.guruh)}</td><td class="n">${g.qarzdorlar}</td><td class="n">${som(g.summa)}</td></tr>`).join("")}</tbody></table>` : `<p class="muted">${t("Hali birorta guruh chati botga ulanmagan. Kurator guruhni «Telegram bot» sahifasidan ulaydi.")}</p>`}</div>
      <div class="card"><h3>🤖 ${t("Xat matni")}</h3><div class="kt-dl"><button class="btn ghost" id="kxai">🤖 ${t("AI bilan yozdirish")}</button><span class="kt-mini">${t("{guruh} va {soni} o‘rniga har bir guruh nomi va soni qo‘yiladi. Matn bo‘sh bo‘lsa – har bir guruhga AI alohida yozadi.")}</span></div>
        <textarea class="kt-letter" id="kxm" placeholder="${t("Bo‘sh qoldirsangiz, AI har bir guruh uchun alohida yozadi")}"></textarea>
        <p class="kt-mini">✔ ${t("Ranjituvchi so‘zlar (jazo, chetlatish, ism-familiya va h.k.) avtomatik tekshiriladi.")}</p>
        <div class="err" id="kxe"></div><div class="row"><span class="spacer"></span><button class="btn" id="kxsend" ${gs.length ? "" : "disabled"}>✈ ${t("Guruhlarga yuborish")}</button></div></div>`;
    const sel = () => [...box.querySelectorAll("[data-g]:checked")].map(x => +x.dataset.g);
    box.querySelector("#kxai").onclick = async () => { const b = box.querySelector("#kxai"); b.disabled = true; try { const r = await api("/api/kontrakt/ogohlantirish/korish", { method: "POST", body: { group_ids: sel(), ai: true } }); box.querySelector("#kxm").value = r.matn.split(r.guruh).join("{guruh}"); toast(r.ai ? t("AI xat tayyorladi") : t("AI javob bermadi – tayyor shablon qo‘yildi"), "ok"); } catch (e) { box.querySelector("#kxe").textContent = e.message; } b.disabled = false; };
    box.querySelector("#kxsend").onclick = async () => {
      if (!window.confirm(t("Xat {0} ta guruh chatiga yuborilsinmi?", sel().length))) return;
      try { const r = await api("/api/kontrakt/ogohlantirish", { method: "POST", body: { group_ids: sel(), matn: box.querySelector("#kxm").value.trim() || null, ai: true } }); toast(t("Yuborildi: {0}", r.yuborildi), "ok"); } catch (e) { box.querySelector("#kxe").textContent = e.message; }
    };
  }

  /* ---------- o‘zgarishlar jurnali */
  let JF = { q: "", amal: "" };
  async function journalTab(box) {
    const d = await api("/api/kontrakt/jurnal?" + new URLSearchParams(JF));
    const det = r => { const x = r.details || {}; if (x.oldin && x.keyin) return Object.keys(x.keyin).map(k => `${esc(k)}: ${esc(String(x.oldin[k] ?? "—"))} → <b>${esc(String(x.keyin[k] ?? "—"))}</b>`).join("<br>");
      return Object.entries(x).filter(([k]) => k !== "sid").map(([k, v]) => `${esc(k)}: ${esc(typeof v === "object" ? JSON.stringify(v) : String(v))}`).join(" · "); };
    box.innerHTML = `<div class="card"><h3>📜 ${t("O‘zgarishlar jurnali")}</h3><p class="kt-mini">${t("To‘lovlar, shartnomalar, qoidalar va rollar bo‘yicha har bir o‘zgarish: kim, qachon, nima edi va nima bo‘ldi. Rahbariyat, buxgalteriya, registrator ofisi va administratorga ko‘rinadi.")}</p>
      <div class="kt-form"><input id="kjq" placeholder="${t("Qidirish (login, talaba…)")}" value="${esc(JF.q)}"><select id="kja"><option value="">${t("Barcha amallar")}</option>${Object.entries(d.amallar).map(([k, v]) => `<option value="${k}" ${JF.amal === k ? "selected" : ""}>${esc(t(v))}</option>`).join("")}</select></div></div>
      <div class="card"><div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("Vaqt")}</th><th>${t("Kim")}</th><th>${t("Amal")}</th><th>${t("Talaba")}</th><th>${t("Tafsilot")}</th></tr></thead><tbody>
      ${d.rows.map(r => `<tr><td style="white-space:nowrap">${esc(fdate(r.ts))}</td><td>${esc(r.login || "—")}<div class="kt-mini">${esc(r.role || "")}</div></td><td>${esc(t(r.amal_nomi))}</td><td>${r.details && r.details.sid ? `<a href="javascript:void 0" data-sid="${r.details.sid}">${esc(r.talaba || "#" + r.details.sid)}</a>` : "—"}</td><td class="kt-mini">${det(r)}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">${t("Yozuvlar yo‘q")}</td></tr>`}</tbody></table></div></div>`;
    box.querySelector("#kjq").onchange = e => { JF.q = e.target.value; journalTab(box); };
    box.querySelector("#kja").onchange = e => { JF.amal = e.target.value; journalTab(box); };
    bindRows(box, () => journalTab(box));
  }

  /* ---------- rollar: buxgalteriya, registrator ofisi, dekan */
  const ROLN = () => ({ buxgalter: t("Buxgalteriya"), registrator: t("Registrator ofisi"), dekan: t("Dekan") });
  async function rolesTab(box) {
    const d = await api("/api/kontrakt/rollar");
    const adm = ST.me.role === "admin";
    const can = r => adm || (r === "dekan" && ROL.rol === "registrator") || (r === "buxgalter" && BUX);
    const opts = Object.entries(ROLN()).filter(([k]) => can(k));
    box.innerHTML = `<div class="card"><h3>🔑 ${t("Kontrakt rollari")}</h3>
      <ul class="kt-mini"><li><b>${t("Buxgalteriya")}</b> – ${t("fayl yuklaydi, to‘lov va cheklarni tasdiqlaydi, qaytarishni rasmiylashtiradi, qoidalarni o‘zgartiradi.")}</li>
        <li><b>${t("Registrator ofisi")}</b> – ${t("rahbariyatdagi hamma narsa + to‘liq kontrakt paneli; dekanlarni qo‘shadi; guruhlarga xat yuboradi.")}</li>
        <li><b>${t("Dekan")}</b> – ${t("rahbariyat imkoniyatlari + faqat o‘z fakulteti bo‘yicha kontrakt paneli va har haftalik qarzdorlar ro‘yxati.")}</li>
        <li>${t("Administrator va rahbariyat barcha statistikani ko‘radi, o‘zgartirmaydi.")}</li></ul>
      <div style="overflow:auto"><table class="kt-tbl"><thead><tr><th>${t("F.I.Sh.")}</th><th>${t("Login")}</th><th>${t("Rollar")}</th><th></th></tr></thead><tbody>
      ${d.users.map(u => `<tr><td>${esc(u.full_name || "")}</td><td class="kt-mini">${esc(u.login)}</td><td>${u.rollar.map(r => `<span class="kt-role ${r}">${esc(ROLN()[r] || r)}${r === "dekan" && u.fakultet ? " · " + esc(u.fakultet) : ""}${can(r) ? ` <a href="javascript:void 0" data-rdel="${u.id}/${r}" title="${t("Olib tashlash")}">✕</a>` : ""}</span>`).join("") || `<span class="kt-mini">${t("rahbariyat")}</span>`}</td>
        <td>${opts.length ? `<button class="btn ghost small" data-radd="${u.id}">+ ${t("Rol")}</button>` : ""}</td></tr>`).join("")}</tbody></table></div></div>
      ${opts.length ? `<div class="card"><h3>➕ ${t("Yangi hisob va rol")}</h3><div class="kt-form"><select id="krr">${opts.map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("")}</select>
        <select id="krf"><option value="">${t("Fakultet (dekan uchun)")}</option>${d.fakultetlar.map(f => `<option value="${f.id}">${esc(f.name)}</option>`).join("")}</select>
        <input id="krn" placeholder="${t("F.I.Sh.")}"><input id="krl" placeholder="${t("Login")}"><input id="krp" type="password" placeholder="${t("Parol")}"><button class="btn" id="kradd">${t("Yaratish")}</button></div><div class="err" id="kre"></div></div>` : ""}`;
    const err = m => { const e = box.querySelector("#kre"); if (e) e.textContent = m; else toast(m, "bad"); };
    box.querySelectorAll("[data-rdel]").forEach(a => a.onclick = async () => { const [id, r] = a.dataset.rdel.split("/"); try { await api(`/api/kontrakt/rollar/${id}/${r}`, { method: "DELETE" }); rolesTab(box); } catch (e) { err(e.message); } });
    box.querySelectorAll("[data-radd]").forEach(b => b.onclick = () => modal(`<h3>+ ${t("Rol berish")}</h3><div class="kt-form"><select id="mr">${opts.map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("")}</select>
        <select id="mf"><option value="">${t("Fakultet (dekan uchun)")}</option>${d.fakultetlar.map(f => `<option value="${f.id}">${esc(f.name)}</option>`).join("")}</select></div>
        <div class="err" id="me"></div><div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="mgo">${t("Saqlash")}</button></div>`, bg => {
      bg.querySelector("#mgo").onclick = async () => { try { await api("/api/kontrakt/rollar", { method: "POST", body: { user_id: +b.dataset.radd, rol: bg.querySelector("#mr").value, faculty_id: +bg.querySelector("#mf").value || null } }); bg.remove(); rolesTab(box); } catch (e) { bg.querySelector("#me").textContent = e.message; } };
    }));
    const ad = box.querySelector("#kradd"); if (ad) ad.onclick = async () => { try { await api("/api/kontrakt/rollar", { method: "POST", body: { rol: box.querySelector("#krr").value, faculty_id: +box.querySelector("#krf").value || null, full_name: box.querySelector("#krn").value, login: box.querySelector("#krl").value.trim(), password: box.querySelector("#krp").value } }); toast(t("Saqlandi"), "ok"); rolesTab(box); } catch (e) { err(e.message); } };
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
      <div class="err" id="kse"></div>${BUX ? `<div class="row"><button class="btn" id="ksave">${t("Saqlash")}</button></div>` : ""}`;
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

  /* buxgalteriya / registrator ofisi / dekan: rol yorlig‘i va menyu nomi */
  const prevShell = window.shell;
  if (typeof prevShell === "function") {
    window.shell = function () {
      const r = prevShell.apply(this, arguments);
      try {
        if (ST.me && ST.me.role === "rahbariyat") {
          const k = "kt_rol_" + ST.me.id;
          const set = v => { if (!v) return; const tg = document.querySelector(".role-tag"); if (tg) tg.textContent = t(v); const a = document.querySelector('a[data-k="kontrakt"]'); if (a && a.lastChild) a.lastChild.textContent = v === "Buxgalteriya" ? t("Buxgalteriya (kontrakt)") : t("Kontrakt paneli"); };
          const v = sessionStorage.getItem(k); if (v != null) set(v);
          else api("/api/kontrakt/rol").then(x => { const s = x.rol === "buxgalter" ? "Buxgalteriya" : x.rol_nomi || ""; sessionStorage.setItem(k, s); set(s); }).catch(() => { });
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
    if (r === "rahbariyat" || r === "admin") return staff(c);
    c.innerHTML = `<div class="card"><p>${t("Kontrakt ma’lumotlari faqat buxgalteriya va rahbariyatga ko‘rinadi.")}</p></div>`;
  };
})();
