# D-285 BRIEF: Ofis, genel gorev sonucundaki alintilari kaynakla denetler

## KARAR ID
D-285 · 8 bilesen calismasinin 1. urun adimi (B1 nesnel denetleyici, B2 Ofis'in kostugu salt okunur arac).

## ROL
ARCHITECT, on incelemeden sonra BUILDER: Devin. VERIFIER: CI. COMMITTER: operator.

## HEDEF
Genel gorevin (GEN) ozeti bugun yalniz "SHA dogru, ozet bos degil" ile kabul bekliyor; icindeki iddiayi Ofis denetlemiyor. Bu karar:
1. `request_body_genel` istemi, depoya dayanan her bulgu icin ayri satir ister: `KANIT: <yol>:<satir> | <o satirdan aynen alinti>`.
2. Yeni `tools/office_pilot_kanit.py`, dogrulanmis ozetteki bu satirlari kartin `source_sha`'sindaki dosyayla karsilastirir.
3. `/pilot` `detail` yaniti `kanit` alanini tasir; ekran sayiyi ve eslesmeyen satirlarin nedenini gosterir.
Duzeltme turu YOK (sonraki karar); Kabul/Ret kurali DEGISMEZ; yalniz onay penceresinin METNI denetim sonucunu tasir (Kabul'de denetim tam degilse uyarir, engellemez).

## KANIT (master `d74a631`)
- `tools/office_pilot.py` `genel_terminal`: yalniz `summary` bos degil ve `head_sha == source_sha` olculur.
- `tools/office_pilot.py` `detail`: ozet, karttaki `summary_sha256` ile eslesince doner. Alintilar ozetin icinde oldugu icin ayni ozetle baglidir; yeni sema ya da journal alani gerekmez.
- `tools/office_pilot_review.py`: ikinci oturum yargi uretir, nesnel olcum degildir ve ayri ACU harcar.

## SOZLESME
`denetle(ozet, sha)` -> `{durum, toplam, eslesen, hatali: [{sira, neden}]}`; istisna sizdirmaz (on inceleme A2-T1).
- `durum`: `denetlendi` | `kanit_yok` (hic KANIT satiri yok) | `kaynak_yok` (commit yerel depoda yok) | `okunamadi` (git hatasi, eksik nesne, zaman asimi) | `sinir_asildi` (40'tan cok satir: git hic kosmaz; ya da okunacak farkli dosyalarin toplami 8 MB ustu: icerik okunmaz). `denetlendi` disinda `toplam=eslesen=0`, `hatali` bos.
- `neden` kapali liste: `bicim`, `yol`, `dosya_yok`, `satir_yok`, `alinti_farkli`, `alinti_kisa`, `dosya_buyuk`, `tekrar`, `celiski`.
- `KANIT:` ile baslayan (onunde girinti, liste isareti ya da numarasi, `>`, vurgu isareti olsa da) ama bicime uymayan satir atlanmaz, `bicim` hatasi sayilir. Satir ortasindaki `KANIT:` yalniz ardindan `:sayi |` geliyorsa sayilir; tam genislik harf NFKC ile yakalanir. SINIR: baska alfabenin benzer harfi (Kiril) yakalanmaz. Ayni yol:satir ikinci kez gelirse `tekrar`: sayiyi sisirmez (A1-T6). Ayni yol:satir icin hem uyan hem uymayan alinti varsa hepsi `celiski`; sira sonucu degistirmez.
- Yanitta yol, alinti, git hata metni ya da dosya icerigi YOK; yalniz sira ve kapali neden (A1-T3).
- `sha` tam 40 kucuk harf hex degilse git hic kosmaz (A1-T1).
- Okuma yalniz git nesnesinden: arguman listesi, kabuk yok, calisma agaci okunmaz. `git ls-tree -l --full-tree` tek cagrida kip, boyut ve nesne kimligini verir; icerik yalniz o kimlikten okunur, yol ikinci kez cozulmez (A1-T2). Yalniz 100644/100755; en cok 1 MB, boyut okumadan ONCE bilinir (A1-T4).
- Yol: bos, `.`, `..`, `.git` parcasi, `:`, `\`, kontrol karakteri, bas `-` ya da `/` yok; desen yorumlanmaz (`--literal-pathspecs`).
- Ortam: devralinan `GIT_*` degiskenleri silinir; `GIT_NO_LAZY_FETCH=1`, `GIT_TERMINAL_PROMPT=0`, `GIT_NO_REPLACE_OBJECTS=1`, `protocol.allow=never`. Kullanicinin kendi git ayar dosyasi KAPATILMAZ: Windows'ta `safe.directory` oradadir ve Ofis'in diger git cagrilari da onu kullanir.
- Toplam sure en cok 5 sn (tek butce, butun cagrilar); ekranin 40 sn okuma sinirinin altinda.
- Eslesme: satir sonu CR'si ve iki uctaki bosluk atilir, alinti satirda aynen gecer; alinti en az 12 bosluksuz karakter.
- Denetim `detail` icinde kalir: ozet, kartla ayni SHA'da iken bir kez olculur. Ayri istek (A2 onerisi) ikinci saglayici cagrisi isterdi.

## EKRAN
`Kaynak denetimi  5/6 alıntı kaynakla aynı` ve hatali satirlar. Sabit not her durumda: `Yalnız KANIT satırları denetlenir; alıntının aynı olması sonucun doğru olduğunu göstermez.` Alan eksik, bilinmeyen durum, tutarsiz sayi -> `denetlenmedi` (A1-T7). `kaynak_yok` metni Ofis'i yeniden acmayi soyler. `kanit_yok`, `kaynak_yok`, `okunamadi`, `sinir_asildi` BASARI GIBI gosterilmez. Metin `textContent` ile yazilir.

## DONDURULMUS
Allowlist `unfrozen` disindaki her sey. Ozellikle journal semasi, `transition`, `genel_terminal`, `evaluate`, Kabul/Ret, ACU sinirlari, `office_pilot_review.py`.

## TRAP LISTESI
T1-T16 (`TRAP_LIST.md`) gecerli.

## LIMIT + ARTEFAKT LISTESI
Satir limitleri allowlist'te.
1. `tools/office_pilot_kanit.py` (yeni)
2. `tools/office_pilot.py` (istem metni; `detail` icinde tek alan)
3. `tools/test_pilot_kanit.py` (yeni)
4. `office3d/office3d_console.js` (genel kart satirlari ve metin islevi)
5. `scripts/office3d_d285_test.mjs` (yeni), `scripts/ci_verify.sh` (tek satir)
6. `scripts/ci_regression.txt`, `scripts/ci_protected_paths.txt` (yalniz ekleme)
7. `scripts/office_verifier_d285.ps1` (sablon kopyasi)
8. `D-285_{BRIEF,REPORT,PRE_REVIEW,INDEPENDENT_REVIEW}.md`, `D-285_allowlist.json`, `qa_reports/D-285.json`, `qa_reports/D-285-review.json`
9. `DECISION_LOG.md` (yalniz ekleme)
`detail` yanit anahtarlarini TAM olcen mevcut test varsa yalniz `kanit` anahtari eklenir; baska beklenti degismez.

## SELF-TEST LISTESI
- K1 dogru alinti -> eslesen. K2 bir karakteri farkli alinti -> `alinti_farkli`. K3 dogru alinti, yanlis satir -> `alinti_farkli`; satir 0 ya da dosya disi -> `satir_yok`.
- K4 calisma agacinda degistirilmis dosya sonucu DEGISTIRMEZ (kaynak commit). K5 dosya yalniz calisma agacinda -> `dosya_yok`.
- K6 `../`, mutlak yol, `C:\`, `-x`, `a:b`, NUL, sembolik bag, dizin -> red; git disinda dosya acilmaz.
- K7 KANIT yok -> `kanit_yok`. K8 bozuk satir -> `bicim`. K9 41 satir -> `sinir_asildi`. K10 bilinmeyen SHA -> `kaynak_yok`. K11 git hatasi/zaman asimi -> `okunamadi`. K12 1 MB ustu -> `dosya_buyuk`. K13 kisa alinti -> `alinti_kisa`.
- K14 yanit ve hata metninde yol, alinti, dosya icerigi YOK. K15 `detail` yaniti `kanit` tasir; denetim hata verse de ozet ve nonce doner. K16 ozet SHA'si tutmazsa denetim KOSMAZ.
- E1-E4 ekran: tam eslesme, kismi, kanit yok, okunamadi; hicbiri "doğru" ya da "geçti" demez, Kabul/Ret gorunurlugu degismez.
- K17 40 satir denetlenir, 41 -> `sinir_asildi` ve git sayaci 0; gecersiz SHA'da da 0. K18 CRLF, `|` iceren alinti, son satir, 11/12 karakter siniri. K19 ayni yol:satir -> `tekrar`. K20 git stderr'indeki isaret metni yanitta YOK. K21 devralinan `GIT_DIR` etkisiz; `refs/replace` icerigi degistirmez. K22 blob'u eksik depo -> `okunamadi`, ag istegi yok. K23 `denetle` beklenmeyen istisnada `okunamadi`. K24 toplam sure butcesi cagrilar arasinda paylasilir.
- K27 onekli, K28 farkli harfli (`Kanıt:`, `kanit:`) ya da numarali (`KANIT 2:`) satir paydadan dusmez, `bicim` sayilir. K29 ekran testi (47 kontrol) dogrulayicinin olctugu modulun icinden de kosar.
- K31 satir ortasi, tam genislik, U+FFFD -> `bicim`. K32 toplam 8 MB siniri, icerik okunmadan. K33 ekran testi iki bozuk ekran kopyasinda kirmizi.
- K30 ayni satira celisen alintilar, iki sirada da 0 eslesme ve `celiski`.
- K34 baska tablo hucresindeki `yol:satir` KANIT sayilmaz; ayni satirdaki gercek KANIT hucresi sayilir; kacisli `\|` hucreyi bitirmez. K35 kisa alinti da celiskiye girer; dogru ama kisa alinti `alinti_kisa` kalir, siradan bagimsiz.
- K36 isaretli liste (`- [x] KANIT: yol:1 metin`) ayirici eksik olsa da `bicim` sayilir, dusmez. Istem 1000 karakter ust sinirini yazar (K25).
- E5 `hatali` alani yok ya da liste degil, `toplam` > 40 -> `denetlenmedi`.
- E6 hicbir durum "doğru", "geçti", "başarılı", "onay" demez. E7 inceleme kartinda (`GEN-R-`) denetim satiri yok.
- E8-E11 onay penceresi: sonuc yazilir; Kabul'de tam eslesme disinda (kismi, bozuk, yapilamadi) `DİKKAT: kaynak denetimi tam değil.`; Ret'te uyari yok. E12 inceleme kartinda metin yok.
- E5 `kanit` yok/null/bilinmeyen durum/eslesen>toplam/negatif -> `denetlenmedi`.
- Mutasyon: olculen kosul bozmalarinin sonucu REPORT'ta sayiyla yazilir; "her kosul" iddiasi yoktur (`--literal-pathspecs` yakalanmaz).
- Canli kabul (merge sonrasi, operator onayli, en cok 1 ACU): iki farkli gercek GEN gorevinde alintilar denetlenir; biri yeni Ofis acilisinda tekrarlanir. Canli olcumden once B1/B2 puani YUKSELMEZ.

## CAPABILITY GAPS
- [CAPABILITY_GAP: anlam_denetimi] Alinti gercek olabilir ama iddiayi desteklemeyebilir; bunu olcmez.
- [CAPABILITY_GAP: kanitsiz_iddia] Kaynak gosterilmeyen cumleyi bulmaz.
- [CAPABILITY_GAP: duzeltme_turu] Eksik kaniti yeniden isteyen adim yok.
- [CAPABILITY_GAP: review_provenance] Inceleme kaydinin kaynagini kapi makineyle kanitlamaz; D-281 kapatir, bu karar kapatmaz.
- `source_sha` uzak `master` ucudur (`remote_master_sha`). `ofis_guncelle.py` acilista uzak `master`'i indirir, bu yuzden commit genelde yereldedir. Acilistan sonra merge olduysa, guncelleme atlandiysa ya da ag yoksa `kaynak_yok` doner. Otomatik fetch bu kararda YOK.
- A1-T5 (ayirac sizmasi) mevcut kodda kapali: `submit_general` ayirac iceren metni reddeder.

## REDDEDILENLER
- Hatali alintida karti otomatik reddetmek: operator karari ve journal semasi degisirdi.
- LLM ile denetim: olcum deterministik kalmali.
- Yapisal cikti semasina alan eklemek: inceleme oturumu ayni semayi kullanir, ozet SHA'si alani kapsamazdi.

## FULL_SECURE BEYANI
Bagimsiz on inceleme kod yazilmadan once yapildi (iki parca, 14 tehdit; `D-285_PRE_REVIEW.md`). Karsiliklari yukarida isaretlidir.

## CIKTI
Commit Devin'in dalinda, PR acik; merge operatorde.
