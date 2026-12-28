# Bagimsiz inceleme
builder_model: devin
reviewer_model: deepseek-v4.1-flash-free

INCELENDI_SHA: fd8f4a1c4798907484d0bb0f67a5198005f01c55

YUKSEK: 0 ORTA: 1 DUSUK: 5


## PARCA 1/1
YOLLAR: ["scripts/office_verifier_d908.ps1", "scripts/review_runner.py", "superagent/03_briefs/D-908_BRIEF.md", "superagent/03_briefs/D-908_allowlist.json"]
PARCA_SAYIM: yuksek=0 orta=1 dusuk=5

# D-908 Bağımsız Güvenlik İncelemesi — Parça 1/1

## Gerçek Durum (kanıta bağlı)

İnceleme yalnız bu parçadaki 4 yol üzerinde yapıldı: `scripts/office_verifier_d908.ps1`, `scripts/review_runner.py`, `superagent/03_briefs/D-908_BRIEF.md`, `superagent/03_briefs/D-908_allowlist.json`. Kapanış yolları (`D-908_REPORT.md`, `D-908.json`) modele gönderilmedi, incelenmedi. İncelenen SHA: `fd8f4a1c4798907484d0bb0f67a5198005f01c55`, base/merge-base: `96d9fd2f77abab70191c34918d434b0bbcace254`. **Kod çalıştırılmadı**; tüm davranış çıkarımları diff ve dosya indeksinden okumaya dayanır ve `UNVERIFIED (koşulmadı)` olarak işaretlendi. `scripts/review_runner.py`'nin yalnız diff'i, ilk 40 satırlık import bloğu ve ilk 160 imza indeksi görüldü; dosyanın tamamı görülmedi.

Diff'in fiili değişikliği iki noktadadır:
- `scripts/review_runner.py`: `DropAuthRedirect` (95-104), `GITHUB_API` sabiti, `api_json`/`api_bytes` imzasına `root` parametresi (113-127) ve `self_test` içinde V13c (1577-1595). Artifact digest/provenance kontrolleri (`reusable_artifact`, 153-182), `trusted_review_run`, `find_reusable` **değişmemiştir** (diff'te yok; indeks satır 153, 184 bağlamda sabit).
- `scripts/office_verifier_d908.ps1`: yeni dosya, D-139 şablon kopyası (girdide `VERIFIER_SABLON_ESITLIK byte_equal=true`; bağımsız olarak yeniden hesaplanmadı → `UNVERIFIED`).

Fix'in kendisi okumayla doğru görünüyor (`UNVERIFIED (koşulmadı)`): `DropAuthRedirect.redirect_request` (95-104) hedef `(scheme, netloc)` farklıysa `new.remove_header("Authorization")` yapar; `a.scheme=="https"` iken `b.scheme!="https"` ise `ReviewError` atar; `api_json/api_bytes` bunu `build_opener(DropAuthRedirect)` ile kullanır (varsayılan `HTTPRedirectHandler` alt sınıfla değiştirilir, diğer varsayılan handler'lar korunur); `GITHUB_API` eski URL ile birebir aynı (`https://api.github.com/`). Self-test V13c (1577-1595) başka porta yönlenen `/zip` ve `/js` için token'ın düşmesini, aynı host içi `/yerel→/son` için korunmasını ve https→http düşüşünün reddini ölçer; hedef sunucu (`/blob`, `/json`) Authorization gelirse 401 döndürerek sızıntıyı test içinde patlatır. Token'ın taşınmaması gereken durumlar için `remove_header` anahtarının `Authorization` ile eşleşmesi `Request.add_header`'ın `key.capitalize()` davranışına dayanır (CPython 3.x).

### A) Tehdit listesi

| Tehdit | Yüzey dosya:satır | Mevcut önlem | Kalan risk |
|---|---|---|---|
| GitHub token'ının yönlendirme ile başka sunucuya sızması (asıl düzeltme) | `scripts/review_runner.py:95-104`, `113-127`, `1577-1595` | Netloc/scheme farkında Authorization silinir; https düşüşü reddedilir; V13c testi | Yalnız `api_json`/`api_bytes` kapsanıyor. Modülün diff dışındaki kısmında ve `scripts/github_app_check.py`'de (`D-908_BRIEF.md:23` beyanı) başka token taşıyan `urlopen` çağrısı olup olmadığı bu parçadan doğrulanamaz → `UNVERIFIED` |
| Kapının test girdisini PR'ın kendisinin yazması (fail-open) | `scripts/office_verifier_d908.ps1:65-85`, `D-908_allowlist.json:29-32` | `journal_sha_unchanged` zorunlu; test modülü yoksa `MISSING` FAIL; boş çıktı+exit 0 artık FAIL (75-84) | `tests` listesi allowlist'ten gelir; `"tests": []` durumunda hiçbir self-test koşmadan PASS üretilebilir (bkz. O-1). Şablon mirası |
| Frozen/limit girdilerinin PR'dan gelmesi | `D-908_allowlist.json:3-28`, `scripts/office_verifier_d908.ps1:28-50` | Değişen yollar `ci_gate.py --frozen-only` ile ölçülür; `FROZEN_VIOLATIONS` satırı yoksa/sıfırdan farklıysa FAIL (fail-closed) | `unfrozen` ve `limits` metinlerini builder yazar; `scripts/review_runner.py` (güvenilir koşucunun kendisi) `unfrozen` içinde (satır 4). Ayrıca verifier `python scripts/ci_gate.py` ile PR çalışma ağacındaki kopyayı çağırır (satır 43-45); CI'ın güvenilir checkout kullanıp kullanmadığı `UNVERIFIED`. Bu PR'da `ci_gate.py` ne diff'te ne `unfrozen`'da |
| Donmuş dosyaların görünmeden değişmesi | `scripts/office_verifier_d908.ps1:38-50` | `--no-renames` tabanlı frozen ölçümü, harf duyarlı olduğu beyanı (satır 3-4) | `DECISION_LOG.md` `unfrozen`'da (kapanış yolu); bu diff'te değişmemiş. Frozen listesi `* (unfrozen dışındaki tüm yollar)` dışında ikinci bir sabit korunan desen göstermiyor → `UNVERIFIED` |
| Kayıt bütünlüğü (verify.jsonl) | `scripts/office_verifier_d908.ps1:88-115` | FAIL her zaman append; PASS yalnız son kayıt aynı kararın PASS'ı değilse eklenir; journal SHA'sı test öncesi/sonrası karşılaştırılır | Yerel koşu `verifier_actor=rubi-verifier` kaydı üretir; PR'a giren PASS'ın `github-actions` olması kuralı bu parçada değil (`UNVERIFIED`) |
| İnceleme akışının kendi kendini kilitlemesi (süreç) | `D-908_BRIEF.md:21-22` | Beyan edilmiş: PR'ı eski runner inceler; aynı PR'ın ikinci incelemesi eski sürümde durur | Bu, düzeltmenin merge öncesi ikinci kez doğrulanmasını engeller; kod güvenliği değil süreç riski |
| Workflow/tedarik zinciri | — | Bu parçada `.github/**` dosyası yok | Kapsam dışı; `UNVERIFIED` |

### B) Bulgular

**O-1 — ORTA — `scripts/office_verifier_d908.ps1:65-85` + `superagent/03_briefs/D-908_allowlist.json:29-32`**
Senaryo: `allowlist.tests` boş bırakılır (veya yalnız `journal_sha_unchanged` kalır). `foreach($t in @($al.tests))` hiç dönmez; `limits` (28-34) ve `frozen` (38-50) ölçümleri geçtiği sürece `journal_sha_unchanged` (88-89) iki eşit geçerli SHA ile PASS olur ve `-DryRun` exit 0 verir. Yani verifier, hiçbir davranış testi koşmadan PASS üretir (fail-open). Bu davranışın D-139 şablonundan aynen geldiği girdideki `VERIFIER_SABLON_ESITLIK byte_equal=true` bilgisine dayanır (`UNVERIFIED`, şablon ayrıca okunmadı); `ci_gate.py`'nin allowlist `tests` alanında zorunlu test seti dayatıp dayatmadığı bu parçadan görülmüyor (`UNVERIFIED`). Bu PR'ın kendi allowlist'i boş değil (`incident_log`, `journal_sha_unchanged`), yani bu PR bu yoldan atlamıyor.
Önerilen düzeltme: verifier'da sabit bir asgari test seti (örn. `incident_log` + `journal_sha_unchanged` zorunlu) ya da `ci_gate.py` tarafında `tests` alanı için şema/zorunluluk kontrolü; şablon değişikliği gerekiyorsa D-kararı ile.

**D-1 — DÜŞÜK — `scripts/office_verifier_d908.ps1:17-19`**
`$td.StartsWith($rp, OrdinalIgnoreCase)` içerme kontrolü harf duyarsız. Linux gibi harf duyarlı dosya sisteminde `/repo/` ile `/Repo/` farklı dizinlerdir; `repo/` önekiyle başlayan kardeş bir dizin `-TestDir` olarak kabul edilir ve `verify.jsonl`/`allowlist.json` repo dışına yazılabilir/okunabilir (`UNVERIFIED (koşulmadı)`). Etki sınırlıdır: `-TestDir` yerel/operatör argümanıdır, CI girdisi değildir.
Önerilen düzeltme: platforma göre `Ordinal` karşılaştırma (veya her iki biçimi de ayırıp yalnız eşleşen ayırıcıyı kabul etme) + sembolik bağlantı gerçek yol doğrulaması.

**D-2 — DÜŞÜK — `scripts/office_verifier_d908.ps1:12`, `28-34`, `20`**
Test modunda (`-TestDir`) allowlist `$td`'den okunur ama `limits` anahtarları `Set-Location $root` sonrası repo köküne göre çözülür. Yani fixture dizinindeki dosyaların satır limitleri ölçülemez; test modu, gerçek repo dosyalarını ölçer (`UNVERIFIED (koşulmadı)`). Güvenlik atlaması değil, ölçüm doğruluğu sorunudur.
Önerilen düzeltme: TestDir modunda limit yollarını `$td`'ye göre çöz veya bu davranışı açıkça belgeleyip fixture testlerini buna göre kur.

**D-3 — DÜŞÜK — `scripts/review_runner.py` self_test sonu (`total = 87`, diff'te bağlam satırı)**
V13c yeni bir test ekliyor (1577-1595), ancak `total = 87` satırı diff'te değişmeden kalmış görünüyor. Toplam sayaç güncellenmediyse çıktı `(N/87)` yanlış olur. Hüküm `failures` listesine bağlı basıldığı için hatalı sayaç FAIL'i PASS'e çevirmez (`UNVERIFIED`: taban sürümdeki test sayısı görülmedi).
Önerilen düzeltme: sayacı gerçek test sayısına güncelle veya dinamik hesapla.

**D-4 — DÜŞÜK — `scripts/review_runner.py:113`, `121`**
`api_json`/`api_bytes` üretim yardımcılarına `root=GITHUB_API` test kancası eklendi. Bugün yalnız `self_test` varsayılan dışı `root` geçiriyor (indekste başka çağıran görünmüyor; tam dosya `UNVERIFIED`). İleride bir çağıran `root`'a dış girdi geçirirse token başka sunucuya gidebilir; `DropAuthRedirect` yalnız yönlendirmeyi korur, ilk isteği korumaz.
Önerilen düzeltme: `root` parametresini testte monkeypatch ile vermek ya da `root`'u yalnız `https` + izinli host listesiyle sınırlamak.

**D-5 — DÜŞÜK — `superagent/03_briefs/D-908_BRIEF.md:23`**
Beyan edilen kapsam dışı boşluk: `scripts/github_app_check.py` aynı deseni taşıyor ve bu PR'da düzeltilmiyor; telafi edici bir önlem (ör. token'ın yalnız `api.github.com`'a gönderilmesi, ayrı iş takibi) metinde yok. Beyanın doğruluğu dosya görülmediği için `UNVERIFIED`.
Önerilen düzeltme: boşluğu takip kararına (D-281) açık referansla bağlamak ya da bu PR'da aynı `DropAuthRedirect`'i o dosyaya da uygulamak.

### C) Sonuç

Bu parçada token sızıntısını kapatan düzeltme (`DropAuthRedirect` + V13c) okumayla doğru ve diff sadece beyan edilen kapsamda (`unfreeze_scope` ile uyumlu); kapı atlatma, donmuş dosya ihlali veya kayıt sahteciliği içeren bir değişiklik yok. Buna karşılık `tests` listesinin allowlist'ten gelmesi şablon kaynaklı bir fail-open noktası olarak duruyor; kalan dört düşük bulgu ölçüm/test doğruluğu ve test kancası hijyeniyle ilgili. Kod çalıştırılmadı; davranış iddiaları `UNVERIFIED (koşulmadı)`.

İnceinine alınan tam SHA: `fd8f4a1c4798907484d0bb0f67a5198005f01c55` (base `96d9fd2f77abab70191c34918d434b0bbcace254`). Merge tavsiyesi: YÜKSEK bulgu yok; O-1 için ya bu PR'da asgari test seti zorunluluğu eklenmesi ya da D-139 şablonuna ayrı kararla işlenmesi koşuluyla merge edilebilir. O-1 kapatılmadan merge edilirse, allowlist `tests` alanının boş bırakılamayacağı mekanik olarak güvence altında değildir.

--- RUNNER_KANIT_DETERMINISTIK ---
PR kodu runner tarafindan calistirilmadi; asagidaki komutlar yalniz git nesne/diff denetimidir.
git diff --stat 96d9fd2f77abab70191c34918d434b0bbcace254...fd8f4a1c4798907484d0bb0f67a5198005f01c55 -> exit 0
git diff --check 96d9fd2f77abab70191c34918d434b0bbcace254...fd8f4a1c4798907484d0bb0f67a5198005f01c55 -> exit 0
git merge-base --is-ancestor 96d9fd2f77abab70191c34918d434b0bbcace254 fd8f4a1c4798907484d0bb0f67a5198005f01c55 -> exit 0
