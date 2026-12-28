# D-284 RAPOR — kapı ve `stable` sıkılaştırması

## Gerçek Durum (kanıta bağlı)
Kod ve testler Linux'ta tamam. **Bağımsız son inceleme YAPILMADI**, Windows ölçülmedi, `promote` gerçek GitHub'da koşmadı. Taban `master` `d74a631` (D-260 birleştirildi; tek çakışma DECISION_LOG'daydı, iki tarafın satırları duruyor. LIMIT SUPERSESSION: `DECISION_LOG.md` 375->385). verify kaydı ve merge yapılmadı.

FULL_SECURE ön incelemesi (A1, A2) `D-284_PRE_REVIEW.md` içindedir. `gate` ve `promote` değişikliğinin ilk taslağı bu ön incelemeden **önce** yazılmıştı; yalnız `limits` kuralı baştan sona ön incelemeden sonra yazıldı.

## Ne değişti
| Yer | Önce | Sonra |
|---|---|---|
| `gate` | `master`'da kapı kodu yoksa base dalındaki, o da yoksa PR'daki kopya koşuyordu | Yalnız `origin/master`; okunamazsa iş kırmızı |
| `promote` | PR head'inde `gate`/`ubuntu`/`windows` adlı yeşil check arıyordu | Tek PR, en yeni `verify.yml` `pull_request` koşusu ve o koşunun üç işi; `.github` altını değiştiren PR'da otomatik terfi yok; commit, PR head'ini ikinci ebeveyn olarak taşıyan merge commit'i olmalı |
| allowlist `limits` | Kapı okumuyordu; boş bırakılırsa satır ölçümü atlanıyordu | Boş olmayan nesne, pozitif tam sayı, head'de var olan yol, çift anahtar yok, değişen her dosya kapsanır |
| `ofis_guncelle.py` | `stable`'daki yeni sürüm sormadan kuruluyordu | Konsolda `E` yazılmadan kurulmaz; 60 sn yanıtsızlık, başka yanıt ya da konsol yoksa kurulmaz, Ofis eski sürümle açılır |

`limits` kapsamı dışında kalan yalnız `.md` dosyaları ve kapanış yollarıdır.

## Testler (Linux)
- `scripts/ci_gate.py --self-test`: 110/110 (yeni: L1-L8). Mevcut testlerin beklentisi değişmedi; ortak test verisine geçerli `limits` eklendi.
- `tools/test_promote.py --self-test`: 14/14 (P1-P12, K1-K2). `verify.yml`'deki gerçek betik, gerçek `jq` ve `git` ile koşar; `gh` sahtedir.
- `limits` mutasyonu: koşullar tek tek bozuldu, 10/10 yakalandı. İlk koşuda `.md` istisnası yakalanmamıştı; L8 bunun için eklendi.
- `gate` ve `promote` mutasyonu: 24 koşuldan 19'u testle yakalanır. Kalan 5'i yedek kontroldür (dört `gh` hata çıkışı ve koşu numarası biçimi): kaldırılınca sonraki kontrol yine `stable`'ı yazdırmaz, bu yüzden sonuç değişmez. Sonradan eklenen koşullarda (P9-P11) 10 mutasyonun 10'u yakalandı.

- `scripts/ofis_guncelle.py --self-test`: 55/55 (yeni: O1-O6, O8-O12). Mevcut beklentiler değişmedi; onay sorusu eski testlerde `E` sayılır. Linux'ta gerçek sözde-konsol, Windows yolunda sahte tuş okuma.
- Otomatik PR taraması (Devin Review; bağımsız inceleme SAYILMAZ) `664758e`: Linux konsolunda `E` + iki Ctrl+D, Enter olmadan onay sayılıyor ve süre aşılıyordu (sözde-konsolda ölçüldü: 2 sn yerine 4,6 sn). Tek okumaya geçildi, satır sonu şart; O12 iki yeni durumla genişledi, eski okuma koduyla kırmızı. Windows okuma yolu değişmedi.
- Windows CI (`2a81d95`, deneme deposu): O5 ve O10 kırmızı; `664758e` tabanlı koşuda O2b ve O10. Neden test ölçümü: `hal()` ağacı `autocrlf=false`, ürün ise sistem ayarı `autocrlf=true` ile okuyordu; aynı ayarla Linux'ta 3 koşunun 1'inde üretildi. `hal()` artık ürünün `git`'ini kullanıyor ve okuma hatasında durur, beklentiler aynı: aynı ayarla 12/12 koşu geçti. Windows'ta yeniden ölçülecek.
- Onay mutasyonu: 25 denemeden 24'ü yakalandı, bozulmamış kopya geçti. Yakalanmayan (`merge` hedefi `origin/stable`): bu ref yalnız fetch anında güncellenir, bu yüzden ekrandaki SHA ile aynıdır.

## `41cb2e3` incelemesinin sonuçlandırılması (2026-12-28)
İnceleme: yüksek 5, orta 13, düşük 4, tavsiye ret. Önem dereceleri değiştirilmedi.

| Bulgu | Durum | Kanıt / kalan iş |
|---|---|---|
| H1, H2 | AÇIK | Kodla kapanmaz: `master`'a giren iş akışı sonrakileri belirler. Zorunlu CODEOWNERS onayı ve ayrı kapı uygulaması gerekir |
| H3 | AÇIK | İnceleme kaydının kökeni D-281'e bağlı |
| H4 | DARALTILDI | K2: `verify.yml`'in betik dışındaki yetki yüzeyi ölçülür, 20 bozmanın 20'si yakalandı. Verifier'ın D-139 ile bayt aynılığını kapı ölçer. PR'ın kendi testini zayıflatması yine de incelemeyle yakalanır |
| H5 | DARALTILDI | Kod değil, geçiş şartı: aşağıdaki "İlk geçiş" |
| O3 | KAPATILDI | K2 |
| O4 | KAPATILDI | Sahte `gh`, `jq` hatasını artık hata koduyla döndürür |
| O5 | KAPATILDI | P12: PR'ın `merge_commit_sha` değeri terfi edilen commit olmalı; önce kırmızı ölçüldü |
| O6 | ÇÜRÜTÜLDÜ | `is_closing` inceleme kaydını sınırdan muaf tutar (`ci_gate.py` `limit_ihlalleri`) |
| Diğer orta ve düşükler | AÇIK | Yeni incelemede yeniden değerlendirilecek |

### İlk geçiş
1. Merge'den önce kurulu Ofis'te `agentos.guncelleme` değeri `off` olmalı. Eski sürüm (`4a65659`) bu ayara uyar: kendi testi U08 geçer, 24/24.
2. Merge'den sonra operatör tam SHA'yı ve farkı okur, ileri sarmayı elle yapar.
3. Ancak bundan sonra ayar kaldırılır; sonraki sürümler sorulur.

Gerçek bilgisayarda bu geçiş YAPILMADI.

## Kural değişikliğinin yan etkisi
Allowlist `limits` içine henüz var olmayan dosya yazılamaz. Bu yüzden inceleme dosyaları (`D-NNN_INDEPENDENT_REVIEW.md`, `D-NNN-review.json`) `limits`'e konmaz; `unfrozen`'da durur. Eski kapalı kararların allowlist'leri etkilenmez.

## Açık kalanlar
- Son bağımsız inceleme `41cb2e3` içindi. Bu sürümün incelemesi YAPILMADI.
- Gerçek PowerShell 5.1 konsolunda soru, Ctrl+C ve metin seçimi ÖLÇÜLMEDİ. Soruyu getiren sürümün kendisi bir kez sormadan kurulur.
- `gate_job_spoof`: PR kendi `verify.yml`'ini değiştirip sahte yeşil iş üretebilir. İlk incelemenin 1. parçası (head `4874eb3`, tamamlanmadı: 1/4 parça) bunu yüksek yazdı. Bunun üzerine `.github` değiştiren PR'ın merge'de kendiliğinden `stable`'a geçmesi durduruldu. Açık **tam kapanmadı**: kötü niyetli iş akışı bir kez `master`'a girerse sonraki koşuları o belirler. Koruma, korunan yol incelemesi ve operatör kararıdır; tam çözüm ayrı `agentos-gate` uygulamasıdır.
- Bu PR `.github` değiştirdiği için içeriği `stable`'a ancak bir sonraki uygun merge ile gider. LIMIT SUPERSESSION: `verify.yml` 115->122, `test_promote.py` 210->250.
- `review_provenance`: inceleme kaydının kaynağı makineyle kanıtlanmaz.
- `limit_ust_siniri`: PR kendi limitini yüksek yazabilir ya da kodu `.md` adıyla ekleyebilir.
- Art arda iki merge'de ilk `promote` iptal olabilir; `stable` sonraki merge'e kadar geride kalır.
- 100 satıra dolan API yanıtı reddedilir (sahte `gh` ile ölçüldü); gerçek sayfalama denenmedi.
- Yeni kapı kuralları ancak merge'den sonra etkilidir.

## TRAP raporu
T5: `ci_gate.py` limiti 1080, pay dar. T9: hiçbir test gevşetilmedi. Diğerlerinde ihlal görülmedi.
