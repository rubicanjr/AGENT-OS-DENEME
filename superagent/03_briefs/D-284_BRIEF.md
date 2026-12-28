# D-284 BRIEF — kapi ve `stable` sikilastirmasi

## KARAR ID
D-284 · D-281'in yedi parcaya bolunmesinin 1. PR'i. D-281, D-282, D-283 numaralari yerel taslaklarda kullanildi.

## ROL
ARCHITECT + BUILDER: Devin. VERIFIER: GitHub Actions. COMMITTER: operator; Devin merge etmez. Korunan yol -> FULL_SECURE.

## HEDEF
Bugunku kapidaki uc acigi yalniz DARALTARAK kapatmak. Yeni inceleme mekanizmasi, yeni gizli deger ve yeni zorunlu kontrol YOK.
1. `verify.yml` `gate`: `ci_gate.py` yalniz `origin/master`'dan okunur. Okunamazsa is FAIL olur; base dalindaki ve PR head'indeki kopya KOSULMAZ.
2. `verify.yml` `promote`: `gate`, `ubuntu`, `windows` sonucu yalniz check adindan degil, merge edilen PR head SHA'sinin EN YENI (en buyuk kosu numarali) `verify.yml` `pull_request` kosusunun son deneme islerinden okunur. `$SHA` tam bir merge edilmis PR'a, PR head'i de tam bir PR'a ait olmali. Kosu yok, eksik, kirmizi, iptal ya da okunamiyorsa `stable` yazilmaz. `$SHA`, ebeveynleri (onceki master, PR head) olan bir merge commit'i olmali ve `.github` agacini degistirmemeli; degistiren PR'da otomatik terfi YOK (son inceleme P1-1 uzerine eklendi). 100 satira dolan API yaniti belirsiz sayilir.
3. `ci_gate.py` allowlist `limits` alani: bos olmayan nesne; degerler pozitif tam sayi (bool degil); anahtarlar head'de var; JSON'da ayni anahtar iki kez gecemez. Degisen ve head'de duran HER dosyanin limiti var; istisna yalniz `*.md` ve kapanis yollari. Uzanti listesi YOK (A2-T2, T3).
4. `scripts/ofis_guncelle.py` `guncelle()`: `stable`'daki yeni surum ancak operator bilgisayarindaki konsolda `E` yazarsa kurulur. Soru, tum mevcut denetimlerden ve listeden sonra, ilk yazmadan (`refs/ofis/onceki`) once gelir. Bos, baska metin, EOF, Ctrl+C, okuma hatasi, konsol olmayan giris/cikis ya da 60 sn sessizlik -> KURULMADI, cikis 0. Ekranda 40 haneli hedef surum yazar; soru sonrasi dal, HEAD, izlenen dosyalar, yerel cakisma ve hedef ref yeniden olculur, degistiyse cikis 1. Env, bayrak ya da ayarla otomatik onay YOK. (Son inceleme Y-1 uzerine; ayri on inceleme B1/B2.)

## KANIT (master `56b7d3e` uzerinde olculdu)
- `verify.yml` son dal: `git show "$CI_HEAD_SHA:scripts/ci_gate.py"` kosuluyor.
- `verify.yml` `promote`: `commits/$H/check-runs` icinde yalniz ad ve `success` araniyor; baska bir workflow ayni adi uretebilir.
- `office_verifier_d139.ps1:28` limitleri `limits` alanindan doner; alan bos ise hicbir satir olcumu yapilmaz. `ci_gate.py` bu alani okumaz. D-264 bagimsiz incelemesinde yazildi.
- Mevcut kayitlarda `limits` bos olan iki karar var (D-149, D-150); ikisi de kapali. Kural yalniz yeni PR'lara uygulanir.

## DONDURULMUS
Allowlist `unfrozen` disindaki her sey. Ozellikle `REVIEWER_REGISTRY.json`, `ROLE_SEPARATION.md`, `ci_verify.*`. `ci_protected_paths.txt` yalniz yeni test dosyasini ekler.

## BILINEN SINIR
- `verify.yml`'i degistiren PR kendi `gate` isini degistirebilir. Bu PR onu KAPATMAZ: korunan yol + operator merge karari surer; bagimsiz `agentos-gate` 6. PR'dadir. [CAPABILITY_GAP: gate_job_spoof]
- Inceleme kaydinin kokeni mekanik kanitlanmaz (D-281 2-7. PR). [CAPABILITY_GAP: review_provenance]
- `promote`, `verify.yml` kosusuna bakar; `.github` degistiren PR merge aninda `stable`'a gecmez. AMA master'a giren is akisi sonraki kosulari (`promote` dahil) belirler; kotu niyetli bir is akisi merge edilirse bu kontrol onu durduramaz. Tam cozum 6. PR.
- `.github` degistiren PR'in icerigi `stable`'a ancak `.github`'a dokunmayan bir sonraki merge ile gider. Squash/rebase merge'de de terfi yok.
- Limitin sayisi olculmez: PR kendi limitini yuksek yazabilir ya da kodu `.md` adiyla koyabilir. Ikisi de allowlist'te gorunur, inceleme isidir. [CAPABILITY_GAP: limit_ust_siniri]
- Art arda iki merge'de `cancel-in-progress` ilk `promote`'u iptal edebilir; `stable` bir sonraki merge'e kadar geride kalir, yanlis commit'e gitmez.
- `promote` uygulama kimligi istemez; o sart 6. PR'a birakildi, yoksa ofis guncelleme alamaz.
- Yeni `ci_gate.py` kurallari ancak merge'den sonra etkilidir: kapi master'daki surumu kosar.
- Acilis sorusu yalniz bilgisayara kurulumu korur; merge anindaki sahte yesil ve inceleme kokeni surer. Operator kotu degisikligi hem merge eder hem `E` derse kurulur. Yerelde zaten calisan kotu surec ya da sozde-konsol soruyu yanitlayabilir; elle `git pull` sorulmaz.
- Soruyu getiren surumun KENDISI eski kodla, sormadan kurulur; sonrakiler sorulur. GECIS SARTI: merge'den ONCE her kurulumda `agentos.guncelleme off` dogrulanir; ilk gecis elle, operatorun okudugu tam SHA ile yapilir (REPORT "Ilk gecis"). `--geri` ile D-284 oncesine donulurse o surumun sormayan kodu kosar.
- Son denetim ile `merge` arasinda milisaniyelik pencere kalir; `merge` yalniz ekrandaki SHA'yi alir.
- Pencere gorunurlugu olculmez: Windows Terminal'de `GetConsoleWindow` gizli pencere dondurur, olcum mesru soruyu engellerdi. Kisayol gorunur `powershell.exe -File` acar (`ofis_bootstrap.ps1:60-62`); gorunmese de 60 sn sonra ofis acilir.
- Gercek PowerShell 5.1 konsolu, Ctrl+C ve fareyle metin secimi OLCULMEDI (UNVERIFIED).

## FULL_SECURE BEYANI
Madde 1-2'nin ilk taslagi D-281 dalinda bu brief'ten ONCE yazildi. Bu yuzden D-284 on incelemesi tasarimi gercekten once goruyor denemez; yalniz madde 3 ve bu daldaki uygulama on incelemeden sonra yazilir. Bagimsiz on inceleme sonucu gelmeden bu dalda kod yazilmaz.

## TRAP LISTESI
T1-T16 (`TRAP_LIST.md`) gecerli. Ozellikle T5 limit payi, T9 test gevsetilmez.

## LIMIT + ARTEFAKT LISTESI
Satir limitleri allowlist'te.
1. `.github/workflows/verify.yml`
2. `scripts/ci_gate.py`
3. `tools/test_promote.py` (yeni; `verify.yml`'deki gercek `promote` ve `gate` betigini gercek jq ve git, sahte `gh` ile kosar)
4. `scripts/ci_regression.txt` (tek satir ekleme)
5. `scripts/ci_protected_paths.txt` (tek satir ekleme: yeni test)
6. `scripts/office_verifier_d284.ps1` (sablon kopyasi)
7. `scripts/ofis_guncelle.py` (soru + self-test), `AGENTS.md` (yalniz `Guncelleme` satiri)
8. `superagent/03_briefs/D-284_{BRIEF,REPORT,PRE_REVIEW,INDEPENDENT_REVIEW}.md`, `D-284_allowlist.json`
9. `superagent/04_docs_memory_context/qa_reports/D-284.json`, `D-284-review.json`
10. `superagent/00_charter/DECISION_LOG.md` (yalniz ekleme)

## SELF-TEST LISTESI
- P1 uc is de yesil -> `stable` yazilir.
- P2 kosu yok; P3 `gate`, `ubuntu`, `windows`'tan biri kirmizi, iptal, atlanmis ya da eksik -> yazilmaz.
- P4 baska workflow yolu, `push` olayi ya da baska head SHA -> yazilmaz.
- P5 en yeni kosu kirmizi, eskisi yesil -> yazilmaz. En yeni yesil, eskisi kirmizi -> yazilir.
- P6 `gh api` hatasi ya da bozuk yanit -> yazilmaz.
- P7 dogrudan push, birden cok merge edilmis PR ya da ayni head'i tasiyan ikinci PR -> yazilmaz. P8 yazma hatasi -> is kirmizi.
- P9 `.github` agaci degismis ya da okunamiyor; P10 `$SHA` iki ebeveynli merge commit'i degil ya da ikinci ebeveyn PR head'i degil; P11 yanit 100 satira dolu -> yazilmaz.
- P12 PR'in `merge_commit_sha` degeri `$SHA` degil -> yazilmaz. K2 `verify.yml`'in betik disi yetki yuzeyi (tetik, is listesi, izin, token, sabit action, olcum satirlari) beklenenle ayni; 20 bozma yakalanir.
- K1 `ci_gate.py` yalniz head'de ya da base dalda, ya da `origin/master` ref'i yok -> `gate` FAIL ve head kodu KOSMAZ (isaret dosyasi olusmaz).
- L1 `limits` yok, `{}`, liste, null -> FAIL. L2 deger 0, negatif, metin, bool -> FAIL. L3 anahtar head'de yok -> FAIL. L4 degisen kod dosyasi limitsiz -> FAIL. L5 silinen kod dosyasi limitsiz -> PASS. L6 gecerli -> PASS. L7 cift anahtar -> FAIL. L8 degisen `.md` limitsiz -> PASS (belgelenmis istisna).
- O1-O6, O8-O12 acilis sorusu: `E`/`e` disinda her yanit, konsolsuz giris ve sure dolmasi kurmaz; reddeden acilis hicbir ref/dosya degistirmez; soru beklerken degisen depo kurulmaz; uzak ilerlerse yalniz ekrandaki surum kurulur; mevcut ret durumlarinda soru yok; gercek surec ve gercek sozde-konsol (Linux), sahte tus okuma (Windows yolu).
- Her yeni kosul kaldirildiginda en az bir test kirilir (mutasyon).

## CAPABILITY GAPS
Yukaridaki iki GAP. `promote` gercek GitHub'da ancak merge sonrasinda kosar; merge oncesi kanit deneme deposundan alinir.

## REDDEDILENLER
- Ayri GitHub App ile `stable` yazimi: on incelemede 6 yuksek tehdit (anahtar, bypass, kilitlenme).
- Ayri `OFIS_GUNCELLE` kisayolu: operatore ek elle is; sure siniri takilma riskini zaten kapatir. Reddedilen surumu hatirlama: ek kalici durum, bu surumde yok.
- Ekranda GitHub baglantisi: `origin` adresini ekrana tasir, gerek yok (O7 bu yuzden yok).
- Limit degerine ust sinir: brief'e gore degisir, bu PR'da olculu bir esik yok.
- Eski allowlist'leri duzeltmek: kapali karar.

## CIKTI
Commit Devin'in dalinda, PR acik; merge operatorde. On inceleme ve son bagimsiz inceleme ayri belgelenir.
