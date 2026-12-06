/* Dissertatsiya rasmlarining platformadagi jonli ko‘rinishlari:
   arxitektura (1–8 oqim), 4 qatlamli model + T1–T8, modullar tuzilmasi, REI algoritmi blok-sxemasi,
   T1–T8 bo‘yicha xalqaro yondashuvlar bilan taqqoslash. */
"use strict";
const Dg = (() => {
  const sub = s => s.replace(/I_k/g, "I<sub>k</sub>");
  const n = i => `<span class="dg-n">${i}</span>`;
  const num = v => v == null ? "" : `<span class="dg-c">${v}</span>`;

  /* III bob: platformaning umumiy arxitekturasi (3.3-jadvaldagi 8 bosqich) */
  function arch() {
    const steps = [
      t("Foydalanuvchi kompyuter, noutbuk yoki mobil telefondan veb-platformaga kiradi"),
      t("Autentifikatsiya va rolga asoslangan kirish tekshiriladi (T8)"),
      t("Rozilik moduli: rozilik = 1 bo‘lsa ma’lumot qayta ishlanadi (T2)"),
      t("LMS, bilim testlari va so‘rovnoma ma’lumotlari API / CSV orqali qabul qilinadi"),
      t("REI tahlil yadrosi: anonimlashtirish, me’yorlash (3.1), I_k (3.2), REI (3.3)"),
      t("Natijalar rolga mos boshqaruv paneliga uzatiladi"),
      t("Natija va tavsiya foydalanuvchiga qaytariladi"),
      t("Inson nazorati: mas’ul xodim tavsiyani ko‘rib chiqib qaror qabul qiladi (T6)"),
    ];
    return `<div class="dg-arch">
      <div class="dg-col"><div class="dg-h">${t("Foydalanuvchilar")}</div>
        <div class="dg-user c1">👤 ${t("Talaba")}</div><div class="dg-user c3">👤 ${t("O‘qituvchi")}</div><div class="dg-user c5">👤 ${t("Rahbariyat / administrator")}</div></div>
      <div class="dg-arrow">${n(1)}<span>⇄</span></div>
      <div class="dg-col"><div class="dg-h">${t("Qurilmalar")}</div>
        <div class="dg-box">🖥 ${t("Kompyuter")}</div><div class="dg-box">💻 ${t("Noutbuk")}</div><div class="dg-box">📱 ${t("Mobil telefon")}</div>
        <div class="dg-box lock">${n(2)} 🔒 ${t("Autentifikatsiya, rolga asoslangan kirish (T8)")}</div></div>
      <div class="dg-arrow"><span>→</span></div>
      <div class="dg-col"><div class="dg-cloud">RaqamEtika<br><small>${t("veb-platformasi")}</small></div>
        <div class="dg-box consent">${n(3)} ${t("Rozilik moduli (T2)")}<br><small>${t("rozilik = 1 bo‘lsa davom")}</small></div></div>
      <div class="dg-arrow"><span>→</span></div>
      <div class="dg-col"><div class="dg-core"><div class="dg-h">${n(5)} ${t("REI tahlil yadrosi")}</div>
        <div class="dg-step s0">${t("Anonimlashtirish (T4)")}</div><div class="dg-step s1">${t("0–1 oralig‘iga me’yorlash (1)")}</div>
        <div class="dg-step s2">${sub(t("I_k hisoblash (2)"))}</div><div class="dg-step s3">REI = Σ w<sub>k</sub>·I<sub>k</sub> (3)</div></div>
        <div class="dg-src">${n(4)}<span>API / CSV ⇄ <b>${t("Ma’lumot manbalari")}</b>: ${t("LMS (Moodle) ko‘rsatkichlari")} · ${t("Bilim testlari bazasi")} · ${t("So‘rovnoma (Likert) bazasi")}</span></div>
        <div class="dg-box">🗄 ${t("Anonim agregatlar va harakatlar jurnali (T8)")}</div></div>
      <div class="dg-arrow">${n(6)}<span>→</span></div>
      <div class="dg-col"><div class="dg-panels"><div class="dg-h">${t("Boshqaruv panellari")}</div>
        <div class="dg-box">${t("Talaba: o‘z REI va tavsiyalari (T5)")}</div><div class="dg-box">${t("O‘qituvchi: guruh agregati")}</div><div class="dg-box">${t("Rahbariyat: anonim kesimlar (n ≥ {0})", ST.meta.min_group_n)}</div></div>
        <div class="dg-human">${n(8)} 👤 ${t("Inson nazorati (T6): mas’ul xodim tavsiyani ko‘rib chiqib qaror qabul qiladi")}</div>
        <div class="dg-back">${n(7)} ↩ ${t("Natija va tavsiya rolga mos ravishda foydalanuvchiga qaytadi")}</div></div>
    </div>
    <ol class="dg-legend">${steps.map((s, i) => `<li>${n(i + 1)} <span>${sub(s)}</span></li>`).join("")}</ol>`;
  }

  /* 4 qatlamli model va etik cheklovlar */
  function layers() {
    const L = [
      [4, t("Taqdimot qatlami"), t("Rolga mos boshqaruv panellari · grafiklar · CSV/XLSX hisobot"), "l4"],
      [3, t("Tahlil qatlami"), t("REI hisoblash · guruhlar kesimida taqqoslash · dinamika · tavsiyalar"), "l3"],
      [2, t("Ishlov berish qatlami"), t("0–1 oralig‘iga me’yorlash · anonimlashtirish · agregatsiya (n ≥ {0})", ST.meta.min_group_n), "l2"],
      [1, t("Ma’lumotlarni yig‘ish qatlami"), t("Bilim testi · so‘rovnoma (Likert) · LMS ko‘rsatkichlari · rozilik moduli"), "l1"],
    ];
    return `<div class="dg-layers"><div><div class="dg-roles"><span>${t("Talaba")}</span><span>${t("O‘qituvchi")}</span><span>${t("Rahbariyat")}</span></div>
      ${L.map(([i, h, s, c]) => `<div class="dg-layer ${c}"><b>${i}. ${h}</b><small>${s}</small></div>`).join("")}
      <div class="muted" style="text-align:center;font-size:12px">${ST.meta.principles.map(p => p.code + " " + p.short).join(" · ")}</div></div>
      <div class="dg-ethics"><b>${t("Etik cheklovlar")}</b>${ST.meta.constraints.map(x => `<div>● ${x.code} ${esc(x.name)}</div>`).join("")}</div></div>`;
  }

  /* Modullar tuzilmasi: ma’lumot qabul qilish → etik filtr → tahlil → hisobot */
  function modules() {
    const M = [
      ["m1", t("Ma’lumot qabul qilish"), [t("Test natijalari"), t("So‘rovnoma javoblari"), t("LMS eksporti (CSV/XLSX, API)")], "importer.py"],
      ["m2", t("Etik filtr"), [t("Rozilik tekshiruvi (T2)"), t("Minimallashtirish (T3)"), t("Anonimlashtirish (T4)")], "analytics.py · security.py"],
      ["m3", t("Tahlil moduli"), [t("Me’yorlash (1)"), t("I_k va REI (2)–(3)"), t("Xolislik auditi (T7)")], "rei.py · stats.py"],
      ["m4", t("Hisobot generatsiyasi"), [t("Rolga mos panel"), t("Tavsiyalar (qarorni inson qabul qiladi)"), t("CSV / XLSX hisobot eksporti")], "reports.py · static/"],
    ];
    return `<div class="dg-mods"><div class="dg-ui">${t("Foydalanuvchi interfeysi (veb, mobil brauzer)")}</div><div class="dg-arrow"><span>⇄</span></div>
      ${M.map(([c, h, items, f], i) => `<div class="dg-mod ${c}"><div class="dg-h">${h}</div>${items.map(x => `<div class="dg-step">${sub(x)}</div>`).join("")}<code class="k">${f}</code></div>${i < 3 ? `<div class="dg-arrow"><span>→</span></div>` : ""}`).join("")}</div>` + `<div class="dg-flowfoot"><div class="dg-src"><b>${t("Ma’lumot manbalari")}</b>: LMS · ${t("Testlar")} · ${t("So‘rovnoma")} → API / CSV import → ${t("Ma’lumot qabul qilish")}</div>
      <div class="dg-back">↩ ${t("javob: indekslar, grafiklar, tavsiyalar")} → ${t("Foydalanuvchi interfeysi (veb, mobil brauzer)")}</div></div>`;
  }

  /* REI hisoblash algoritmi blok-sxemasi, har bosqichda jonli sonlar bilan */
  function flow(s, mn) {
    const box = (cls, txt, cnt, side) => `<div class="fl-row"><div class="fl ${cls}"><span>${txt}</span>${num(cnt)}</div>${side || '<div class="fl-side"></div>'}</div><div class="fl-ar">↓</div>`;
    const side = (cls, txt, cnt) => `<div class="fl-side"><span class="fl-no">${t("yo‘q")} →</span><div class="fl ${cls}"><span>${txt}</span>${num(cnt)}</div></div>`;
    return `<div class="flow">
      ${box("start", t("Boshlash"))}
      ${box("b1", t("Ma’lumotlarni yuklash (CSV / LMS API)"), s ? t("{0} talaba, {1} qiymat", s.loaded, s.values) : null)}
      ${box("b0", t("Keyingi talaba yozuvini olish"))}
      ${box("dia", t("rozilik = 1 ?"), s ? t("ha: {0}", s.consent_yes) : null, side("ex", t("Hisobdan chiqarish (T2)"), s ? s.consent_no : null))}
      ${box("b2", "x′ = (x−min)/(max−min); " + t("teskari") + ": 1−x′", s ? t("{0} qiymat me’yorlandi", s.normalized_values) : null)}
      ${box("b3", "I<sub>k</sub> = (1/m<sub>k</sub>)·Σ x′<sub>kj</sub>, k = 1..5", s ? t("{0} talaba", s.ik_computed) : null)}
      ${box("b4", "REI = Σ w<sub>k</sub>·I<sub>k</sub>", s ? t("{0} talaba (to‘liq emas: {1})", s.rei_computed, s.incomplete) : null)}
      ${box("dia", t("Yozuvlar tugadimi?"), null, `<div class="fl-side"><span class="fl-no">${t("yo‘q")} ↺</span><div class="muted" style="font-size:12px">${t("keyingi yozuvga qaytish")}</div></div>`)}
      ${box("b1", t("Guruhlar bo‘yicha agregatsiya"), s ? t("{0} guruh", s.groups) : null)}
      ${box("dia", t("guruhda n ≥ {0} ?", mn), s ? t("ha: {0}", s.groups_shown) : null, side("hid", t("Guruh yashiriladi (T4)"), s ? s.groups_hidden : null))}
      ${box("b4", t("Panel va tavsiyalarni chiqarish (T5)"), s ? t("{0} signal", s.signals_total) : null)}
      <div class="fl-row"><div class="fl end"><span>${t("Inson qarori (T6) → Tugash")}</span>${s ? num(t("{0} ochiq, {1} yopilgan", s.signals_open, s.signals_closed)) : ""}</div><div class="fl-side"></div></div>
    </div>`;
  }

  /* T1–T8 bo‘yicha xalqaro yondashuvlar bilan taqqoslash (I bob) */
  const FW = ["Jobin va boshq. (2019)", "Floridi, Cowls (2019)", "Pardo, Siemens (2014)", "DELICATE (2016)", "Nguyen va boshq. (2023)"];
  const MX = [
    [0, 0, 0, 2, 1], [1, 1, 2, 2, 1], [1, 0, 0, 0, 1], [1, 0, 0, 2, 1],
    [2, 2, 2, 2, 2], [1, 2, 0, 0, 2], [2, 2, 0, 0, 1], [1, 0, 2, 2, 2]];
  function matrix() {
    const lab = v => [["", "–"], ["part", t("qisman")], ["full", t("to‘liq")]][v];
    return `<div class="tbl-wrap"><table class="t mx"><tr><th></th>${FW.map(f => `<th>${esc(LANG === "uz" ? f : f.replace(" va boshq.", " et al."))}</th>`).join("")}<th>${t("Taklif etilgan platforma")}</th></tr>
      ${ST.meta.constraints.map((x, i) => `<tr><td><b>${x.code}</b> ${esc(x.name)}</td>${MX[i].map(v => { const [c, l] = lab(v); return `<td class="mx-${c || "none"}">${l}</td>`; }).join("")}<td class="mx-full">${t("to‘liq")}</td></tr>`).join("")}</table></div>`;
  }
  return { arch, layers, modules, flow, matrix };
})();
