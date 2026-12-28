# D-285 REPORT

## Gercek Durum (kanita bagli)
Kod ve cevrimdisi testler Linux'ta tamam. Bagimsiz KOD incelemesi, Windows, GitHub CI ve gercek Ofis gorevi: OLCULMEDI. B1/B2 puani degismedi.

## Olcum (Linux, 2026-12-27)
- `test_pilot_kanit` 31, `office3d_d285_test` 47: hepsi gecti (2026-12-28).
- `8601fe3` bagimsiz incelemesi: yuksek 1, orta 4, dusuk 12. O-2 ve O-3 once kirmizi testle dogrulandi (ekran 32/39; K28 FAIL), sonra duzeltildi. O-1: K29 ekran testini dogrulayici kapsamina aldi. O-4: verifier'in D-139 kopyasi oldugunu kapi zaten bayt olarak olcer. D-4 (40 siniri), D-10, D-11, D-12 duzeltildi.
- K30 (dis gorus X-01): ayni satira dogru+yanlis alinti 1/2, yanlis+dogru 0/2 veriyordu; once kirmizi olculdu, simdi iki sirada da 0/2 `celiski`. TEST BEKLENTISI DEGISTI: K14/K20 eski (hatali) davranisi bekliyordu; ayni girdide artik 1 yerine 0 eslesme ister, yani daha siki.
- `628c8fe` incelemesinin ara bulgulari (P1-1 toplam boyut, P1-2 satir ortasi, P1-3 U+FFFD, P1-5 protokol, P3-1 ekran testi): K31-K33 ve `GIT_ALLOW_PROTOCOL=none` ile kapatildi. P1-4, P1-6, P3-3, P3-4 dusuk, ACIK.
- `628c8fe` incelemelerinin SONU: imzasiz butunlesik inceleme yuksek 4, orta 9, dusuk 11 ("merge etme"); GitHub'da imzalanan parcali inceleme yuksek 0, orta 5, dusuk 18. Kotu sonuc gecerlidir, HIGH=0 ILAN EDILMEDI.
- Imzali O-1: kismi denetimde Kabul penceresi uyarmiyordu. E8-E11 once kirmizi (40/47), sonra duzeltildi. Yeni kosulun 6 bozma denemesinin 6'si yakalandi.
- Imzali O-2 (gosterilen denetim sonucu karar kaydina girmiyor) ACIK, [CAPABILITY_GAP: kanit_karar_kaydi]: kapanis semasi anahtar kumesini TAM ister (`validate_review_close`); yeni alan yazilirsa onceki surum gunlugun tamamini reddeder, surum geri alma bozulur. Ayri karar ve gecis plani gerekir.
- Otomatik PR taramasi (Devin Review, bagimsiz inceleme SAYILMAZ) `a4c9f4d`: tablo hucresinden yanlis uyari ve kisa alintida kacan celiski. K34/K35 once kirmizi, sonra duzeltildi. `e6c7323`: ilk duzeltme kacisli `\|` sonrasindaki bozuk KANIT'i atliyordu (eksik denetim tam gorunurdu); K34 genisletildi, once kirmizi, sonra duzeltildi.
- Ayni tarama, `f9fc2bd`: isaretli listede ayiricisiz KANIT satiri paydadan dusuyordu (K36, once kirmizi) ve istem 1000 karakter sinirini yazmiyordu (K25); ikisi duzeltildi. Tablo hucresindeki `Kanit: evet` icin uyari BILEREK kalir: suphede eksik sayilir. Yukaridaki test ve mutasyon sayilari onceki surume aittir; `test_pilot_kanit` simdi 32.
- T-286 oturumunun bulgusu: aday satir deseni 32000 karakterlik `- ` dizisinde 5 sn suruyor ve `AZAMI_SURE` onu kesmiyordu. Desen dogrusal hale getirildi; 299593 kisa girdide eski desenle ayni sonuc, K36 bes tekrarli girdide sureyi olcer.
- P4-2: bos `tests` listesini kapi zaten reddeder (D-235 G-7); listeyi PR'in secmesi ACIK.
- LIMIT DEGISTI: `test_pilot_kanit.py` 310 -> 370 satir (K30-K33). Ekran metni degisti: `sinir_asildi` artik boyutu da kapsar.
- Y-1 ACIK: kayit ayni PR'da builder tarafindan yazilabilir. Iki dosyayi `unfrozen`'dan cikarmak kapatmaz: kapi kaydi PR icinde ister, `unfrozen` disi yolu ise reddeder. Kapanis D-281'e baglidir; bu kapanmadan uretim PR'i ACILMAZ.
- Kalan dusukler (D-1..D-3, D-5..D-9) bilincli acik: davranisi yanlis gostermezler.
- Ilk kod incelemesi (`c1e73f4`, YARIM: P2 ve P3 bitti, digerleri kosmadi; kayit sayilmaz) sonrasi: K26 `detail`'i bu deponun gercek HEAD'i ve gercek git ile kosar (P3-4/P3-5); ekran aralik disi ya da tekrar eden `sira` gelirse `denetlenmedi` yazar (P2-1). Duzeltme geri alininca yeni testler kirmizi.
- Otomatik PR taramasi (Devin Review; bagimsiz inceleme SAYILMAZ) `a66e30e`: `1.`, `+`, `>`, `**` gibi onekli KANIT satirlari paydadan dusuyordu, uydurma satir varken ekran 1/1 gosterebilirdi. Duzeltildi, K27 eklendi.
- `test_pilot_genel` 42, `test_pilot_inceleme` 16, `test_pilot_durdur` 23, `test_office_pilot` 42; ekran d213, d254, d257, d264, d277: cikis 0.
- Kosul bozma: 39 denemenin 38'i yakalandi. Yakalanmayan `--literal-pathspecs`: `ls-tree` yolu desen saymaz ve `:` zaten reddedilir; ek katman olarak kaldi.

## Baslangic -> sonuc
Once: ozetteki iddia icin nesnel olcum 0. Simdi: bicime uyan her KANIT satiri kaynak commit'teki dosyayla karsilastirilir; gercek gorevde isabet orani OLCULMEDI.

## Test beklentisi degisikligi
`detail` anahtar kumesini olcen iki test yalniz `kanit` ile genisledi.

## Acik
- [CAPABILITY_GAP: anlam_denetimi], [CAPABILITY_GAP: kanitsiz_iddia], [CAPABILITY_GAP: duzeltme_turu], [CAPABILITY_GAP: review_provenance].
- Acilistan sonra merge edilen commit yerelde yoksa `kaynak_yok`.
- Bellek tavani olculmedi; icerik toplami en cok 8 MB.
- Builder'in yeni istem bicimine uyup uymadigi canli olculmedi.

## TRAP
T1-T16 okundu. PASS ilan edilmedi; merge, verify kaydi ve bagimsiz denetim yapilmadi. Commit yalniz `d-285-kanit-denetimi` dalinda.
