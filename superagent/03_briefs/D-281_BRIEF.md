# D-281 BRIEF — birlesik provenance, enforcement ve authoritative gate

## KARAR ID
D-281 · operator karari 2026-12-26: D-281 + D-282 tek PR. Koordinator karari 2026-12-26 13:08: bagimsiz incelemedeki iki YUKSEK bulgu da ayni D-281 PR'inda ele alinir; D-283 tasarimi bu karara katildi. Bu dosya gercek karar brief'idir; inceleme kaydi degildir.

## ROL
ARCHITECT + BUILDER ayni ajan; VERIFIER GitHub Actions; COMMITTER operator. FULL_SECURE zorunlu. Bu dosyadaki hicbir self-test bagimsiz inceleme sayilmaz. `D-281-review.json` bilincli olarak yazilmadi.

## HEDEF
Korunan PR icin mekanik kapi uc katmanli olur:
1. Guvenilir `master` review workflow'undan gelen artifact/run/digest/head_sha zinciri; public repoda attestation ek katmani.
2. Legacy `claude`/`deepseek`/`human` kayitlarinin yetersizligi; sabit operator `rubicanjr`'in OWNER + APPROVED + current-head GitHub onayi. Onay govdesi `RAPOR: <artifact-rapor-sha256 ilk16>` satirini tam esitlikle tasir.
3. PR'in yazamayacagi ozel GitHub App'in urettigi `agentos-gate` check-run'i. Bu check yalniz master tanimli `authoritative-gate` workflow'unda olculur; PR kodu checkout edilmez ve calistirilmaz.

Ucuncu katman bu PR merge edilip operator App/environment/branch-protection kurulumunu tamamlayana kadar aktif enforcement degildir; `gate_job_spoof` bu nedenle hala ACIK yazilir.

## KAPSAM SOYACAGI
D-281 provenance/attestation, D-282 enforcement ve D-283 App-pinned authoritative gate tasarimi bu tek kararda birlesti. `D-282_*` artefaktiklari ve `TASLAK_D281_D282_BIRLESIK.md` tarihsel tasarim kanitidir; bagimsiz karar olarak uygulanmis sayilmaz. `D-283_GATE_APP_TASLAK.md` artik gelecek karar taslagim degil, bu karara katilan mimarinin tarihsel gerekce ozetidir.

## KANIT VE RESMI BELGELER
- `workflow_run`: tetiklenen workflow dosyasi default branch'te olmalidir; `GITHUB_SHA` default branch son commit'i ve `GITHUB_REF` default branch'tir: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- `workflow_dispatch`: manuel tetik icin workflow dosyasi default branch'te olmalidir; input'lar `inputs` altinda gelir: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- Environment, environment secret ve deployment branch: Free'de yalniz public; private icin Pro/Team. Public->private donusunde kurallar ve environment secret'lari yok sayilir: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- Artifact attestation: Free/Pro/Team'de yalniz public repo; private/internal icin Enterprise Cloud: https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- Check-run yazma REST API'si GitHub App token'i ister; OAuth app/authenticated user check suite/create yazamaz: https://docs.github.com/en/rest/checks/runs ve https://docs.github.com/en/rest/guides/using-the-rest-api-to-interact-with-checks
- Check suite, ayni App'in ayni commit'teki check-run'larini toplar; push'ta otomatik suite acilir ve yeni check-run repo+SHA'ya gore dogru suite'e eklenir: https://docs.github.com/en/rest/guides/using-the-rest-api-to-interact-with-checks
- Required check icin success sayilan sonuclar `success`, `skipped`, `neutral`; en yeni head SHA'sinda pass gerekir: https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks
- Required status check istenirken belirli bir GitHub App kaynak olarak secilebilir; baska kisi/integration yazar ise merge edilemez: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- Branch protection API `required_status_checks.checks[]` icinde `context` ve `app_id` kabul eder: https://docs.github.com/en/rest/branches/branch-protection
- Ayni job/check adinin birden cok workflow'da kullanilmasi ambiguous sonuc uretir; benzersiz ad onerilir: yukaridaki protected-branches belgesi.
- PR reviews REST alanlari `state`, `commit_id`, `user`, `author_association`, `submitted_at`, `id`; liste siralamasi taahhut degildir, kod `(submitted_at,id)` ile siralar: https://docs.github.com/en/rest/pulls/reviews
- Workflow runs REST `created` parametresi ISO8601/search-syntax araligi kabul eder ve filtreli sorgu en cok 1000 sonuc dondurur: https://docs.github.com/en/rest/actions/workflow-runs ve https://docs.github.com/en/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax
- `gh attestation verify` signer workflow/source-ref/digest politikasi: https://cli.github.com/manual/gh_attestation_verify ; signer prefix/source-ref case-fold duzeltmesi icin gh >=2.102.0: https://github.com/cli/cli/releases/tag/v2.102.0
- ubuntu-24.04 runner-images olcumu (26.12): image 20261129.29.1, GitHub CLI 2.106.0: https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md ; rolling image duserse validator fail-closed.
Belgeden cikmayan gercek repo davranislari UNVERIFIED birakildi.

## DONDURULMUS
Bu karar disindaki karar artefaktiklari, journal, verify kayitlari, `stable` ve `master` dogrudan yazilmaz.

## TRAP LISTESI
T1-T6 gecerli; ozellikle T5 limit payi, T6 verify artefakti BUILDER yazamaz.

## LIMIT + HEDEF (su anki agac olculen)
- `scripts/review_runner.py`: limit 1610, olculen 1575, pay 35; beyanli LIMIT SUPERSESSION 1520->1610
- `scripts/review_provenance.py`: limit 860, olculen 853, pay 7; beyanli LIMIT SUPERSESSION 480->620->860
- `scripts/review_closing.py`: limit 170, olculen 163, pay 7
- `scripts/review_provider_probe.py`: limit 140, olculen 136, pay 4
- `scripts/review_bootstrap.py`: limit 180, olculen 168, pay 12; beyanli LIMIT SUPERSESSION 130->140->180
- `scripts/review_harness.py`: limit 75, olculen 68, pay 7; beyanli LIMIT SUPERSESSION 70->75
- `scripts/review_provenance_testkit.py`: limit 60, olculen 56, pay 4
- `scripts/ci_gate.py`: limit 1120, olculen 1086, pay 34; beyanli LIMIT SUPERSESSION 1075->1120
- `scripts/ci_verify.sh`: limit 95, olculen 93, pay 2
- `.github/workflows/review.yml`: limit 80, olculen 72, pay 8
- `.github/workflows/verify.yml`: limit 135, olculen 125, pay 10; beyanli LIMIT SUPERSESSION 125->135
- `.github/workflows/authoritative-gate.yml`: yeni, limit 70, olculen 53, pay 17
- `scripts/authoritative_gate.py`: yeni, limit 360, olculen 348, pay 12
- `scripts/github_app_check.py`: yeni, limit 280, olculen 267, pay 13
- `scripts/office_verifier_d281.ps1` ve `scripts/office_verifier_d282.ps1`: limit 130, olculen 121, pay 9

## ARTEFAKT LISTESI
Degisen tum yollar allowlist'tedir: workflow'lar, gate/review helper'lari, registry/yetki belgeleri, D-281/D-282/D-283 tarihsel-brief artefaktiklari, QA ve bu PR'in yeni DECISION_LOG satiri.

## BIRLESIK TASARIM
1. Taban kanit zinciri: workflow_run event/path/result, run-name head SHA+dal, artifact id/digest/ad/expiry, trusted-first artifact, PR `created_at` ile daraltilmis sayfali scan, silinmis/expired artifact tespiti, canli artifact fingerprint/hukum okumasi, artifact ureten <=20 / skipped <=30 cap, zip digest/entry, rapor bayti, schema-6 provenance, compare coverage, kaynak verify joblari ve PR/base/branch baglari.
2. Attestation public repoda zorunlu ek katmandir; private'a donus sessiz gevseme degil FAIL'dir.
3. Enforcement: registry TRUST/origin-master'dan okunur. PR icindeki registry gevsetmesi enforcement'i kapatamaz. Legacy reviewer kayitlari yeni korunan PR'da yetersizdir.
4. Operator onayi: sabit operator `rubicanjr`; `User` tipi, OWNER association, APPROVED state ve current head `commit_id` aranir. API hatasi, onay yoklugu, baska kullanici, PR yazari self-approval, eski SHA, DISMISSED/CHANGES_REQUESTED, bozuk timestamp/id ve 100-review scan cap FAIL. Login casefold. Son operator karari `(submitted_at,id)` ile olculur.
5. Rapor baglama: onay govdesinde tek ve ayni `RAPOR: <ilk16>` satiri zorunludur. Beklenen deger PR'daki review kaydindan ya da rapor dosyasindan degil, provenance'i dogrulanan artifact rapor baytinin SHA256'sindan gelir. Yok/yanlis/eski/birden cok farkli/buyuk-hex kod FAIL. `YUKSEK>0` hicbir operator onayiyla acilmaz. Job summary yalniz satir basindaki tek gecerli `BOOTSTRAP_RAPOR_SHA256=` degerini kullanir; birden cok farkli/bozuk degerde veya artifact dogrulanmadiysa onay kodu gostermez, acikca "onaylamayin" uyarisi verir.
6. Harness: `.github/workflows/**`, CODEOWNERS, CI/gate/review_*/registry/protected-path/yetki belgeleri ortak `review_harness.py` tanimidir. Yeni veya degisen her workflow dosyasi harness sayilir ve operator onayi ister. Runner master'dan kosar, PR kodunu calistirmaz; harness PR'ini inceler ve `harness=true` yazar. Tam-tek `harness_diff` operator onayiyla acilir; ek provenance hatasi acilmaz.
7. Authoritative gate: `.github/workflows/authoritative-gate.yml` `workflow_run` + `workflow_dispatch` ile kosar. Default-branch tanimi kullanilir, master checkout edilir, PR nesneleri yalniz git object/diff olarak fetch edilir. `ci_gate` ve helper'lar master kopyasidir. Check-run commit SHA'ya yazildigi icin compute yalniz `base_ref=master` PR'da success uretebilir; master disi tabanda failure sonucu "tabani master yapip workflow_dispatch ile yeniden kos" der ve write adimi son API okumasinda da base'i yeniden dogrular.
8. App key isolation: ozel anahtar ve installation token yalniz son check-write adiminin env'indedir; kapinin olcum adiminda yoktur. JWT stdlib + openssl ile uretilir; anahtar argv'ye/kalici dosyaya/loga yazilmaz. JWT `exp=now+540` ile 10 dk tavaninin 60 sn altindadir.
9. Check yazimi: yalniz `success` veya `failure`; `neutral`/`skipped` yazilmaz. Yazmadan once PR head ve base API'den yeniden okunur. Head degisti/PR kapandi/base master degil/API/429/timeout/eksik anahtar ise success yazilmaz. Ayni head'deki app-owned tum duplicate check'ler ayni sonuca update edilir; duplicate success/failure yarisi azaltilir. Uyusmazlikta ayni head'deki eski app-owned sonuclar failure'a cekilir (merge edilmis PR haric). Hicbir kosu tetiklenmezse eski sonuc durur; bu sinir `agentos_gate_stale_success` olarak aciktir.
10. Eszamanlilik: global tek concurrency kuyrugu `cancel-in-progress: false` ile eski kosunun yeni olcumle karismasini azaltir. Pending kosunun iptal edilmeden beklemesi availability maliyetidir; operator gerektiginde `workflow_dispatch` ile yeniden kosar. Gercek GitHub kuyruk davranisi UNVERIFIED.
11. Promote: `AGENTOS_GATE_APP_ID` tanimli degilse ya da sayisal degilse `stable` ILERLEMEZ; `gate` adi PR'in kendi workflow'undan uretilebildigi icin ad-bazli yol kaldirildi. Tanimliysa `ubuntu`+`windows` success ve en son app-owned `agentos-gate` success aranir. Bedeli: App kurulana kadar ve D-281'in kendi merge commit'inde `stable` yerinde kalir. Eski `gate` job'u bu PR'da kaldirilmaz.
12. App ID kaynagi: repo variable `AGENTOS_GATE_APP_ID`. Secim gerekcesi: secret degildir, rotation icin korunan kod PR'i gerekmez, App private key olmadan tek basina check sahteleme yetmez. Registry'ye koymak rotation'i korunan PR'a baglar ve bootstrap dongusu yaratir. Variable degisikligi icin gereken tam GitHub rolu olculmedi -> UNVERIFIED; nihai enforcement operatorun branch protection App-pin secimidir.
13. Prompt-injection taramasi: runner PR'in ekledigi satirlarda verdict/modele-talimat benzeri metni deterministik tarar ve job summary'de UYARI yazar. FAIL degildir cunku repo raporlari bu kalibi mesru olarak icerir. `prompt_injection` ACIK kalir.
14. Ilk PR bootstrap'i: master henuz yeni mekanizmayi icermedigi icin bu PR kendi yeni kapisini kullanamaz; master'in eski kapisiyla olculur. Kabul operatorun bagimsiz inceleme ve bilincli merge kararina dayanir; mekanizmanin kendini onaylamasi degildir.
15. Taban-dal olcumu: gercek ci_gate reprosu G22'de sabittir; ayni SHA `taban`'a karsi docs-only PASS, master'a karsi korunan-yol FAIL verir. Eski `gate` job'unda da ayni commit-check/base-retarget zafiyeti vardir; ancak o job PR'in workflow tanimindan geldigi icin guvenlik anlaminda kucuk duzeltme yoktur (PR kontrolu kaldirabilir) ve bu zaten `gate_job_spoof` gap'inin parcasidir. Yigin PR etkisi: #118/#120 gibi master disi tabanli PR'lar authoritative success alamaz; merge sirasinda taban master yapilip `workflow_dispatch` ile yeniden olculmeli ya da yigin bottom-up kapatilmalidir. Ayni SHA'li birden cok acik PR varsa success yalniz master'a karsi olcumden uretilir; GitHub'un commit duzeyi check'i diger PR'larda da gostermesi platform siniridir ve `base_retarget_lock` acik kalir.

## ACIK ORTA/DUSUK BULGULAR
- O-2: ilk PR TRUST/eski master registry ile olculur; yeni zorunluluk merge oncesi kendini uygulayamaz. Iki asamali operator karari gerekir.
- O-3: 20/30/1000/30/100 scan ve ufuk sinirlari mesru PR'i kilitleyebilir. Gevsetilmez; kurtarma yeni PR.
- O-4: environment/deployment-branch/secret ayarlari operator isidir; repo icinde mekanik kanit yok.
- O-5: gercek Actions, gh attestation, Reviews API, environment secret ve iki saglayici kosulmadi; UNVERIFIED.
- O-6: branch protection ve App-pin gercek durumu repo icinde kanitli degil. Operator kurulumdan sonra protection API ciktisini tarih/SHA ile kaydedecek.
- D-2: `tools/agent_loop.py`, `tools/eval_runner.py`, `tools/respan_microtest.py` protected listesinde yok; bu PR'da liste degistirilmez. DUSUK acik.
- B-1 notu: `office_pilot*` korunan listede VAR; 911e'nin bu kismi yanlisti.

## PRIVATE GECIS PLANININ SINIRI
0 USD/private Free: environment secret, deployment branch, required reviewers, private branch protection ve private attestation yok; repo secret'ini yazma yetkili BUILDER okuyabilir. Ayri reviewer deposu/kimligi esdeger guvenlik saglamadigi olculmedi -> `[CAPABILITY_GAP: private_zero_cost_review_isolation]`. Pro environment/branch protection acar ama attestation icin resmi belgeye gore Enterprise Cloud gerekir. Repo private'a donerse validator FAIL verir.

## SELF-TEST LISTESI (hedef olcum)
R1 provenance 144/144. R2 review_runner 87/87. R3 provider_probe P1 PASS. R4 ci_gate 122/122. R5 review_bootstrap 30/30. R6 review_harness 2/2. R7 review_closing 6/6. R8 authoritative_gate 24/24. R9 github_app_check 20/20. R10 py_compile exit 0. R11 regression 34/34. R12 bash -n exit 0. Son rapor gercek olcumleri yazar; burasi hedef listesidir.

## CAPABILITY GAPS
`[CAPABILITY_GAP: review_provenance]`, `[CAPABILITY_GAP: prompt_injection]`, `[CAPABILITY_GAP: gate_job_spoof]`, `[CAPABILITY_GAP: llm_review_quality]`, `[CAPABILITY_GAP: artifact_delete]`, `[CAPABILITY_GAP: empty_change_verdict_shopping]`, `[CAPABILITY_GAP: base_retarget_lock]`, `[CAPABILITY_GAP: admin_bypass]`, `[CAPABILITY_GAP: private_zero_cost_review_isolation]`, `[CAPABILITY_GAP: long_pr_review_lock]`, `[CAPABILITY_GAP: review_scan_availability]`, `[CAPABILITY_GAP: agentos_gate_stale_success]` acik. Authoritative gate kodu eklendi ama operator kurulumu ve gercek negatif kabul testleri bitmeden `gate_job_spoof` KAPANDI yazilmaz. `agentos_gate_stale_success`: PR/head cozulebildikten sonra olcum kurulumu bozulursa failure artik gercek head'e yazilir. Buna ragmen trigger/PR cozulemezse, write API/key yoksa, base master olmadigi icin write reddedilirse veya onay geri cekme/changes-request sonrasi yeni authoritative kosu yapilmazsa eski success yerinde kalabilir; operator merge oncesi guncel workflow_dispatch kosusu istemelidir.

## REDDEDILENLER
Fork PR destegi, PR kodunu calistiran review/gate, private sessiz gevsemesi, bypass/env anahtari, repoda private key birakma, paket kurma, `neutral`/`skipped` check yazimi, korunan listeyi bu PR'da genisletme.

## OPERATOR KURULUMU (en kisa; degerler sohbete yazilmaz)
SIRA sarttir:
1. Bu PR'i eski bootstrap riskini acikca kabul ederek merge et.
2. GitHub App `agentos-authoritative-gate` olustur: webhook kapali/dummy; repo permissions yalniz `Checks: write`, `Contents: read`, `Actions: read`, `Pull requests: read`.
3. App'i yalniz `rubicanjr/AGENT-OS` icin install et; private key uret.
4. Settings -> Environments -> `gate`: once environment + custom deployment branch = yalniz `master`, sonra `AGENTOS_GATE_PRIVATE_KEY` environment secret'i ekle.
5. Repo variable `AGENTOS_GATE_APP_ID` degerini App ID yap.
6. Ilk authoritative run'i izle: sahte `agentos-gate`/eski-SHA negatif denemesinde merge acilmamali; guncel olcumde yalniz success/failure yazilmali.
7. Manuel dispatch yalniz `master` seciliyken yapilir.
8. Ancak negatiflerden sonra branch protection zorunlu check'ini `agentos-gate` + bu App ID'ye cevir; API ciktisini tarih/SHA ile kaydet.
9. `review` environment icin de once deployment branch yalniz `master`, sonra `REVIEWER_API_KEY` ve varsa fallback secret; repo-level `REVIEWER_*` secret kalmasin.
Rollback: zorunlu check'i eski `gate`+`ubuntu`+`windows` duzenine cevir, `AGENTOS_GATE_PRIVATE_KEY` sil, App'i uninstall et. Kod rollback'i bu PR'in revert'idir.

## GERCEK GITHUB KABUL TEST PLANI (plandir, bu iste KOSULMAZ)
1. BUILDER'in ekledigi eski tip deepseek kaydi -> gate RED.
2. Guvenilir master review artifact+attestation zinciri + guncel operator `RAPOR:` onayi -> KABUL.
3. PR dalindaki workflow'dan `review`/`gate` environment secret'ina erisim denemesi -> reddedilir/bos; deger loglanmaz.
4. `verify.yml`'i degistirip sahte yesil `gate` ureten PR merge edilememeli; `agentos-gate` App-pin sonrasinda da sahte ayni-ad check merge acmamali.
5. Eski head SHA'ya success varken yeni push -> yeni head success kabul etmemeli.
6. Operator App kurulumundan sonra branch protection API ciktisi kaydedilir; `agentos-gate` App-pin, strict/up-to-date ve admin durumu olculur.

## CIKTI
Dosya satir+SHA256 raporu; commit/verify/denetim BUILDER isi degildir. Merge kullanicinindir.
