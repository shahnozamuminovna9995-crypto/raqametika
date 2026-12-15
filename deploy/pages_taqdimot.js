/* O‘qituvchi: Taqdimot konstruktori – kutubxona, yaratish ustasi (fan, dars turi, dars shakli, slaydlar soni),
   muharrir, 100 dizayn, animatsiyalar, 24 pedagogik o‘yin, pedagogik tahlil, AI (Gemini – o‘qituvchining o‘z
   Google kaliti), video darslik (ekran + mikrofon yozuvi), eksport (HTML, PPTX, PDF). Pleyer: taqdimot_player.js */
"use strict";
(function () {
  const TQ = { cat: null, deck: null, id: null, sel: 0, dirty: false, c: null };
  const E = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const lines = s => String(s || "").split("\n").map(x => x.trim()).filter(Boolean);
  

  const CSS = `
.tqx-hero{border-radius:20px;padding:26px 28px;color:#fff;background:linear-gradient(120deg,#4f46e5 0%,#7c3aed 45%,#db2777 100%);position:relative;overflow:hidden;margin-bottom:16px}
.tqx-hero h2{margin:0 0 6px;font-size:26px}.tqx-hero p{margin:0;opacity:.92;max-width:760px}
.tqx-hero:after{content:"";position:absolute;right:-60px;top:-60px;width:260px;height:260px;border-radius:50%;background:rgba(255,255,255,.12)}
.tqx-hero .row{margin-top:16px;position:relative;z-index:1}
.tqx-hero .btn{background:#fff;color:#4f46e5;font-weight:700}.tqx-hero .btn.ghost{background:rgba(255,255,255,.14);color:#fff;border-color:rgba(255,255,255,.5)}
.tqx-feat{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.tqx-feat .tqf{cursor:pointer;transition:transform .15s,box-shadow .15s,border-color .15s;position:relative}.tqx-feat .tqf:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(15,23,42,.10);border-color:var(--brand,#2563eb)}.tqx-feat .tqf:after{content:"▶";position:absolute;right:10px;bottom:8px;font-size:11px;color:var(--brand,#2563eb);opacity:.55}.tqx-feat .tqf:hover:after{opacity:1}
.tqx-feat div{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:10px 12px;display:flex;gap:10px;align-items:flex-start}
.tqx-feat i{font-style:normal;font-size:22px;line-height:1}.tqx-feat b{display:block;font-size:13px}.tqx-feat small{color:var(--ink2)}
.tqx-lib{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
.tqx-lib .it{background:var(--surface);border:1px solid var(--line);border-radius:16px;overflow:hidden;box-shadow:var(--shadow);display:flex;flex-direction:column}
.tqx-lib .it .meta{padding:10px 12px;display:flex;flex-direction:column;gap:6px}
.tqx-lib .it .meta b{font-size:14px}
.tqx-pick{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.tqx-pick button{font:inherit;text-align:left;background:var(--surface);border:2px solid var(--line);border-radius:14px;padding:10px 12px;cursor:pointer;color:var(--ink)}
.tqx-pick button.on{border-color:var(--pri2);background:var(--pri-soft);box-shadow:0 0 0 3px rgba(37,99,235,.15)}
.tqx-pick button i{font-style:normal;font-size:22px;display:block}.tqx-pick small{color:var(--ink2);display:block;font-size:11.5px}
.tqx-lt{grid-template-columns:repeat(auto-fill,minmax(230px,1fr))}
.tqx-step{display:flex;gap:10px;align-items:center;margin:18px 0 8px}.tqx-step span{width:28px;height:28px;border-radius:50%;background:var(--pri2);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}
.tqx-step h3{margin:0;font-size:16px}
.tqx-ed{display:grid;grid-template-columns:200px 1fr 340px;gap:12px;align-items:start}
.tqx-tb{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:12px;position:sticky;top:0;z-index:5;background:var(--bg);padding:6px 0}
.tqx-st{font-size:12.5px;padding:4px 9px;border-radius:999px;background:var(--surface2);color:var(--muted)}.tqx-st.ok{color:#15803d;background:rgba(22,163,74,.12)}.tqx-st.wait{color:#b45309;background:rgba(245,158,11,.14)}.tqx-st.bad{color:#b91c1c;background:rgba(220,38,38,.12)}
.tqx-where{margin:4px 0 12px;padding:9px 12px;border-radius:10px;background:rgba(37,99,235,.08);font-size:13.5px;line-height:1.45}
.tqx-tb input.tt{font:inherit;font-weight:700;font-size:16px;padding:7px 10px;border-radius:10px;border:1px solid var(--input-line);background:var(--input);color:var(--ink);min-width:240px;flex:1}
.tqx-thumbs{display:flex;flex-direction:column;gap:8px;max-height:calc(100vh - 170px);overflow:auto;padding-right:4px}
.tqx-thumbs .th{position:relative;border-radius:8px;border:3px solid transparent;cursor:pointer}
.tqx-thumbs .th.on{border-color:var(--pri2)}
.tqx-thumbs .th .n{position:absolute;right:4px;bottom:4px;z-index:5;background:rgba(0,0,0,.6);color:#fff;font-size:11px;border-radius:6px;padding:1px 6px}
.tqx-main{background:#0f172a;border-radius:14px;padding:12px}
.tqx-main .pv{border-radius:8px;overflow:hidden}
.tqx-side .card{padding:12px}
.tqx-side .field{margin-bottom:8px}.tqx-side textarea{min-height:90px;font-size:13px}
.tqx-side label{font-size:12px;font-weight:600}
.tqx-dg{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;max-height:60vh;overflow:auto;padding:4px}
.tqx-dg .d{cursor:pointer;border-radius:10px;border:3px solid transparent;font-size:12px}
.tqx-dg .d.on{border-color:var(--pri2)}
.tqx-chips{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
.tqx-chips button{font:inherit;font-size:12px;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:999px;padding:4px 12px;cursor:pointer}
.tqx-chips button.on{background:var(--pri2);color:#fff;border-color:var(--pri2)}
.tqx-games{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px;max-height:62vh;overflow:auto}
.tqx-games .g{border:1px solid var(--line);border-radius:14px;padding:12px;background:var(--surface);display:flex;flex-direction:column;gap:6px}
.tqx-games .g.top{border:2px solid #7c3aed;background:linear-gradient(180deg,rgba(124,58,237,.08),transparent)}
.tqx-games .g small{color:var(--ink2)}
.tqx-anim{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px}
.tqx-anim button{font:inherit;padding:14px 8px;border-radius:12px;border:2px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer}
.tqx-anim button.on{border-color:var(--pri2);background:var(--pri-soft)}
.tqx-anim button:hover span{animation:tqPop .6s}
.tqx-anim span{display:inline-block;font-size:22px}
.tqx-wide{max-width:min(1150px,96vw)!important;width:96vw;text-align:left}
.tqx-ai{background:linear-gradient(120deg,rgba(66,133,244,.12),rgba(234,67,53,.08),rgba(251,188,5,.1),rgba(52,168,83,.1));border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.tqx-badge{display:inline-block;font-size:11px;border-radius:999px;padding:2px 9px;background:var(--pri-soft);color:var(--pri2);font-weight:700}
.tqx-plan td,.tqx-plan th{font-size:12.5px}
.tqx-bar{height:10px;border-radius:6px;background:linear-gradient(90deg,#4f46e5,#db2777)}
@media (max-width:1100px){.tqx-ed{grid-template-columns:1fr}.tqx-thumbs{flex-direction:row;max-height:none;overflow:auto}.tqx-thumbs .th{flex:0 0 150px}}
#tq-print{display:none}
@media print{body>*:not(#tq-print){display:none!important}#tq-print{display:block}#tq-print .pg{page-break-after:always;break-after:page;position:relative;overflow:hidden}@page{size:landscape;margin:0}}
`;
  function css() {
    if (!document.getElementById("tqx-css")) { const s = document.createElement("style"); s.id = "tqx-css"; s.textContent = CSS; document.head.appendChild(s); }
    TQP.ensureCss();
  }
  async function cat() { if (!TQ.cat) TQ.cat = await api("/api/taqdimot/katalog"); return TQ.cat; }
  const design = id => (/^g\d+$/.test(String(id || "")) ? TQP.genDesign(id) : (TQ.cat.designs.find(d => d.id === id) || TQ.cat.designs[0]));
  const randGen = style => { for (let k = 0; k < 400; k++) { const id = TQP.randDesignId(); if (!style || TQP.genDesign(id).style === style) return id; } return TQP.randDesignId(); };
  function prep(deck) {
    deck._design = design(deck.design);
    const sj = TQ.cat.subjects[deck.subject]; deck.subjectIcon = sj ? sj.icon : "";
    return deck;
  }
  const wideModal = (html, fn) => modal(html, bg => { bg.querySelector(".modal").classList.add("tqx-wide"); fn && fn(bg); });
  const dl = (blob, name) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000); };
  const fname = s => (String(s || "taqdimot").replace(/[\\/:*?"<>|]+/g, " ").trim().slice(0, 60) || "taqdimot");
  const saveSt = (txt, cls) => { const el = document.getElementById("tqSt"); if (el) { el.textContent = txt; el.className = "tqx-st " + (cls || ""); } };
  const mark = () => { TQ.dirty = true; saveSt("✎ " + t("O‘zgarishlar saqlanmoqda…"), "wait"); clearTimeout(TQ.autoT); TQ.autoT = setTimeout(() => { if (TQ.dirty && TQ.deck) save(true); }, 3000); };

  /* ================================================================== KUTUBXONA */
  window.addEventListener("beforeunload", e => { if (TQ.deck && TQ.dirty) { save(true); e.preventDefault(); e.returnValue = ""; } });
  PAGES.taqdimot = async c => {
    TQ.c = c; css(); await cat(); await aiState();
    if (TQ.deck && TQ.dirty) return editor();
    library();
  };
  async function library() {
    const c = TQ.c; TQ.deck = null; TQ.id = null; TQ.dirty = false;
    const list = await api("/api/taqdimot");
    const K = TQ.cat;
    c.innerHTML = `<div class="tqx-hero"><h2>🎞 ${t("Taqdimot konstruktori")}</h2>
      <p>${t("Mavzu, fan va dars turini tanlang – platforma pedagogik tuzilmaga mos, animatsiyali, zamonaviy taqdimot va mavzuga oid interfaol o‘yinlarni tayyorlaydi. Maqsad – talabani fanga qiziqtiradigan dars.")}</p>
      <div class="row"><button class="btn" id="tqNew">＋ ${t("Yangi taqdimot")}</button><button class="btn ghost" id="tqAiNew">🤖 ${t("AI bilan yaratish")}</button><button class="btn ghost" id="tqLect">📖 ${t("Ma’ruza matni tayyorlash")} (AI)</button><button class="btn ghost" id="tqLive">📡 ${t("Jonli dars (talabalar telefondan)")}</button>${TQ.ai && TQ.ai.can_set ? `<button class="btn ghost" id="tqAiSet">⚙ ${t("AI sozlamasi")}</button>` : ""}</div></div>
      <div class="card"><h3>📁 ${t("Mening taqdimotlarim")} <span class="muted">(${list.length})</span></h3>
      <p class="tqx-where">☁ ${t("Taqdimotlaringiz platforma serverida, shaxsiy hisobingizda saqlanadi. Boshqa kompyuter yoki telefondan kirsangiz ham shu ro‘yxatda turadi. Muharrirdagi har bir o‘zgarish 3 soniyada avtomatik saqlanadi. Faylni kompyuterga olish uchun muharrirda «⬇ Eksport» (PowerPoint, PDF, HTML) tugmasini bosing.")}</p>
      ${list.length ? `<div class="tqx-lib">${list.map(x => `<div class="it" data-id="${x.id}"><div class="th" data-th="${x.id}" style="min-height:130px;background:var(--surface2)"></div><div class="meta"><b>${E(x.title)}</b>
        <span class="muted">${E((K.lesson_types[x.lesson_type] || {}).name || "")} · ${E((K.subjects[x.subject] || {}).name || "")} · ${x.n_slides} ${t("slayd")}</span><span class="muted">${fdate(x.updated_at)}</span>
        <div class="row"><button class="btn small" data-o="${x.id}">✎ ${t("Ochish")}</button><button class="btn ghost small" data-p="${x.id}">▶</button><button class="btn ghost small" data-c="${x.id}" title="${t("Nusxa")}">⧉</button><span class="spacer"></span><button class="btn ghost small" data-d="${x.id}" title="${t("O‘chirish")}">🗑</button></div></div></div>`).join("")}</div>`
        : `<p class="muted">${t("Hali taqdimot yo‘q. «Yangi taqdimot» tugmasini bosing – 3 qadamda tayyor bo‘ladi.")}</p>`}</div>
      <div class="card mt"><h3>${t("Konstruktor imkoniyatlari")} <span class="tqx-badge">${K.functions.length}</span></h3><p class="sub">${t("Istalgan kartani bosing – funksiya shu zahoti ochiladi.")}</p><div class="tqx-feat">${K.functions.map((f, i) => `<div class="tqf" data-f="${i}" role="button" tabindex="0"><i>${f.icon}</i><span><b>${E(t(f.name))}</b><small>${E(t(f.desc))}</small></span></div>`).join("")}</div></div>
      <div class="card mt"><h3>🎮 ${t("Pedagogik o‘yinlar")} <span class="tqx-badge">${K.games.length}</span></h3><p class="sub">${t("Taqdimot tayyor bo‘lgach, mavzu, fan va dars turiga qarab mos o‘yinlar taklif qilinadi.")}</p>
        <div class="tqx-feat">${K.games.map(g => `<div class="tqf" data-gm="${g.id}" role="button" tabindex="0"><i>🎲</i><span><b>${E(g.name)}</b><small>${E(g.desc)} · ${g.min} ${t("daq.")}</small></span></div>`).join("")}</div></div>`;
    c.querySelector("#tqNew").onclick = () => wizard({});
    const on = (id, f) => { const el = c.querySelector(id); if (el) el.onclick = f; };
    on("#tqAiNew", () => needAi(() => wizard({ ai: true }))); on("#tqLect", () => needAi(() => lectureModal())); on("#tqAiSet", () => aiSettings());
    c.querySelector("#tqLive").onclick = () => liveModal(null);
    c.querySelectorAll("[data-o]").forEach(b => b.onclick = () => open(+b.dataset.o));
    c.querySelectorAll("[data-p]").forEach(b => b.onclick = async () => { const d = prep(await api("/api/taqdimot/" + b.dataset.p)); TQP.present(d, { fullscreen: true }); });
    c.querySelectorAll("[data-c]").forEach(b => b.onclick = async () => { const d = await api("/api/taqdimot/" + b.dataset.c); d.title = d.title + " (" + t("nusxa") + ")"; await api("/api/taqdimot", { method: "POST", body: d }); toast(t("Nusxa olindi"), "ok"); library(); });
    c.querySelectorAll("[data-d]").forEach(b => b.onclick = async () => { if (!confirm(t("Taqdimot o‘chirilsinmi?"))) return; await api("/api/taqdimot/" + b.dataset.d, { method: "DELETE" }); library(); });
    c.querySelectorAll("[data-f]").forEach(b => { b.onclick = () => runFeature(+b.dataset.f, list); b.onkeydown = e => { if (e.key === "Enter") b.click(); }; });
    c.querySelectorAll("[data-gm]").forEach(b => { b.onclick = () => gameLauncher(b.dataset.gm, list); b.onkeydown = e => { if (e.key === "Enter") b.click(); }; });
    // eskizlar (birinchi slayd)
    for (const x of list.slice(0, 24)) {
      api("/api/taqdimot/" + x.id).then(d => { const h = c.querySelector(`[data-th="${x.id}"]`); if (h && d.slides && d.slides.length) { prep(d); TQP.renderInto(h, d, 0, { width: h.clientWidth || 250 }); } }).catch(() => { });
    }
  }
  const SAMPLE = `1. Raqamli etika tushunchasi
Raqamli etika — raqamli muhitda insonlar xulq-atvorini tartibga soluvchi axloqiy me’yorlar tizimi.
Maxfiylik — shaxsga oid ma’lumotlarni ruxsatsiz oshkor qilmaslik tamoyili.
Akademik halollik — o‘quv ishlarida mustaqillik va manbalarga to‘g‘ri havola berish.
Mualliflik huquqi — asar muallifining qonun bilan himoyalangan huquqlari majmui.
Kiberbulling — raqamli muhitda boshqalarni haqorat qilish yoki ta’qib qilish.
2. Tarixiy rivojlanish
1985 yilda kompyuter etikasi alohida yo‘nalish sifatida shakllandi. 1992 yilda ACM axloq kodeksi qabul qilindi. 2018 yilda GDPR kuchga kirdi.
3. Amaliy bosqichlar
- Manbani aniqlash
- Ruxsat va litsenziyani tekshirish
- Havola berish
- Natijani tekshirish
Talabalar ijtimoiy tarmoqlarda boshqalarning shaxsiy ma’lumotlarini tarqatmasligi kerak.`;
  // Funksiya kartasi uchun taqdimot: oxirgi taqdimot ochiladi, bo‘lmasa namuna yaratiladi
  async function withDeck(list, fn) {
    if (list && list.length) await open(list[0].id);
    else {
      toast(t("Namuna taqdimot yaratilmoqda…"));
      const deck = await api("/api/taqdimot/yarat", { method: "POST", body: { topic: t("Raqamli etika asoslari"), subject: "umumiy", lesson_type: "maruza", form: "anaviy", slides: 12, text: SAMPLE, games: 2, institution: (ST.meta && ST.meta.institution) || "" } });
      TQ.deck = prep(deck); TQ.id = null; TQ.sel = 0; TQ.dirty = true; editor(); await save(true);
    }
    if (fn) setTimeout(fn, 80);
  }
  async function runFeature(i, list) {
    const ed = fn => withDeck(list, fn);
    const A = [
      () => ed(designModal), () => wizard({}), () => wizard({}), () => wizard({}), () => wizard({}), () => wizard({}),
      () => ed(animModal), () => ed(animModal), () => ed(animModal), () => wizard({}),
      () => needAi(() => ed(aiMenu)), () => needAi(() => lectureModal()),
      () => ed(null), () => ed(() => { const n = document.getElementById("xNotes"); if (n) { n.scrollIntoView({ block: "center" }); n.focus(); } }),
      () => ed(() => TQP.present(TQ.deck, { start: 0, fullscreen: true, onClose: () => editor() })),
      () => ed(() => { TQP.present(TQ.deck, { start: 0, fullscreen: true, onClose: () => editor() }); toast(t("Chizish uchun D tugmasini bosing, lazer – L"), "ok"); }),
      () => ed(() => gamesModal(false)),
      () => ed(async () => { const d = TQ.deck, sl = { id: "s" + Math.random().toString(36).slice(2, 9), type: "game", title: "", items: [], notes: "", extra: {} }; const pos = Math.max(1, d.slides.length - 2); d.slides.splice(pos, 0, sl); TQ.sel = pos; await setGame(sl, "viktorina"); drawAll(); toast(t("Viktorina qo‘shildi"), "ok"); }),
      () => ed(addSlideModal), () => ed(videoModal),
      () => { const el = TQ.c.querySelector(".tqx-lib") || TQ.c.querySelector(".card"); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); },
      () => ed(exportModal), () => ed(planModal), () => ed(planModal)
    ];
    try { await (A[i] || (() => wizard({})))(); } catch (e) { toast(e.message, "bad"); }
  }
  // O‘yin kartasi: mavzu/taqdimotdan o‘yinni darhol tuzib o‘ynatish yoki taqdimotga qo‘shish
  function gameLauncher(gid, list) {
    const K = TQ.cat, g = K.games.find(x => x.id === gid) || {};
    wideModal(`<h3>🎲 ${E(g.name || "")}</h3><p class="sub">${E(g.desc || "")} · ⏱ ${g.min} ${t("daq.")} · Bloom: ${E(g.bloom || "")}</p>
      <ol style="margin:0 0 10px 18px;padding:0">${(g.steps || []).map(x => `<li>${E(x)}</li>`).join("")}</ol>
      <div class="field"><label>${t("O‘yin mazmuni qayerdan olinsin")}</label><select id="gmSrc">${list.map(x => `<option value="${x.id}">📁 ${E(x.title)}</option>`).join("")}<option value="txt" ${list.length ? "" : "selected"}>📝 ${t("Matndan (mavzu matnini yozaman)")}</option></select></div>
      <div id="gmTx" ${list.length ? 'style="display:none"' : ""}><div class="field"><label>${t("Mavzu")}</label><input id="gmT" value="${E(t("Raqamli etika asoslari"))}"></div>
      <div class="field"><label>${t("Mavzu matni")} <span class="muted">(${t("«Atama — ta’rif» qatorlari, bosqichlar, faktlar. Namuna o‘rniga o‘z matningizni qo‘ying")})</span></label><textarea id="gmX" rows="8">${E(SAMPLE)}</textarea></div></div>
      <div class="err" id="gmE"></div>
      <div class="row"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button><button class="btn ghost" id="gmAdd">＋ ${t("Taqdimotga qo‘shish")}</button><button class="btn" id="gmPlay">▶ ${t("O‘ynash")}</button></div>`, bg => {
      const q = id => bg.querySelector("#" + id), err = q("gmE");
      q("gmSrc").onchange = () => { q("gmTx").style.display = q("gmSrc").value === "txt" ? "" : "none"; };
      const base = async () => {
        const v = q("gmSrc").value;
        if (v !== "txt") { const d = await api("/api/taqdimot/" + v); return { deck: d, id: +v }; }
        const topic = q("gmT").value.trim() || t("Mavzu");
        const d = await api("/api/taqdimot/yarat", { method: "POST", body: { topic, subject: "umumiy", lesson_type: "maruza", form: "anaviy", slides: 10, text: q("gmX").value, games: 0, institution: (ST.meta && ST.meta.institution) || "" } });
        return { deck: d, id: null };
      };
      const mk = async d => api("/api/taqdimot/oyin", { method: "POST", body: { game: gid, info: await richInfo(d), topic: d.title } });
      q("gmPlay").onclick = async () => {
        err.textContent = ""; q("gmPlay").disabled = true;
        try {
          const { deck } = await base(); const gd = await mk(deck);
          const one = prep(Object.assign({}, deck, { slides: [{ id: "g1", type: "game", title: gd.name, items: [], notes: "", extra: gd }] }));
          TQP.present(one, { start: 0, fullscreen: true });
        } catch (e) { err.textContent = e.message; }
        q("gmPlay").disabled = false;
      };
      q("gmAdd").onclick = async () => {
        err.textContent = ""; q("gmAdd").disabled = true;
        try {
          const { deck, id } = await base(); const gd = await mk(deck);
          delete deck._id;
          const sl = { id: "s" + Math.random().toString(36).slice(2, 9), type: "game", title: gd.name, items: [], notes: t("O‘yin qoidasini tushuntiring, vaqtni belgilang."), extra: gd };
          const pos = Math.max(1, deck.slides.length - 2); deck.slides.splice(pos, 0, sl);
          TQ.deck = prep(deck); TQ.id = id; TQ.sel = pos; TQ.dirty = true; bg.remove(); editor(); await save(true);
          toast(t("O‘yin taqdimotga qo‘shildi"), "ok");
        } catch (e) { err.textContent = e.message; q("gmAdd").disabled = false; }
      };
    });
  }
  async function open(id) { TQ.deck = prep(await api("/api/taqdimot/" + id)); TQ.id = id; TQ.sel = 0; TQ.dirty = false; delete TQ.deck._id; editor(); }

  /* ================================================================== YARATISH USTASI */
  function wizard(o) {
    const c = TQ.c, K = TQ.cat;
    const st = { subject: o.subject || "umumiy", lesson_type: "maruza", form: "anaviy", style: "gradient", anim: "up", transition: "fade", aspect: "16:9", density: 2, games: 2, slides: 16, ai: !!o.ai, text: o.text || "", topic: o.topic || "" };
    const LTI = { maruza: "🎤", amaliyot: "🛠", seminar: "💬", laboratoriya: "🔬" };
    const INC = [["agenda", "Reja"], ["goals", "Maqsad va natijalar"], ["problem", "Muammoli savol"], ["terms", "Tayanch tushunchalar"], ["summary", "Xulosa"], ["questions", "Nazorat savollari"], ["homework", "Uy vazifasi"], ["refs", "Adabiyotlar"], ["reflection", "Refleksiya"], ["case", "Keys"], ["compare", "Taqqoslash"], ["table", "Jadval / mezonlar"], ["chart", "Diagramma"], ["steps", "Bosqichlar"], ["safety", "Xavfsizlik (lab.)"], ["equipment", "Jihozlar (lab.)"], ["results", "Natijalar jadvali"], ["game", "O‘yin slaydlari"], ["thanks", "Yakuniy slayd"]];
    const inc = new Set(INC.map(x => x[0]));
    const draw = () => {
      const lt = K.lesson_types[st.lesson_type];
      st.slides = Math.max(lt.range[0], Math.min(lt.range[1] + 20, st.slides));
      c.innerHTML = `<div class="row mb"><button class="btn ghost small" id="wBack">← ${t("Kutubxona")}</button><h2 style="margin:0 8px">${st.ai ? "🤖 " + t("AI bilan taqdimot yaratish") : "＋ " + t("Yangi taqdimot")}</h2></div>
      <div class="card">
        <div class="tqx-step"><span>1</span><h3>${t("Mavzu")}</h3></div>
        <div class="field"><input id="wTopic" placeholder="${t("Masalan: Raqamli etika tamoyillari")}" value="${E(st.topic)}" style="font-size:16px"></div>
        <div class="tqx-step"><span>2</span><h3>${t("Fan")}</h3></div>
        <div class="tqx-pick">${Object.entries(K.subjects).map(([k, v]) => `<button data-sj="${k}" class="${st.subject === k ? "on" : ""}"><i>${v.icon}</i>${E(v.name)}${v.tip ? `<small>${E(v.tip)}</small>` : ""}</button>`).join("")}</div>
        <div class="tqx-step"><span>3</span><h3>${t("Dars turi va pedagogik omillar")}</h3></div>
        <div class="tqx-pick tqx-lt">${Object.entries(K.lesson_types).map(([k, v]) => `<button data-lt="${k}" class="${st.lesson_type === k ? "on" : ""}"><i>${LTI[k]}</i><b>${E(v.name)}</b> <small>${v.minutes} ${t("daq.")}</small><small>${v.factors.slice(0, 4).map(E).join(" · ")}</small></button>`).join("")}</div>
        <div class="note mt"><b>${E(lt.name)}:</b> ${lt.factors.map(E).join("; ")}.</div>
        <div class="tqx-step"><span>4</span><h3>${t("Dars shakli")}</h3></div>
        <div class="tqx-pick">${Object.entries(K.forms).map(([k, v]) => `<button data-fm="${k}" class="${st.form === k ? "on" : ""}"><b>${E(v.name)}</b><small>${E(v.desc)}</small></button>`).join("")}</div>
        <div class="tqx-step"><span>5</span><h3>${t("Hajm va ko‘rinish")}</h3></div>
        <div class="grid g3">
          <div class="field"><label>${t("Slaydlar soni")}: <b id="wN">${st.slides}</b></label><input type="range" id="wSl" min="4" max="60" value="${st.slides}"><small class="muted">${t("Tavsiya")}: ${lt.range[0]}–${lt.range[1]}</small></div>
          <div class="field"><label>${t("Format")}</label><select id="wAs">${["16:9", "4:3", "1:1"].map(a => `<option ${a === st.aspect ? "selected" : ""}>${a}</option>`).join("")}</select></div>
          <div class="field"><label>${t("Matn zichligi")}</label><select id="wDn"><option value="1" ${st.density == 1 ? "selected" : ""}>${t("Kam matn (vizual)")}</option><option value="2" ${st.density == 2 ? "selected" : ""}>${t("O‘rtacha")}</option><option value="3" ${st.density == 3 ? "selected" : ""}>${t("Batafsil")}</option></select></div>
          <div class="field"><label>${t("Dizayn uslubi")}</label><select id="wSt">${[["gradient", "Gradient"], ["tolqin", "To‘lqin"], ["geometrik", "Geometrik"], ["minimal", "Minimal"], ["klassik", "Klassik"]].map(([k, v]) => `<option value="${k}" ${k === st.style ? "selected" : ""}>${v}</option>`).join("")}</select></div>
          <div class="field"><label>${t("Animatsiya")}</label><select id="wAn">${Object.entries(K.animations).map(([k, v]) => `<option value="${k}" ${k === st.anim ? "selected" : ""}>${E(v)}</option>`).join("")}</select></div>
          <div class="field"><label>${t("O‘yin slaydlari soni")}</label><select id="wGm">${[0, 1, 2, 3, 4, 5, 6].map(n => `<option ${n == st.games ? "selected" : ""}>${n}</option>`).join("")}</select></div>
        </div>
        <details class="mt"><summary><b>${t("Qaysi bo‘limlar bo‘lsin")}</b></summary><div class="tqx-chips" id="wInc">${INC.map(([k, v]) => `<button data-in="${k}" class="${inc.has(k) ? "on" : ""}">${E(t(v))}</button>`).join("")}</div></details>
        <div class="tqx-step"><span>6</span><h3>${t("Mazmun manbai")}</h3></div>
        ${st.ai ? `<div class="tqx-ai">🤖 ${t("Slaydlar mazmunini Google Gemini sun’iy intellekti tuzadi. Pastga ma’ruza matnini qo‘ysangiz, AI aynan shu matnga tayanadi.")}</div>` : `<p class="muted">${t("Ma’ruza matnini qo‘ying – platforma uni bo‘limlar, tushunchalar, bosqichlarga ajratib slaydlar va o‘yinlar tuzadi. Matn bo‘lmasa, tahrirlanadigan shablon tayyorlanadi.")}</p>`}
        <div class="field"><textarea id="wTx" rows="8" placeholder="${t("Ma’ruza matni (ixtiyoriy). Ta’riflarni «Atama — ta’rif» ko‘rinishida yozsangiz, o‘yinlar ham avtomatik tuziladi.")}">${E(st.text)}</textarea></div>
        <div class="row"><label class="btn ghost small" style="cursor:pointer">📄 ${t(".txt fayldan yuklash")}<input type="file" id="wFile" accept=".txt,.md,text/plain" hidden></label><button class="btn ghost small" id="wLect">📖 ${t("AI bilan ma’ruza matni yozish")}</button></div>
        <div class="row mt"><span class="spacer"></span><button class="btn" id="wGo" style="padding:12px 26px;font-size:15px">✨ ${t("Taqdimotni yaratish")}</button></div>
        <div class="err" id="wErr"></div>
      </div>`;
      const sync = () => { st.topic = c.querySelector("#wTopic").value; st.text = c.querySelector("#wTx").value; st.slides = +c.querySelector("#wSl").value; st.aspect = c.querySelector("#wAs").value; st.density = +c.querySelector("#wDn").value; st.style = c.querySelector("#wSt").value; st.anim = c.querySelector("#wAn").value; st.games = +c.querySelector("#wGm").value; };
      c.querySelector("#wBack").onclick = library;
      c.querySelectorAll("[data-sj]").forEach(b => b.onclick = () => { sync(); st.subject = b.dataset.sj; draw(); });
      c.querySelectorAll("[data-lt]").forEach(b => b.onclick = () => { sync(); st.lesson_type = b.dataset.lt; st.slides = K.lesson_types[st.lesson_type].default; draw(); });
      c.querySelectorAll("[data-fm]").forEach(b => b.onclick = () => { sync(); st.form = b.dataset.fm; draw(); });
      c.querySelectorAll("[data-in]").forEach(b => b.onclick = () => { const k = b.dataset.in; inc.has(k) ? inc.delete(k) : inc.add(k); b.classList.toggle("on"); });
      c.querySelector("#wSl").oninput = e => c.querySelector("#wN").textContent = e.target.value;
      c.querySelector("#wFile").onchange = async e => { const f = e.target.files[0]; if (f) c.querySelector("#wTx").value = await f.text(); };
      if (c.querySelector("#wLect")) c.querySelector("#wLect").onclick = () => { sync(); needAi(() => lectureModal({ auto: true, topic: st.topic, subject: st.subject, lesson_type: st.lesson_type, onUse: txt => { st.text = txt; c.querySelector("#wTx").value = txt; } })); };
      c.querySelector("#wGo").onclick = async () => {
        sync(); const err = c.querySelector("#wErr"); err.textContent = "";
        if (!st.topic.trim()) { err.textContent = t("Mavzuni kiriting"); return; }
        let aiErr = null; const btn = c.querySelector("#wGo"); btn.disabled = true; btn.textContent = "⏳ " + t("Tayyorlanmoqda…");
        try {
          const body = { topic: st.topic, subject: st.subject, lesson_type: st.lesson_type, form: st.form, slides: st.slides, aspect: st.aspect, density: st.density, style: st.style, anim: st.anim, games: st.games, text: st.text, include: [...inc, "title"], institution: (ST.meta && ST.meta.institution) || "" };
          let deck = await api("/api/taqdimot/yarat", { method: "POST", body });
          if (st.ai || aiOn()) {  // matn berilmagan bo‘lsa – mavzu bo‘yicha AI yozadi
            btn.textContent = "🤖 " + t("AI slaydlarni to‘ldirmoqda…");
            try { deck = await aiFillDeck(deck, st); } catch (ae) { aiErr = ae.message; }
          }
          if (!o.design) deck.design = randGen(st.style);  // har taqdimotga takrorlanmas dizayn
          TQ.deck = prep(deck); TQ.id = null; TQ.sel = 0; TQ.dirty = true;
          editor(); save(true);
          if (aiErr) modal(`<h3>⚠ ${t("AI ishlamadi")}</h3><div class="warnbox">${E(aiErr)}</div><p>${t("Taqdimot AI’siz, shablon va matningiz asosida tayyorlandi. Keyinroq muharrirdagi «🤖 AI» tugmasi bilan slaydlarni to‘ldirishingiz mumkin.")}</p><div class="row"><span class="spacer"></span>${TQ.ai && TQ.ai.can_set ? `<button class="btn ghost" id="aeS">⚙ ${t("AI sozlamasi")}</button>` : ""}<button class="btn" data-close>${t("Tushunarli")}</button></div>`, bg => { const b = bg.querySelector("#aeS"); if (b) b.onclick = () => { bg.remove(); aiSettings(); }; });
          else setTimeout(() => gamesModal(true), 300);
        } catch (e) { err.textContent = e.message; btn.disabled = false; btn.textContent = "✨ " + t("Taqdimotni yaratish"); }
      };
    };
    draw();
  }

  /* ================================================================== MUHARRIR */
  function editor() {
    const c = TQ.c, d = TQ.deck, K = TQ.cat;
    c.innerHTML = `<div class="tqx-tb"><button class="btn ghost small" id="eLib">← ${t("Kutubxona")}</button><input class="tt" id="eTitle" value="${E(d.title)}">
      <button class="btn ghost small" id="eDes">🎨 ${t("Dizayn")}</button><button class="btn ghost small" id="eAn">✨ ${t("Animatsiya")}</button><button class="btn ghost small" id="eGm">🎮 ${t("O‘yinlar")}</button>
      <button class="btn ghost small" id="ePl">🧭 ${t("Pedagogik tahlil")}</button><button class="btn ghost small" id="eAi">🤖 AI</button><button class="btn ghost small" id="eVid">🎬 ${t("Video darslik")}</button>
      <button class="btn ghost small" id="eExp">⬇ ${t("Eksport")}</button><button class="btn ghost small" id="eLive">📡 ${t("Jonli dars")}</button><button class="btn small" id="ePres">▶ ${t("Namoyish")}</button><button class="btn small" id="tqSave">💾 ${t("Saqlash")}</button><span class="tqx-st ${TQ.dirty ? "wait" : "ok"}" id="tqSt" title="${t("Taqdimot platforma serverida, shaxsiy hisobingizda saqlanadi")}">${TQ.dirty ? "✎ " + t("O‘zgarishlar saqlanmoqda…") : "☁ " + t("Saqlangan – «Mening taqdimotlarim»da")}</span></div>
      <div class="tqx-ed"><div class="tqx-thumbs" id="eTh"></div><div><div class="tqx-main"><div class="pv" id="ePv"></div></div>
      <div class="row mt"><button class="btn ghost small" id="eAdd">＋ ${t("Slayd qo‘shish")}</button><button class="btn ghost small" id="eDup">⧉ ${t("Nusxa")}</button><button class="btn ghost small" id="eUp">↑</button><button class="btn ghost small" id="eDn">↓</button><button class="btn ghost small" id="eDel">🗑 ${t("O‘chirish")}</button><span class="spacer"></span><button class="btn ghost small" id="ePrev">◀</button><span class="muted" id="eCnt"></span><button class="btn ghost small" id="eNext">▶</button></div></div>
      <div class="tqx-side" id="eSide"></div></div>`;
    const $c = s => c.querySelector(s);
    $c("#eLib").onclick = async () => { clearTimeout(TQ.autoT); if (TQ.dirty && !(await save(true)) && !confirm(t("Saqlanmagan o‘zgarishlar bor. Chiqilsinmi?"))) return; TQ.dirty = false; library(); };
    $c("#eTitle").oninput = e => { d.title = e.target.value; if (d.slides[0] && d.slides[0].type === "title") { d.slides[0].title = d.title; } mark(); drawThumb(0); if (TQ.sel === 0) drawPv(); };
    $c("#eDes").onclick = designModal; $c("#eAn").onclick = animModal; $c("#eGm").onclick = () => gamesModal(false); $c("#ePl").onclick = planModal;
    if ($c("#eAi")) $c("#eAi").onclick = () => needAi(aiMenu); $c("#eLive").onclick = () => liveModal(d); $c("#eVid").onclick = videoModal; $c("#eExp").onclick = exportModal;
    $c("#ePres").onclick = () => TQP.present(d, { start: TQ.sel, fullscreen: true, onClose: () => drawPv() });
    $c("#tqSave").onclick = () => save(false);
    $c("#eAdd").onclick = addSlideModal;
    $c("#eDup").onclick = () => { const s = JSON.parse(JSON.stringify(d.slides[TQ.sel])); s.id = "s" + Math.random().toString(36).slice(2, 9); d.slides.splice(TQ.sel + 1, 0, s); TQ.sel++; mark(); drawAll(); };
    $c("#eUp").onclick = () => { const i = TQ.sel; if (i > 0) { [d.slides[i - 1], d.slides[i]] = [d.slides[i], d.slides[i - 1]]; TQ.sel--; mark(); drawAll(); } };
    $c("#eDn").onclick = () => { const i = TQ.sel; if (i < d.slides.length - 1) { [d.slides[i + 1], d.slides[i]] = [d.slides[i], d.slides[i + 1]]; TQ.sel++; mark(); drawAll(); } };
    $c("#eDel").onclick = () => { if (d.slides.length <= 1) return; d.slides.splice(TQ.sel, 1); TQ.sel = Math.min(TQ.sel, d.slides.length - 1); mark(); drawAll(); };
    $c("#ePrev").onclick = () => select(TQ.sel - 1); $c("#eNext").onclick = () => select(TQ.sel + 1);
    drawAll();
    void K;
  }
  function select(i) { const d = TQ.deck; TQ.sel = Math.max(0, Math.min(d.slides.length - 1, i)); TQ.c.querySelectorAll(".tqx-thumbs .th").forEach((x, k) => x.classList.toggle("on", k === TQ.sel)); drawPv(); drawSide(); }
  function drawAll() {
    const d = TQ.deck, h = TQ.c.querySelector("#eTh"); if (!h) return;
    h.innerHTML = d.slides.map((s, i) => `<div class="th ${i === TQ.sel ? "on" : ""}" data-i="${i}"><span class="n">${i + 1}${s.type === "game" ? " 🎮" : ""}</span><div class="hh"></div></div>`).join("");
    h.querySelectorAll(".th").forEach(x => { x.onclick = () => select(+x.dataset.i); });
    d.slides.forEach((_, i) => drawThumb(i));
    drawPv(); drawSide();
  }
  function drawThumb(i) {
    const h = TQ.c.querySelector(`#eTh .th[data-i="${i}"] .hh`); if (!h) return;
    TQP.renderInto(h, TQ.deck, i, { width: h.parentElement.clientWidth - 6 || 180 });
  }
  function drawPv() {
    const pv = TQ.c.querySelector("#ePv"); if (!pv) return;
    TQP.renderInto(pv, TQ.deck, TQ.sel, { width: pv.clientWidth || 700, interactive: true });
    const n = TQ.c.querySelector("#eCnt"); if (n) n.textContent = (TQ.sel + 1) + " / " + TQ.deck.slides.length;
  }
  let pvT = null;
  const changed = () => { mark(); clearTimeout(pvT); pvT = setTimeout(() => { drawPv(); drawThumb(TQ.sel); }, 250); };

  /* --- o‘yin ma’lumotini oddiy matn ko‘rinishida tahrirlash --- */
  function gameToText(e, p) {
    p = p || {};
    switch (e) {
      case "quiz": case "quiz_timer": return (p.items || []).map(q => [q.q, ...q.o, "ABCD"[q.a]].join(" | ")).join("\n");
      case "tf": return (p.items || []).map(q => [q.s, q.a ? "+" : "-", q.why || ""].join(" | ")).join("\n");
      case "match": case "memory": return (p.pairs || []).map(x => x[0] + " — " + x[1]).join("\n");
      case "fill": return (p.items || []).map(x => x.s + " | " + x.a).join("\n");
      case "anagram": case "hangman": return (p.items || []).map(x => x.w + " — " + x.h).join("\n");
      case "categorize": case "venn": case "debate": return [(p.a || "") + " | " + (p.b || ""), ...(e === "debate" ? ["# " + (p.thesis || "")] : []), ...(p.items || []).map(x => x[0] + " | " + (x[1] + 1))].join("\n");
      case "cluster": return [p.center || "", ...(p.items || [])].join("\n");
      case "fishbone": return [p.head || "", ...(p.items || [])].join("\n");
      case "case": return [p.text || "", ...(p.items || [])].join("\n");
      case "kwl": return (p.cols || []).join("\n");
      case "hats": return (p.hats || []).map(h => h.join(" | ")).join("\n");
      default: return (p.items || []).join("\n");
    }
  }
  function textToGame(e, txt) {
    const L = lines(txt), sp = s => s.split("|").map(x => x.trim()), dash = s => { const m = s.split(/\s+[—–-]\s+/); return [m[0], m.slice(1).join(" – ")]; };
    switch (e) {
      case "quiz": case "quiz_timer": return { items: L.map(l => { const a = sp(l); const ans = (a[a.length - 1] || "A").toUpperCase(); const o = a.slice(1, a.length - 1); return { q: a[0], o, a: Math.max(0, "ABCD".indexOf(ans[0])) }; }).filter(x => x.o.length >= 2), sec: e === "quiz_timer" ? 20 : 0 };
      case "tf": return { items: L.map(l => { const a = sp(l); return { s: a[0], a: !/^[-−n0f]/i.test(a[1] || "+"), why: a[2] || "" }; }) };
      case "match": case "memory": return { pairs: L.map(dash).filter(x => x[1]) };
      case "fill": return { items: L.map(l => { const a = sp(l); return { s: a[0].includes("_____") ? a[0] : a[0].replace(/_+/, "_____"), a: a[1] || "" }; }) };
      case "anagram": case "hangman": return { items: L.map(dash).map(x => ({ w: x[0], h: x[1] })) };
      case "categorize": case "venn": case "debate": { const h = sp(L[0] || "A | B"); const th = L.find(l => l.startsWith("#")); return { a: h[0], b: h[1] || "B", thesis: th ? th.slice(1).trim() : "", items: L.slice(1).filter(l => !l.startsWith("#")).map(l => { const a = sp(l); return [a[0], Math.max(0, (+a[1] || 1) - 1)]; }) }; }
      case "cluster": return { center: L[0] || "", items: L.slice(1) };
      case "fishbone": return { head: L[0] || "", items: L.slice(1) };
      case "case": return { text: L[0] || "", items: L.slice(1) };
      case "kwl": return { cols: L.slice(0, 3) };
      case "hats": return { hats: L.map(sp) };
      default: return { items: L, sec: e === "blitz" ? 15 : 0 };
    }
  }
  const GAME_HELP = {
    quiz: "Har qator: Savol | A | B | C | D | to‘g‘ri harf", quiz_timer: "Har qator: Savol | A | B | C | D | to‘g‘ri harf", tf: "Har qator: Fikr | + yoki - | izoh",
    match: "Har qator: Atama — ta’rif", memory: "Har qator: Atama — ta’rif (6 tagacha)", fill: "Har qator: Gap _____ bilan | javob", order: "Bosqichlarni TO‘G‘RI tartibda yozing",
    anagram: "Har qator: So‘z — izoh", hangman: "Har qator: So‘z — izoh", categorize: "1-qator: A toifa | B toifa; keyin: element | 1 yoki 2", venn: "1-qator: A | B; keyin elementlar",
    debate: "1-qator: A | B; # tezis; keyin dalillar", cluster: "1-qator: markaz; keyin tushunchalar", fishbone: "1-qator: muammo; keyin sabablar", case: "1-qator: vaziyat matni; keyin savollar",
  };
  function drawSide() {
    const d = TQ.deck, s = d.slides[TQ.sel], K = TQ.cat, h = TQ.c.querySelector("#eSide"); if (!h || !s) return;
    const ex = s.extra = s.extra || {};
    const f = (id, lab, val, ta, rows) => `<div class="field"><label>${lab}</label>${ta ? `<textarea id="${id}" rows="${rows || 5}">${E(val)}</textarea>` : `<input id="${id}" value="${E(val)}">`}</div>`;
    let x = "";
    const k = s.type;
    if (["title", "section", "thanks"].includes(k)) x += f("xSub", t("Kichik sarlavha"), ex.subtitle || "") + (k === "title" ? f("xAu", t("Muallif"), ex.author || "") + f("xOrg", t("Tashkilot"), ex.org || "") : "");
    if (k === "quote") x += f("xQt", t("Iqtibos"), ex.text || "", true, 3) + f("xQa", t("Muallif"), ex.author || "");
    if (k === "formula") x += f("xFm", t("Formula"), ex.formula || "");
    if (k === "code") x += f("xCd", t("Kod"), ex.code || "", true, 8);
    if (k === "table" || k === "results") x += f("xTh", t("Ustunlar (| bilan)"), (ex.head || []).join(" | ")) + f("xTr", t("Qatorlar (har qator yangi satrda, kataklar | bilan)"), (ex.rows || []).map(r => r.join(" | ")).join("\n"), true);
    if (k === "chart") x += f("xCh", t("Ma’lumot (Nom: qiymat)"), (ex.labels || []).map((l, i) => l + ": " + ((ex.values || [])[i] ?? "")).join("\n"), true);
    if (k === "compare" || k === "twocol") x += f("xCa", t("Chap sarlavha"), ex.a || "") + f("xCai", t("Chap bandlar"), (ex.ai || []).join("\n"), true, 3) + f("xCb", t("O‘ng sarlavha"), ex.b || "") + f("xCbi", t("O‘ng bandlar"), (ex.bi || []).join("\n"), true, 3);
    if (k === "case") x += f("xCs", t("Vaziyat matni"), ex.text || "", true, 4);
    if (k === "image") x += `<div class="field"><label>${t("Rasm")}</label><div class="row"><label class="btn ghost small" style="cursor:pointer">🖼 ${t("Yuklash")}<input type="file" id="xImg" accept="image/*" hidden></label>${ex.src ? `<button class="btn ghost small" id="xImgDel">✕</button>` : ""}<input id="xIc" value="${E(ex.icon || "")}" placeholder="emoji" style="width:70px"></div></div>`;
    if (k === "game") {
      x += `<div class="field"><label>${t("O‘yin turi")}</label><select id="xGame">${K.games.map(g => `<option value="${g.id}" ${g.id === ex.game ? "selected" : ""}>${E(g.name)}</option>`).join("")}</select></div>
        <div class="row mb"><button class="btn ghost small" id="xGReb">↻ ${t("Mavzudan qayta tuzish")}</button>${aiOn() ? `<button class="btn ghost small" id="xGAi">🤖 ${t("AI bilan to‘ldirish")}</button>` : ""}</div>
        <div class="field"><label>${t("O‘yin mazmuni")} <span class="muted">(${E(t(GAME_HELP[ex.engine] || "Har qatorda bitta element"))})</span></label><textarea id="xGd" rows="9">${E(gameToText(ex.engine, ex.data))}</textarea></div>`;
    }
    const itemsLab = { game: null, title: t("Qo‘shimcha qatorlar"), quote: null, code: t("Izoh bandlari") }[k];
    h.innerHTML = `<div class="card"><div class="field"><label>${t("Slayd maketi")}</label><select id="xType">${Object.entries(K.layouts).map(([kk, v]) => `<option value="${kk}" ${kk === k ? "selected" : ""}>${E(t(v))}</option>`).join("")}</select></div>
      ${f("xTitle", t("Sarlavha"), s.title || "")}
      ${itemsLab === null ? "" : f("xItems", itemsLab || t("Bandlar (har biri yangi qatorda)"), (s.items || []).join("\n"), true, 6)}
      ${x}
      ${f("xNotes", "🗒 " + t("Ma’ruzachi izohi / video matni"), s.notes || "", true, 4)}
      <div class="grid g2"><div class="field"><label>${t("Animatsiya")}</label><select id="xAn"><option value="">${t("Umumiy")}</option>${Object.entries(K.animations).map(([kk, v]) => `<option value="${kk}" ${kk === s.anim ? "selected" : ""}>${E(v)}</option>`).join("")}</select></div>
      <div class="field"><label>${t("O‘tish")}</label><select id="xTr"><option value="">${t("Umumiy")}</option>${Object.entries(K.transitions).map(([kk, v]) => `<option value="${kk}" ${kk === s.transition ? "selected" : ""}>${E(v)}</option>`).join("")}</select></div></div>
      ${aiOn() && k !== "game" ? `<button class="btn ghost small" id="xAi">🤖 ${t("AI bilan yaxshilash")}</button>` : ""}</div>`;
    const g = id => h.querySelector("#" + id);
    const bind = (id, fn) => { const el = g(id); if (el) el.oninput = () => { fn(el.value); changed(); }; };
    bind("xTitle", v => s.title = v); bind("xItems", v => s.items = lines(v)); bind("xNotes", v => s.notes = v);
    bind("xSub", v => ex.subtitle = v); bind("xAu", v => ex.author = v); bind("xOrg", v => ex.org = v);
    bind("xQt", v => ex.text = v); bind("xQa", v => ex.author = v); bind("xFm", v => ex.formula = v); bind("xCd", v => ex.code = v); bind("xCs", v => ex.text = v);
    bind("xTh", v => ex.head = v.split("|").map(x => x.trim())); bind("xTr", v => ex.rows = lines(v).map(r => r.split("|").map(x => x.trim())));
    bind("xCh", v => { const L = lines(v).map(l => l.split(/:(?=[^:]*$)/)); ex.labels = L.map(a => a[0].trim()); ex.values = L.map(a => parseFloat((a[1] || "0").replace(",", ".")) || 0); });
    bind("xCa", v => ex.a = v); bind("xCb", v => ex.b = v); bind("xCai", v => ex.ai = lines(v)); bind("xCbi", v => ex.bi = lines(v)); bind("xIc", v => ex.icon = v);
    bind("xGd", v => ex.data = textToGame(ex.engine, v));
    g("xType").onchange = e => { s.type = e.target.value; if (s.type === "game" && !ex.engine) { setGame(s, "viktorina"); return; } mark(); drawPv(); drawThumb(TQ.sel); drawSide(); };
    g("xAn").onchange = e => { s.anim = e.target.value || undefined; changed(); };
    g("xTr").onchange = e => { s.transition = e.target.value || undefined; changed(); };
    if (g("xImg")) g("xImg").onchange = async e => { const fl = e.target.files[0]; if (!fl) return; ex.src = await shrink(fl); changed(); drawSide(); };
    if (g("xImgDel")) g("xImgDel").onclick = () => { delete ex.src; changed(); drawSide(); };
    if (g("xGame")) g("xGame").onchange = e => setGame(s, e.target.value);
    if (g("xGReb")) g("xGReb").onclick = () => setGame(s, ex.game);
    if (g("xGAi")) g("xGAi").onclick = () => aiGame(s);
    if (g("xAi")) g("xAi").onclick = () => aiSlide(s);
  }
  // O‘yin uchun mazmun: matn tahlili + slaydlardagi «Atama — ta’rif» + kerak bo‘lsa AI
  async function richInfo(d) {
    const info = Object.assign({ terms: [], facts: [], steps: [], questions: [] }, d.info || {});
    const terms = [...(info.terms || [])], seen = new Set(terms.map(x => String(x.t).toLowerCase()));
    for (const sl of (d.slides || []).filter(x => ["terms", "bullets", "twocol"].includes(x.type))) for (const it of sl.items || []) {
      const m = String(it).match(/^\s*([^—–]{2,60}?)\s+[—–]\s+(.{6,})$/);
      if (m && !/tahrirlang|^tushuncha \d/i.test(it) && !seen.has(m[1].toLowerCase())) { seen.add(m[1].toLowerCase()); terms.push({ t: m[1].trim(), d: m[2].trim() }); }
    }
    info.terms = terms.filter(x => !/tahrirlang|^Tushuncha \d+$/i.test(x.t + " " + x.d));
    if (info.terms.length < 4 && aiOn()) {
      try {
        const r = (await gem(`«${d.title}» mavzusi bo‘yicha talabalar uchun o‘yin materiali tuzing (o‘zbek tilida, lotin). Faqat JSON qaytaring: {"terms":[{"t":"atama","d":"qisqa aniq ta’rif"}] (8 ta), "facts":["to‘g‘ri fakt"] (6 ta), "steps":["bosqich"] (5 ta, mantiqiy tartibda), "questions":["muhokama savoli"] (6 ta)}`, true));
        if (r && Array.isArray(r.terms)) { info.terms = r.terms.filter(x => x && x.t && x.d); if (r.facts) info.facts = r.facts; if (r.steps && r.steps.length >= 3) info.steps = r.steps; if (r.questions) info.questions = r.questions; d.info = Object.assign(d.info || {}, info); }
      } catch (e) { /* AI bo‘lmasa – mavjud ma’lumot bilan */ }
    }
    if (info.terms.length < 3) toast(t("Mavzu matnida «Atama — ta’rif» qatorlari kam – o‘yindagi namunaviy bandlarni tahrirlang yoki matn kiriting"), "warn");
    return info;
  }
  async function setGame(s, gid) {
    const d = TQ.deck;
    const gd = await api("/api/taqdimot/oyin", { method: "POST", body: { game: gid, info: await richInfo(d), topic: d.title } });
    s.type = "game"; s.extra = gd; s.title = gd.name; s.items = []; mark(); drawPv(); drawThumb(TQ.sel); drawSide();
  }
  function shrink(file, max = 1280) {
    return new Promise((res, rej) => {
      const img = new Image(); img.onload = () => { const k = Math.min(1, max / Math.max(img.width, img.height)); const cv = document.createElement("canvas"); cv.width = img.width * k; cv.height = img.height * k; cv.getContext("2d").drawImage(img, 0, 0, cv.width, cv.height); res(cv.toDataURL("image/jpeg", .82)); URL.revokeObjectURL(img.src); };
      img.onerror = () => rej(new Error(t("Rasmni o‘qib bo‘lmadi"))); img.src = URL.createObjectURL(file);
    });
  }
  function addSlideModal() {
    const K = TQ.cat;
    modal(`<h3>＋ ${t("Slayd qo‘shish")}</h3><div class="tqx-pick">${Object.entries(K.layouts).map(([k, v]) => `<button data-l="${k}"><b>${E(t(v))}</b></button>`).join("")}</div><div class="row mt"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      bg.querySelectorAll("[data-l]").forEach(b => b.onclick = async () => {
        const k = b.dataset.l, d = TQ.deck;
        const s = { id: "s" + Math.random().toString(36).slice(2, 9), type: k, title: t(K.layouts[k]), items: k === "game" ? [] : [t("Birinchi band"), t("Ikkinchi band")], notes: "", extra: {} };
        if (k === "chart") s.extra = { labels: ["A", "B", "C"], values: [3, 5, 4] };
        if (k === "table") s.extra = { head: ["1", "2", "3"], rows: [["", "", ""]] };
        if (k === "compare") s.extra = { a: "A", b: "B", ai: ["…"], bi: ["…"] };
        d.slides.splice(TQ.sel + 1, 0, s); TQ.sel++; bg.remove();
        if (k === "game") { await setGame(s, (d.suggest && d.suggest[0] && d.suggest[0].id) || "viktorina"); }
        mark(); drawAll();
      });
    });
  }
  async function save(silent) {
    const d = TQ.deck; if (!d) return false;
    clearTimeout(TQ.autoT);
    if (TQ.saving) { TQ.again = true; return TQ.saving; }
    saveSt("⏳ " + t("Saqlanmoqda…"), "wait");
    TQ.saving = (async () => {
      try {
        TQ.dirty = false;
        d.plan = await api("/api/taqdimot/reja", { method: "POST", body: d });
        if (TQ.id) await api("/api/taqdimot/" + TQ.id, { method: "PUT", body: d });
        else TQ.id = (await api("/api/taqdimot", { method: "POST", body: d })).id;
        const tm = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        saveSt("✓ " + t("Saqlandi") + " " + tm + " – " + t("«Mening taqdimotlarim»da"), "ok");
        if (!silent) toast(t("Saqlandi") + ": " + t("Taqdimot konstruktori") + " → " + t("Mening taqdimotlarim"), "ok");
        return true;
      } catch (e) { TQ.dirty = true; saveSt("⚠ " + t("Saqlanmadi") + ": " + e.message, "bad"); toast(e.message, "bad"); return false; }
    })();
    const r = await TQ.saving; TQ.saving = null;
    if (TQ.again) { TQ.again = false; if (TQ.dirty) return save(true); }
    return r;
  }

  /* ================================================================== DIZAYN, ANIMATSIYA */
  function designModal() {
    const d = TQ.deck, K = TQ.cat; let style = "gen", tone = "";
    wideModal(`<h3>🎨 ${t("Dizayn tanlash")} <span class="tqx-badge">${(K.designs.length + TQP.GEN.total).toLocaleString("ru-RU")}</span></h3>
      <div class="tqx-chips" id="dSt"><button data-s="gen" class="on">♾ ${t("Takrorlanmas")} (${TQP.GEN.total.toLocaleString("ru-RU")})</button><button data-s="">${t("Tayyor 100 ta")}</button>${[["gradient", "Gradient"], ["tolqin", "To‘lqin"], ["geometrik", "Geometrik"], ["minimal", "Minimal"], ["klassik", "Klassik"]].map(([k, v]) => `<button data-s="${k}">${v}</button>`).join("")}
      <span style="width:12px"></span><button data-t="" class="on">☯ ${t("Hammasi")}</button><button data-t="l">☀ ${t("Yorug‘")}</button><button data-t="d">🌙 ${t("Qorong‘i")}</button></div>
      <div class="tqx-dg" id="dGrid"></div><div class="row mt"><label>${t("Shrift o‘lchami")} <input type="range" id="dFs" min="80" max="130" value="${(d.opts && d.opts.font) || 100}"></label>
      <label><input type="checkbox" id="dNum" ${d.opts.numbers !== false ? "checked" : ""}> ${t("Slayd raqami")}</label><label><input type="checkbox" id="dPr" ${d.opts.progress !== false ? "checked" : ""}> ${t("Progress chiziq")}</label>
      <label>${t("Pastki yozuv")} <input id="dFt" value="${E(d.opts.footer || "")}"></label><label>${t("Format")} <select id="dAs">${["16:9", "4:3", "1:1"].map(a => `<option ${a === d.aspect ? "selected" : ""}>${a}</option>`).join("")}</select></label>
      <span class="spacer"></span><button class="btn" data-close>${t("Tayyor")}</button></div>`, bg => {
      const grid = bg.querySelector("#dGrid");
      const sample = Object.assign({}, d, { slides: [d.slides[0]] });
      const draw = () => {
        let list;
        if (style === "gen") {
          list = []; const cur = /^g/.test(d.design) ? [TQP.genDesign(d.design)] : [];
          for (let k = 0; list.length < 24 && k < 3000; k++) { const z = TQP.genDesign(TQP.randDesignId()); if (!tone || (tone === "d") === z.dark) list.push(z); }
          list = cur.concat(list);
        } else list = K.designs.filter(x => (!style || x.style === style) && (!tone || (tone === "d") === x.dark));
        grid.innerHTML = (style === "gen" ? `<div style="grid-column:1/-1" class="row"><button class="btn small" id="dMore">🎲 ${t("Yana 24 ta yangi dizayn")}</button><span class="muted">${t("Har bosishda yangi, takrorlanmaydigan dizaynlar")}</span></div>` : "") + list.map(x => `<div class="d ${x.id === d.design ? "on" : ""}" data-id="${x.id}"><div class="hh"></div>${E(x.name)}</div>`).join("");
        grid.querySelectorAll(".d").forEach(el => {
          const dz = list.find(z => z.id === el.dataset.id);
          TQP.renderInto(el.querySelector(".hh"), Object.assign({}, sample, { _design: dz }), 0, { width: 160 });
          el.onclick = () => { d.design = dz.id; d._design = dz; grid.querySelectorAll(".d").forEach(z => z.classList.toggle("on", z === el)); mark(); drawAll(); };
        });
      };
      grid.addEventListener("click", e => { if (e.target.closest("#dMore")) draw(); });
      bg.querySelectorAll("[data-s]").forEach(b => b.onclick = () => { style = b.dataset.s; bg.querySelectorAll("[data-s]").forEach(z => z.classList.toggle("on", z === b)); draw(); });
      bg.querySelectorAll("[data-t]").forEach(b => b.onclick = () => { tone = b.dataset.t; bg.querySelectorAll("[data-t]").forEach(z => z.classList.toggle("on", z === b)); draw(); });
      bg.querySelector("#dFs").oninput = e => { d.opts.font = +e.target.value; changed(); };
      bg.querySelector("#dNum").onchange = e => { d.opts.numbers = e.target.checked; changed(); };
      bg.querySelector("#dPr").onchange = e => { d.opts.progress = e.target.checked; changed(); };
      bg.querySelector("#dFt").oninput = e => { d.opts.footer = e.target.value; changed(); };
      bg.querySelector("#dAs").onchange = e => { d.aspect = e.target.value; mark(); drawAll(); draw(); };
      draw();
    });
  }
  function animModal() {
    const d = TQ.deck, K = TQ.cat, a = d.anim;
    const IC = { fade: "◐", up: "⬆", left: "➡", right: "⬅", zoom: "🔍", pop: "💥", flip: "🔄", rotate: "↻", blur: "🌫", drop: "⬇", type: "⌨", bounce: "🏀", swing: "🎐", none: "▭" };
    modal(`<h3>✨ ${t("Animatsiya va o‘tishlar")}</h3><p class="sub">${t("Har bir band (sarlavha, ro‘yxat, karta) shu effekt bilan paydo bo‘ladi. Slaydga alohida effektni muharrirdan berish mumkin.")}</p>
      <div class="tqx-anim" id="aT">${Object.entries(K.animations).map(([k, v]) => `<button data-a="${k}" class="${k === a.type ? "on" : ""}"><span>${IC[k] || "✨"}</span><br>${E(v)}</button>`).join("")}</div>
      <h4>${t("Slaydlar orasidagi o‘tish")}</h4><div class="tqx-chips">${Object.entries(K.transitions).map(([k, v]) => `<button data-tr="${k}" class="${k === a.transition ? "on" : ""}">${E(v)}</button>`).join("")}</div>
      <h4>${t("Rejim")}</h4><div class="tqx-chips">${Object.entries(K.anim_modes).map(([k, v]) => `<button data-m="${k}" class="${k === a.mode ? "on" : ""}">${E(v)}</button>`).join("")}</div>
      <div class="field"><label>${t("Tezlik")}: <b id="aSv">${a.speed}×</b></label><input type="range" id="aSp" min="0.5" max="2" step="0.25" value="${a.speed}"></div>
      <div class="row"><button class="btn ghost" id="aTry">▶ ${t("Sinab ko‘rish")}</button><span class="spacer"></span><button class="btn" data-close>${t("Tayyor")}</button></div>`, bg => {
      const pick = (sel, key) => bg.querySelectorAll(sel).forEach(b => b.onclick = () => { a[key] = b.dataset[Object.keys(b.dataset)[0]]; bg.querySelectorAll(sel).forEach(z => z.classList.toggle("on", z === b)); mark(); drawAll(); });
      pick("[data-a]", "type"); pick("[data-tr]", "transition"); pick("[data-m]", "mode");
      bg.querySelector("#aSp").oninput = e => { a.speed = +e.target.value; bg.querySelector("#aSv").textContent = a.speed + "×"; mark(); };
      bg.querySelector("#aTry").onclick = () => TQP.present(d, { start: TQ.sel });
    });
  }

  /* ================================================================== O‘YINLAR VA PEDAGOGIK TAHLIL */
  function gamesModal(afterCreate) {
    const d = TQ.deck, K = TQ.cat, sug = d.suggest || [];
    const top = new Set(sug.slice(0, 6).map(x => x.id));
    const cardHtml = (g, s) => `<div class="g ${top.has(g.id) ? "top" : ""}"><div class="row"><b>🎲 ${E(g.name)}</b><span class="spacer"></span>${top.has(g.id) ? `<span class="tqx-badge">★ ${t("tavsiya")}</span>` : ""}</div>
      <small>${E(g.desc)}</small><small>⏱ ${g.min} ${t("daq.")} · Bloom: ${E(g.bloom)}</small>${s ? `<small>💡 ${E(s.why)}</small>` : ""}
      <ol style="margin:4px 0 0 16px;padding:0;font-size:12px">${g.steps.map(x => `<li>${E(x)}</li>`).join("")}</ol>
      <div class="row"><span class="spacer"></span><button class="btn small" data-g="${g.id}">＋ ${t("Taqdimotga qo‘shish")}</button></div></div>`;
    const sById = Object.fromEntries(sug.map(s => [s.id, s]));
    const ordered = [...sug.map(s => K.games.find(g => g.id === s.id)).filter(Boolean), ...K.games.filter(g => !sById[g.id])];
    wideModal(`<h3>🎮 ${afterCreate ? t("Taqdimot tayyor! Mavzuga mos pedagogik o‘yinlar") : t("Pedagogik o‘yinlar")}</h3>
      <p class="sub">${t("Shu pedagogik o‘yinlardan taqdimotingizda foydalanishingiz mumkin. ★ – fan, dars turi va dars shakliga eng mosi. O‘yin joriy slayddan keyin qo‘shiladi va mavzu tushunchalaridan avtomatik tuziladi.")}</p>
      <div class="tqx-games">${ordered.map(g => cardHtml(g, sById[g.id])).join("")}</div><div class="row mt"><span class="spacer"></span><button class="btn" data-close>${t("Yopish")}</button></div>`, bg => {
      bg.querySelectorAll("[data-g]").forEach(b => b.onclick = async () => {
        const s = { id: "s" + Math.random().toString(36).slice(2, 9), type: "game", title: "", items: [], notes: t("O‘yin qoidasini tushuntiring, vaqtni belgilang."), extra: {} };
        const pos = afterCreate ? Math.max(1, d.slides.length - 3) : TQ.sel + 1;
        d.slides.splice(pos, 0, s); TQ.sel = pos; await setGame(s, b.dataset.g); drawAll();
        b.textContent = "✓ " + t("Qo‘shildi"); b.disabled = true;
      });
    });
  }
  async function planModal() {
    const d = TQ.deck, p = await api("/api/taqdimot/reja", { method: "POST", body: d }); d.plan = p;
    const K = TQ.cat, LN = K.layouts, mx = Math.max(...p.rows.map(r => r.min), 1);
    const games = d.slides.filter(s => s.type === "game").length, inter = d.slides.filter(s => ["game", "problem", "case", "questions", "reflection"].includes(s.type)).length;
    wideModal(`<h3>🧭 ${t("Pedagogik tahlil va dars rejasi")}</h3>
      <div class="grid g4">${kpi(t("Rejadagi vaqt"), Math.round(p.total) + " " + t("daq."), t("dars: {0} daq.", p.minutes))}${kpi(t("Slaydlar"), d.slides.length)}${kpi(t("O‘yinlar"), games)}${kpi(t("Faollashtiruvchi bosqichlar"), inter, pct(inter / d.slides.length))}</div>
      <div class="grid g2 mt"><div class="card"><h4>${t("Dars turining pedagogik omillari")}</h4><ul>${p.factors.map(f => `<li>${E(f)}</li>`).join("")}</ul><h4>${t("Tavsiyalar")}</h4><ul>${p.tips.map(f => `<li>${E(f)}</li>`).join("")}</ul></div>
      <div class="card"><h4>${t("Vaqt taqsimoti")}</h4><div class="tbl-wrap" style="max-height:360px"><table class="t tqx-plan"><tr><th>№</th><th>${t("Slayd")}</th><th>${t("Maket")}</th><th class="num">${t("daq.")}</th><th style="width:30%"></th></tr>
      ${p.rows.map(r => `<tr><td>${r.n}</td><td>${E(r.title)}</td><td class="muted">${E(t(LN[r.type] || r.type))}</td><td class="num">${r.min}</td><td><div class="tqx-bar" style="width:${100 * r.min / mx}%"></div></td></tr>`).join("")}</table></div></div></div>
      <div class="row mt"><button class="btn ghost" id="plDoc">⬇ ${t("Dars ishlanmasi (.doc)")}</button><span class="spacer"></span><button class="btn" data-close>${t("Yopish")}</button></div>`, bg => {
      bg.querySelector("#plDoc").onclick = () => lessonDoc(d, p);
    });
  }
  function lessonDoc(d, p) {
    const K = TQ.cat, lt = K.lesson_types[d.lesson_type] || {}, sj = K.subjects[d.subject] || {}, fm = K.forms[d.form] || {};
    let cum = 0;
    const html = `<html><head><meta charset="utf-8"><title>${E(d.title)}</title><style>body{font-family:'Times New Roman';font-size:14pt}td,th{border:1px solid #000;padding:4px 6px;font-size:12pt}table{border-collapse:collapse;width:100%}h1{font-size:16pt;text-align:center}</style></head><body>
      <h1>${t("Dars ishlanmasi")}</h1><p><b>${t("Mavzu")}:</b> ${E(d.title)}<br><b>${t("Fan")}:</b> ${E(sj.name || "")}<br><b>${t("Dars turi")}:</b> ${E(lt.name || "")} (${p.minutes} ${t("daq.")})<br><b>${t("Dars shakli")}:</b> ${E(fm.name || "")}<br><b>${t("O‘qituvchi")}:</b> ${E(d.author || "")}</p>
      <p><b>${t("Pedagogik omillar")}:</b></p><ul>${p.factors.map(f => `<li>${E(f)}</li>`).join("")}</ul>
      <table><tr><th>№</th><th>${t("Bosqich (slayd)")}</th><th>${t("Mazmun")}</th><th>${t("Vaqt")}</th></tr>${d.slides.map((s, i) => { const r = p.rows[i] || { min: 0 }; cum += r.min; return `<tr><td>${i + 1}</td><td>${E(s.title)}</td><td>${E((s.items || []).join("; ") || (s.extra && (s.extra.desc || s.extra.text)) || "")}${s.notes ? "<br><i>" + E(s.notes) + "</i>" : ""}</td><td>${r.min} ${t("daq.")} (${Math.round(cum)})</td></tr>`; }).join("")}</table></body></html>`;
    dl(new Blob(["﻿" + html], { type: "application/msword" }), fname(d.title) + " - dars ishlanmasi.doc");
  }

  /* ================================================================== EKSPORT */
  function exportModal() {
    modal(`<h3>⬇ ${t("Eksport")}</h3><div class="tqx-pick tqx-lt">
      <button data-x="html"><i>🌐</i><b>HTML</b><small>${t("Internetsiz, istalgan brauzerda – barcha animatsiya va o‘yinlar bilan")}</small></button>
      <button data-x="pptxi"><i>📊</i><b>PowerPoint (.pptx) – ${t("aynan dizayn")}</b><small>${t("Slaydlar saytdagidek ko‘rinadi (har slayd yuqori sifatli rasm), izohlar bilan")}</small></button>
      <button data-x="pptx"><i>📝</i><b>PowerPoint (.pptx) – ${t("tahrirlanadigan matn")}</b><small>${t("Matnni PowerPoint’da o‘zgartirish mumkin, dizayn soddalashadi")}</small></button>
      <button data-x="pdf"><i>🖨</i><b>PDF / ${t("chop etish")}</b><small>${t("Har slayd alohida sahifa – «PDF sifatida saqlash»ni tanlang")}</small></button>
      <button data-x="doc"><i>📄</i><b>${t("Dars ishlanmasi")} (.doc)</b><small>${t("Bosqichlar, vaqt va ma’ruzachi matni")}</small></button>
      <button data-x="notes"><i>🗒</i><b>${t("Ma’ruza matni")} (.doc)</b><small>${t("Barcha slayd izohlari bitta hujjatda")}</small></button></div>
      <div class="row mt"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      bg.querySelectorAll("[data-x]").forEach(b => b.onclick = async () => {
        const d = TQ.deck, x = b.dataset.x;
        try {
          if (x === "html") await exportHtml(d);
          if (x === "pptx") dl(await api("/api/taqdimot/pptx", { method: "POST", body: d }), fname(d.title) + ".pptx");
          if (x === "pptxi") {
            const sm = b.querySelector("small"), old = sm.textContent, imgs = [];
            for (let i = 0; i < d.slides.length; i++) { sm.textContent = "⏳ " + (i + 1) + " / " + d.slides.length; imgs.push(await TQP.toImage(d, i, { scale: 1.5 })); }
            sm.textContent = "⏳ PowerPoint…";
            const body = Object.assign({}, d, { _images: imgs }); delete body._design;
            dl(await api("/api/taqdimot/pptx", { method: "POST", body }), fname(d.title) + ".pptx"); sm.textContent = old;
          }
          if (x === "pdf") { bg.remove(); printDeck(d); }
          if (x === "doc") lessonDoc(d, await api("/api/taqdimot/reja", { method: "POST", body: d }));
          if (x === "notes") { const h = `<html><head><meta charset="utf-8"></head><body style="font-family:'Times New Roman';font-size:14pt"><h1 style="text-align:center">${E(d.title)}</h1>${d.slides.map((s, i) => `<h3>${i + 1}. ${E(s.title)}</h3>${(s.items || []).length ? `<ul>${s.items.map(z => `<li>${E(z)}</li>`).join("")}</ul>` : ""}<p>${E(s.notes || "")}</p>`).join("")}</body></html>`; dl(new Blob(["﻿" + h], { type: "application/msword" }), fname(d.title) + " - matn.doc"); }
        } catch (e) { toast(e.message, "bad"); }
      });
    });
  }
  async function exportHtml(d) {
    const js = await (await fetch("/static/taqdimot_player.js?t=" + Date.now(), { credentials: "same-origin" })).text();
    const data = JSON.stringify(d).replace(/</g, "\\u003c");
    const html = `<!DOCTYPE html><html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${E(d.title)}</title><style>html,body{margin:0;height:100%;background:#0f172a;font-family:system-ui,sans-serif}.again{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:14px;color:#fff}.again button{font:600 18px system-ui;padding:14px 26px;border-radius:14px;border:0;background:#4f46e5;color:#fff;cursor:pointer}</style></head><body>
<script>${js.replace(/<\/script/gi, "<\\/script")}<\/script>
<script>var DECK=${data};TQP.ensureCss();function go(){TQP.present(DECK,{onClose:function(){document.body.innerHTML='<div class="again"><h2>'+TQP.esc(DECK.title)+'</h2><button onclick="go()">▶ Namoyishni boshlash</button><small>RaqamEtika · taqdimot konstruktori</small></div>';}});}go();<\/script></body></html>`;
    dl(new Blob([html], { type: "text/html" }), fname(d.title) + ".html");
  }
  function printDeck(d) {
    let p = document.getElementById("tq-print"); if (p) p.remove();
    p = document.createElement("div"); p.id = "tq-print"; document.body.appendChild(p);
    const [W, H] = TQP.SIZE[d.aspect] || TQP.SIZE["16:9"], pw = 1080, sc = pw / W;
    p.innerHTML = d.slides.map((s, i) => `<div class="pg" style="width:${pw}px;height:${H * sc}px">${TQP.slideHtml(d, s, i, { allOn: true }).replace('class="tq-slide', `style="transform:scale(${sc});transform-origin:0 0;position:absolute" class="tq-slide`)}</div>`).join("");
    setTimeout(() => { window.print(); setTimeout(() => p.remove(), 1500); }, 300);
  }

  /* ================================================================== VIDEO DARSLIK */
  const VT = {
    qisqa: { name: "Qisqa tushuntirish (3–5 daq.)", desc: "Asosiy slaydlar, tez sur’at, subtitrlar.", per: 3, notes: false, filter: s => !["game", "refs", "homework", "reflection", "agenda"].includes(s.type), max: 9 },
    toliq: { name: "To‘liq video ma’ruza", desc: "Barcha slaydlar; vaqt izoh matni uzunligiga qarab. O‘yinlar savol-pauza bo‘ladi.", per: 4, notes: true, filter: () => true, pause: true },
    masala: { name: "Masala yechimi bosqichma-bosqich", desc: "Formula, bosqich, kod slaydlari sekin ochiladi (matematika, fizika, informatika).", per: 6, notes: true, filter: s => ["title", "goals", "formula", "steps", "code", "table", "chart", "bullets", "summary", "thanks", "terms"].includes(s.type), subjects: ["matematika", "fizika", "informatika", "kimyo", "muhandislik", "iqtisodiyot"] },
    lab: { name: "Laboratoriya namoyishi", desc: "Xavfsizlik → jihozlar → bosqichlar → natijalar.", per: 5, notes: true, filter: s => ["title", "goals", "safety", "equipment", "steps", "results", "chart", "questions", "thanks", "image"].includes(s.type), types: ["laboratoriya"] },
    interaktiv: { name: "Interaktiv (savol-pauzalar bilan)", desc: "Har 3 slayddan keyin «Videoni to‘xtating – javob bering» pauzasi.", per: 4, notes: true, filter: s => s.type !== "game", every: 3 },
    hikoya: { name: "Hikoya / vaqt chizig‘i", desc: "Sekin o‘tishlar, iqtibos va rasm slaydlari (tarix, adabiyot, san’at).", per: 5, notes: true, filter: s => s.type !== "game", subjects: ["tarix", "til", "sanat", "geografiya", "pedagogika"], transition: "fade" },
  };
  function videoDeck(d, key) {
    const v = VT[key], qs = (d.info && d.info.questions) || [];
    let sl = d.slides.filter(v.filter).map(s => JSON.parse(JSON.stringify(s)));
    if (v.max && sl.length > v.max) sl = [sl[0], ...sl.slice(1, v.max - 1), sl[sl.length - 1]];
    const pause = (q, i) => ({ id: "p" + i, type: "problem", title: "⏸ " + t("Videoni to‘xtating va javob bering"), items: [q], notes: q, extra: {} });
    if (v.pause) sl = sl.map((s, i) => s.type === "game" ? pause((s.extra && s.extra.data && s.extra.data.items && s.extra.data.items[0] && (s.extra.data.items[0].q || s.extra.data.items[0].s || s.extra.data.items[0])) || qs[i % Math.max(1, qs.length)] || t("Asosiy tushunchani o‘z so‘zingiz bilan tushuntiring"), i) : s).map(s => typeof s.items[0] === "object" ? Object.assign(s, { items: [] }) : s);
    if (v.every && qs.length) { const out = []; let k = 0; sl.forEach((s, i) => { out.push(s); if (i > 1 && i % v.every === 0 && i < sl.length - 2) out.push(pause(qs[k++ % qs.length], i)); }); sl = out; }
    const nd = Object.assign({}, d, { slides: sl, anim: Object.assign({}, d.anim, { mode: "auto", transition: v.transition || d.anim.transition }) });
    return { deck: nd, v };
  }
  function videoModal() {
    const d = TQ.deck;
    const rec = Object.entries(VT).find(([, v]) => (v.types && v.types.includes(d.lesson_type)) || (v.subjects && v.subjects.includes(d.subject)));
    let key = rec ? rec[0] : "toliq";
    const can = !!(navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia && window.MediaRecorder);
    wideModal(`<h3>🎬 ${t("Video darslik tayyorlash")}</h3>
      <p class="sub">${t("Taqdimot animatsiyalari bilan o‘zi aylanadi, siz mikrofonda gapirasiz (yoki izohlar subtitr bo‘lib chiqadi), brauzer esa ekranni video faylga (.webm) yozadi. Fan va dars turiga mos shablonni tanlang.")}</p>
      <div class="tqx-pick tqx-lt" id="vT">${Object.entries(VT).map(([k, v]) => `<button data-v="${k}" class="${k === key ? "on" : ""}"><b>${E(t(v.name))}</b>${rec && rec[0] === k ? ` <span class="tqx-badge">★ ${t("tavsiya")}</span>` : ""}<small>${E(t(v.desc))}</small></button>`).join("")}</div>
      <div class="grid g3 mt"><div class="field"><label>${t("Har band uchun soniya")}</label><input type="number" id="vS" min="1" max="30" value="4"></div>
      <div class="field"><label>${t("O‘yin/pauza slaydida soniya")}</label><input type="number" id="vG" min="3" max="120" value="10"></div>
      <div class="field"><label>${t("Sur’at")}</label><select id="vN"><option value="1">${t("Izoh matni uzunligiga qarab")}</option><option value="0">${t("Belgilangan soniya")}</option></select></div></div>
      <div class="row"><label><input type="checkbox" id="vMic" checked> 🎙 ${t("Mikrofon ovozini yozish")}</label><label><input type="checkbox" id="vCap" checked> 💬 ${t("Subtitr (izohlardan)")}</label><label><input type="checkbox" id="vTts"> 🔊 ${t("Brauzer ovozida o‘qish")}</label></div>
      ${can ? `<div class="note mt">${t("«Yozishni boshlash»dan keyin brauzer qaysi ekranni yozishni so‘raydi – «Ushbu tab» (This tab) ni tanlang va tab ovozini yoqing. Yozuv oxirgi slaydda o‘zi to‘xtaydi.")}</div>` : `<div class="warnbox mt">${t("Bu qurilma brauzeri ekranni yozishni qo‘llamaydi (odatda telefonlarda). Kompyuterda Chrome yoki Edge’dan foydalaning. Hozir faqat avtoijro ko‘rish mumkin.")}</div>`}
      <div class="row mt"><button class="btn ghost" id="vPrev">▶ ${t("Avtoijroni ko‘rish")}</button><button class="btn ghost" id="vScr">📝 ${t("Video ssenariysi (.txt)")}</button><span class="spacer"></span><button class="btn" id="vRec" ${can ? "" : "disabled"}>⏺ ${t("Yozishni boshlash")}</button></div>`, bg => {
      bg.querySelectorAll("[data-v]").forEach(b => b.onclick = () => { key = b.dataset.v; bg.querySelectorAll("[data-v]").forEach(z => z.classList.toggle("on", z === b)); bg.querySelector("#vS").value = VT[key].per; });
      bg.querySelector("#vS").value = VT[key].per;
      const opts = () => ({ secPerStep: +bg.querySelector("#vS").value || 4, gameSec: +bg.querySelector("#vG").value || 10, useNotesTime: bg.querySelector("#vN").value === "1", captions: bg.querySelector("#vCap").checked, speak: bg.querySelector("#vTts").checked, mic: bg.querySelector("#vMic").checked });
      bg.querySelector("#vPrev").onclick = () => { const { deck } = videoDeck(d, key); TQP.present(deck, Object.assign(opts(), { auto: true, fullscreen: true })); };
      bg.querySelector("#vScr").onclick = () => { const { deck } = videoDeck(d, key); const txt = `${d.title}\n${t("Video ssenariysi")} – ${t(VT[key].name)}\n\n` + deck.slides.map((s, i) => `${t("Sahna")} ${i + 1}: ${s.title}\n${t("Ekranda")}: ${(s.items || []).join("; ")}\n${t("Ovoz")}: ${s.notes || "—"}\n`).join("\n"); dl(new Blob([txt], { type: "text/plain;charset=utf-8" }), fname(d.title) + " - video ssenariy.txt"); };
      bg.querySelector("#vRec").onclick = async () => { const o = opts(); bg.remove(); await recordVideo(videoDeck(d, key).deck, o); };
    });
  }
  async function recordVideo(deck, o) {
    let disp, mic = null;
    try { disp = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio: true, preferCurrentTab: true, selfBrowserSurface: "include" }); }
    catch (e) { toast(t("Ekran yozish rad etildi"), "bad"); return; }
    if (o.mic) { try { mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); } catch (e) { toast(t("Mikrofonga ruxsat berilmadi – ovozsiz yoziladi"), "bad"); } }
    const ac = new AudioContext(), dest = ac.createMediaStreamDestination();
    [disp, mic].forEach(s => { if (s && s.getAudioTracks().length) ac.createMediaStreamSource(s).connect(dest); });
    const stream = new MediaStream([...disp.getVideoTracks(), ...dest.stream.getAudioTracks()]);
    const mime = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm", "video/mp4"].find(m => MediaRecorder.isTypeSupported(m)) || "";
    const rec = new MediaRecorder(stream, mime ? { mimeType: mime, videoBitsPerSecond: 5e6 } : undefined), chunks = [];
    rec.ondataavailable = e => e.data.size && chunks.push(e.data);
    let player = null, stopped = false;
    const stop = () => {
      if (stopped) return; stopped = true;
      try { rec.state !== "inactive" && rec.stop(); } catch (e) { /* */ }
      [disp, mic].forEach(s => s && s.getTracks().forEach(tr => tr.stop())); try { ac.close(); } catch (e) { /* */ }
      if (player) player.close();
    };
    rec.onstop = () => {
      const blob = new Blob(chunks, { type: (mime || "video/webm").split(";")[0] }), url = URL.createObjectURL(blob);
      const ext = blob.type.includes("mp4") ? "mp4" : "webm";
      wideModal(`<h3>🎬 ${t("Video tayyor")}</h3><video src="${url}" controls style="width:100%;max-height:60vh;background:#000;border-radius:10px"></video><p class="muted">${t("Hajmi")}: ${(blob.size / 1048576).toFixed(1)} MB. ${t("WebM faylni YouTube, Moodle, Telegram qabul qiladi; MP4 kerak bo‘lsa, istalgan konvertor bilan o‘giring.")}</p>
        <div class="row"><span class="spacer"></span><button class="btn" id="vDl">⬇ ${t("Yuklab olish")}</button><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => { bg.querySelector("#vDl").onclick = () => dl(blob, fname(TQ.deck.title) + " - video." + ext); });
    };
    disp.getVideoTracks()[0].onended = stop;
    // 3-2-1 sanoq
    const cd = document.createElement("div"); cd.style.cssText = "position:fixed;inset:0;z-index:10000;background:rgba(2,6,23,.9);color:#fff;display:flex;align-items:center;justify-content:center;font:800 140px system-ui"; document.body.appendChild(cd);
    for (const n of [3, 2, 1]) { cd.textContent = n; await new Promise(r => setTimeout(r, 900)); }
    cd.remove();
    rec.start(1000);
    player = TQP.present(deck, Object.assign({}, o, { auto: true, rec: true, onEnd: () => setTimeout(stop, 1500), onClose: stop }));
  }

  /* ================================================================== SUN’IY INTELLEKT (Google Gemini, o‘qituvchining o‘z kaliti) */
  const aiOn = () => !!(TQ.ai && TQ.ai.enabled);
  function needAi(fn) {
    if (aiOn()) return fn();
    if (TQ.ai && TQ.ai.can_set) return aiSettings(fn);
    modal(`<h3>🤖 ${t("Sun’iy intellekt")}</h3><p>${t("AI hali ulanmagan. Uni administrator bir marta ulaydi – o‘qituvchidan hech narsa talab qilinmaydi. Konstruktor AI’siz ham to‘liq ishlaydi.")}</p><div class="row"><span class="spacer"></span><button class="btn" data-close>${t("Tushunarli")}</button></div>`);
  }
  async function aiState() { try { TQ.ai = await api("/api/taqdimot/ai/holat"); } catch (e) { TQ.ai = { enabled: false }; } return TQ.ai; }
  function aiSettings(after) {
    const st = TQ.ai || {};
    if (!st.can_set) { modal(`<h3>🤖 ${t("Sun’iy intellekt")}</h3><p>${st.enabled ? "✓ " + t("AI platformada ulangan – hech narsa sozlash shart emas.") : t("AI hali ulanmagan. Uni administrator bir marta ulaydi – o‘qituvchidan hech narsa talab qilinmaydi. Konstruktor AI’siz ham to‘liq ishlaydi.")}</p><div class="row"><span class="spacer"></span><button class="btn" data-close>${t("Tushunarli")}</button></div>`); return; }
    modal(`<h3>🤖 ${t("Sun’iy intellektni ulash (administrator, bir marta)")}</h3>
      <p>${t("Bitta kalit butun platforma uchun serverda saqlanadi. O‘qituvchilar hech narsa sozlamaydi – AI tugmalari ularda avtomatik ishlaydi.")}</p>
      <ol style="padding-left:18px;line-height:1.7"><li><a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">aistudio.google.com/apikey</a> ${t("sahifasiga kiring")}.</li>
      <li>${t("«Create API key» tugmasini bosing va kalitni nusxalang (bepul limit mavjud).")}</li><li>${t("Kalitni pastga joylab «Saqlash»ni bosing – server uni tekshiradi.")}</li></ol>
      ${st.enabled ? `<div class="okbox">✓ ${t("Ulangan")}: ${E(st.model || "")} ${E(st.key_tail || "")}</div>` : ""}
      <div class="field"><label>API ${t("kalit")} <span class="muted">(AIza… / AQ.…)</span></label><input id="aiK" type="password" placeholder="AIza… / AQ.…" autocomplete="off"></div>
      <div class="err" id="aiE"></div><div class="row">${st.enabled ? `<button class="btn ghost" id="aiDel">${t("AI’ni o‘chirish")}</button>` : ""}<span class="spacer"></span><button class="btn ghost" data-close>${t("Bekor qilish")}</button><button class="btn" id="aiS">${t("Saqlash")}</button></div>`, bg => {
      const e = bg.querySelector("#aiE");
      bg.querySelector("#aiS").onclick = async () => {
        const k = bg.querySelector("#aiK").value.replace(/\s+/g, "");
        if (k.length < 20) { e.textContent = t("Kalit juda qisqa: aistudio.google.com/apikey sahifasidagi kalitni to‘liq nusxalang."); return; }
        e.textContent = "⏳ " + t("Kalit tekshirilmoqda…");
        try { await api("/api/taqdimot/ai/kalit", { method: "PUT", body: { key: k } }); await aiState(); bg.remove(); toast(t("AI ulandi"), "ok"); if (after) after(); else if (TQ.deck) editor(); else if (TQ.c) library(); }
        catch (x) { e.textContent = x.message; }
      };
      const del = bg.querySelector("#aiDel"); if (del) del.onclick = async () => { await api("/api/taqdimot/ai/kalit", { method: "PUT", body: { key: "" } }); await aiState(); bg.remove(); toast(t("AI o‘chirildi")); if (!TQ.deck && TQ.c) library(); };
    });
  }
  // Brauzer → Google Gemini to‘g‘ridan-to‘g‘ri, oqim bilan (bepul serverdan Google’ga POST osilib qoladi)
  const GAPI = "https://generativelanguage.googleapis.com/v1beta/";
  function gAuth(cn, url) { const h = {}; if (cn.mode === "q") url += (url.includes("?") ? "&" : "?") + "key=" + encodeURIComponent(cn.key); else if (cn.mode === "b") h.Authorization = "Bearer " + cn.key; else h["x-goog-api-key"] = cn.key; return [url, h]; }
  // Kalitda ishlaydigan va tez javob beradigan modellarni bir marta sinab tanlaydi (sessiya davomida eslab qoladi)
  async function gModels(cn) {
    if (TQ.gModels) return TQ.gModels;
    try { const c = JSON.parse(sessionStorage.getItem("tqGemOrder") || "null"); if (c && c.length) return (TQ.gModels = c); } catch (e) { }
    let names = [];
    try {
      const [u, h] = gAuth(cn, GAPI + "models?pageSize=200"); const j = await (await fetch(u, { headers: h })).json();
      names = (j.models || []).filter(m => (m.supportedGenerationMethods || []).includes("generateContent") && /gemini/.test(m.name) && /flash/.test(m.name) && !/image|tts|audio|live|embed|transcribe|omni|nano|banana|customtools|robotics|computer/.test(m.name)).map(m => m.name);
    } catch (e) { }
    const v = n => { const m = n.match(/gemini-(\d+(?:\.\d+)?)/); return (m ? +m[1] : 2) * 10 - (/lite/.test(n) ? 3 : 0) - (/preview|exp/.test(n) ? 2 : 0); };
    names.sort((a, b) => v(b) - v(a));
    const probe = async m => {
      const ctl = new AbortController(), tm = setTimeout(() => ctl.abort(), 12000), t0 = Date.now();
      try {
        const [u, h] = gAuth(cn, GAPI + m + ":generateContent");
        const r = await fetch(u, { method: "POST", headers: Object.assign({ "Content-Type": "application/json" }, h), signal: ctl.signal, body: JSON.stringify({ contents: [{ parts: [{ text: "OK deb javob bering" }] }] }) });
        return r.ok ? { m, ms: Date.now() - t0 } : null;
      } catch (e) { return null; } finally { clearTimeout(tm); }
    };
    const ok = (await Promise.all(names.slice(0, 10).map(probe))).filter(Boolean).map(x => x.m);
    TQ.gModels = ok.sort((a, b) => v(b) - v(a));
    if (TQ.gModels.length) sessionStorage.setItem("tqGemOrder", JSON.stringify(TQ.gModels));
    return TQ.gModels;
  }
  async function gemOnce(cn, model, prompt, json, onChunk, waitFirst) {
    const body = { contents: [{ role: "user", parts: [{ text: prompt }] }], generationConfig: { temperature: 0.7, maxOutputTokens: 16384 } };
    if (json) body.generationConfig.responseMimeType = "application/json";
    const ctl = new AbortController(); let first = false;
    const t1 = setTimeout(() => { if (!first) ctl.abort(); }, waitFirst), t2 = setTimeout(() => ctl.abort(), 300000);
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
  async function gem(prompt, json, onChunk) {
    if (!aiOn()) throw new Error(t("Sun’iy intellekt hali ulanmagan (administrator sozlaydi)"));
    const cn = await api("/api/taqdimot/ai/ulanish");
    const tried = new Set(); let last = null, txt = "";
    const queue = [...(await gModels(cn))]; if (!queue.length) queue.push(cn.model);
    for (let k = 0; k < 4 && queue.length; k++) {
      const m = queue.shift(); if (tried.has(m)) continue; tried.add(m);
      try { txt = await gemOnce(cn, m, prompt, json, onChunk, 40000); if (txt) break; }
      catch (e) {
        last = e;
        if (e.status && ![429, 500, 503, 504, 404].includes(e.status)) break;  // kalit xatosi va h.k. – boshqa model yordam bermaydi
        if (!queue.length && !tried.has(cn.model)) queue.push(cn.model);
        if (k === 0) { TQ.gModels = null; sessionStorage.removeItem("tqGemOrder"); }
      }
    }
    if (!txt) throw new Error(last ? (last.name === "AbortError" ? t("Google AI hozir javob bermayapti, birozdan keyin qayta urinib ko‘ring") : last.message) : t("AI javob bermadi, qayta urinib ko‘ring"));
    if (!json) return txt;
    try { return JSON.parse(txt.replace(/^```(?:json)?|```$/gm, "").trim()); } catch (e) { throw new Error(t("AI javobini o‘qib bo‘lmadi, qayta urinib ko‘ring")); }
  }
  const ctxLine = d => { const K = TQ.cat; return `Fan: ${(K.subjects[d.subject] || {}).name}. Dars turi: ${(K.lesson_types[d.lesson_type] || {}).name}. Dars shakli: ${(K.forms[d.form] || {}).name}. Oliy ta’lim talabalari uchun.`; };
  async function aiFillDeck(deck, st) {
    const K = TQ.cat, lt = K.lesson_types[deck.lesson_type];
    const plan = deck.slides.map((s, i) => ({ n: i + 1, type: s.type, title: s.title, game: s.type === "game" ? s.extra.game : undefined }));
    const prompt = `Siz tajribali oliy ta’lim pedagogi va taqdimot dizayneri sizsiz. Mavzu: «${deck.title}». ${ctxLine(deck)}
Pedagogik omillar: ${lt.factors.join("; ")}.
Quyidagi slayd tuzilmasini SAQLAGAN holda (soni, tartibi va type qiymatlari bir xil) har bir slaydni mazmun bilan to‘ldiring. Til: o‘zbek (lotin).
Maqsad – talabani fanga qiziqtirish va mazmunan boy, ilmiy aniq taqdimot: har slaydda 4–6 band, har band 14–28 so‘z, ichida aniq dalil (sana, raqam, nom, joy, manba) yoki hayotiy misol bo‘lsin. Umumiy, bo‘sh gaplar («muhim ahamiyatga ega» kabi) yozmang. Qiziqarli fakt va muammoli savollar qo‘shing. Jadval va diagramma slaydlarida haqiqiy ma’lumot bering.
Har slayd "notes" maydoniga o‘qituvchi aytadigan 3–6 gaplik tushuntirish yozing (video uchun ham ishlatiladi).
Maxsus maydonlar (extra): title/thanks → {"subtitle"}; quote → {"text","author"}; formula → {"formula"}; code → {"code","lang"}; table/results → {"head":[...],"rows":[[...]]}; chart → {"labels":[...],"values":[sonlar]}; compare/twocol → {"a","b","ai":[...],"bi":[...]}; case → {"text"}; game → {"game": berilgan id}. timeline bandlari "yil — voqea" ko‘rinishida; terms bandlari "Atama — ta’rif".
Shuningdek: "terms" (8–10 ta {"t","d"}), "facts" (8–10 ta to‘g‘ri qisqa fikr), "steps" (5–7 ta mantiqiy bosqich, to‘g‘ri tartibda).
${st && st.text ? "Ma’ruza matni (asosiy manba):\n" + st.text.slice(0, 30000) + "\n" : ""}
Tuzilma: ${JSON.stringify(plan)}
Faqat JSON qaytaring: {"slides":[{"type","title","items":[...],"notes","extra":{}}],"terms":[...],"facts":[...],"steps":[...]}`;
    const ai = await gem(prompt, true);
    const out = await api("/api/taqdimot/ai-normallash", { method: "POST", body: { base: deck, ai } });
    // titul ma’lumotlarini saqlab qolish
    if (out.slides[0] && deck.slides[0] && out.slides[0].type === "title") out.slides[0].extra = Object.assign({}, deck.slides[0].extra, out.slides[0].extra);
    return out;
  }
  async function aiSlide(s) {
    const d = TQ.deck;
    try {
      toast("🤖 " + t("AI ishlamoqda…"));
      const r = await gem(`Mavzu: «${d.title}». ${ctxLine(d)} Quyidagi slaydni yaxshilang: aniqroq, qiziqarliroq, talabaga tushunarli; 3–5 qisqa band; notes – 3–6 gaplik o‘qituvchi tushuntirishi. Til: o‘zbek (lotin). type o‘zgarmasin.
Slayd: ${JSON.stringify({ type: s.type, title: s.title, items: s.items, notes: s.notes, extra: s.type === "image" ? {} : s.extra })}
Faqat JSON: {"title","items":[...],"notes","extra":{}}`, true);
      if (r.title) s.title = String(r.title); if (Array.isArray(r.items)) s.items = r.items.map(String); if (r.notes) s.notes = String(r.notes);
      if (r.extra && typeof r.extra === "object" && s.type !== "image") s.extra = Object.assign(s.extra || {}, r.extra);
      mark(); drawPv(); drawThumb(TQ.sel); drawSide(); toast(t("Slayd yangilandi"), "ok");
    } catch (e) { toast(e.message, "bad"); }
  }
  async function aiGame(s) {
    const d = TQ.deck;
    try {
      toast("🤖 " + t("AI ishlamoqda…"));
      const r = await gem(`Mavzu: «${d.title}». ${ctxLine(d)} Pedagogik o‘yin uchun material tayyorlang (o‘zbek, lotin): "terms" – 8 ta {"t":"atama","d":"qisqa ta’rif"}, "facts" – 8 ta qisqa fikr (to‘g‘ri), "steps" – 6 ta to‘g‘ri tartibdagi bosqich, "questions" – 10 ta qiziqarli savol (osondan qiyinga). Faqat JSON.`, true);
      d.info = { terms: (r.terms || []).filter(x => x && x.t), facts: (r.facts || []).map(String), steps: (r.steps || []).map(String), questions: (r.questions || []).map(String) };
      await setGame(s, s.extra.game || "viktorina"); toast(t("O‘yin AI materiali bilan yangilandi"), "ok");
    } catch (e) { toast(e.message, "bad"); }
  }
  function aiMenu() {
    modal(`<h3>🤖 ${t("Sun’iy intellekt yordamchisi")}</h3><div class="tqx-pick tqx-lt">
      <button data-m="all"><i>✨</i><b>${t("Barcha slaydlarni AI bilan to‘ldirish")}</b><small>${t("Tuzilma saqlanadi, mazmun, izohlar va o‘yinlar yangilanadi")}</small></button>
      <button data-m="slide"><i>✏️</i><b>${t("Joriy slaydni yaxshilash")}</b><small>${t("Matnni aniqroq va qiziqarliroq qiladi")}</small></button>
      <button data-m="notes"><i>🗒</i><b>${t("Barcha izohlarni yozish")}</b><small>${t("Ma’ruzachi va video uchun matn")}</small></button>
      <button data-m="lect"><i>📖</i><b>${t("Ma’ruza matni tayyorlash")}</b><small>${t("To‘liq matn → Word")}</small></button>
      <button data-m="set"><i>⚙</i><b>${t("AI sozlamasi")}</b><small>${aiOn() ? "✓ " + t("ulangan") : t("ulanmagan")}</small></button></div>
      <div class="row mt"><span class="spacer"></span><button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      bg.querySelectorAll("[data-m]").forEach(b => b.onclick = async () => {
        const m = b.dataset.m, d = TQ.deck; bg.remove();
        try {
          if (m === "set") return aiSettings();
          if (m === "slide") return aiSlide(d.slides[TQ.sel]);
          if (m === "lect") return lectureModal({ topic: d.title, subject: d.subject, lesson_type: d.lesson_type });
          toast("🤖 " + t("AI ishlamoqda… (30–60 soniya)"));
          if (m === "all") { const nd = await aiFillDeck(d, {}); TQ.deck = prep(nd); }
          if (m === "notes") {
            const r = await gem(`Mavzu: «${d.title}». ${ctxLine(d)} Har bir slayd uchun o‘qituvchi aytadigan 3–6 gaplik tushuntirish matnini yozing (o‘zbek, lotin), video darslik ovozi uchun ham mos. Slaydlar: ${JSON.stringify(d.slides.map(s => ({ title: s.title, items: s.items })))}. Faqat JSON: {"notes":["...", ...]} – soni slaydlar soniga teng.`, true);
            (r.notes || []).forEach((n, i) => { if (d.slides[i]) d.slides[i].notes = String(n); });
          }
          editor(); mark(); toast(t("Tayyor"), "ok");
        } catch (e) { toast(e.message, "bad"); }
      });
    });
  }
  function lectureModal(o) {
    o = o || {}; const K = TQ.cat;
    wideModal(`<h3>📖 ${t("Ma’ruza matni tayyorlash (AI)")}</h3>
      <div class="grid g3"><div class="field"><label>${t("Mavzu")}</label><input id="lT" value="${E(o.topic || "")}"></div>
      <div class="field"><label>${t("Fan")}</label><select id="lS">${Object.entries(K.subjects).map(([k, v]) => `<option value="${k}" ${k === o.subject ? "selected" : ""}>${E(v.name)}</option>`).join("")}</select></div>
      <div class="field"><label>${t("Dars turi")}</label><select id="lL">${Object.entries(K.lesson_types).map(([k, v]) => `<option value="${k}" ${k === o.lesson_type ? "selected" : ""}>${E(v.name)}</option>`).join("")}</select></div>
      <div class="field"><label>${t("Hajm")}</label><select id="lV"><option value="900">${t("Qisqa (~900 so‘z)")}</option><option value="1800" selected>${t("O‘rtacha (~1800 so‘z)")}</option><option value="3000">${t("To‘liq (~3000 so‘z)")}</option></select></div>
      <div class="field"><label>${t("Daraja")}</label><select id="lD"><option>${t("Bakalavr 1–2 kurs")}</option><option>${t("Bakalavr 3–4 kurs")}</option><option>${t("Magistratura")}</option></select></div>
      <div class="field"><label>${t("Qo‘shimcha talab")}</label><input id="lX" placeholder="${t("masalan: O‘zbekistondan misollar")}"></div></div>
      <div class="row"><button class="btn" id="lGo">🤖 ${t("Yozish")}</button><span class="muted" id="lSt"></span></div>
      <div class="field mt"><textarea id="lOut" rows="14" placeholder="${t("Matn shu yerda paydo bo‘ladi, tahrirlashingiz mumkin")}"></textarea></div>
      <div class="row"><button class="btn ghost" id="lDoc">⬇ Word (.doc)</button><button class="btn ghost" id="lTxt">⬇ .txt</button><span class="spacer"></span>${o.onUse ? `<button class="btn" id="lUse">✓ ${t("Shu matnni ishlatish")}</button>` : `<button class="btn" id="lMk">🎞 ${t("Shu matndan taqdimot")}</button>`}<button class="btn ghost" data-close>${t("Yopish")}</button></div>`, bg => {
      const g = id => bg.querySelector("#" + id);
      g("lGo").onclick = async () => {
        const topic = g("lT").value.trim(); if (!topic) { g("lSt").textContent = t("Mavzuni kiriting"); return; }
        g("lGo").disabled = true; g("lSt").textContent = "⏳ " + t("AI yozishni boshladi…");
        try {
          const clean = x => x.replace(/\*\*/g, "").replace(/^#+\s*/gm, "");
          const txt = await gem(`Siz ${K.subjects[g("lS").value].name} fanidan tajribali professor sizsiz. «${topic}» mavzusida ${K.lesson_types[g("lL").value].name.toLowerCase()} uchun matn yozing. Auditoriya: ${g("lD").value}. Hajm: taxminan ${g("lV").value} so‘z. Til: o‘zbek adabiy tili (lotin).
Tuzilma: Reja; O‘quv maqsadlari; Tayanch tushunchalar (har biri alohida qatorda «Atama — ta’rif» ko‘rinishida); raqamlangan bo‘limlar (1., 2., 3. …) – har bo‘limda tushuntirish, hayotiy/amaliy misol, qiziqarli fakt; kerak bo‘lsa formulalar va raqamlangan bosqichlar; Xulosa; Nazorat savollari (6–8 ta); Adabiyotlar (xalqaro va milliy manbalar).
Markdown belgilarisiz (#, **) oddiy matn yozing. ${g("lX").value ? "Qo‘shimcha: " + g("lX").value : ""}`, false, part => { const o = g("lOut"); o.value = clean(part); o.scrollTop = o.scrollHeight; g("lSt").textContent = "✍ " + t("AI yozmoqda…") + " " + part.split(/\s+/).length + " " + t("so‘z"); });
          g("lOut").value = txt.replace(/\*\*/g, "").replace(/^#+\s*/gm, ""); g("lSt").textContent = "✓";
        } catch (e) { g("lSt").textContent = e.message; }
        g("lGo").disabled = false;
      };
      if (o.auto && o.topic) setTimeout(() => g("lGo").click(), 50);
      const doc = () => `<html><head><meta charset="utf-8"></head><body style="font-family:'Times New Roman';font-size:14pt;line-height:1.5"><h2 style="text-align:center">${E(g("lT").value)}</h2>${E(g("lOut").value).split(/\n/).map(l => `<p style="margin:0 0 6pt">${l}</p>`).join("")}</body></html>`;
      g("lDoc").onclick = () => dl(new Blob(["﻿" + doc()], { type: "application/msword" }), fname(g("lT").value) + " - maruza.doc");
      g("lTxt").onclick = () => dl(new Blob([g("lOut").value], { type: "text/plain;charset=utf-8" }), fname(g("lT").value) + " - maruza.txt");
      if (g("lUse")) g("lUse").onclick = () => { o.onUse(g("lOut").value); bg.remove(); };
      if (g("lMk")) g("lMk").onclick = () => { const txt = g("lOut").value, topic = g("lT").value, sj = g("lS").value; bg.remove(); wizard({ topic, text: txt, subject: sj }); };
    });
  }
  /* ================================================================== JONLI DARS – o‘qituvchi paneli */
  const LCOL = ["#e21b3c", "#1368ce", "#d89e00", "#26890c", "#7c3aed", "#0891b2"];
  const LSH = ["▲", "◆", "●", "■", "★", "⬟"];
  function liveBank(d) {
    const bank = [];
    if (!d) return bank;
    d.slides.forEach(s => {
      const ex = s.extra || {}, p = ex.data || {};
      if (s.type !== "game") { if (s.type === "questions" || s.type === "problem") (s.items || []).forEach(q => bank.push({ kind: "open", q })); return; }
      if (ex.engine === "quiz" || ex.engine === "quiz_timer") (p.items || []).forEach(x => bank.push({ kind: "quiz", q: x.q, o: x.o, a: x.a }));
      else if (ex.engine === "tf") (p.items || []).forEach(x => bank.push({ kind: "tf", q: x.s, o: ["Rost", "Yolg‘on"], a: x.a ? 0 : 1 }));
      else if (["wheel", "boxes", "blitz", "ladder"].includes(ex.engine)) (p.items || []).forEach(q => bank.push({ kind: "open", q }));
    });
    const seen = new Set();
    return bank.filter(x => { const k = x.kind + x.q; if (seen.has(k)) return false; seen.add(k); return true; });
  }
  async function liveModal(d) {
    const url = location.origin + "/#/jonli?k=";
    const r = await api("/api/jonli", { method: "POST", body: { title: d ? d.title : t("Jonli dars"), url } });
    const code = r.code, bank = liveBank(d);
    let poll = null, sec = 30;
    wideModal(`<div class="row"><h3 style="margin:0">📡 ${t("Jonli dars")}</h3><span class="spacer"></span><button class="btn ghost small" id="lvFs">⛶ ${t("Proyektor rejimi")}</button><button class="btn ghost small" id="lvEnd">⏹ ${t("Yakunlash")}</button></div>
      <div style="display:grid;grid-template-columns:230px 1fr 320px;gap:14px;margin-top:10px" id="lvGrid">
        <div class="card" style="text-align:center"><div class="muted">${t("Talabalar kirishi")}:</div><b style="font-size:13px">${E(location.host)} → ${t("Jonli dars")}</b>
          <div style="font:900 44px/1.1 system-ui;letter-spacing:6px;color:#7c3aed;margin:8px 0">${code}</div>${r.qr && typeof qrSvg === "function" ? qrSvg(r.qr, 180) : ""}
          <div class="mt"><b id="lvJ" style="font-size:28px">0</b><div class="muted">${t("talaba qo‘shildi")}</div></div></div>
        <div class="card" id="lvCur"><p class="muted">${t("O‘ng tomondagi savolni yuboring – talabalar telefonida darhol chiqadi.")}</p></div>
        <div class="card" style="max-height:66vh;overflow:auto"><div class="row"><b>${t("Savollar")}</b><span class="spacer"></span><label class="muted">⏱ <select id="lvSec"><option value="0">∞</option><option value="20">20s</option><option value="30" selected>30s</option><option value="60">60s</option></select></label></div>
          <div class="row mt" style="flex-wrap:wrap;gap:6px"><button class="btn small" data-qk="pulse">🤔 ${t("Tushundingizmi?")}</button><button class="btn ghost small" data-qk="open">💬 ${t("Ochiq savol")}</button><button class="btn ghost small" data-qk="quiz">❓ ${t("O‘z savolim")}</button></div>
          ${bank.length ? bank.map((b, i) => `<div style="border-top:1px solid var(--line);padding:8px 0;font-size:13px"><span class="tqx-badge">${{ quiz: "Test", tf: "Rost/Yolg‘on", open: "Ochiq" }[b.kind]}</span> ${E(b.q)}<div class="row"><span class="spacer"></span><button class="btn ghost small" data-b="${i}">➤ ${t("Yuborish")}</button></div></div>`).join("") : `<p class="muted">${t("Taqdimotda Viktorina yoki Rost/Yolg‘on o‘yini bo‘lsa, savollar shu yerda chiqadi.")}</p>`}
          <h4>🏆 ${t("Reyting")}</h4><div id="lvB" class="muted">—</div></div></div>`, bg => {
      const g = id => bg.querySelector("#" + id);
      const push = async (q) => { sec = +g("lvSec").value; await api(`/api/jonli/${code}/push`, { method: "POST", body: Object.assign({ sec: q.kind === "pulse" ? 0 : sec }, q) }); tick(); };
      bg.querySelectorAll("[data-b]").forEach(b => b.onclick = () => push(bank[+b.dataset.b]));
      bg.querySelectorAll("[data-qk]").forEach(b => b.onclick = () => {
        const k = b.dataset.qk;
        if (k === "pulse") return push({ kind: "pulse", q: t("Mavzu tushunarli bo‘ldimi?"), o: ["👍 " + t("Tushundim"), "🤔 " + t("Qisman"), "👎 " + t("Tushunmadim")] });
        const q = prompt(k === "open" ? t("Ochiq savol matni (javoblar so‘z buluti bo‘ladi):") : t("Savol | A | B | C | D | to‘g‘ri harf"));
        if (!q) return;
        if (k === "open") return push({ kind: "open", q });
        const a = q.split("|").map(x => x.trim()); const ans = (a[a.length - 1] || "A").toUpperCase();
        push({ kind: "quiz", q: a[0], o: a.slice(1, -1), a: Math.max(0, "ABCD".indexOf(ans[0])) });
      });
      g("lvFs").onclick = () => { const m = bg.querySelector(".modal"); document.fullscreenElement ? document.exitFullscreen() : m.requestFullscreen && m.requestFullscreen(); };
      g("lvEnd").onclick = async () => { await api(`/api/jonli/${code}/end`, { method: "POST" }); clearInterval(poll); bg.remove(); toast(t("Jonli dars yakunlandi"), "ok"); };
      const tick = async () => {
        if (!document.body.contains(bg)) { clearInterval(poll); return; }
        let x; try { x = await api(`/api/jonli/${code}/results`); } catch (e) { return; }
        g("lvJ").textContent = x.joined;
        g("lvB").innerHTML = x.board.length ? `<ol style="padding-left:18px;margin:0">${x.board.map(b => `<li><b>${E(b.name)}</b> – ${b.points}</li>`).join("")}</ol>` : "—";
        const st = x.state || {}, cur = g("lvCur");
        if (!st.kind || st.kind === "none") return;
        let body = "";
        if (st.kind === "open") {
          const mx = Math.max(1, ...x.words.map(w => w[1]));
          body = `<div style="display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:center;min-height:200px;padding:10px">${x.words.map(([w, n], i) => `<span style="font-size:${14 + 34 * n / mx}px;font-weight:${n === mx ? 900 : 600};color:${LCOL[i % LCOL.length]}">${E(w)}</span>`).join("") || `<span class="muted">${t("Javoblar kutilmoqda…")}</span>`}</div>`;
        } else {
          const tot = Math.max(1, x.answered);
          body = `<div style="display:flex;gap:12px;align-items:flex-end;height:220px;padding:10px 0">${(st.o || []).map((o, i) => { const n = x.counts[String(i)] || 0; const ok = st.reveal && st.a === i; return `<div style="flex:1;text-align:center"><b>${n}</b><div style="height:${8 + 140 * n / tot}px;background:${LCOL[i]};border-radius:8px 8px 0 0;opacity:${st.reveal && !ok && st.a != null ? .35 : 1};transition:height .5s"></div><div style="font-size:12px;margin-top:4px">${LSH[i]} ${E(o)} ${ok ? "✓" : ""}</div></div>`; }).join("")}</div>`;
        }
        cur.innerHTML = `<div class="row"><span class="tqx-badge">#${x.qn}</span><span class="spacer"></span><b>${x.answered} / ${x.joined}</b>&nbsp;${t("javob")}</div><h3 style="font-size:22px">${E(st.q)}</h3>${body}
          <div class="row">${st.kind !== "open" && st.a != null && !st.reveal ? `<button class="btn" id="lvRv">✓ ${t("To‘g‘ri javobni ochish")}</button>` : ""}${st.kind === "open" && x.texts.length ? `<details><summary>${t("Barcha javoblar")} (${x.texts.length})</summary><ul>${x.texts.map(z => `<li>${E(z)}</li>`).join("")}</ul></details>` : ""}</div>`;
        const rv = cur.querySelector("#lvRv"); if (rv) rv.onclick = async () => { await api(`/api/jonli/${code}/reveal`, { method: "POST" }); tick(); };
      };
      poll = setInterval(tick, 2000); tick();
    });
  }

  /* ================================================================== JONLI DARS – talaba sahifasi */
  PAGES.jonli = async c => {
    css();
    const m = location.hash.match(/[?&]k=([A-Za-z0-9]+)/);
    let code = m ? m[1].toUpperCase() : (sessionStorage.getItem("jonli_code") || "");
    const joinView = (err) => {
      c.innerHTML = `<div class="tqx-hero" style="text-align:center"><h2>📡 ${t("Jonli darsga qo‘shilish")}</h2><p style="margin:0 auto">${t("O‘qituvchi ekranidagi 5 belgili kodni kiriting – savollarga telefoningizdan javob berasiz, tez va to‘g‘ri javob uchun ball olasiz.")}</p></div>
        <div class="card" style="max-width:420px;margin:0 auto;text-align:center"><input id="jK" value="${E(code)}" maxlength="8" placeholder="KOD" style="font:800 34px system-ui;text-align:center;letter-spacing:8px;text-transform:uppercase;width:100%;padding:10px;border-radius:14px">
        <button class="btn mt" id="jGo" style="width:100%;padding:14px;font-size:17px">${t("Qo‘shilish")} →</button><div class="err">${E(err || "")}</div></div>`;
      c.querySelector("#jGo").onclick = async () => {
        code = c.querySelector("#jK").value.trim().toUpperCase();
        try { await api(`/api/jonli/${code}/join`, { method: "POST" }); sessionStorage.setItem("jonli_code", code); play(); } catch (e) { joinView(e.message); }
      };
      c.querySelector("#jK").addEventListener("keydown", e => { if (e.key === "Enter") c.querySelector("#jGo").click(); });
    };
    let poll = null, lastQ = -1, sent = false;
    const play = () => {
      const tick = async () => {
        if (!document.body.contains(c) || !location.hash.startsWith("#/jonli")) { clearInterval(poll); return; }
        let s; try { s = await api(`/api/jonli/${code}/state`); } catch (e) { clearInterval(poll); sessionStorage.removeItem("jonli_code"); joinView(e.message); return; }
        if (!s.active) { clearInterval(poll); sessionStorage.removeItem("jonli_code"); c.innerHTML = `<div class="card" style="text-align:center"><h2>🏁 ${t("Jonli dars yakunlandi")}</h2>${s.me ? `<p style="font-size:20px">${t("Sizning o‘rningiz")}: <b>${s.me.rank}</b> · ${s.me.points} ${t("ball")}</p>` : ""}${topHtml(s.top)}</div>`; return; }
        if (s.qn !== lastQ) { lastQ = s.qn; sent = !!s.mine; draw(s); } else if (s.reveal || s.mine || s.left != null) draw(s, true);
      };
      const topHtml = top => top && top.length ? `<h4>🏆 ${t("Eng yaxshi 5")}</h4><ol style="text-align:left;display:inline-block">${top.map(x => `<li><b>${E(x.name)}</b> – ${x.points}</li>`).join("")}</ol>` : "";
      const draw = (s, soft) => {
        const st = s.state || {};
        const head = `<div class="row mb"><span class="tqx-badge">📡 ${E(code)}</span><b style="margin-left:8px">${E(s.title || "")}</b><span class="spacer"></span>${s.me ? `<span class="tqx-badge">#${s.me.rank} · ${s.me.points} ${t("ball")}</span>` : ""}${s.left != null && !s.mine && !s.reveal ? `<span class="tqx-badge" style="background:#fee2e2;color:#b91c1c;margin-left:6px">⏱ ${s.left}s</span>` : ""}</div>`;
        if (!st.kind || st.kind === "none") { c.innerHTML = head + `<div class="card" style="text-align:center;padding:40px"><div style="font-size:54px">⏳</div><h3>${t("O‘qituvchi savol yuborishini kuting…")}</h3>${topHtml(s.top)}</div>`; return; }
        if (soft && c.querySelector("#jIn") && document.activeElement === c.querySelector("#jIn")) return;
        let body = "";
        if (s.mine || s.reveal) {
          const my = s.mine;
          const res = s.reveal && my && my.correct != null ? (my.correct ? `<div style="font-size:60px">🎉</div><h2 style="color:#16a34a">${t("To‘g‘ri!")} +${my.points}</h2>` : `<div style="font-size:60px">😕</div><h2 style="color:#dc2626">${t("Noto‘g‘ri")}</h2>${st.o && st.a != null ? `<p>${t("To‘g‘ri javob")}: <b>${E(st.o[st.a])}</b></p>` : ""}`)
            : my ? `<div style="font-size:60px">✅</div><h3>${t("Javobingiz qabul qilindi")}</h3><p class="muted">${t("Natijani o‘qituvchi ochadi")}</p>` : `<div style="font-size:60px">⌛</div><h3>${t("Javob qabul qilish tugadi")}</h3>`;
          body = `<div class="card" style="text-align:center;padding:30px">${res}${topHtml(s.top)}</div>`;
        } else if (st.kind === "open") {
          body = `<div class="card"><div class="field"><input id="jIn" maxlength="200" placeholder="${t("Javobingiz…")}" style="font-size:18px;padding:12px"></div><button class="btn" id="jSend" style="width:100%;padding:14px">${t("Yuborish")}</button></div>`;
        } else {
          body = `<div style="display:grid;grid-template-columns:${(st.o || []).length > 2 ? "1fr 1fr" : "1fr"};gap:12px">${(st.o || []).map((o, i) => `<button data-o="${i}" style="font:700 18px system-ui;min-height:96px;border:0;border-radius:16px;color:#fff;background:${LCOL[i]};cursor:pointer;padding:12px;box-shadow:0 6px 0 rgba(0,0,0,.18)">${LSH[i]}<br>${E(o)}</button>`).join("")}</div>`;
        }
        c.innerHTML = head + `<div class="card mb"><h2 style="margin:0;font-size:22px">${E(st.q)}</h2></div>` + body;
        const send = async v => { if (sent) return; sent = true; try { await api(`/api/jonli/${code}/answer`, { method: "POST", body: { answer: String(v) } }); tick(); } catch (e) { sent = false; toast(e.message, "bad"); } };
        c.querySelectorAll("[data-o]").forEach(b => b.onclick = () => send(b.dataset.o));
        const js = c.querySelector("#jSend"); if (js) { js.onclick = () => { const v = c.querySelector("#jIn").value.trim(); if (v) send(v); }; c.querySelector("#jIn").addEventListener("keydown", e => { if (e.key === "Enter") js.click(); }); }
      };
      clearInterval(poll); poll = setInterval(tick, 2000); tick();
    };
    if (code && sessionStorage.getItem("jonli_code") === code) play(); else joinView();
  };

})();
