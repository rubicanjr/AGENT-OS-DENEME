# Bagimsiz inceleme
builder_model: devin
reviewer_model: deepseek-v4.1-flash-free

INCELENDI_SHA: c43537823650f46606d1bd0381a2e204ce09153d

YUKSEK: 1 ORTA: 2 DUSUK: 2


## PARCA 1/1
YOLLAR: ["scripts/ci_regression.txt", "scripts/office_verifier_d904.ps1", "superagent/03_briefs/D-904_BRIEF.md", "superagent/03_briefs/D-904_allowlist.json", "tools/rapor_satiri.py"]
PARCA_SAYIM: yuksek=1 orta=2 dusuk=2

Gercek Durum (kanita bagli)

Bu inceleme 1. parcadir; yalniz `scripts/ci_regression.txt`, `scripts/office_verifier_d904.ps1`, `superagent/03_briefs/D-904_BRIEF.md`, `superagent/03_briefs/D-904_allowlist.json`, `tools/rapor_satiri.py` degerlendirildi. Kod calistirilmadi; asagidaki davranis cikarimlari `UNVERIFIED (kosulmadi)` isaretlidir.

A) Tehdit listesi

| Tehdit | Yuzey (dosya:satir) | Mevcut onlem | Kalan risk |
|---|---|---|---|
| Sahte bagimsiz review kaydi / kayit sahteciligi | `superagent/03_briefs/D-904_allowlist.json:10-13`; `check_review` (TRUST/master `scripts/ci_gate.py` alintisi) | registry, `reviewer != builder`, rapor SHA256, verdict satiri | PR review raporu, review JSON ve DECISION_LOG'u unfrozen ilan ediyor; `claude`/`deepseek`/`human` icin provenance API dogrulamasi yok. Builder sahte review kaydi uretebilir. |
| Kapi girdilerinin PR tarafindan belirlenmesi | `scripts/office_verifier_d904.ps1:14-24,43-50,65-84`; `D-904_allowlist.json:3-36` | frozen kontrolu, journal SHA256, self-test exit+output | Allowlist ve test listesi PR'dan okunuyor; `unfreeze_scope` metni mekanik uygulanmiyor. Frozen kume genisletilebilir veya test listesi kisaltilabilir. |
| Operator onay kodunun 64-bit'e kirpilmasi | `tools/rapor_satiri.py:9`; `superagent/03_briefs/D-904_BRIEF.md:5` | Gate tam SHA hesapladigini iddia ediyor | Onay yalniz `RAPOR: <16 hex>` uzerinden yapilirsa 64-bit collision/prefix yeniden kullanimi riski. |
| Verifier yol ayiraci / case davranisi | `scripts/office_verifier_d904.ps1:13-19,72-73` | `TestDir` repo icinde kontrolu | Linux'ta ters bolu ve `OrdinalIgnoreCase` prefix kontrolu yanlis RED veya hedef dizin disina cikma uretebilir. Guvenlik bypass'i degil, fail-closed davranis. |
| `-TestDir` modunun gate'i atlamasi | `scripts/office_verifier_d904.ps1:96-99,115` | TestDir repo icinde olmali, test modu | CI'da yanlislikla `-TestDir` kullanilirsa gate kosulmaz; yerel test modu icin tasarlanmis. |

B) Bulgular

Y-1 — YUKSEK — `superagent/03_briefs/D-904_allowlist.json:10-13` (ayrica `unfrozen` listesi genel olarak `:3-14`)
Senaryo: PR, `D-904_INDEPENDENT_REVIEW.md`, `D-904-review.json` ve `DECISION_LOG.md` yollarini `unfrozen` ilan ediyor. `check_review`, `github-actions` disindaki reviewer'lar icin yalnizca registry kaydi, `reviewer != builder`, rapor SHA256'si, verdict satiri ve `session_url` desenini kontrol ediyor; bu kayitlarin gercekten iddia edilen reviewer tarafindan yazildigina dair provenance dogrulamasi yok. Builder, `reviewer=claude`, `builder=devin`, `yuksek=0` ve rapor SHA256'si uyusan sahte bir review kaydi ekleyerek gate'in review sartini gecebilir. Bu, kayit sahteciligi ve kapi atlatma riskidir. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Review raporu ve `D-904-review.json` PR'in kendi `unfrozen` listesine eklenmemeli; bu artefaktlar yalniz operator/guvenilir kapanis yoluyla ve provenance kaydiyla eklenmeli. `claude`/`deepseek`/`human` kayitlari icin de imzali/out-of-band onay veya API provenance zorunlu tutulmali. `DECISION_LOG.md` gibi kayit dosyalari PR allowlist'inden cikarilmali ya da satir bazli mekanik kontrolle sinirlandirilmali.

O-1 — ORTA — `scripts/office_verifier_d904.ps1:14-24,43-50,65-84`; `superagent/03_briefs/D-904_allowlist.json:3-36`
Senaryo: Verifier, `allowlist.json` yolunu PR icinden aliyor; `unfrozen` listesini `ci_gate.py --frozen-only`'a aynen geciyor ve `tests` listesini ayni dosyadan okuyor. `unfreeze_scope` alanindaki "yalniz su satir eklenir" ifadeleri kodda mekanik olarak uygulanmiyor. Bir PR, korunan bir dosyayi `unfrozen` listesine ekleyebilir veya `tests` listesinden `incident_log` gibi testleri cikarabilir; bu verifier bunu tespit etmez. Mevcut diff'te bu yapilmamis olsa da mekanizma PR kontrollu bir kapi girdisine dayaniyor. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Allowlist ve test listesi master'daki guvenilir bir kopyadan okunmali ya da PR allowlist'i korunan bir sablonla karsilastirilmali; `unfreeze_scope` satir bazli mekanik kontrole baglanmali; `tests` icin asgari sabit test kumesi zorunlu tutulmali.

O-2 — ORTA — `tools/rapor_satiri.py:9`; `superagent/03_briefs/D-904_BRIEF.md:5`
Senaryo: Yardimci, rapor baytlarinin SHA256'sinin yalniz ilk 16 hex karakterini (`64-bit`) basiyor. BRIEF bu satirin operator onayinda kullanildigini soyluyor. Eger master'daki operator onay karsilastirmasi da yalniz bu 16 hex prefix'i karsilastiriyorsa, saldirgan ayni prefix'e sahip farkli bir rapor uretmek icin yaklasik `2^32` deneme yapabilir veya onaylanmis bir prefix'i baska rapor icin yeniden kullanabilir. Gate'in tam SHA hesapladigi iddiasi kodda bu PR icinde dogrulanamiyor. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Operator onay satirinda en az 32 hex (128-bit) veya tam 64 hex SHA256 kullanilmali; onay kaydi raporun tam SHA256'sina ve raporun kendisine baglanmali; prefix'in tek basina onay yerine gecmeyecegi mekanik olarak garanti edilmeli.

D-1 — DUSUK — `scripts/office_verifier_d904.ps1:13-14,72-73`
Senaryo: `Join-Path` icinde `superagent\04_docs_memory_context\qa_reports\...` ve `$mod = 'tools\' + $t + '.py'` gibi sabit ters bolu kullaniliyor. Windows PowerShell'de calisir; Linux/PowerShell Core'da bu yollar dosya adi olarak yorumlanip `Test-Path` basarisiz olabilir ve verifier `exit 2`/FAIL uretir. BRIEF'in "ubuntu yesil" iddiasi bu parcada dogrulanamiyor. Bu bir fail-closed davranistir, kapi atlatma degildir. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Yol birlestirmeyi `Join-Path` zinciri veya `[System.IO.Path]::Combine` ile platformdan bagimsiz yap; modul aramasini `tools` ve `scripts` dizinleri icin ayri `Join-Path` cagrilariyla kur.

D-2 — DUSUK — `scripts/office_verifier_d904.ps1:15-19,96-99,115`
Senaryo: `TestDir` kontrolu `StartsWith($rp, [StringComparison]::OrdinalIgnoreCase)` ile yapiliyor. Linux gibi case-sensitive dosya sistemlerinde, yalnizca buyuk/kucuk harf farki olan kardes bir dizin (`/repo/AGENT` ile `/repo/agent`) bu kontrolu gecebilir; ayrica `-TestDir` modu gate'i kosmadan `exit 0` yapar ve `verify.jsonl` yazimi/allowlist okumasi bu dizinden yapilir. Normal CI akisi `-DryRun` kullaniyorsa etkisi sinirlidir; yine de test modu CI'ya sizmamali. `UNVERIFIED (kosulmadi)`.
Onerilen duzeltme: Windows disinda `Ordinal` karsilastirma kullan; `TestDir`'in gercek bir alt dizin oldugunu symlink/junction cozumlemesi sonrasi dogrula; `-TestDir` ile `-DryRun` disindaki modlarin CI'da reddedildigini workflow tarafinda garanti et.

C) Sonuc

Incelenen tam SHA: `c43537823650f46606d1bd0381a2e204ce09153d`. Base: `96d9fd2f77abab70191c34918d434b0bbcace254`.
Bulgu sayilari: 1 yuksek, 2 orta, 2 dusuk. Merge tavsiyesi: YUKSEK bulgu kapatilmadan merge edilmemeli; duzeltme sonrasi DELTA review istenmeli.

--- RUNNER_KANIT_DETERMINISTIK ---
PR kodu runner tarafindan calistirilmadi; asagidaki komutlar yalniz git nesne/diff denetimidir.
git diff --stat 96d9fd2f77abab70191c34918d434b0bbcace254...c43537823650f46606d1bd0381a2e204ce09153d -> exit 0
git diff --check 96d9fd2f77abab70191c34918d434b0bbcace254...c43537823650f46606d1bd0381a2e204ce09153d -> exit 0
git merge-base --is-ancestor 96d9fd2f77abab70191c34918d434b0bbcace254 c43537823650f46606d1bd0381a2e204ce09153d -> exit 0
