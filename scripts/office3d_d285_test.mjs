// node scripts/office3d_d285_test.mjs — D-285: kaynak denetimi satirlari. Ag ve paket yok.
let passed = 0, failed = 0;
const check = (label, value) => { console.log(value ? "[OK]" : "[FAIL]", label); value ? passed++ : failed++; };
class Element {
  children = []; dataset = {}; style = {}; value = ""; listeners = {}; hidden = false; disabled = false;
  set textContent(value) { this.text = value; this.children = []; }
  get textContent() { return this.text || ""; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(key, value) { this[key] = value; }
  addEventListener(key, callback) { this.listeners[key] = callback; }
  dispatchEvent(event) { this.listeners[event.type]?.(event); }
  querySelector() { return null; }
  remove() {}
}
globalThis.document = Object.assign(new Element(), { body: new Element(), head: new Element(), createElement: () => new Element(), getElementById: () => null });
globalThis.CustomEvent = class { constructor(type, { detail }) { this.type = type; this.detail = detail; } };
globalThis.setInterval = () => {};
globalThis.window = { confirm: () => true, prompt: () => null };
const { syncBoard, selectTask, ui, pair } = await import("../office3d/office3d_console.js");
const hex = c => c.repeat(64), flush = async () => { for (let i = 0; i < 12; i++) await new Promise(r => setImmediate(r)); };
const reply = body => ({ status: 200, json: async () => body });
const NOT = "Yalnız KANIT satırları denetlenir; alıntının aynı olması sonucun doğru olduğunu göstermez.";
let kanit, kart;
globalThis.fetch = async (url, init) => {
  if (url.endsWith("/pair")) return reply({ session: "fixture" });
  if (url.endsWith("/intents")) return reply({ kinds: [] });
  const body = JSON.parse(init.body);
  if (body.review) return reply({ durum: "yok" });
  return reply(body.detail ? { summary: "ozet", detail_nonce: "n", summary_sha256: hex("d"), ...(kanit === undefined ? {} : { kanit }) } : kart);
};
await pair("fixture");
let no = 0;
const ac = async (k, id = "GEN-" + ++no) => {
  kanit = k;
  kart = { card: { task_id: id, state: "WAITING_DECISION", verification: "operator_review", source_sha: "a".repeat(40), session_id: "devin-" + "3".repeat(32),
    files: [], server: "genel-serit-v1", files_changed: 0, summary_sha256: hex("d") }, journal_id: hex("b"), event_seq: 2, event_sha256: hex("c") };
  const row = ["WAITING_DECISION", id, "D-209", "BUILDER", "OK"];
  syncBoard({ valid: [row], waiting: [], conflicts: new Set() }); selectTask(null); selectTask(row); await flush();
  const lines = ui.pilot.textContent.split("\n"), i = lines.findIndex(l => l.startsWith("Kaynak denetimi  "));
  return { i, durum: i < 0 ? "" : lines[i].slice(17), blok: i < 0 ? [] : lines.slice(i + 1, lines.indexOf(NOT)), not: lines.includes(NOT),
    dugme: ui.pilot.children.filter(b => !b.hidden).map(b => b.textContent).join(), metin: lines.join("\n") };
};
const DUGME = "Kabul,Ret,İncelet (en çok 1 ACU)", hepsi = [];
const bak = async (label, k, durum, blok = []) => {
  const e = await ac(k); hepsi.push(e);
  check(label, e.durum === durum && e.blok.join("|") === blok.join("|") && e.not && e.dugme === DUGME);
};
await bak("E1 tam eslesme", { durum: "denetlendi", toplam: 6, eslesen: 6, hatali: [] }, "6/6 alıntı kaynakla aynı");
await bak("E2 kismi eslesme nedeniyle", { durum: "denetlendi", toplam: 2, eslesen: 1, hatali: [{ sira: 2, neden: "alinti_farkli" }] },
  "1/2 alıntı kaynakla aynı", ["  2. KANIT satırı: alıntı kaynakla aynı değil"]);
await bak("E3 kanit yok", { durum: "kanit_yok", toplam: 0, eslesen: 0, hatali: [] }, "yapılamadı: sonuçta kaynak satırı yok");
await bak("E4a okunamadi", { durum: "okunamadi", toplam: 0, eslesen: 0, hatali: [] }, "yapılamadı: kaynak okunamadı");
await bak("E4b kaynak surum yok", { durum: "kaynak_yok", toplam: 0, eslesen: 0, hatali: [] }, "yapılamadı: kaynak sürüm bu bilgisayarda yok; Ofis'i kapatıp yeniden açın");
await bak("E4c sinir asildi", { durum: "sinir_asildi", toplam: 0, eslesen: 0, hatali: [] }, "yapılmadı: kaynak satırı ya da dosya boyutu sınırı aşıldı");
const D = (toplam, eslesen, hatali = []) => ({ durum: "denetlendi", toplam, eslesen, hatali });
const kotu = [undefined, null, {}, [], "denetlendi", { durum: "bilinmeyen" }, { durum: "toString" }, { durum: 5 }, D(1, 2), D(-1, -1), D(1, -1), D(1, -1, [{ sira: 1, neden: "yol" }, { sira: 2, neden: "yol" }]), D(0, 0), D(2, 1),
  D("1", "1"), D(1.5, 1.5), { durum: "denetlendi", toplam: 1, eslesen: 1 , hatali: [{ sira: 1, neden: "yol" }] }, D(2, 1, [{ sira: 2, neden: "<b>x" }]),
  D(2, 1, [{ sira: 2, neden: "constructor" }]), D(2, 1, [null]), D(2, 1, [{ sira: "2", neden: "yol" }]),
  D(2, 1, [{ sira: 0, neden: "yol" }]), D(2, 1, [{ sira: 3, neden: "yol" }]), D(3, 1, [{ sira: 2, neden: "yol" }, { sira: 2, neden: "yol" }]),
  { durum: "denetlendi", toplam: 3, eslesen: 3 }, D(3, 3, "x"), D(3, 3, null), D(3, 3, {}), D(3, 3, 0), D(3, 3, { length: 0 }), D(41, 41)];
for (const [i, k] of kotu.entries()) await bak("E5." + (i + 1) + " bozuk alan basari gibi gorunmez", k, "denetlenmedi");
check("E6 hicbir durum dogru/gecti/basarili/onay demez", hepsi.every(e => !/(^|[^\p{L}])(doğru|geçti|başarılı|onay)([^\p{L}]|$)/iu.test([e.durum, ...e.blok].join("\n"))));
check("E7 inceleme kartinda denetim satiri yok", (await ac(D(1, 1), "GEN-R-01")).i === -1);
const sor = async (k, i, id) => {
  const sorular = [];
  await ac(k, id);
  window.confirm = m => { sorular.push(m); return false; };
  ui.pilot.children[i].listeners.click(); await flush();
  return sorular.length === 1 ? sorular[0] : "";
};
const UYARI = "DİKKAT: kaynak denetimi tam değil.", KISMI = D(2, 1, [{ sira: 2, neden: "alinti_farkli" }]);
let m = await sor(D(2, 2), 0);
check("E8 tam eslesmede onay penceresi sayiyi yazar, uyari yok", m.includes("Kaynak denetimi: 2/2 alıntı kaynakla aynı") && !m.includes("DİKKAT"));
m = await sor(KISMI, 0);
check("E9 kismi eslesmede Kabul penceresi uyarir", m.includes("Kaynak denetimi: 1/2 alıntı kaynakla aynı") && m.includes(UYARI));
for (const [i, k] of [undefined, D(3, 3, "x"), { durum: "kanit_yok" }, { durum: "okunamadi" }].entries())
  check("E10." + (i + 1) + " yapilamayan denetimde Kabul penceresi uyarir", (await sor(k, 0)).includes(UYARI));
m = await sor(KISMI, 1);
check("E11 Ret penceresi sayiyi yazar, uyari yok", m.includes("Kaynak denetimi: 1/2") && !m.includes("DİKKAT"));
m = await sor(D(1, 1), 0, "GEN-R-02");
check("E12 inceleme kartinda denetim metni yok", m.includes("Karar: ACCEPTED") && !m.includes("Kaynak denetimi"));
console.log(`d285 ${failed ? "FAIL" : "PASS"} ${passed}/${passed + failed}`);
if (failed) process.exit(1);
