# D-288 BRIEF: kabul edilmis ve kaniti tam eslesen ders deposu (birinci dilim, Ofis'e bagli DEGIL)

## AMAC
`memory_recall.py` dersi yalniz metinden kimliklendirir, `verified` cagiranin bayragidir, proje/kaynak/curutme nedeni yoktur ve varsayilan DB gecici dizindedir. Bu haliyle Ofis'e baglanamaz.

## ROL
ARCHITECT + BUILDER: Devin. Bagimsiz inceleme: `review` workflow'u. Merge: operator.

## KAPSAM
- Yeni `tools/ders_deposu.py`; `memory_recall.py` DEGISMEZ.
- Kayit yalniz operatorce kabul edilmis kart (`DONE`, `closed_accepted`, `accepted`) + `denetlendi` ve tam eslesen denetimle; kosulu `ders_ekle` kendisi denetler.
- Kimlik proje + kaynak SHA + metin. Farkli ustveriyle tekrar ve curutulmus dersi geri ekleme RET.
- Gizli deger, e-posta, telefon: maskelenmez, RET. Sure zorunlu, en cok 90 gun.
- Geri cagirma: ayni proje, etkin, suresi dolmamis, her satir esigi gecer; yoksa bos.
- DB yolu acik ve mutlak; link RET; sema surumu farkliysa acilmaz; kilitte 1 sn.
- `ci_regression.txt`: `ders_deposu 23`.

## KAPSAM DISI
Ofis istemine baglama, istek butcesi, bozuk DB'de derssiz devam (ikinci dilim, D-285'ten sonra). Vektor arama, LLM ozeti.

## KABUL
`ders_deposu.py --self-test` exit 0 (Linux 24 `[OK]`; sembolik link acilamayan Windows'ta 23 ve bir `NOT_RUN`); ubuntu ve windows yesil.

## RISKLER VE SINIRLAR
- DB dosyasina dogrudan yazabilen kullaniciya karsi koruma yok. Kart ve denetim sozluktur; cagiran sahte sozluk verebilir, gercek kaynaga baglama ikinci dilimde.
- Dizin ACL'i bu modulde denetlenmez; Ofis'e baglanirken cagiran saglar.
- Telefon/e-posta ve gizli deger kaliplari sezgiseldir; ad, adres ve bilinmeyen anahtar bicimleri yakalanmaz.
- Tasarimdan sapma: BM25 esigi (`MIN_SCORE`) yerine en az 2 ortak, en az 4 harfli sozcuk. Olcum: tek dersli depoda `MIN_SCORE` hic gecilmiyor. Bu esik on incelemede YOKTU.

## GERI ALMA
Modulu ve regresyon satirini kaldiran revert PR'i. Hicbir calisan yol modulu cagirmaz.

## FULL_SECURE
Koddan ONCE bagimsiz on inceleme YAPILDI (28.12.2026, taban `d74a631`, dis model, iki bolum, tasarim uzerinde). Imzali artifact DEGIL, kaynagi BUILDER beyani [CAPABILITY_GAP: review_provenance].
- A1 sha256 `1cff3acd90b076b613bd197360a419103b8b77e8888b07b3109b629670dd0d12`
- A2 sha256 `000c0ff09bf95048c35f7419df91d322fe60d790b2e8aade0fc2cb0c5908f66d`

| Bulgu | Karar | Test |
|---|---|---|
| A1-T1 DB yolu yonlendirme | KABUL | Y1, Y2 |
| A1-T2, A2-T6 kimlik | KABUL | K1, K2, K3, H2c |
| A1-T4, A2-T5 dogrulama kapisi | KABUL | H3a, H3b |
| A1-T5, A2-T7 gizli deger | KABUL | H4 |
| A1-T6, A2-T2 sema surumu | KABUL | H7 |
| A2-T1 satir bazli esik | KABUL | H2d |
| A2-T4 kilit | KISMEN: bekleme siniri burada, Ofis siniri ikinci dilimde | H8a, H8b |
| A1-T3, A1-T7, A2-T3 enjeksiyon, butce | IKINCI DILIM | yok |
