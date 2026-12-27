# D-284 BAGIMSIZ ON INCELEME (FULL_SECURE)

Inceleyici: deepseek, kod yazmaz; taban `56b7d3e` ve brief'in ilk hali. Iki bolum: A1 (`verify.yml`), A2 (`ci_gate.py` limits).
Tehdit ve kabul testi metni inceleyicinindir; "Builder karari" satirlari Devin'in, uygulamadan sonra eklendi.
Madde 1-2'nin ilk taslagi bu incelemeden ONCE yazilmisti; bkz. brief FULL_SECURE BEYANI.

## A1

- **A1-T1 · YUKSEK** `pull_request` olayinda kosan `verify.yml` PR'in kendi kopyasindan gelir; PR hem `gate` adimini degistirip hem `scripts/ci_gate.py` ekleyerek head kodunu kosturabilir, K1 testi yalniz degismemis workflow'u olcer.
  - Kabul testi: Deneme deposunda bir PR `.github/workflows/verify.yml` icindeki `gate` secim blogunu dogrudan `python3 scripts/ci_gate.py` ile degistirsin ve isaret dosyasi yazan bir `scripts/ci_gate.py` eklesin: `gate` job'u FAIL olmali ve isaret dosyasi olusmamali.
  - Builder karari: K1 yalniz degismemis verify.yml'i olcer. KAPATILMADI: gate_job_spoof, 6. PR.
- **A1-T2 · YUKSEK** Tabanda dogrulandi (verify.yml:65-71): `origin/master` yoksa `origin/$CI_BASE_REF`'e, o da yoksa `$CI_HEAD_SHA`'ya dusuluyor; `master` disi bir base dala acilan PR o dalin `ci_gate.py`'sini kosturur, `origin/master` ref'i checkout'ta yoksa da head kodu kosar.
  - Kabul testi: Uc vaka: (a) base'de `ci_gate.py` yokken head'de isaret yazan kopya -> `gate` FAIL ve isaret yok; (b) base dali `master` olmayan PR, o dalda sahte `ci_gate.py` varken -> FAIL; (c) checkout'ta `origin/master` ref'i yokken -> FAIL, head kodu kosmaz.
  - Builder karari: Kabul: base dal ve head yedegi kaldirildi (K1 uc vaka).
- **A1-T3 · YUKSEK** Tabanda dogrulandi (verify.yml:98): `promote` yalniz check adi + `success` ariyor; baska workflow/uygulama ayni adi uretip `gate`/`ubuntu`/`windows` success yazabilir. Brief 'head'in verify.yml kosusundan okunur' diyor ama hangi alanlarin (check_suite.app.id=15368, workflow yolu, olay, `check_run.head_sha==H`) suzulecegini soylemiyor.
  - Kabul testi: Deneme deposunda H icin verify kosusunun `gate`'i kirmizi iken ikinci bir workflow ya da Checks API ile `gate` adli success check olustur: `stable` ilerlememeli; kontrol olarak uc is yesilken (P1) ilerlemeli.
  - Builder karari: Kabul: check adi yerine verify.yml kosusunun isleri (P4).
- **A1-T4 · YUKSEK** `check-runs` listesi yeniden denemelerde ayni adli eski deneme kayitlarini da dondurebilir; brief 'son deneme isleri' dese de check_run uzerinde deneme numarasi yok, kosu/attempt eslemesi tanimlanmamis.
  - Kabul testi: Deneme deposunda 1. deneme uc is yesil, 2. deneme `gate` kirmizi -> `stable` yazilmaz; 1. deneme kirmizi, 2. deneme yesil -> yazilir; eski deneme success + yeni deneme failure karisik listede ilerleme olmaz.
  - Builder karari: Kabul: `jobs?filter=latest` (P1, P5). Gercek GitHub yeniden denemesi OLCULMEDI.
- **A1-T5 · ORTA** 'En yeni verify.yml pull_request kosusu' ayni head SHA icin birden cok PR/base dal/olay ve hala `in_progress` kosu varken belirsizdir; `created_at` esitliginde/run id sirasinda secim kurali yok.
  - Kabul testi: Ayni H icin: master'a acilan yesil kosu + daha yeni baska base dala acilan kirmizi kosu -> ilerleme yok; daha yeni master kosusu `in_progress` iken -> ilerleme yok, o kosu bitince tetikleyici varsa ilerler.
  - Builder karari: Kabul: en buyuk kosu numarasi, bitmemisse yazma yok; head birden cok PR'daysa yazma yok (P2, P5, P7).
- **A1-T6 · YUKSEK** `concurrency: cancel-in-progress: true` (verify-${{ github.ref }}) art arda iki merge'de eski `promote`'u iptal eder, iptal sonrasi `stable` geride kalir ve yeni push olmadan yeniden tetikleyici yoktur; ayrica taban `stable`i PR head'e (`$SHA` mi `$H` mi belirsiz) tasirsa squash/rebase merge sonrasi `force=false` guncellemesi reddedilip kalici kilitlenir.
  - Kabul testi: Deneme deposunda art arda squash-merged iki PR (aralar 2 sn) sonrasi `stable` master'in merge commit'ine (github.sha) ilerlemeli, PR head'ine degil; `promote` ortada iptal edilip sonra yeniden tetiklendiginde `stable` kendini toparlayabilmeli, 'not a fast forward' ile kalici takilmamali.
  - Builder karari: Hedef `github.sha` ve degismedi. Iptal siniri brief'te beyan edildi; ayri uzlastirma isi eklenmedi.
- **A1-T7 · ORTA** Kosu isleri/baglantili check'ler okunurken gh api hatasi, bos/bozuk yanit, sayfalama kesmesi (varsayilan 30, per_page=100 siniri) veya `--jq` bos cikisi 'kosu yok' ile karisabilir; PATCH hatasinda ref degismis olabilir, islem tekrar edilebilir olmalidir.
  - Kabul testi: Sahte gh ile HTTP 429/500, gecersiz JSON, bos dizi, 100'den fazla satir kesmesi ve `--jq` bos cikisi: her birinde `promote` sifirdan farkli cikmali ve `stable` degismemeli; ilk PATCH hata verip ikinci deneme basarili olunca `stable` dogru SHA'ya bir kez yazilmali.
  - Builder karari: Kabul: P6, P8. 100'den fazla satir vakasi test edilmedi; eksik is = yazma yok.
- **A1-T8 · ORTA** `commits/$SHA/pulls` bir master commit'ine birden cok merged PR dondurebilir; taban `[0]` ile keyfi secim yapiyor, brief yalniz 'kosu yok' (P7) durumunu ele aliyor, coklu eslesme kurali yok.
  - Kabul testi: Deneme deposunda ayni master commit'ine bagli iki merged PR (biri yesil biri kirmizi) uzerinde `promote` ilerlememeli; tek ve yesil merged PR'da ilerlemeli; dogrudan push'ta (P7) ilerlememeli.
  - Builder karari: Kabul: tam bir merge edilmis PR sarti (P7).

Daha guvenli secenekler (inceleyici):
- `gate` bootstrap'inin tamamen kaldirilmasi: `origin/master`'da `ci_gate.py` yoksa kapi FAIL (ilk PR operator istisnasi), base dal ve head fallback'i yok.
- `gate` isinin PR'in degistiremedigi bir workflow tanimindan kosmasi (`pull_request_target` veya `workflow_run` ile base'deki `ci_gate.py`), ayrica branch protection/ruleset ile 'gate' zorunlu check'inin yalniz GitHub Actions uygulamasindan gelmesinin sart kosulmasi.
- `promote`'un check adi yerine kosu kimligiyle calismasi: `.github/workflows/verify.yml` icin `event=pull_request`, `head_sha=H`, `check_suite.app.id=15368` suzgeci, en buyuk `run_attempt` icin `/actions/runs/{id}/jobs` uzerinden job sonuclari ve `check_run.head_sha==H` dogrulamasi; ya da kosunun urettigi run-id'ye bagli artefakt/imzali kanit okunmasi.
- `stable` hedefinin PR head'i degil `github.sha` (merge commit) olmasi, `H`'nin `$SHA`'nin atasi oldugunun ve `pull_request.merge_commit_sha==SHA` eslesmesinin kontrolu, tam olarak bir merged PR sarti.
- `promote` icin ayri ve `cancel-in-progress: false` bir concurrency grubu, idempotent create/PATCH, hata/kesilme sonrasi `stable`'i ileri saran zamanli (schedule veya workflow_dispatch) uzlastirma kosusu ve 'not a fast forward' durumunda durust hata + otomatik duzeltme.

Ozet (inceleyici): Inceleme taban kodda (56b7d3e) verify.yml:65-71'deki bootstrap/head fallback'i, verify.yml:98'deki ad+success check okumasini ve `limits` alanina ci_gate.py'de hic referans olmadigini dogruladi; ci_gate.py'nin tam okumasi arac kesmesi nedeniyle tamamlanamadi, D-149/D-150 ve TRAP_LIST iddialari dogrulanmadi ve tasarim testleri kosulmadi.

## A2

- **A2-T1 · YUKSEK** `limits` alani bos/bozuk tipte geldiginde (yok, `{}`, `[]`, null, 0, -1, 5.0, "5", true gibi) kapi gecerse verifier'daki dongu hicbir satir olcumu yapmaz; tabanda d139 `limits`'i tip kontrolsuz `[int]$p.Value` ile dolasir ve ci_gate bu alani hic okumaz, yani tek savunma gate'te eklenecek kontroldur.
  - Kabul testi: Yeni `ci_gate.py` self-test'inde ayni PR icin limits sirasiyla yok, `{}`, `[]`, null, 0, -1, 5.0, "5", true, ic ice nesne iken gate FAIL ve `stable` yazilmaz; limits kontrolunu silen mutantta en az bir test kirilir.
  - Builder karari: Kabul: L1, L2.
- **A2-T2 · YUKSEK** Kod uzantisi listesi sabit ve buyuk/kucuk harf duyarsizligi belirtilmemis; `.PY`, `.Yaml`, `.cmd`, `.bat`, `.pyw`, `.psm1`, `.ts`, `.json` ya da uzantisiz dosya kod sayilmazsa limits zorunlulugundan cikar (taban testlerinde `scripts/x.cmd` gibi yurutulebilir uzantilar mevcut).
  - Kabul testi: `tools/x.PY`, `scripts/run.cmd`, `scripts/run.bat`, `tools/run` (shebang'li, uzantisiz) ve kod iceren `.json` dosyasi ekleyen limitsiz PR'larda gate FAIL olur; liste disi her yeni uzanti bilerek kabul ediliyorsa D-284 raporunda gerekce satiri bulunur.
  - Builder karari: Kabul: uzanti listesi kaldirildi, `.md` ve kapanis yollari disinda her dosya (L4).
- **A2-T3 · YUKSEK** Limitli buyuk bir `.py` dosyasi `.md`/`.txt`/`.json` adina yeniden adlandirilirsa veya silinip kod sayilmayan uzantiyla yeniden eklenirse degisen yol artik kod sayilmaz; tabanda degisim `--no-renames` ile olculur, ancak L5 silinen dosyayi limitsiz PASS saydigi icin silme+ekleme cifti atlatma olur.
  - Kabul testi: Limit ustundeki `tools/buyuk.py` icerigi ayni birakilarak `tools/buyuk.md`'ye rename eden ve `tools/buyuk.py`'yi silip `tools/buyuk.txt` ekleyen iki ayri PR'da limits girdisi yokken gate FAIL olur ya da ayni blob'un kod sayilmayan adla gelmesi acikca raporlanir.
  - Builder karari: Kismen: `.txt` vakasi L4'te. `.md` adi limitsiz kalir: beyan edilen sinir.
- **A2-T4 · YUKSEK** Limit degerini PR'in kendisi yazdigi icin ust sinir yok: 5000 satirlik yeni dosyaya `limits: {"dosya": 100000}` yazan PR gate'i PASS eder; brief ust siniri bilerek reddettigi icin kapi kendi beyanina guvenir.
  - Kabul testi: Taban dosyasina 200+ satir ekleyip limits degerini cok yuksek (or. 100000) yazan PR'da gate FAIL ya da en az `CHANGED_BEYOND_SLACK` turu bir uyari/olcum satiri uretir; sinir tanimlanmiyorsa D-284 raporunda bunun bilinen zayiflik oldugu yazilir.
  - Builder karari: KAPATILMADI: limit_ust_siniri, brief'te beyan.
- **A2-T5 · ORTA** Gate (json/lindisiyle tip ve anahtar kapsami) ile verifier (PowerShell `[int]` ve `@(Get-Content).Count`) ayni degeri farkli olcebilir: "5"/true/5.9 verifier'da sessizce 5/1/5 olabilir, CRLF-BOM-son satir da satir sayimini kaydirabilir; biri PASS digeri FAIL ya da tersi olur.
  - Kabul testi: Ayni allowlist ("5", true, 5.0 tipleri; CRLF'li dosya limit=N-1; BOM'lu dosya) hem yeni `ci_gate.py` hem `office_verifier_d284.ps1` ile kosulur, ikisi ayni sonucu verir ve tip hatasi verifier'da da exit!=0 olur.
  - Builder karari: Kapi yalniz tam sayi kabul eder; verifier'in tip donusumune kotu deger ulasmaz. Satir sayisini kapi olcmez.
- **A2-T6 · ORTA** Yeni kural merge sonrasi tum kosan `ci_gate.py` yonetici surumunde devreye girer; tabandaki self-test fiksturleri (ci_gate.py:636, 687, 804, 813, 820, 841) `limits` icermedigi icin D-200 fikstürleri kirilir, limitsiz eski allowlist'li acik PR'lar da (acik PR olup olmadigi burada dogrulanmadi, UNVERIFIED) yeniden degerlendirilir.
  - Kabul testi: Uygulama sonrasi `ci_gate.py` self-test'lerinin tamami gecer (fiksturlere limits eklenmis, T9 geregi mevcut assertion'lardan hicbiri silinmemis); limitsiz eski allowlist'li ornek PR ve yalniz dosya-basligi degistiren PR icin beklenen sonuc acikca yazilmis ve tek teste baglanmis olur.
  - Builder karari: Fiksturlere limits eklendi, hicbir beklenti silinmedi. Limitsiz eski allowlist'li acik PR merge sonrasi FAIL alir.
- **A2-T7 · ORTA** Self-test L1-L6 su senaryolari kapsamiyor: buyuk harf uzanti, `.cmd`/`.pyw`/uzantisiz dosya, rename ile uzanti degistirme, float 5.0, ayni anahtarin JSON'da iki kez gecmesi, silinmis dosyaya anahtar (verifier MISSING), limits anahtarinin degismeyen dosyaya yazilmasi; bu yuzden yeni kosullardan biri mutasyonla silinince testler kirilmaz.
  - Kabul testi: D-284 REPORT'ta bu yedi senaryo icin en az birer test satiri ve her yeni kosulu (bos limits, tip, anahtar-head, kapsam, uzanti listesi) silen ayri mutantta en az bir kirmizi test gosterilir.
  - Builder karari: Kabul: L2, L3, L4, L5, L7 ve mutasyon.

Daha guvenli secenekler (inceleyici):
- Uzanti beyaz listesi yerine 'degisen her dosya, docs/markdown degilse koddur' kuralini kullan ve listeyi yine de genis tut (.cmd .bat .pyw .psm1 .ts .json dahil, buyuk/kucuk harf duyarsiz); boylece uzanti/rename atlatmasi tek kuralda kapanir.
- Limit degerini PR'in beyanina birakma: tabandaki dosyanin satir sayisi + sabit pay (T5) gibi bir formul ile gate hesaplasin, allowlist'teki sayi yalniz gerekce olsun; satir sayimini gate ve verifier'in cagirdigi tek paylasilan yardimci yapsin ve tip dogrulamasini `--frozen-only` yolunda da tekrarlasin.
- Rename/silme+ekleme icin blob hash'ine bak: ayni icerik kod sayilmayan uzantiyla geliyorsa kod say; yeni kural icin fiksturlere limits eklenirken mevcut assertion'lar degistirilmez ve her kosul icin ayri mutasyon testi zorunlu tutulur.

Ozet (inceleyici): Bu yanit yalniz taban `56b7d3e` uzerinde kosulan uc grep komutunun kanitina dayanir: d139 limits'i tip kontrolsuz okur, taban ci_gate limits alanini hic okumaz, degisim `--no-renames` ile olculur; verify.yml ve promote ayrintilari ile acik PR durumu UNVERIFIED kaldi, yeni tasarimin kodu olmadigi icin L1-L6 davranisi tasarim metninden alindi. En buyuk riskler uzanti/rename atlatmasi, kendi beyan edilen limits degeri ve gate-verifier olcum tutarsizligi; kabul testleri bu uc noktada somut dosya ve degerlerle mutasyon dahil tanimlandi.
