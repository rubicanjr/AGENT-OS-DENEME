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

# Ek on inceleme: acilis onayi (B1/B2, kod yazilmadan once)

Inceleyici: deepseek (ucretsiz servis). Taban `9f524c1`. Bulgular inceleyicinin, `Karsilik` BUILDER beyanidir.

## B1 (yanit sha256 `c91dfd0e7a67bd89acd2afc4e89510773f7b0bdf3fb0045cf3806e342aeeca23`)

Taban (9f524c1) guncelle() icinde isatty/input/onay kodu yok; taban, tum denetimlerden ve listelemeden sonra onceki ref'ini yazip merge --ff-only yapiyor, yani tasarim bu adimin onune soru koymayi hedefliyor. Tasarim insansiz son adimi kapatma yonunde tutarli (isatty fail-closed, otomatik onay yok), ancak dondurulmus SHA dogrulamasi, cevap sonrasi denetimlerin tamaminin yeniden kosulmasi ve Unicode/duz metin taklidine karsi ekran ayristirmasi belirsiz ya da eksik; kotu is akisi, sahte yesil ve review_provenance kapanmiyor.

- **B1-T1 ORTA** Onayin atlatilmasi: stdin'in tty oldugu bir PTY/ConPTY altinda calisan zamanlanmis gorev ya da zararli yerel surec 'E' gonderebilir; tabanda isatty/input/otomatik onay kodu yok ve ofis_ac.ps1'in konsolu devraldigi iddiasi bu incelemede okunamadi (UNVERIFIED).
  - Kabul testi: O10'a ek olarak pty tahsis eden bir kosucudan 'E\n' gonderilince ya kurulum olmamali ya da bu, tasarimda acik bir sinir olarak belgelenmeli; gercek Windows kabugunda stdin'in isatty olup olmadigi olculup raporlanmali (UNVERIFIED).
  - Karsilik: Belgeli sinir: sozde-konsol/yerel kotu surec yanitlayabilir. Boru O10.
- **B1-T2 YUKSEK** Gosterilen SHA ile kurulan SHA farki: tabanda hedef bir kez refs/ofis/uzak-stable'dan okunup 7 hanesi gosteriliyor; soru sirasinda ayni ref'i yerel bir surec degistirirse ya da ekrandaki 7 hane baska bir commit'e denk gelirse tam 40 haneli baska SHA kurulabilir. Tasarim 'stable yeniden okunmaz' diyor ama ref'i dondurup kurulumdan once dogrulamayi ve 40 haneyi gostermeyi tanimlamiyor.
  - Kabul testi: Soru beklerken refs/ofis/uzak-stable baska commit'e tasinip E verilince ya kurulan HEAD ekranda yazili 40 haneli SHA'ya birebir esit olmali ya da kurulum olmamali; 7 haneli onek cakismasi icin de ayri test gecmeli.
  - Karsilik: O2b, O4, O5: 40 hane ekranda, hedef ref degisirse ret, merge SHA ile.
- **B1-T3 YUKSEK** Soru sirasinda yaris: cevaptan sonra dal/HEAD/agac/yerel cakisma yeniden olculse de bu olcum ile update-ref/merge arasinda TOCTOU penceresi kalir; ayrica tabandaki status --untracked-files=no izlenmeyen/ignore'lu dosyalari gormedigi icin soru sirasinda olusturulan boyle bir dosya yeniden olculmezse sessizce silinebilir.
  - Kabul testi: Soru beklerken (a) gelen surumun ekledigi yola .gitignore'lu bir dosya yaz, (b) refs/ofis/uzak-stable'i baska commit'e tasi, (c) HEAD'e yerel commit at; her vakada cikis 10 olmamali, HEAD eski kalmali ve (a)'daki dosya bayt-ayni durmali.
  - Karsilik: O5 (a-c dahil 5 durum); milisaniyelik pencere belgeli.
- **B1-T4 ORTA** Ekran taklidi: tabandaki temiz() yalniz ASCII C0/DEL ayiklar; U+202E (RTL override), U+200B gibi gorunmez Unicode ve commit konusuna yazilmis 'Kurmak icin E yazip Enter'a basin' metni guvenilir soru satirini taklit edip sahte SHA/onay izlenimi uretebilir. O9 yalniz kontrol karakterini kapsar, gorunmez Unicode'u ve duz metin taklidini kapsamaz.
  - Kabul testi: Konusu U+202E, U+200B ve birebir soru metnini iceren dis metinle uretilen ekran cikti baytlarinda ham U+202E/U+200B bulunmamali; soru metni yalniz guvenilir kodun tek satirinda gecmeli, dis metin satirlari ayirt edilir onekle gorunmeli.
  - Karsilik: O9: gorunmez/yon karakterleri ayiklanir, dis metin onekli.
- **B1-T5 ORTA** Etkilesimsiz calisma: isatty yanlisken sorulmamasi ve kurulmamasi dogru yonde, ancak onaysiz sonuc da 0 donduruyor; tabanda 0 'guncel/atlandi' demek oldugu icin cagiran sarmalayici 0'i basari sayarsa Ofis sessizce sonsuza dek eski surumde kalir ve gorunur bir hata yukselmez.
  - Kabul testi: stdin boru/kapali iken guncelle() 0 donmeli, HEAD/ref'ler degismemeli ve cikti tam 'KURULMADI' icermeli; ofis_ac.ps1'in 0/1/10 icin ne yaptigi Windows'ta olculmeli (UNVERIFIED), 0 'kurulmadi' anlamini tasiyorsa ayri cikis kodu sozlesmesi test edilmeli.
  - Karsilik: O2b: cikis 0 korunur (`ofis_ac.ps1` yalniz 10'a bakar), KURULMADI satiri.
- **B1-T6 YUKSEK** D-284 yuksek bulgulari kapsami: bu tasarim yalniz son adimi (bilgisayarin sormadan kurmasi) kapatir; master'a giren kotu is akisinin stable'a terfi etmesi, PR'daki sahte yesil (gate_job_spoof), inceleme kaydinin kokeni (review_provenance) ve Y-3 kapanmaz. Ekrandaki 'CI-yesil' ifadesi kanit degil iddiadir; onay kodu incelemesi degildir.
  - Kabul testi: Sahte yesil uretilmis bir stable commit'i ile operatore E bastirilan uctan uca testte kurulumun gerceklestigi ve bu sonucun 'Kapatmadigi' listesinde belgeli oldugu, onay yoksa ayni commit'in kurulmadigi dogrulanmali; gate_job_spoof/review_provenance testleri bu ekle degismeden ayni sekilde kirik kalmali.
  - Karsilik: Brief BILINEN SINIR; merge anindaki riskler acik.
- **B1-T7 ORTA** Gecis'te bir kerelik onaysiz kurulum: D-284 .github degistirdigi icin onay mekanizmasini getiren guncelleme tam da sormadan kurulacak; bunu durduran ya da kullaniciya ayrica bildiren bir adim tanimli degil. Bu, ayni guncelleme icinde bilinen bir atlama penceresidir.
  - Kabul testi: onceki=pre-D-284, yeni=D-284 iceren stable iken isatty olmayan ortamda guncelle() calistirilinca exit 10 ve HEAD degisimi gozlemlenmeli (belgelenmis istisna); ayni senaryoda bir sonraki acilis 10 vermeyip sormali ve ilk kurulumun onaysiz oldugu ciktiya yazilmali.
  - Karsilik: Brief BILINEN SINIR; tek seferlik istisna kapatilmadi.

Oneriler: Hedefi cevaptan sonra gecici bir ref'e (orn. refs/ofis/onay-yeni) update-ref ile dondurup merge'i o 40 haneli SHA'ya yap; ekranda 7 yerine en az 12-40 hane goster ve onayi 'E' yerine SHA'nin ilk 8-12 hanesini yazarak al (konu metninden taklit edilemez). / Cevaptan sonra tum denetim setini (status --untracked-files=all, yerel_cakisma, refs/ofis/uzak-stable == dondurulmus SHA, index.lock yok) tek bir kilitli kritik bolgede yeniden kos ve merge'ten hemen once sabit SHA'yi yeniden dogrula. / temiz() Unicode gorunmez/RTL karakterleri (U+200B-200F, U+202A-202E, U+2066-2069) de ayiklasin; dis metin satirlari guvenilir prompt'tan ayirt edilir bir onekle ve prompt yalniz guvenilir kodun tek satirinda yazilsin. / Onaysiz sonuc icin 0'dan farkli ayri bir cikis kodu (orn. 11) ya da makine-okunur bir 'KURULMADI' satiri kullan; ofis_ac.ps1'in 0/1/10 davranisi Windows'ta olculup sozlesme yazili hale getirilsin. / Gecis'teki onaysiz kurulum icin ilk kurulumda da sorulmasi ya da en azindan 'bu guncelleme onay mekanizmasini ekliyor, onaysiz kuruldu' seklinde kalici isaret/bildirim; merge-time sahte yesil ve review_provenance icin ayri tasiyici onlem alinmasi.

## B2 (yanit sha256 `f4fadc8caee6c63880c4bc830052f31bcb4ca1c6734ed490328fc0ee2282d007`)

Tasarımın çekirdeği (onay kod içinde, SHA-kilitli, onaysız çıkış 0, mevcut ret durumlarında sormama) taban davranışıyla uyumlu; ancak PS 5.1 kısayolunun soruyu görünür bir konsolda mı çalıştırdığı taban kodda doğrulanmadı ve okumada zaman aşımı yok, bu yüzden Ofis'in açılışta takılması ve operatörün habersiz eski sürümde kalması yüksek riskli. Ayrıca taban self-testleri tty olmayan stdin'de 10 beklediği için ya kırılacak ya da güvenli olmayan bir onay enjeksiyonu gerekecek; geçiş dönemi istisnası ve gerçek konsol testinin ilk açılışa ertelenmesi kabul testlerini yetersiz bırakıyor.

- **B2-T1 YUKSEK** OFIS_AC gizli/penceresiz veya bağsız konsolda başlarsa sys.stdin.isatty() yine True dönebilir ve input() görünmeden sonsuza dek bekler; soru servisler başlamadan önce sorulduğu için Ofis hiç açılmaz, tasarımda zaman aşımı yok.
  - Kabul testi: Masaüstü OFIS_AC kısayolunun gerçek hedefiyle (ofis_bootstrap.ps1'in kurduğu biçimde, UNVERIFIED) başlat: soru görünür ve yanıtlanabilir olmalı; ayrıca konsola bağlı olmayan veya görünmeyen konsolda okuma en geç 30 sn'de zaman aşımına düşüp kurmadan çıkış 0 ile Ofis'in açılması ölçülür.
  - Karsilik: 60 sn sure (O11, O12). Kisayol gorunur powershell.exe acar (ofis_bootstrap.ps1:60-62).
- **B2-T2 YUKSEK** Kısayol OFIS_AC'ı penceresiz başlatıyorsa (ofis_bootstrap.ps1'in kısayol tanımı taban commit'te okunamadı, UNVERIFIED) stdin her açılışta EOF olur, soru hiç görünmez ve operatör her açılışta 'KURULMADI' ile kalıcı olarak eski sürümde kalır.
  - Kabul testi: Güncelleme bekleyen temiz kurulumda aynı kısayol iki kez açılsın: her ikisinde de ekranda soru ve onaysız 0 görülmeli; tersi (soru yok, yalnız 0) çıkarsa kısayol değişikliği şart, test bu iki çıktıyı ayırt etmeli.
  - Karsilik: Kodda dogrulandi: kisayol penceresiz degil. Gercek makinede OLCULMEDI.
- **B2-T3 ORTA** Windows PowerShell 5.1 eski konsolunda QuickEdit seçimi, pencere odağının kaybı veya RDP kopması okumayı hata değil süresiz blok yapar; soru servis başlatmadan önce olduğundan Ofis takılı kalır ve tasarımda süre sınırı yok.
  - Kabul testi: Gerçek PS 5.1 konsolunda soru beklerken fareyle ekran seçilip beklenir: en geç 30 sn içinde 'KURULMADI' yazılıp Ofis açılmalı (zaman aşımı testi yoksa bu satır KIRMIZI sayılır).
  - Karsilik: Sure siniri var; metin secimi ekran yazimini durdurabilir, UNVERIFIED.
- **B2-T4 ORTA** Geçiş döneminde D-284'ün stable'a gelişi de sormayan son otomatik kurulumdur; ayrıca brief'in önerdiği gibi geçişten önce agentos.guncelleme off yapan operatör geçişten sonra da kapalı kalır ve soru hiç sorulmadığı için habersiz eski sürümde kalır.
  - Kabul testi: Geçiş senaryosu gerçek repo klonunda kurulsun: D-284 stable'a girdiğinde tam bir otomatik kurulum (çıkış 10) ve sonraki stable ilerlemesinde ekranda soru olmalı; veto off iken ekranda 'KAPALI' satırı ve soru olmamalı, AGENTS.md bu kalıcılığı açıkça yazmalı.
  - Karsilik: Veto acikken KAPALI satiri zaten yazilir (U08); belgeli.
- **B2-T5 ORTA** Geri alma etkileşimi tanımsız: D-284 öncesi bir sürüme --geri ile dönüldüğünde o sürümün sormayan ofis_guncelle.py'si çalışır, --guncele-don ile master'a dönüşte ise master zaten soran kodu içerir; ret sonrası refs/ofis/onceki'nin eski kalması --geri hedefini değiştirir.
  - Kabul testi: Onaylı kurulumdan sonra --geri ve --guncele-don çalıştırılsın: soru yalnız --guncele-don sonrasındaki ilk açılışta veya hiç çıkmamalı, önceki ref'i ret sonrası bayt-aynı kalmalı, R16 testi promptlu kodla yeşil olmalı.
  - Karsilik: R1-R18 yesil; D-284 oncesine donus siniri belgeli.
- **B2-T6 ORTA** Taban self-testleri (U01–U16) guncelle(w, out=log.append) çağırıp 10 bekliyor; CI'da stdin tty değil, bu yüzden yeni tasarımla hepsi 0 döner ve kırılır, E yolunu sınamak için stdin enjeksiyonu ise 'env/bayrak ile otomatik onay yok' kuralıyla çatışma riski taşır.
  - Kabul testi: Mevcut self-test dosyası kod satırı değişmeden yeşil olmalı; E yolu yalnız guncelle()'nin parametresi ya da sys.stdin/sys.stdout örneğiyle sınanmalı, üretim girişinde bu yolları açan hiçbir env/bayrak/argüman bulunmamalı (grep denetimi).
  - Karsilik: Self-test icinde sarmal; mevcut beklentiler degismedi. Uretimde env/bayrak yok (O10).
- **B2-T7 ORTA** Kabul testlerinin tamamı Python düzeyinde sahte stdin ile koşuyor, gerçek PS 5.1 konsolu (cp857/cp1254 altında Türkçe istem metninin kodlanması, Ctrl+C'nin PowerShell'e etkisi, kısayolun konsol türü) yalnız 'operatörün ilk açılışında' ölçülecek; yani en yüksek riskli alan üretim makinesinde ilk kez sınanır.
  - Kabul testi: ci_verify Windows job'una gerçek powershell.exe -File ofis_ac.ps1 koşumu eklenmeli ve E, boş Enter, EOF, Ctrl+C için dört otomatik satır üretilmeli; eklenemiyorsa bu dört ölçüm raporda UNVERIFIED yazılıp geçiş öncesi elle koşulmalı.
  - Karsilik: O11 sahte; gercek PS 5.1 UNVERIFIED yazildi.
- **B2-T8 DUSUK** Reddeden operatör her OFIS_AC açılışında 20 commit + dosya listesi eşliğinde aynı soruyla karşılaşır ve 'bir daha sorma' yok; ekranı geçmek için alışkanlıkla Enter'a basan operatör kalıcı olarak eski sürümde kalır, tek çıkış olan agentos.guncelleme off ise ekranda görünmez.
  - Kabul testi: Ret sonrası ikinci ve üçüncü açılışta sorunun tekrarlandığı, yalnız boş Enter'la 0 dönüldüğü ve onaysız çıktının sabit satır sayısını aşmadığı ölçülmeli; ayrıca onaysız çıktıda agentos.guncelleme off'u hatırlatan bir satırın bulunup bulunmadığı test edilmeli.
  - Karsilik: KURULMADI satiri vetoyu hatirlatir; reddi hatirlama yok.

Oneriler: Soruyu OFIS_AC açılışından tamamen çıkar; güncellemeyi yalnız operatörün açıkça tıkladığı ayrı 'OFIS_GUNCELLE' kısayolu/komutu yapsın, böylece açılışta takılma imkânsız olur ve geçiş dönemi istisnası da gerekmez. / Soru kalsın diyorsa: okuma öncesi Win32 GetConsoleMode/GetConsoleWindow ile görünür ve etkileşimli konsol doğrula, okumaya 30 sn zaman aşımı koy (msvcrt/select); görünür konsol yoksa veya süre dolarsa hiçbir şey yazmadan kurma ve Ofis'i aç. / İlk açılıştaki tek seferlik sormayan geçişi kaldır: promptlu kod stable'a elle bir kez çalıştırılarak (operatörün kendi E'si) kurulsun ve otomatik kurulum aynı sürümde kapansın. / Reddetmeyi sürüm başına hatırla (reddedilen SHA bir ref'e yazılsın) ve aynı sürüm için ikinci açılışta tek satır hatırlatmaya düş; 'kalıcı kapat' seçeneğini ekranda açıkça göster. / Prompt ve kontrol karakteri testlerini gerçek Windows CI'da ConPTY/WriteConsoleInput ile koşulsuz hale getir; değilse ilk gerçek ölçüm operatör makinesinde yapılmasın, geçiş elle doğrulanmış konsol testine bağlansın.
