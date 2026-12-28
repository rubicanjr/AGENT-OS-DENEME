# Bagimsiz inceleme
builder_model: devin
reviewer_model: deepseek-v4.1-flash-free

INCELENDI_SHA: e3cdcbbfee8acaa1c5c3d5a8e990b93dd544c815

YUKSEK: 0 ORTA: 3 DUSUK: 5


## PARCA 1/1
YOLLAR: ["scripts/github_app_check.py", "scripts/office_verifier_d909.ps1", "superagent/03_briefs/D-909_BRIEF.md", "superagent/03_briefs/D-909_allowlist.json"]
PARCA_SAYIM: yuksek=0 orta=3 dusuk=5

# Gercek Durum (kanita bagli)

Inceleme yalniz 1. parcadaki yollari kapsar: `scripts/github_app_check.py`, `scripts/office_verifier_d909.ps1`, `superagent/03_briefs/D-909_BRIEF.md`, `superagent/03_briefs/D-909_allowlist.json`. Incelenen SHA: `e3cdcbbfee8acaa1c5c3d5a8e990b93dd544c815` (base `96d9fd2f77abab70191c34918d434b0bbcace254`). Kod CALISTIRILMADI; asagidaki davranis iddialari yalniz yama/HEAD metni okunarak cikarilmistir, bu yuzden kosum gerektiren her davranis `UNVERIFIED (kosulmadi)` isaretlidir. Bu parcada `scripts/ci_gate.py`, workflow dosyalari, `tools/role_gate.py`, `tools/incident_log.py`, `D-909_REPORT.md`, `D-909.json` ve (kapanis kaydi olarak harita disi birakilan) `D-909-verify.jsonl` yoktur; onlara dayanan her yargi `UNVERIFIED (görülmedi)` olarak isaretlenmistir. Parca 1'de guvenlik acisindan geriye giden bir degisiklik (gevsetilmis kontrol, yeni yetki, yeni sizinti yuzeyi) bulunmadi; degisiklikler `github_app_check.py` icinde fail-closed yonunde.

Parcadaki fiili degisiklik ozeti:
- `NoRedirect` (`github_app_check.py:35-39`) her 3xx'te `HTTPError` firlatir; `Api` opner'i `ProxyHandler({})` + `NoRedirect` ile kurulur (`:43-47`), ortam vekili ve yonlendirme izlenmez.
- `Api.HOST` sabitlendi, `host` parametresi kaldirildi (`:41-45`); yol `PATH_RE` + `"//"`/`".."` reddiyle dogrulanir (`:8, :50-51`); hata metninde sorgu atilir, yalniz yontem/yol/HTTP kodu veya istisna tipi yazilir (`:60-62`).
- `written()` (`:113-118`) 2xx yanitinda `id` (int, >0), `conclusion` ve `head_sha` eslesmesini zorunlu kilar; `patch_all` (`:121-129`) ve `write_check` POST yolu (`:131 vd.`) bunu kullanir.
- `redirect_tests` (`:186 vd.`) A20-A27: iki yerel HTTP sunucusu ile gercek `Api`/`main()` uctan uca kosar; yontem x 5 kod, Location'siz 302, 17 gecersiz yol, baslik/govde aktarimi, vekil yoksayma, `main()` alti adimda 302 ve 18 bozuk yazma yaniti olculur.
- `office_verifier_d909.ps1` D-139 sablonu (harness `VERIFIER_SABLON_ESITLIK` byte_equal=true, sha256 `c1bcade7...`; sablon dosyasi bu parcada yok, esitlik harness beyanidir).
- `D-909_BRIEF.md` tehdit/karar tablosu ve `[CAPABILITY_GAP: review_provenance]` beyani (`:29-31`) mevcut; "30 `[OK]`" iddiasi sayimla tutarli (self_test 20 test + redirect_tests 10 test = 30; `A02` iki kez, `A20`/`A22` iki ayri t).

## A) Tehdit listesi

| Tehdit | Yuzey (dosya:satir) | Mevcut onlem | Kalan risk |
|---|---|---|---|
| Yonlendirme ile JWT/kurulum tokeninin baska adrese gitmesi, POST'un GET'e donmesi | `scripts/github_app_check.py:35-39`, `:46`, `:53-56` | `NoRedirect.redirect_request` `HTTPError` firlatir; opner varsayilan `HTTPRedirectHandler`'i atlar; A20/A20b/A22/A27b | Yok (kod okumasi; kosum `UNVERIFIED (kosulmadi)`; Python <3.11'de 308 icin handler yok ama yonlendirme de izlenmez, hata olusur) |
| Ortam vekili (`HTTP_PROXY` vb.) uzerinden token sizmasi | `:46`, `:52` | `ProxyHandler({})`; A26 | Yok (`UNVERIFIED (kosulmadi)`) |
| Path'ten host degistirme / URL karistirma (`//x`, `@`, `\`, `%2f`, satir sonu, mutlak URL) | `:8`, `:50-52` | `PATH_RE.fullmatch` + `"//" in path` + `".." in path`; A23 (17 vaka) | `Api.HOST` sinif degiskeni olarak atanabilir kalir (bkz. D-3) |
| Hata metniyle sorgu/anahtar sizmasi | `:60-62`, `:155-158` (`main`), A27b | Sorgu `split("?")[0]` ile atilir; yalniz tip/kod yazilir; `str(e)[:200]` | Yok |
| Bos/yanlis 2xx yanitinin check yazimi sayilmasi | `:113-118`, `:121-129`, `:131 vd.` | `written()` + A27c (9 bozuk govde x POST/PATCH) | `name`/`app.id` denetlenmez (beyan edilmis, BRIEF:38; D-2) |
| Kapinin girdilerini PR'in yazmasi (allowlist: `limits`, `tests`, `unfrozen`) | `D-909_allowlist.json:3-32`; `office_verifier_d909.ps1:28-34`, `:65-85` | `ci_gate.py --frozen-only` (bu parcada yok) + `al.decision` capraz kontrolu | O-2, O-3; allowlist sema dogrulamasi `UNVERIFIED (görülmedi)` |
| Verifier'in olcmeden yesil vermesi (fail-open, SKIP, hata yutma) | `office_verifier_d909.ps1:28-34`, `:45-50`, `:55-61`, `:65-85`, `:108-115` | Frozen exit/violN ayrimi, journal sentinel (MISSING/NOT_A_FILE/UNREADABLE -> FAIL), selftest `exit0+output`, FAIL'de `exit 1` | `limits`/`tests` anahtari yoksa dongu sessizce bos gecer (O-2) |
| Kayit butunlugu (verify/PASS kaydi, review artefakti, DECISION_LOG) | `ps1:101-115`; `allowlist.json:8-12, 14-17`; sozlesme `check_record`/`check_review` | `ci_gate.py` mekanik denetimi (bu parcada yok); sablon geregi review artefaktlari unfrozen'da | DECISION_LOG kapsami yalniz duz metin; `UNVERIFIED (görülmedi)` (O-3) |
| Test modu / TestDir ile repo disina yazma | `ps1:15-20`, `:53-54`, `:115` | Repo-ici onek kontrolu, TestDir modunda gate kosulmaz | Windows'ta olmayan dosya sistemlerinde harf duyarsiz onek (D-1) |
| Verifier'in kendi ciktisi (`D-909-verify.jsonl`) ile allowlist uyumu | `allowlist.json:3-13`; `ps1:13` | `ci_gate` kapanis yollari istisnasi (bu parcada yok) | D-5, `UNVERIFIED (görülmedi)` |

## B) Bulgular

**O-1 — ORTA — D-909 verifier, PR'in guvenlik kabul kriterini olcmuyor**
Dosya:satir: `superagent/03_briefs/D-909_allowlist.json:29-32`, `superagent/03_briefs/D-909_BRIEF.md:19`.
Senaryo: BRIEF kabulu `github_app_check.py --self-test` exit 0 (30 `[OK]`) diyor; ancak verifier yalniz `$al.tests` listesindeki modulleri kosar (`ps1:65-85`) ve liste `["incident_log", "journal_sha_unchanged"]`. `github_app_check` listede yok; dolayisiyla bu PR'in getirdigi A20-A27 yonlendirme/vekil/beyaz liste/yazim dogrulama testleri D-909 verifier kaydinda hic olculmez. `tests` listesi PR'in kendi dosyasindan geldigi icin bu, "kapinin girdisini PR yazar" yuzeyiyle birlesir. `incident_log` modulunun varligi ve `--self-test` cikti uretmesi bu parcadan gorulmuyor: `UNVERIFIED (görülmedi)`. A20-A27'nin baska bir CI workflow'unda kosuldugu bu parcadan gorulmuyor: `UNVERIFIED (kosulmadi/görülmedi)`.
Onerilen duzeltme: `tests` listesine `"github_app_check"` ekleyin (veya verifier'da bu betik icin adlandirilmis, atlanamayan bir adim tanimlayin); kabul kriterindeki "30 `[OK]`" sayisini verifier ciktisinda da dogrulayin.

**O-2 — ORTA — Verifier'da `limits`/`tests` anahtari eksikse olcum sessizce bos gecer (fail-open)**
Dosya:satir: `scripts/office_verifier_d909.ps1:28-34` (limitler), `:65-85` (testler), `:22-23` (yalniz `decision` kontrolu).
Senaryo: `$al.limits` yoksa/bossa `$al.limits.PSObject.Properties` uzerindeki `foreach` sifir kez doner ve hicbir `AddChk` cagrilmaz; `$al.tests` bossa test dongusu de sifir kez doner. `$checks` yalniz `frozen_src_m` + `journal_sha_unchanged` ile dolar ve `$verdict='PASS'` olur. Ayni sekilde `limits` anahtarlari PR tarafindan secildigi icin var olan ama kucuk baska dosyalara isaret eden anahtarlar da denetimi bosaltabilir. Allowlist bu PR'in kendi dosyasi oldugundan, `ci_gate.py` allowlist semasini/limitlerin dusurulemedigini denetlemiyorsa "olcmeden yesil" mumkundur; `ci_gate.py` bu parcada yok: `UNVERIFIED (görülmedi)`. Davranis okumadan cikarildi: `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: `if(-not $al.limits -or @($al.limits.PSObject.Properties).Count -eq 0){ AddChk 'limits' 'present' 'MISSING' $false }`, ayni sekilde `tests` icin zorunlu `Count -ge 1` ve `decision_id`; limit anahtarlarinin yol normalizasyonu (`..`, mutlak yol) reddi.

**O-3 — ORTA — DECISION_LOG.md kapsami yalniz duz metin; kayit butunlugu mekanik denetime bagli**
Dosya:satir: `superagent/03_briefs/D-909_allowlist.json:12`, `:16`; review artefaktlari `:9-11`.
Senaryo: `unfrozen` `superagent/00_charter/DECISION_LOG.md`'yi iceriyor, kapsam "yalniz D-909 kapanis satiri eklenir" olarak yalniz `unfreeze_scope` metninde beyan edilmis. Bu parcada gorulen hicbir mekanizma bu kapsami olcmuyor; `ci_gate.py` fark kapsamasi (eklenen satirlarin yalniz D-909 kapanis satiri oldugu) uygulamiyorsa PR eski karar satirlarini degistirebilir/silebilir — bu durumda bulgu YUKSEK ("kayit sahteciligi") olur. `ci_gate.py` bu parcada yok: `UNVERIFIED (görülmedi)`. Review artefaktlarinin (`D-909_INDEPENDENT_REVIEW.md`, `D-909-review.json`) unfrozen'da olmasi sablon geregidir ve tek basina bulgu sayilmadi; sozlesme `check_review` bu iki dosyayi yalniz yapisal olarak (defter, oturum URL deseni, ozet, verdict eslesmesi) dogrular, incelemeyi kimin urettigini kanitlamaz.
Onerilen duzeltme: `ci_gate.py`'de DECISION_LOG icin satir ekleme disi farki (veya en azindan degisiklik bayt araligini) reddeden mekanik kontrol oldugunu kanitlayan dosya:satir gosterin; yoksa allowlist'te `DECISION_LOG.md` kapsamini bu PR icin kaldirin/zorunlu kapanis adimina birakin.

**D-1 — DUSUK — TestDir icerme kontrolu harf duyarsiz**
Dosya:satir: `scripts/office_verifier_d909.ps1:15-20` (`OrdinalIgnoreCase` `:18`).
Senaryo: Linux gibi harf duyarli dosya sisteminde `$root=/w/repo` iken `-TestDir /w/REPO/x` onek kontrolunu gecer; TestDir modu `verify.jsonl`'u bu dizine yazar ve `allowlist.json`/`office_events.jsonl`'u buradan okur (`:19`, `:53-54`). Gate kosulmadigi ve yazim yalniz TestDir altina oldugu icin etki sinirli; yine de yol niyeti yanlis olculur. Davranis `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Windows disinda `Ordinal`, Windows'ta `OrdinalIgnoreCase` karsilastirma; ayrica `$td` icin `..`/sembolik baglanti cozumlemesi sonrasi karsilastirma.

**D-2 — DUSUK — `written()` yanitta `name`/`app.id` dogrulamaz**
Dosya:satir: `scripts/github_app_check.py:113-118`; beyan `D-909_BRIEF.md:38`.
Senaryo: POST/PATCH 2xx govdesinde `id`/`conclusion`/`head_sha` eslesirken `name` farkli ya da `app.id` yanlis olabilir; `write_check` bunu basari sayar. Beyan edilmis ("KISMEN"), TLS sabit host nedeniyle saldiri yuzeyi dar. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: `name == CHECK_NAME` ve `app.id == sorted app_id` esitligini de `written` cagrilarinda zorunlu kilin (patch/POST icin `app_id` parametresi gecirin).

**D-3 — DUSUK — `Api.HOST` yazilabilir sinif degiskeni; "sunucu sabit" degismezi yapiyla zorlanmiyor**
Dosya:satir: `scripts/github_app_check.py:43`, testte monkeypatch `:216` (`Api.HOST = a.url`), A24 iddiasi `redirect_tests` icinde (`:228-237`).
Senaryo: Surec icinde `Api.HOST` atanirsa JWT/kurulum tokeni baska adrese gider; D-909'un amaci tam olarak bunu engellemekti. Surec ici saldirgan zaten kodu ve tokeni ele gecirmis olur; yine de degismezi yalniz test iddiasina baglamak zayif. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: modul duzeyi sabit `_API_HOST` + salt-okunur `@property`/`__init__` icinde `_host = _API_HOST`; testler icin ayri `api_factory` parametresi (uretim cagrilarinda varsayilan).

**D-4 — DUSUK — Yorum davranisla celisiyor: DryRun'da FAIL kaydi yazilmaz**
Dosya:satir: `scripts/office_verifier_d909.ps1:94-98` (`DryRun` cikis), `:101-113` (kayit adimi).
Senaryo: Yorum "E2: FAIL HER ZAMAN eklenir -> gate SON kaydi okudugu icin eski PASS gecersiz kalir" diyor; ancak CI'nin kullandigi `-DryRun` yolunda FAIL hicbir kayda gecmez, yalniz exit 1 olur. Fail-closed davranisi bozmaz; fakat "FAIL olcumu de kayda gecer" beyani DryRun icin dogru degildir ve kayda bakan sonraki reviewer eski PASS'i gorebilir. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Yorumu DryRun istisnasini belirtecek sekilde duzeltin ya da DryRun'da da (TestDir disi) FAIL kaydinin append edilmesini saglayin.

**D-5 — DUSUK — Verifier'in kendi ciktisi `D-909-verify.jsonl` allowlist `unfrozen` listesinde yok**
Dosya:satir: `superagent/03_briefs/D-909_allowlist.json:3-13`; yazim yolu `scripts/office_verifier_d909.ps1:13`.
Senaryo: DryRun disi yerel kosum `superagent/04_docs_memory_context/qa_reports/D-909-verify.jsonl`'a ekleme yapar; bu dosya `unfrozen` listesinde yok. Commit edilirse `--frozen-only` ihlali olarak gorunur (fail-closed), ya da `ci_gate.py` bu yolu kapanis yolu sayiyorsa istisna tanimlidir. `ci_gate.py` bu parcada yok: `UNVERIFIED (görülmedi)`.
Onerilen duzeltme: Kapanis yollari haritasinda `D-NNN-verify.jsonl` istisnasinin bulundugunu dosya:satir ile gosterin; yoksa verifier'in kendi kayit yolunu allowlist kapsamina alin.

## C) Sonuc

- Kapsam: 1/1 parca, 4 dosya; kod calistirilmadi; davranis iddialari `UNVERIFIED (kosulmadi)`.
- Incelenen tam SHA: `e3cdcbbfee8acaa1c5c3d5a8e990b93dd544c815` (base `96d9fd2f77abab70191c34918d434b0bbcace254`).
- Sayim: yuksek=0, orta=3 (O-1, O-2, O-3), dusuk=5 (D-1..D-5).
- Duzeltme yonu net ve kucuktur (allowlist `tests`'e `github_app_check`, verifier'da limit/test anahtarlarinin zorunlu kilinmasi, DECISION_LOG kapsaminin mekanik denetimi icin `ci_gate.py` kaniti).
- Merge tavsiyesi (yalniz 1. parca): YUKSEK bulgu yok; `github_app_check.py` degisiklikleri fail-closed yonunde ve guvenlik yuzeyini kucultur. O-1 ve O-2 kapatilmadan ya da "baska CI adiminda kosuluyor / `ci_gate.py` sema ve kapsam denetimi yapiyor" kaniti dosya:satir ile gosterilmeden merge etmeyin; O-3 icin ayni kanit istenmelidir. D-1..D-5 merge engelleyici degildir. Parca 1 kapanis kayitlarini icermedigi icin D-909 icin nihai hukum bu tek partiden verilmemistir.

--- RUNNER_KANIT_DETERMINISTIK ---
PR kodu runner tarafindan calistirilmadi; asagidaki komutlar yalniz git nesne/diff denetimidir.
git diff --stat 96d9fd2f77abab70191c34918d434b0bbcace254...e3cdcbbfee8acaa1c5c3d5a8e990b93dd544c815 -> exit 0
git diff --check 96d9fd2f77abab70191c34918d434b0bbcace254...e3cdcbbfee8acaa1c5c3d5a8e990b93dd544c815 -> exit 0
git merge-base --is-ancestor 96d9fd2f77abab70191c34918d434b0bbcace254 e3cdcbbfee8acaa1c5c3d5a8e990b93dd544c815 -> exit 0
