/* Telegram bot: har bir foydalanuvchi hisobini botga ulaydi; so‘rovnoma muallifi ochiq so‘rovnomani bog‘langan
   talabalarga Telegram orqali yuboradi; administrator bot tokenini kiritadi (token faqat serverda saqlanadi). */
"use strict";
(function () {
  const K = "telegram";
  const prev = window.ISHSTOL_ADD || (x => x);
  window.ISHSTOL_ADD = M => {
    M = prev(M);
    for (const r in M) {
      const g = M[r][0][1];
      if (!g.some(x => x[0] === K)) g.splice(Math.min(g.length, 2), 0, [K, "✈", t("Telegram bot")]);
    }
    return M;
  };

  const CSS = `
.tg-hero{border-radius:20px;padding:24px 26px;color:#fff;background:linear-gradient(120deg,#0088cc 0%,#229ed9 55%,#5ec8f2 100%);margin-bottom:16px;position:relative;overflow:hidden}
.tg-hero h2{margin:0 0 6px;font-size:24px}.tg-hero p{margin:0;opacity:.95;max-width:720px}
.tg-hero:after{content:"✈";position:absolute;right:22px;top:6px;font-size:110px;opacity:.16;transform:rotate(-12deg)}
.tg-hero .btn{background:#fff;color:#0088cc;font-weight:700;margin-top:14px}
.tg-ok{display:inline-flex;gap:6px;align-items:center;background:rgba(255,255,255,.2);border-radius:99px;padding:4px 12px;margin-top:10px;font-weight:600}
.tg-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:10px 0}
.tg-steps div{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:12px}
.tg-steps b{display:block;color:#0088cc;font-size:20px}
.tg-tbl{width:100%;border-collapse:collapse}.tg-tbl td,.tg-tbl th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.tg-tbl th{font-size:12px;color:var(--ink2);font-weight:600}
.tg-pill{display:inline-block;border-radius:99px;padding:2px 9px;font-size:12px;background:#e0f2fe;color:#0369a1}
.tg-code{font-family:monospace;font-size:15px;background:#f1f5f9;border-radius:8px;padding:4px 10px;user-select:all}`;
  const addCss = () => { if (!document.getElementById("tg-css")) { const s = document.createElement("style"); s.id = "tg-css"; s.textContent = CSS; document.head.appendChild(s); } };
  const dt = s => s ? String(s).slice(0, 16).replace("T", " ") : "";

  async function mine(c) {
    const me = await api("/api/telegram/me");
    const bot = me.bot ? "@" + me.bot : "";
    if (!me.configured) {
      return `<div class="tg-hero"><h2>✈ ${t("Telegram bot")}</h2><p>${t("Bot hali sozlanmagan. Administrator bot tokenini kiritgandan keyin shu yerda hisobingizni ulaysiz.")}</p></div>`;
    }
    if (me.linked) {
      return `<div class="tg-hero"><h2>✈ ${t("Telegram bot")} ${esc(bot)}</h2>
        <p>${t("Hisobingiz Telegramga ulangan. Yangi so‘rovnomalar va muhim xabarlar Telegramingizga keladi.")}</p>
        <span class="tg-ok">✅ ${esc(me.tg_name || "")}${me.tg_username ? " (@" + esc(me.tg_username) + ")" : ""}</span><br>
        <a class="btn" href="https://t.me/${esc(me.bot)}" target="_blank" rel="noopener">${t("Botni ochish")}</a>
        <button class="btn" id="tgun" style="background:rgba(255,255,255,.15);color:#fff;border-color:rgba(255,255,255,.5)">${t("Uzish")}</button></div>`;
    }
    return `<div class="tg-hero"><h2>✈ ${t("Telegram bot")} ${esc(bot)}</h2>
      <p>${t("Hisobingizni Telegramga ulang: so‘rovnomalar (masalan, SWOT tahlil) va muhim xabarlar to‘g‘ridan-to‘g‘ri Telegramingizga keladi.")}</p>
      <button class="btn" id="tglink">✈ ${t("Telegramni ulash")}</button></div>
      <div class="tg-steps"><div><b>1</b>${t("«Telegramni ulash» tugmasini bosing")}</div><div><b>2</b>${t("Telegram ochiladi – «START» (Boshlash) ni bosing")}</div><div><b>3</b>${t("Bot «Hisobingiz ulandi» deb javob beradi")}</div></div>
      <div id="tgcode"></div>`;
  }

  function bindMine(c) {
    const l = c.querySelector("#tglink");
    if (l) l.onclick = async () => {
      try {
        const r = await api("/api/telegram/link", { method: "POST" });
        window.open(r.url, "_blank", "noopener");
        c.querySelector("#tgcode").innerHTML = `<div class="card"><p>${t("Telegram ochilmasa, telefoningizda {0} botini toping va unga quyidagi kodni yuboring ({1} daqiqa amal qiladi):", "@" + esc(r.bot), r.ttl_min)}</p>
          <p><span class="tg-code">${esc(r.code)}</span> &nbsp; <a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.url)}</a></p>
          <button class="btn ghost" id="tgchk">${t("Uladim – tekshirish")}</button></div>`;
        c.querySelector("#tgchk").onclick = () => PAGES[K](c);
      } catch (e) { toast(e.message, "bad"); }
    };
    const u = c.querySelector("#tgun");
    if (u) u.onclick = () => confirmBox(t("Telegramni uzish"), t("Telegram orqali xabarlar kelmay qoladi. Davom etasizmi?"), t("Uzish"),
      async () => { await api("/api/telegram/me", { method: "DELETE" }); PAGES[K](c); });
  }

  async function surveys(c) {
    const d = await api("/api/telegram/surveys");
    const rows = d.items.map(s => `<tr><td><b>${esc(s.title)}</b>${s.is_open ? "" : ` <span class="tg-pill">${t("muddat tashqarisida")}</span>`}</td>
      <td>${s.audience}</td><td>${s.linked}</td><td>${s.done}</td><td>${s.waiting}</td>
      <td class="muted">${s.last_sent_at ? dt(s.last_sent_at) + " · " + s.last_sent : "—"}</td>
      <td><button class="btn" data-send="${s.id}" ${!d.configured || !s.is_open || !s.waiting ? "disabled" : ""}>✈ ${t("Ulanganlarga")}</button>
        ${d.can_all && s.public ? `<button class="btn ghost" data-all="${s.id}" ${!d.configured || !s.is_open || !s.subs_new ? "disabled" : ""} title="${t("Ochiq (loginsiz) havola – botning barcha obunachilariga")}">📣 ${t("Hammaga")} (${s.subs_new})</button>` : ""}</td></tr>`).join("");
    return `<div class="card"><h3>📋 ${t("So‘rovnomani Telegram orqali yuborish")}</h3>
      <p class="muted">${t("Faqat ochiq so‘rovnomalar. «Ulanganlarga» – platforma hisobini botga ulagan va hali to‘ldirmagan auditoriyaga. «Hammaga» – so‘rovnomaning ochiq (loginsiz) havolasi bo‘lsa, botni ishga tushirgan barcha obunachilarga (har biriga bir marta). So‘rovnoma ochilganda ulanganlarga avtomatik ham yuboriladi.")}</p>
      <p>👥 ${t("Bot obunachilari")}: <b>${d.subs}</b> ${d.bot ? `· <a href="https://t.me/${esc(d.bot)}" target="_blank" rel="noopener">@${esc(d.bot)}</a>` : ""}</p>
      ${d.items.length ? `<div style="overflow:auto"><table class="tg-tbl"><tr><th>${t("So‘rovnoma")}</th><th>${t("Auditoriya")}</th><th>${t("Botga ulangan")}</th><th>${t("To‘ldirgan")}</th><th>${t("Yuboriladi")}</th><th>${t("Oxirgi yuborish")}</th><th></th></tr>${rows}</table></div>`
        : `<div class="muted">${t("Ochiq so‘rovnoma yo‘q. Avval «So‘rovnomalar» bo‘limida so‘rovnomani yarating va yuboring (holati «ochiq»).")}</div>`}</div>`;
  }

  function bindSurveys(c) {
    c.querySelectorAll("[data-send]").forEach(b => b.onclick = () => confirmBox(t("Telegram orqali yuborish"),
      t("So‘rovnoma havolasi botga ulangan va hali to‘ldirmagan foydalanuvchilarga Telegramda yuboriladi."), t("Yuborish"), async () => {
        b.disabled = true; b.textContent = t("Yuborilmoqda…");
        const r = await api(`/api/telegram/surveys/${b.dataset.send}/send`, { method: "POST" });
        toast(t("Yuborildi: {0}, xato: {1}, botga ulanmagan: {2}", r.sent, r.failed, r.not_linked), r.failed ? "bad" : "ok");
        PAGES[K](c);
      }, false));
    c.querySelectorAll("[data-all]").forEach(b => b.onclick = () => confirmBox(t("Barcha obunachilarga yuborish"),
      t("So‘rovnomaning ochiq havolasi botning barcha obunachilariga yuboriladi (avval olganlarga qayta yuborilmaydi)."), t("Yuborish"), async () => {
        b.disabled = true;
        const r = await api(`/api/telegram/surveys/${b.dataset.all}/send-all`, { method: "POST" });
        toast(t("Yuborildi: {0}, xato: {1}", r.sent, r.failed), r.failed ? "bad" : "ok");
        PAGES[K](c);
      }, false));
  }

  async function groups(c) {
    const d = await api("/api/telegram/groups");
    const lead = ["rahbariyat", "admin"].includes(ST.me.role);
    const rows = d.items.map(g => `<tr><td><b>${esc(g.name)}</b></td><td>${g.students}</td><td>${g.linked_students}</td><td>${g.birthdays}</td>
      <td>${g.chat ? `✅ ${esc(g.chat_title || "")}` : `<span class="muted">—</span>`}</td>
      <td style="white-space:nowrap"><button class="btn ${g.chat ? "ghost" : ""}" data-glink="${g.id}" ${d.configured ? "" : "disabled"}>✈ ${g.chat ? t("Qayta ulash") : t("Guruh chatiga ulash")}</button>
        ${g.chat ? `<button class="btn ghost" data-gsend="${g.id}">🗓 ${t("Jadvalni yuborish")}</button><button class="btn ghost danger" data-gun="${g.id}">✕</button>` : ""}</td></tr>`).join("");
    return `<div class="card"><h3>👥 ${t("Guruh chatlari: dars jadvali, motivatsiya, tug‘ilgan kunlar")}</h3>
      <p class="muted">${t("Guruhning Telegram chatiga botni qo‘shing: «Guruh chatiga ulash» tugmasini bosing → Telegram ochiladi → guruh chatini tanlang. Bot har kuni birinchi dars boshlanishidan 1 soat oldin guruh yo‘nalishiga (kasbiga) moslab AI tayyorlagan, har kuni yangi motivatsion xatni (#yaxshiyamborsiz) va bugungi jadvalni, kechqurun (19:00 dan) ertangi jadvalni yuboradi, tug‘ilgan kunlarni soat 09:00 da F.I.Sh. bilan tabriklaydi. Hisobini ulagan talabalarga shaxsan ham yuboriladi.")}</p>
      ${d.items.length ? `<div style="overflow:auto;max-height:420px"><table class="tg-tbl"><tr><th>${t("Guruh")}</th><th>${t("Talabalar")}</th><th>${t("Botga ulangan")}</th><th>🎂</th><th>${t("Telegram chat")}</th><th></th></tr>${rows}</table></div>`
        : `<div class="muted">${t("Guruhlar yo‘q")}</div>`}
      ${lead ? `<div class="row" style="gap:18px;flex-wrap:wrap;margin-top:10px">
        <label><input type="checkbox" id="tgd1" ${d.daily ? "checked" : ""}> ${t("Darsdan 1 soat oldin motivatsiya + jadval")}</label>
        <label><input type="checkbox" id="tgd2" ${d.evening ? "checked" : ""}> ${t("Kechki ertangi jadval")}</label>
        <label><input type="checkbox" id="tgd3" ${d.dm ? "checked" : ""}> ${t("Talabalarga shaxsan ham")}</label>
        <label><input type="checkbox" id="tgd4" ${d.gquiz ? "checked" : ""}> ${t("Chorshanba 14:00 – guruhlarda viktorina-so‘rov")}</label>
        <label><input type="checkbox" id="tgd5" ${d.digest ? "checked" : ""}> ${t("Yakshanba 18:00 – talabalarga haftalik dayjest")}</label></div>
      <div class="field" style="margin-top:10px"><label>🎂 ${t("Tug‘ilgan kunlar: HEMIS talabalar Excel faylini yuklang (Talaba ID + Tug‘ilgan sana; faqat oy-kun saqlanadi)")}</label>
        <input type="file" id="tgbf" accept=".xlsx,.xls,.csv"></div>` : ""}
      ${lead ? `<div class="row" style="margin-top:8px"><button class="btn ghost" id="tgmv">🤖 ${t("Bugungi motivatsion xatlarni ko‘rish")}</button></div><div id="tgmvo"></div>` : ""}
      <p class="muted">${t("Talabalar o‘z tug‘ilgan kunini botda ham kiritishi mumkin: /tugilgan 15.03")}</p></div>`;
  }
  function bindGroups(c) {
    c.querySelectorAll("[data-glink]").forEach(b => b.onclick = async () => {
      try { const r = await api(`/api/telegram/groups/${b.dataset.glink}/link`, { method: "POST" }); window.open(r.url, "_blank", "noopener");
        toast(t("Telegramda «{0}» guruh chatini tanlang", r.group), "ok"); } catch (e) { toast(e.message, "bad"); } });
    c.querySelectorAll("[data-gsend]").forEach(b => b.onclick = async () => {
      try { const r = await api(`/api/telegram/groups/${b.dataset.gsend}/send-schedule`, { method: "POST" }); toast(t("Yuborildi: {0}", r.sent), "ok"); } catch (e) { toast(e.message, "bad"); } });
    c.querySelectorAll("[data-gun]").forEach(b => b.onclick = () => confirmBox(t("Guruh chatini uzish"), t("Bot bu guruh chatiga xabar yubormay qo‘yadi."), t("Uzish"),
      async () => { await api(`/api/telegram/groups/${b.dataset.gun}/link`, { method: "DELETE" }); PAGES[K](c); }));
    ["tgd1", "tgd2", "tgd3", "tgd4", "tgd5"].forEach(id => { const el = c.querySelector("#" + id); if (el) el.onchange = () => api("/api/telegram/groups-settings", { method: "PUT",
      body: { daily: c.querySelector("#tgd1").checked, evening: c.querySelector("#tgd2").checked, dm: c.querySelector("#tgd3").checked,
              gquiz: c.querySelector("#tgd4").checked, digest: c.querySelector("#tgd5").checked } }).then(() => toast(t("Saqlandi"), "ok")); });
    const mv = c.querySelector("#tgmv");
    if (mv) mv.onclick = async () => { mv.disabled = true; mv.textContent = t("AI tayyorlamoqda…");
      try { const r = await api("/api/telegram/motivation/preview", { method: "POST" });
        c.querySelector("#tgmvo").innerHTML = r.items.length ? r.items.map(x => `<div class="card" style="white-space:pre-wrap"><b>${esc(x.direction)}</b>\n${esc(x.text)}</div>`).join("")
          : `<div class="muted">${t("Avval kamida bitta guruh chatini ulang")}</div>`; }
      catch (e) { toast(e.message, "bad"); } mv.disabled = false; mv.textContent = "🤖 " + t("Bugungi motivatsion xatlarni ko‘rish"); };
    const f = c.querySelector("#tgbf");
    if (f) f.onchange = async () => { const fd = new FormData(); fd.append("file", f.files[0]);
      try { const r = await api("/api/telegram/birthdays", { method: "POST", body: fd }); toast(t("Saqlandi: {0}, topilmadi: {1}", r.saved, r.not_found), "ok"); PAGES[K](c); }
      catch (e) { toast(e.message, "bad"); } };
  }

  function announce() {
    return `<div class="card"><h3>📣 ${t("E’lon yuborish")}</h3>
      <div class="field"><label>${t("Kimga")}</label><select id="tgat">
        <option value="hammasi">${t("Botning barcha obunachilariga")}</option><option value="ulangan">${t("Hisobi ulanganlarga")}</option>
        <option value="talaba">${t("Talabalarga")}</option><option value="oqituvchi">${t("O‘qituvchilarga")}</option><option value="rahbariyat">${t("Rahbariyatga")}</option></select></div>
      <div class="field"><label>${t("Matn")}</label><textarea id="tgatx" rows="4" maxlength="3500"></textarea></div>
      <div class="row"><button class="btn" id="tgasend">📣 ${t("Yuborish")}</button></div></div>`;
  }
  function bindAnnounce(c) {
    const b = c.querySelector("#tgasend");
    if (b) b.onclick = () => confirmBox(t("E’lon yuborish"), t("E’lon Telegram orqali darhol yuboriladi. Davom etasizmi?"), t("Yuborish"), async () => {
      const r = await api("/api/telegram/announce", { method: "POST", body: { text: c.querySelector("#tgatx").value, target: c.querySelector("#tgat").value } });
      toast(t("Yuborildi: {0}, xato: {1}", r.sent, r.failed), r.failed ? "bad" : "ok"); c.querySelector("#tgatx").value = "";
    }, false);
  }

  async function admin(c) {
    const a = await api("/api/telegram/admin");
    const roles = { talaba: t("Talaba"), oqituvchi: t("O‘qituvchi"), rahbariyat: t("Rahbariyat"), admin: t("Admin") };
    return `<div class="card"><h3>⚙ ${t("Bot sozlamalari (faqat super admin)")}</h3>
      <p>${a.configured ? `✅ ${t("Bot ulangan")}: <b>@${esc(a.bot)}</b> (${esc(a.bot_name)}) · ${t("token")}: <code>${esc(a.token_hint)}</code> · webhook: ${a.webhook_ok ? "✅" : "⚠"}${a.last_error ? ` <span class="err">${esc(a.last_error)}</span>` : ""}${a.error ? ` <span class="err">${esc(a.error)}</span>` : ""}`
        : `⚠ ${t("Bot ulanmagan")}`}</p>
      <p class="muted">👥 ${t("Obunachilar")}: <b>${a.subs}</b> · ${t("Hisobi ulanganlar")}: <b>${a.linked_total}</b> ${Object.entries(a.linked).map(([k, v]) => `· ${roles[k] || k}: ${v}`).join(" ")}</p>
      <p class="muted">🤖 AI: ${a.ai_key ? t("Gemini kaliti bor") : t("Gemini kaliti kiritilmagan (Taqdimot → AI sozlamasi)")}${a.ai_last_ok ? " · ✅ " + dt(a.ai_last_ok) : ""}${a.ai_last_error ? ` · <span class="err">${esc(a.ai_last_error)}</span>` : ""}</p>
      <div class="row" style="gap:18px;flex-wrap:wrap;margin:6px 0 10px">
        <label><input type="checkbox" id="tgai" ${a.ai_on ? "checked" : ""}> ${t("AI javoblari")}</label>
        <label><input type="checkbox" id="tgauto" ${a.auto_survey ? "checked" : ""}> ${t("So‘rovnoma ochilganda avtomatik yuborish")}</label>
        <label><input type="checkbox" id="tgrem" ${a.reminders ? "checked" : ""}> ${t("Muddat eslatmalari (24 soat oldin)")}</label></div>
      ${a.cron_url ? `<p class="muted">⏰ ${t("Kunlik xabarlar sayt trafigi bilan o‘zi ishga tushadi. Aniq vaqtda ishlashi uchun bu manzilni har 15 daqiqada chaqiradigan rejalashtiruvchi qo‘shing (masalan cron-job.org):")}<br><code style="user-select:all">${esc(a.cron_url)}</code></p>` : ""}
      <div class="field"><label>${t("Yangi bot tokeni (@BotFather beradi)")}</label><input id="tgtok" type="password" autocomplete="off" placeholder="123456789:AA..."></div>
      <div class="field"><label>${t("Sayt manzili")}</label><input id="tgurl" value="${esc(a.public_url)}"></div>
      <div class="err" id="tgerr"></div>
      <div class="row"><button class="btn" id="tgsave">${t("Saqlash va ulash")}</button>${a.configured ? `<span class="spacer"></span><button class="btn danger ghost" id="tgoff">${t("Botni o‘chirish")}</button>` : ""}</div></div>`;
  }

  function bindAdmin(c) {
    const s = c.querySelector("#tgsave");
    if (s) s.onclick = async () => {
      s.disabled = true;
      try {
        await api("/api/telegram/settings", { method: "PUT", body: { token: c.querySelector("#tgtok").value.trim(), public_url: c.querySelector("#tgurl").value.trim(),
          ai_on: c.querySelector("#tgai").checked, auto_survey: c.querySelector("#tgauto").checked, reminders: c.querySelector("#tgrem").checked } });
        toast(t("Saqlandi"), "ok"); PAGES[K](c);
      } catch (e) { c.querySelector("#tgerr").textContent = e.message; s.disabled = false; }
    };
    const o = c.querySelector("#tgoff");
    if (o) o.onclick = () => confirmBox(t("Botni o‘chirish"), t("Token o‘chiriladi va bot xabar yubormay qo‘yadi."), t("O‘chirish"),
      async () => { await api("/api/telegram/settings", { method: "DELETE" }); PAGES[K](c); });
  }

  PAGES[K] = async c => {
    addCss();
    const role = ST.me.role;
    let h = await mine(c);
    if (["oqituvchi", "rahbariyat", "admin"].includes(role)) h += await surveys(c);
    if (["oqituvchi", "rahbariyat", "admin"].includes(role)) h += await groups(c);
    if (["rahbariyat", "admin"].includes(role)) h += announce();
    if (role === "admin") h += await admin(c);
    c.innerHTML = h;
    bindMine(c);
    if (/[?&]ulash=1/.test(location.hash)) {
      history.replaceState(null, "", "#/telegram");
      if (c.querySelector("#tglink")) {
        try { const r = await api("/api/telegram/link", { method: "POST" }); location.href = r.url; } catch (e) { toast(e.message, "bad"); }
      } else if (c.querySelector("#tgun")) toast(t("Hisobingiz allaqachon Telegramga ulangan"), "ok");
    }
    bindSurveys(c);
    bindAnnounce(c);
    bindGroups(c);
    bindAdmin(c);
  };
})();
