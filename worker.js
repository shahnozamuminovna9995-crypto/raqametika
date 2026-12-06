/* RaqamEtika – Python ishchi oqimi (Web Worker): asl Python kodi shu yerda ishlaydi,
   interfeys esa to‘xtamasdan javob beradi. */
const here = p => new URL(p, self.location.href).href;
let api = null;
const sync = (py, fill) => new Promise(r => { try { py.FS.syncfs(fill, () => r()); } catch { r(); } });

const ready = (async () => {
  const stdlib = await new Promise(r => { self.addEventListener("message", function f(e) { if (e.data && e.data.init) { self.removeEventListener("message", f); r(e.data.stdlib); } }); });
  const { loadPyodide } = await import(here("pyodide.mjs"));
  const [py, files] = await Promise.all([
    loadPyodide({ indexURL: here("./"), stdLibURL: stdlib }),
    fetch(here("pybundle.json")).then(r => r.json())
  ]);
  self.postMessage({ progress: 1 });
  py.FS.mkdirTree("/data");
  try { py.FS.mount(py.FS.filesystems.IDBFS, {}, "/data"); await sync(py, true); } catch (e) { console.warn("IDBFS", e); }
  for (const [p, b64] of Object.entries(files)) {
    const full = "/home/pyodide/re/" + p;
    py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
    const bin = atob(b64), u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    py.FS.writeFile(full, u8);
  }
  self.postMessage({ progress: 2 });
  await py.runPythonAsync(`
import os, sys
sys.path.insert(0, "/home/pyodide/re")
os.environ["RAQAMETIKA_DATA"] = "/data"
os.environ["RAQAMETIKA_BROWSER"] = "1"
import bridge
`);
  await sync(py, false);
  api = { py, handle: py.pyimport("bridge").handle };
  self.postMessage({ ready: true });
})().catch(e => self.postMessage({ error: String(e && e.message || e) }));

let chain = Promise.resolve();
self.addEventListener("message", e => {
  const m = e.data;
  if (!m || m.init || m.id === undefined) return;
  chain = chain.then(async () => {
    try {
      await ready;
      if (!api) throw new Error("Python ishga tushmadi");
      const res = await api.handle(m.method, m.path, JSON.stringify(m.headers), m.body, m.fname, m.fbytes);
      const [meta, out] = res.toJs();
      res.destroy();
      if (m.method !== "GET") await sync(api.py, false);
      const buf = out.buffer.slice(out.byteOffset, out.byteOffset + out.byteLength);
      self.postMessage({ id: m.id, meta, buf }, [buf]);
    } catch (err) {
      self.postMessage({ id: m.id, error: String(err && err.message || err) });
    }
  });
});
