# Bagimsiz inceleme
builder_model: devin
reviewer_model: deepseek-v4.1-flash-free

INCELENDI_SHA: 589e7c8f874184d56e386989bb1a96ea4b53f6a5

YUKSEK: 0 ORTA: 2 DUSUK: 3


## PARCA 1/1
YOLLAR: ["scripts/office_verifier_d905.ps1", "scripts/review_runner.py", "superagent/03_briefs/D-905_BRIEF.md", "superagent/03_briefs/D-905_allowlist.json"]
PARCA_SAYIM: yuksek=0 orta=2 dusuk=3

Gercek Durum (kanita bagli)

Kapsam: yalniz bu parca (1/1) — `scripts/office_verifier_d905.ps1`, `scripts/review_runner.py`, `superagent/03_briefs/D-905_BRIEF.md`, `superagent/03_briefs/D-905_allowlist.json`. Incelenen commit: `589e7c8f874184d56e386989bb1a96ea4b53f6a5` (base/merge-base: `96d9fd2f77abab70191c34918d434b0bbcace254`). Kapanis yollari (`D-905_REPORT.md`, `qa_reports/D-905.json`) modele gonderilmedi; bu raporda onlar hakkinda bulgu yoktur.

Olcum siniri: hicbir komut kosulmadi; `review_runner.py` icin yalniz `-U60` diff'i + HEAD import/satir-imza indeksi goruldu (dosyanin tamami, `main()` ve entegrasyon noktalari gorulmedi). `ci_gate.py`, `REVIEWER_REGISTRY.json`, `.github/workflows/*`, `role_gate.py` bu parcada yok. Bu nedenle asagidaki cikarimlarin tamami kaynak-okuma kaynaklidir ve **UNVERIFIED (kosulmadi)** olarak isaretlenmistir; yalniz dosya/satir metni ve sağlanan harness olcum satirlari kanittir.

Degisikligin ozu: `review_runner.gate_contract()` sozlesme govdesine `superagent/00_charter/REVIEWER_REGISTRY.json` icindeki `reviewers` listesini ekler (self-test V13b bu davranisi ve hata kurallarini test eder); `office_verifier_d905.ps1` D-139 sablonunun D-905 kopyasidir (harness: `VERIFIER_SABLON_ESITLIK byte_equal=true`, sha256 `7901375642…` — ben yeniden olcmedim); brief amaci (D-904 Y-1: inceleyici `reg` degerini gormuyordu) bu iki dosyayla tutarlidir; allowlist degisen yollari ve kapsam metnini diff ile eslestirir.

A) Tehdit listesi

| Tehdit | Yuzey (dosya:satir) | Mevcut onlem | Kalan risk |
|---|---|---|---|
| Guvenilir sozlesme metnine PR kaynakli icerik sizmasi / prompt enjeksiyonu | `scripts/review_runner.py:571-578` (`root/REVIEWER_REGISTRY.json` okunur, `body +=` ile sozlesmeye eklenir) | Defter `D-905_allowlist.json:1-14` icinde `frozen` kapsamindadir; yorum/sozlesme metni "TRUST/master … PR bunu degistiremez" der | Bu iddia kodda zorlanmiyor: `root` calisma agacinin kim oldugu (master mi PR/merge checkout mu) bu parcada dogrulanamiyor; bkz. O-1, UNVERIFIED (kosulmadi) |
| Kapi sozlesmesi ozetinin (gate_contract_sha256) saptirilmasi | `scripts/review_runner.py:571-579` | Ozet, provenance'a yazilir; `check_review` tarafi bu parcada yok | Ozetin hangi ref'ten yeniden hesaplandigi gorulmuyor (D-2) |
| Allowlist'in kapi girdisi olmasi (kapsam/limit/test listesi PR tarafindan yazilir) | `superagent/03_briefs/D-905_allowlist.json:1-33` | Verifier frozen olcumunu `ci_gate.py --frozen-only --allowlist <PR allowlist>` ile yapar; `unfreeze_scope` metni diff ile uyumlu | TRUST/protected yollarin unfreeze edilemeyecegi kurali `ci_gate.py` tarafinda; bu parcada dogrulanamadi (O-2) |
| Verifier fail-open (journal/allowlist/test) | `scripts/office_verifier_d905.ps1:55-62, 65-85, 87-89, 101-115` | `JSha` sentinel (`MISSING`/`NOT_A_FILE`/`UNREADABLE`), PASS ancak iki okuma da 64-hex ve esit; test exit 0 + bos olmayan cikti; FAIL her zaman append; PASS yalniz son kayit PASS degilse | Dusuk; `-TestDir` disi kayit yazimi yalniz allowlist'li yola |
| Kullanici makinesinde/CI'da istenmeyen kod calismasi | `scripts/office_verifier_d905.ps1:65-85, 118`; `review_runner.py` bu parcada yeni subprocess eklemiyor | Test adi `^[a-z0-9_]+$` (yol gecisi kapali), `tools/` ya da `scripts/` alti; gate cagrisi arguman dizisiyle (shell yok) | Testler allowlist'teki adlarla repo kodu kosar; CI'da beklenen davranis |
| TestDir / BaseRef arguman enjeksiyonu | `scripts/office_verifier_d905.ps1:15-20, 38-44` | `GetFullPath` + repo-koku onek kontrolu (sondaki ayiracli); BaseRef `-` ile baslayamaz ve `^{commit}` ile cozulur | Iyi; `TestDir=$root` reddedilir (onek sonda `\` ister) |
| Inceleme sonrasi kapanis yollarinin degistirilmesi | kapsam disi (modele gonderilmedi) | Mekanik `ci_gate` provenance + `contributed()` | Bu parcada olculemez, UNVERIFIED (kosulmadi) |
| Sablon disi verifier | `scripts/office_verifier_d905.ps1:1-121` | Harness olcumu byte-esit; provenance `verifier_template_facts` | Ben kosmadim; harness olcumune guveniliyor, UNVERIFIED (kosulmadi) |
| Review runner'in kendi kendini onaylamasi | `superagent/03_briefs/D-905_allowlist.json:4` + `review_runner.py` | Korunan yol (scripts/**), operator GitHub onayi + `github-actions` provenance zorunlu | Kapi tarafi bu parcada yok; brief bunu RISKLER'de beyan ediyor |

B) Bulgular

O-1 — ORTA — `scripts/review_runner.py:571-578`
Senaryo: `gate_contract(root)` defteri `os.path.join(root, "superagent/00_charter/REVIEWER_REGISTRY.json")` yolundan, yani runner'in calisma agacindan okur ve dogrudan "guvenilir sozlesme" govdesine ekler (`body += …`). Metin icindeki "TRUST/master REVIEWER_REGISTRY.json; PR bunu degistiremez" ifadesini dogrulayan hicbir kontrol bu kodda yok (ref pinleme, `git show <master>:…`, `HEAD == master` iddiasi yok). Review workflow'un `root`'u master checkout ise risk yok; ancak workflow `pull_request` icin merge/PR checkout yaparsa bir PR kendi defterini koyarak (a) inceleyici prompt'una "guvenilir sozlesme" bolgesinde saldirgan metni sokabilir, (b) provenance'daki `gate_contract_sha256`'yi kendi icerigine gore belirleyebilir. Bu, mevcut `scripts/ci_gate.py` okumasinin (`root/scripts/ci_gate.py`) ayni varsayimina dayanir; yani yeni bir sinif degil, yeni bir bagimlilik. Workflow dosyasi bu parcada olmadigi icin sonuc **UNVERIFIED (kosulmadi)**; varsayim bozulursa siddet YUKSEK'e cikar. Oneri: defteri guvenilir ref'ten oku (`git show <master_sha>:superagent/00_charter/REVIEWER_REGISTRY.json`) ya da calisma agacinin master/base SHA'sina esit oldugunu dogrula ve aksi halde `ReviewError` ile kapat; sozlesmedeki mutlak iddiayi kaldir ya da kodla destekle.

O-2 — ORTA — `superagent/03_briefs/D-905_allowlist.json:1-33` (kapi girdisi PR'in kendisi)
Senaryo: `D-905_allowlist.json` bu PR tarafindan ekleniyor; `unfrozen` (kapsam), `limits` ve `tests` listesi dogrudan verifier'in `ci_gate.py --frozen-only --allowlist …` cagrisina girdi oluyor. Bu PR'da `scripts/review_runner.py` (inceleme sisteminin kendisi) unfreeze edilmis. `unfreeze_scope` metni diff ile uyumlu (yalniz `gate_contract` + V13b), ancak allowlist'in TRUST/protected yollari unfreeze edemeyecegi, `limits` ve `tests` alanlarinin istismar edilemeyecegi kurali `ci_gate.py` tarafinda yasar ve bu parcada gorulmuyor; ayni sekilde `REVIEWER_REGISTRY.json`'un hangi mekanizmayla frozen/protected oldugu (bu allowlist onu listelemiyor, ama allowlist'i yazan PR kurali degistirebiliyorsa) **UNVERIFIED (kosulmadi)**. Oneri: inceleme raporunda/kanitta `ci_gate --frozen-only`'nin (i) protected/TRUST yollari iceren unfreeze girdilerini reddettigini, (ii) `tests` alanini yalniz izinli adlarla sinirladigini, (iii) `REVIEWER_REGISTRY.json` degisimini her durumda ihlal saydigini kanitlayan cikti ekle; bu PR'da secilen limit/yollarin olculen degerlerle (or. `review_runner.py` satir sayisi <= 1610) eslestigini gosteren verifier `-DryRun` ciktisini kanit olarak ver.

D-1 — DUSUK — `scripts/review_runner.py` self_test V13 (diff hunk `@@ -1121,120 +1129,131 @@`)
Senaryo: V13 `len(contract) < 16000` sinirini koruyor; sozlesmeye artik tam defter JSON'u ekleniyor (brief 13,6 KB diyor, sinir 16 KB). Defter buyurse (yeni reviewer/alan) ilgisiz bir degisiklikte `review_runner.py --self-test` FAIL olur ve ubuntu/windows CI kirilir (fail-closed; guvenlik atlatmasi degil, kullanilabilirlik/regresyon). Olcum **UNVERIFIED (kosulmadi)**. Oneri: sozlesme boyu sinirini defter boyundan ayir (defter icin ayri ust sinir) ya da siniri guncelle.

D-2 — DUSUK — `scripts/review_runner.py:574-579` + V13b
Senaryo: Runner sozlesmeye `data["reviewers"]` listesini ham basar ve yalniz "liste mi" ve `version==1` kontrolu yapar; oysa `ci_gate.check_review` tarafi defteri `kimlik` anahtarli bir esleme olarak kullanir (`reg.get(who)`, `sorted(reg)`, `ent.get("kritik") is True`, `reg.get("github-actions")["zorunlu"]`). Iki taraf ayni dosyayi farkli normalize ediyorsa (or. `kimlik` eksik/tekrarlı kayit) inceleyicinin gordugu defter ile kapinin uyguladigi defter ayrisabilir. `ci_gate.registry` govdesi bu parcada olmadigi icin **UNVERIFIED (kosulmadi)**. Ayrica sozlesme ozeti bu defter icerigine bagimli hale geldigi icin, bu PR'in review kaydi eski (master) runner tarafindan eski ozetle uretilirken kapinin head tarafinda yeni ozeti hesaplayip hesaplamadigi (kendi kendini kilit letme riski) dogrulanmalidir; dogru davranis "kapi ozeti guvenilir ref'ten hesaplar" ise sorun yok, "head'den hesaplar" ise D-905 kaydi reddedilir (fail-closed). Oneri: runner'da `ci_gate.registry` ile ayni dogrulama/normalizasyonu kullan ve V13b'ye `kimlik` alani eksik/bozuk kayit negatif testi ekle; kanitta bu PR'in review kaydinin hangi runner/ozetle gate'ten gectigini goster.

D-3 — DUSUK — `scripts/office_verifier_d905.ps1:65-85`
Senaryo: Allowlist `tests` listesindeki adlar `tools/<ad>.py` ya da `scripts/<ad>.py` olarak python ile kosulur; regex yol gecisini engeller, ancak `tests` icerigini belirleyen allowlist PR kaynaklidir (O-2 ile ayni kok). Bu PR'in allowlist'i yalniz `incident_log` ve `journal_sha_unchanged` icerir; `cors_H18_H23` yok. Ad cozumlemesinin `tools/` onceliginden dolayi ayni adli iki dosya varsa hangisinin kostugu belirsizdir (listenin sahibi zaten testi secer, ek risk dusuk). Davranis **UNVERIFIED (kosulmadi)**. Oneri: `--self-test` cagrisina kisa bir zaman asimi ekle ve `tests` adlarinin allowlist'te onayli bir kumeyle sinirlandigini `ci_gate` tarafinda kanitla.

Gozlem (bulgu sayilmaz): `office_verifier_d905.ps1` satir-okuma denetiminde fail-open bir yol gormedim — `JSha` sentinel'leri, "iki okuma da 64-hex ve esit" kosulu, testlerde exit 0 + bos olmayan cikti sarti, `BaseRef`'in `-` ile baslamasinin reddi, `TestDir`'in repo koku onek kontrolu (sondaki ayiracla) ve `-DryRun`'da kayit yazilmamasi kaynak metninde dogru gorunuyor; ancak hicbiri kosulmadi (**UNVERIFIED (kosulmadi)**). `review_runner.py` degisikligi de fail-closed: defter yok/bozuk/`version!=1`/`reviewers` liste degilse `ReviewError` atilir.

C) Sonuc
Sayilar — YUKSEK=0, ORTA=2, DUSUK=3. Incelenen tam SHA: `589e7c8f874184d56e386989bb1a96ea4b53f6a5` (base `96d9fd2f77abab70191c34918d434b0bbcace254`).
Merge tavsiyesi: YUKSEK bulgu yok; merge edilebilir. Kosul: (1) review workflow'unun runner'i master checkout'undan kostugunu (O-1) ve `ci_gate --frozen-only --allowlist`'nin TRUST/protected yol unfreeze'ini ve `REVIEWER_REGISTRY.json` degisimini her durumda reddettigini (O-2) kanitlayan `-DryRun`/CI cikti kaniti eklenmeli; (2) `gate_contract_sha256`'nin hangi ref'ten hesaplandigi (D-2) dogrulanmali. Bu iki kosul saglanmazsa O-1/O-2 YUKSEK'e yukselir ve merge geri cekilmelidir.

--- RUNNER_KANIT_DETERMINISTIK ---
PR kodu runner tarafindan calistirilmadi; asagidaki komutlar yalniz git nesne/diff denetimidir.
git diff --stat 96d9fd2f77abab70191c34918d434b0bbcace254...589e7c8f874184d56e386989bb1a96ea4b53f6a5 -> exit 0
git diff --check 96d9fd2f77abab70191c34918d434b0bbcace254...589e7c8f874184d56e386989bb1a96ea4b53f6a5 -> exit 0
git merge-base --is-ancestor 96d9fd2f77abab70191c34918d434b0bbcace254 589e7c8f874184d56e386989bb1a96ea4b53f6a5 -> exit 0
