# D-281 birleşik tasarım gerekçesi (eski taslak belgesi)

Durum: operatör kararı 2026-12-26 ile kesinleşti; D-281 + D-282 taslağı tek D-281 PR'ı oldu. Bu dosya aktif taslak değil, karar gerekçesinin tarihsel tasarım özetidir; bağlayıcı kapsam `D-281_BRIEF.md` dosyasındadır. D-283 authoritative gate bu belgeden sonra D-281 kapsamına katildi; eski ölçüm satırları o anki taslağa aittir. Bu dosya review kaydı değildir ve `D-281-review.json`/`D-282-review.json` üretmez.

## Tasarım
1. D-281'in güvenilir master `review` workflow'undan gelen artifact/attestation/digest/head_sha zinciri korunur.
2. D-282 enforcement korunur: korunan yolda BUILDER'ın eklediği legacy `claude`/`deepseek`/`human` kaydı yeterli değildir; `github-actions` kaydı ve production `validate` zinciri aranır.
3. Bu birleşik kararda ek şart: korunan yol için Actions incelemesi tek başına yetmez. TRUST registry'deki sabit operatör (`rubicanjr`) için GitHub Reviews API'den mekanik doğrulanan `OWNER` + `APPROVED` + güncel head `commit_id` kaydı gerekir.
4. Harness/yetki değiştiren PR'da Actions artifact'i ancak `harness=true` taşır ve tek hata `harness_diff` ise aynı operatör onayıyla kabul edilir. Ek provenance hatası varsa onay yeterli değildir.
5. Operatör review kayıtları API liste sırasına güvenilmeden `(submitted_at, id)` ile sıralanır. Bozuk `submitted_at`, int olmayan `id`, API hatası, başka kullanıcı, PR yazarının kendi onayı, eski SHA ve DISMISSED/CHANGES_REQUESTED fail-closed'dur. Operatörün kendi açtığı korunan PR için mekanik onay yolu yoktur; bu bilinçli availability bedelidir ve ayrı insan/ikinci-owner mekanizması ancak yeni kararla genişletilebilir.
6. Onay sonrası gate kendiliğinden yeniden koşmaz; operatör ilgili `verify` koşusunda `gate` job'unu Re-run eder veya yeni commit push eder. Onaydan sonraki herhangi bir push `commit_id` eşleşmesini bozar ve RED üretir.

## Y-1/Y-2 değerlendirmesi
- Y-1 (`zorunlu=false` legacy kayıt): bu kararda `github-actions.zorunlu=true` olduğu için kapanır; legacy kayıt korunan PR'i geçiremez.
- Y-2 (prompt injection): KAPANDI yazılmaz. Model çıktısı tek kanıt olmaktan çıkarıldı çünkü mekanik artifact zincirine ek olarak insan operatörün güncel-head GitHub onayı aranır. Operatör onayı enjeksiyonun ürettiği yanlış/seyrek inceleme içeriğini anlamaya mekanik olarak çalışmaz; `[CAPABILITY_GAP: prompt_injection]` ve `[CAPABILITY_GAP: llm_review_quality]` açık kalır.

## Negatif test eşlemesi
| senaryo | test | beklenen |
|---|---|---|
| onay yok | AP7, AP10, B05 | FAIL |
| başka kullanıcı | B05 | FAIL |
| PR yazarının kendi onayı | B15/B17 | FAIL |
| eski SHA'ya onay | B08 | FAIL |
| DISMISSED / CHANGES_REQUESTED | B07/B11, B18 | FAIL |
| API hatasi / JSON hatası | B02/B03 | FAIL |
| ters veya karışık review sırası | B18/B19 | yeni karar kazanır |
| bozuk `submitted_at` / bozuk `id` | B20/B21 | FAIL |
| normal korunan yol + geçerli onay | AP15 | PASS |
| harness + geçerli onay | AP11 | PASS |
| harness + ek provenance hatası | AP12 | FAIL |
| registry gevşetme + onaysız | AP13 | FAIL |

Ölçüm: `ci_gate` self-test 120/120, `review_bootstrap` 21/21. Mutasyonlar ayrı rapor dosyasında: operatör zorunluluğu/registry alanı/APPROVED-state/current-head/API-liste/PR-yazarı kontrolleri ve review sıralama/ISO/id kontrolleri KILLED.

## İlk PR bootstrap'ının dürüst sınırı
Bu birleşik PR master'da henüz olmayan helper'ları, registry alanlarını, `harness=true` üreten runner'ı ve zorunlu operatör-onayı mantığını getirir. Master eski kapıyı koşturduğu için ilk PR kendi yeni mekanizmasını kullanamaz. Kabul yolu ancak operatörün bağımsız incelemesi ve eski kapının kabul ettiği gerçek legacy review kaydı, ya da operatörün platform koruması dışında bilinçli birleştirme kararıdır. İkinci yol kalıcı kural değildir ve mekanizmanın kendi kendini onaylaması sayılmaz. Merge sonrası korunan PR'ler yeni yolu kullanır.

## Açık gap'ler
`gate_job_spoof` D-283 veya eşdeğer uygulama olmadan açık. `long_pr_review_lock` ve `review_scan_availability` bilinçli gevşetilmez; kurtarma yeni PR açmaktır. Artifact/run silme, empty-change verdict shopping, base retarget, admin/plan sınırları ve private-zero-cost isolation açık. Gerçek GitHub kabul testleri koşulmadı; sonuçlar UNVERIFIED.

## Rollback
Birleşik kararın rollback'i `operator_onay_zorunlu` alanını kaldıran/`false` yapan ayrı operatör kararıdır. D-282'nin kendisi de ayrıca `zorunlu=false` revert'iyle geri alınabilir. Gate fail-closed kalırsa mekanik bypass yazılmaz; operatör kararı DECISION_LOG'a yazılır.
