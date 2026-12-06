/* RaqamEtika – interfeys tillari (o‘zbek, rus, ingliz).
   Kalit – o‘zbekcha matn; DICT[kalit] = [ruscha, inglizcha]. {0}, {1} … – o‘rinbosarlar. */
"use strict";
const LANGS = { uz: "O‘zbekcha", ru: "Русский", en: "English" };
let LANG = (() => {
  const q = new URLSearchParams(location.search).get("lang");
  const s = q || localStorage.getItem("re_lang") || (navigator.language || "uz").slice(0, 2);
  return LANGS[s] ? s : "uz";
})();
document.documentElement.lang = LANG;
window.__missing = new Set();

function setLang(l) {
  if (!LANGS[l]) return;
  LANG = l; localStorage.setItem("re_lang", l); document.documentElement.lang = l;
}
function t(s, ...a) {
  let r = s;
  if (LANG !== "uz") {
    const e = DICT[s];
    if (e) r = e[LANG === "ru" ? 0 : 1];
    else window.__missing.add(s);
  }
  return a.length ? r.replace(/\{(\d+)\}/g, (m, i) => (a[+i] !== undefined ? a[+i] : m)) : r;
}
function fmtNum(v, d = 2) {
  if (v == null || Number.isNaN(+v)) return "—";
  const s = Number(v).toFixed(d);
  return LANG === "en" ? s : s.replace(".", ",");
}
window.t = t; window.fmtNum = fmtNum;

const DICT = {};
