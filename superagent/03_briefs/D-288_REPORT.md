# D-288 REPORT (birinci dilim)

- `tools/ders_deposu.py`: 200 satir, sha256 `841656b17a49583d8d975e76b29a0b12eaad16246ccaff72155078cc2314c51f`.
- Self-test 34/34, `memory_recall` 16/16 (Linux). Ilk surumde 17/17, T-288 duzeltmelerinde 12/12 kasitli bozma self-test'i dusurdu; biri once kacti, testi eklendi (gecici kopyada, repoya girmedi).
- Bagimsiz on inceleme koddan once YAPILDI (kaynagi BUILDER beyani). Bitmis kodun imzali incelemesi ve DECISION_LOG satiri bekliyor.
- Ofis bu modulu CAGIRMAZ; bilesen puani degismez.
- Commit/verify/denetim: commit yalniz kendi dalinda; verify kaydi ve yerel denetim yapilmadi.
- TRAP: T6 icin BM25, `redact` ve saat `memory_recall`'dan alinir. `GIZLI` kalibi `redact`'a EKTIR, yerine gecmez; `memory_recall.py` donmus oldugu icin orada genisletilmedi.
- LIMIT DEGISTI: `tools/ders_deposu.py` 175 -> 215 satir (T-288 duzeltmeleri ve testleri).
- Acik: Brief'teki RISKLER VE SINIRLAR.
