/* Barcha rollar uchun: metodika va arxitektura (III bob rasmlari), SUS so‘rovnomasi. */
"use strict";

PAGES.metodika = async c => {
  const m = ST.meta;
  const tab = location.hash.split("?t=")[1] || "formula";
  const T = [["formula", t("REI formulalari")], ["arx", t("Arxitektura (1–8)")], ["qatlam", t("4 qatlamli model")], ["modul", t("Modullar")], ["algoritm", t("Algoritm")], ["taqqos", t("T1–T8 taqqoslash")]];
  let body = "";
  if (tab === "formula") body = `<div class="grid g2"><div class="card"><h3>${t("REI hisoblash algoritmi")}</h3><p class="sub">${t("Dissertatsiya III bob, 3.2-band; kompozit indekslar metodikasi (OECD/JRC)")}</p>
    <div>${t("1) Indikatorni me’yorlash:")}</div><div class="formula">x′ = (x − x<sub>min</sub>) / (x<sub>max</sub> − x<sub>min</sub>);  ${t("teskari indikator uchun")} x′ = 1 − x′ &nbsp;&nbsp;(3.1)</div>
    <div>${t("2) k-tamoyil bo‘yicha qisman indeks:")}</div><div class="formula">I<sub>k</sub> = (1 / m<sub>k</sub>) · Σ<sub>j</sub> x′<sub>kj</sub>,  k = 1…5 &nbsp;&nbsp;(3.2)</div>
    <div>${t("3) Integral indeks:")}</div><div class="formula">REI = Σ<sub>k</sub> w<sub>k</sub> · I<sub>k</sub>,  Σ w<sub>k</sub> = 1 &nbsp;&nbsp;(3.3)</div>
    <p>${t("Joriy vaznlar")}: ${m.weights.map((w, i) => `<span class="chip">w${i + 1} = ${fx(w, 3)}</span>`).join("")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Daraja")}</th><th>${t("Oraliq")}</th><th>${t("Tavsif (2.5-jadval)")}</th></tr>
      <tr><td>${badge("yuqori")}</td><td>REI ≥ ${fx(.75)}</td><td>${LVD().yuqori}</td></tr><tr><td>${badge("orta")}</td><td>${fx(.5)} ≤ REI &lt; ${fx(.75)}</td><td>${LVD().orta}</td></tr><tr><td>${badge("past")}</td><td>REI &lt; ${fx(.5)}</td><td>${LVD().past}</td></tr></table></div>
    <p class="muted">${t("Agar talabada biror indikator bo‘lmasa, m<sub>k</sub> mavjud indikatorlar soniga teng olinadi; tamoyil bo‘yicha birorta indikator bo‘lmasa, vaznlar mavjud tamoyillar orasida qayta me’yorlanadi (kamida 3 ta tamoyil talab etiladi).")}</p></div>
    <div class="card"><h3>${t("Platformaning etik cheklovlari")}</h3><p class="sub">${t("3.6-jadval: platformaning o‘zi raqamli etika talablariga javob beradi")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>№</th><th>${t("Cheklov")}</th><th>${t("Platformada amalga oshirilishi")}</th></tr>${m.constraints.map(x => `<tr><td><b>${x.code}</b></td><td>${esc(x.name)}</td><td>${esc(x.impl)}</td></tr>`).join("")}</table></div></div></div>
    <div class="card mt"><h3>${t("Indikatorlar tizimi (3.4-jadval)")}</h3><p class="sub">${t("B – bilim testi, S – o‘zini o‘zi baholash so‘rovnomasi, X – LMS ko‘rsatkichlari. Forum va chat yozishmalari matni tahlil qilinmaydi (T3).")}</p>
    <div class="tbl-wrap"><table class="t"><tr><th>${t("Tamoyil")}</th><th>${t("Kod")}</th><th>${t("Indikator")}</th><th>${t("Manba")}</th><th class="num">${t("Oraliq")}</th><th>${t("Maqsadi (T1)")}</th></tr>
    ${m.indicators.map(i => `<tr><td><span class="dot" style="background:${Charts.PC[i.k - 1]}"></span>${esc(pshort(i.k))}</td><td><code class="k">${esc(i.code)}</code></td><td>${esc(i.title)}${i.reverse ? ` <span class="chip">${t("teskari")}</span>` : ""}</td><td>${esc(i.source)}</td><td class="num">${i.vmin}–${i.vmax}</td><td class="muted">${esc(i.purpose)}</td></tr>`).join("")}</table></div></div>`;
  else if (tab === "arx") body = `<div class="card"><h3>${t("Platformaning umumiy arxitekturasi")}</h3><p class="sub">${t("Ma’lumotlar oqimi 1–8 bosqichda (3.3-jadval); dasturda har bir bosqich alohida modul sifatida ishlaydi")}</p>${Dg.arch()}</div>`;
  else if (tab === "qatlam") body = `<div class="card"><h3>${t("Platformaning 4 qatlamli modeli va etik cheklovlar")}</h3><p class="sub">${t("Har bir qatlamga T1–T8 cheklovlari ta’sir qiladi")}</p>${Dg.layers()}</div>`;
  else if (tab === "modul") body = `<div class="card"><h3>${t("Platforma yadrosi modullari")}</h3><p class="sub">${t("Ma’lumot qabul qilish → etik filtr → tahlil → hisobot; pastda – dastur kodidagi fayl")}</p>${Dg.modules()}</div>`;
  else if (tab === "algoritm") body = `<div class="card"><h3>${t("REI hisoblash algoritmi blok-sxemasi")}</h3><p class="sub">${["rahbariyat", "admin", "oqituvchi"].includes(ST.me.role) ? `<a href="#/jarayon">${t("Joriy ma’lumotlar bilan ko‘rish →")}</a>` : t("Har bir talaba yozuvi shu bosqichlardan o‘tadi")}</p>${Dg.flow(null, m.min_group_n)}</div>`;
  else body = `<div class="card"><h3>${t("T1–T8 cheklovlarining xalqaro yondashuvlarda aks etishi")}</h3><p class="sub">${t("I bobdagi qiyosiy tahlil: to‘liq / qisman / aks etmagan")}</p>${Dg.matrix()}</div>`;
  c.innerHTML = `<div class="tabs" role="tablist">${T.map(([k, l]) => `<button role="tab" class="${k === tab ? "on" : ""}" data-tab="${k}">${l}</button>`).join("")}</div>${body}`;
  c.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { history.replaceState(null, "", "#/metodika?t=" + b.dataset.tab); PAGES.metodika(c); });
};

PAGES.sus = async c => {
  const d = await api("/api/sus/items");
  c.innerHTML = `<div class="card" style="max-width:880px"><h3>${t("Platformadan foydalanish qulayligini baholang (SUS)")}</h3><p class="sub">${t("10 ta fikr; javobingiz anonim tarzda o‘rtacha ballga qo‘shiladi.")}</p>
    ${d.items.map((q, i) => `<fieldset class="q"><legend class="qt">${i + 1}. ${esc(q)}</legend><div class="likert">${d.likert.map((l, j) => `<label><input type="radio" name="u${i}" value="${j + 1}">${j + 1}<br>${esc(l)}</label>`).join("")}</div></fieldset>`).join("")}
    <div class="err" id="ue" role="alert"></div><button class="btn" id="us">${t("Yuborish")}</button></div>`;
  $("#us").onclick = async () => {
    const a = []; for (let i = 0; i < 10; i++) { const x = c.querySelector(`input[name="u${i}"]:checked`); if (!x) { $("#ue").textContent = t("Barcha fikrlarga javob bering"); return; } a.push(+x.value); }
    try {
      const r = await api("/api/sus", { method: "POST", body: { answers: a } });
      const l = r.score >= 80.3 ? t("A’lo (A)") : r.score >= 68 ? t("Yaxshi (o‘rtachadan yuqori)") : r.score >= 51 ? t("Qoniqarli") : t("Past");
      c.innerHTML = `<div class="okbox">${t("Rahmat! Sizning SUS balingiz: <b>{0}</b> / 100.", fx(r.score, 1))} ${l}. ${t("68 – o‘rtacha chegara, 80,3 dan yuqori – a’lo")}</div>`;
    } catch (e) { $("#ue").textContent = e.message; }
  };
};
