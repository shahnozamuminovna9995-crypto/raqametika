/* RaqamEtika – brauzer versiyasi ko‘prigi.
   Dasturning asl Python kodi (app/*.py) Pyodide yordamida alohida ishchi oqimda (Web Worker) ishlaydi.
   Veb-interfeysning /api/... so‘rovlari tarmoqqa emas, shu kodga uzatiladi.
   Ma’lumotlar bazasi (SQLite) shu brauzerning IndexedDB xotirasida saqlanadi. */
(function () {
  "use strict";
  const origFetch = window.fetch.bind(window);
  const here = p => new URL(p, location.href).href;
  const ls = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch {} }
  };
  let tokMem = ls.get("re_tok");
  const tok = { get: () => tokMem, set: v => { tokMem = v; ls.set("re_tok", v); } };
  const lang = () => ls.get("re_lang") || "uz";
  const MSG = {
    uz: ["Dastur tayyorlanmoqda…", "Birinchi ochilishda biroz vaqt oladi, keyingi safar tezroq."],
    ru: ["Программа готовится…", "Первый запуск занимает немного больше времени."],
    en: ["Preparing the platform…", "The first start takes a little longer."]
  };

  /* --- yuklanish ko‘rsatkichi: yuqorida ingichka chiziq; Python kerak bo‘lgan so‘rov kutilsa – to‘liq oyna */
  let pct = 5, isReady = false, failed = null, strip, ovl;
  function ui() {
    if (!document.body) return;
    if (!strip) {
      strip = document.createElement("div");
      strip.style.cssText = "position:fixed;top:0;left:0;height:3px;z-index:10000;background:#f47230;transition:width .5s,opacity .4s;pointer-events:none";
      document.body.appendChild(strip);
    }
    strip.style.width = pct + "%";
    strip.style.opacity = isReady ? "0" : "1";
    if (ovl) {
      ovl.querySelector("#re-bar").style.width = pct + "%";
      if (failed) { ovl.querySelector("#re-step").textContent = failed; ovl.querySelector("#re-bar").style.background = "#dc2626"; }
      if (isReady) { ovl.remove(); ovl = null; }
    }
  }
  function showOverlay() {
    if (ovl || isReady || !document.body) return;
    const m = MSG[lang()] || MSG.uz;
    ovl = document.createElement("div");
    ovl.setAttribute("role", "status");
    ovl.style.cssText = "position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;background:#0f1d44;color:#eaf0ff;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding:24px";
    ovl.innerHTML = `<div style="max-width:420px;width:100%;text-align:center">
      <div style="width:64px;height:64px;margin:0 auto 18px;border-radius:16px;background:#2563eb;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:24px;color:#fff">RE</div>
      <div style="font-size:22px;font-weight:700;margin-bottom:4px">RaqamEtika</div>
      <div id="re-step" style="opacity:.85;margin-bottom:16px">${m[0]}</div>
      <div style="height:8px;border-radius:4px;background:rgba(255,255,255,.15);overflow:hidden"><div id="re-bar" style="height:100%;width:5%;background:#f47230;border-radius:4px;transition:width .5s"></div></div>
      <div style="opacity:.6;font-size:13px;margin-top:14px">${m[1]}</div></div>`;
    document.body.appendChild(ovl);
    ui();
  }
  document.addEventListener("DOMContentLoaded", ui);
  const creep = setInterval(() => { if (!isReady && pct < 90) { pct += (90 - pct) * 0.06; ui(); } else clearInterval(creep); }, 300);

  /* --- ishchi oqim */
  const worker = new Worker(here("worker.js"), { type: "module" });
  worker.postMessage({ init: true, stdlib: here(window.RE_STDLIB) });
  let readyResolve, readyReject;
  const ready = new Promise((a, b) => { readyResolve = a; readyReject = b; });
  ready.catch(() => {});
  const waiting = new Map(); let seq = 0;
  worker.onmessage = e => {
    const m = e.data;
    if (m.progress) { pct = Math.max(pct, m.progress === 1 ? 60 : 80); ui(); return; }
    if (m.ready) { isReady = true; pct = 100; ui(); readyResolve(); return; }
    if (m.error && m.id === undefined) {
      failed = (lang() === "ru" ? "Ошибка загрузки: " : lang() === "en" ? "Loading failed: " : "Yuklashda xato: ") + m.error;
      showOverlay(); ui(); readyReject(new Error(failed)); return;
    }
    const w = waiting.get(m.id); if (!w) return; waiting.delete(m.id);
    if (m.error) w.reject(new Error(m.error)); else w.resolve(m);
  };
  worker.onerror = e => { failed = "Worker: " + (e.message || e); showOverlay(); ui(); };

  function call(msg) {
    return new Promise((resolve, reject) => {
      const id = ++seq; waiting.set(id, { resolve, reject });
      worker.postMessage({ ...msg, id }, msg.fbytes ? [msg.fbytes.buffer] : []);
    });
  }
  const json = (obj, status) => new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json" } });

  window.fetch = async function (input, init) {
    init = init || {};
    const url = typeof input === "string" ? input : input.url;
    const u = new URL(url, location.href);
    const at = u.pathname.indexOf("/api/");
    if (at < 0) return origFetch(input, init);
    const path = u.pathname.slice(at) + u.search;
    const method = (init.method || "GET").toUpperCase();
    const headers = {};
    new Headers(init.headers || {}).forEach((v, k) => { headers[k] = v; });
    const lg = headers["x-lang"] || "uz";
    /* Tezkor yo‘l: Python hali yuklanayotgan bo‘lsa, kirish sahifasi darhol ochilsin */
    if (!isReady && method === "GET") {
      if (u.pathname.endsWith("/api/meta")) { const c = ls.get("re_meta_" + lg); if (c) return new Response(c, { status: 200, headers: { "content-type": "application/json" } }); }
      if (u.pathname.endsWith("/api/me") && !tok.get()) return json({ detail: "Tizimga kiring" }, 401);
    }
    if (!isReady) { const tm = setTimeout(showOverlay, 400); ready.finally(() => clearTimeout(tm)); }
    const t = tok.get(); if (t) headers.cookie = "re_session=" + t;
    let body, fname, fbytes;
    if (init.body instanceof FormData) {
      for (const [, v] of init.body.entries()) if (v instanceof Blob) { fname = v.name || "fayl.csv"; fbytes = new Uint8Array(await v.arrayBuffer()); }
    } else if (typeof init.body === "string") body = new TextEncoder().encode(init.body);
    const r = await call({ method, path, headers, body, fname, fbytes });
    const meta = JSON.parse(r.meta);
    for (const [op, k, v] of meta.cookies) if (k === "re_session") tok.set(op === "set" ? v : null);
    if (u.pathname.endsWith("/api/meta") && meta.status === 200) ls.set("re_meta_" + lg, new TextDecoder().decode(r.buf));
    return new Response(r.buf, { status: meta.status, headers: meta.headers });
  };

  window.RE_SAVE = async function (blob, fname) {
    let d = null;
    try { d = window.claude && await window.claude.use("downloads"); } catch {}
    if (d) { await d.save({ filename: fname, data: blob }); return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = fname;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
})();
