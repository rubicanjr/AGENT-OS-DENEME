# D-283 TASLAK — App-pinned authoritative gate check

Bu dosya tarihsel tasarim kanitidir. Koordinator karariyla (2026-12-26 13:08) D-283 mimarisi D-281 tek PR kapsamina katildi; `.github/workflows/authoritative-gate.yml`, `scripts/authoritative_gate.py` ve `scripts/github_app_check.py` bu PR icinde uygulanmistir. Gercek GitHub App/environment/branch-protection kurulumu operator isidir ve tamamlanmadan gate_job_spoof KAPANDI yazilmaz.

## Hedef

`gate` zorunlu check'i PR'in kendi `pull_request` workflow'undan degil, yalniz master'da tanimli guvenilir bir `workflow_run` isi tarafindan, ozel bir GitHub App installation token'iyla uretilsin. Branch protection ayni `context` icin bu App'in `app_id`sini zorunlu tutsun. Boylece PR icinde ayni adli bos/yesil job uretmek zorunlu check'i taklit edemez.

## Resmi belge sabitleri

1. Branch protection API `required_status_checks.checks[]` icinde `context` ve `app_id` kabul eder; `app_id` verilmezse son saglayici/herhangi bir app secilebilir, `-1` acikca her app'e izin verir: https://docs.github.com/en/rest/branches/branch-protection
2. Ayni job adinin birden cok workflow'da kullanilmasi ambiguous status check sonucu verir: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
3. Check-run yazma REST izni yalniz GitHub App token'larina aciktir; OAuth/PAT kullanici token'i check-run yazamaz: https://docs.github.com/en/rest/checks/runs
4. `workflow_run` default branch baglaminda kosar; PR head kodu checkout/calistirilmadikca PR kodu calismaz: https://docs.github.com/en/actions/reference/events-that-trigger-workflows
5. Public repo + Free planda environment ve deployment branch kurallari kullanilabilir; private/Free'de yoktur: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
6. Reviews API bootstrap olcumu icin: https://docs.github.com/en/rest/pulls/reviews

## Mimari

1. Operator tek amacli GitHub App `agentos-authoritative-gate` kaydeder; webhook zorunlu degildir/calistirilmaz.
2. App izinleri en dar: `Checks: write`, `Contents: read`, `Actions: read`, `Pull requests: read`; yalniz bu repoya install edilir.
3. App private key repo secret'i DEGIL, `gate` environment secret'i olur; environment deployment branch yalniz `master`.
4. Master'daki yeni `workflow_run` tetikli trusted workflow, `verify` tamamlaninca PR head SHA ve PR numarasini event payload'undan okur. PR kodunu checkout etmez/calistirmaz; master'daki `ci_gate.py`, `review_provenance.py`, `review_bootstrap.py`, `review_harness.py` dosyalarini calistirir.
5. Sonuc `agentos-gate` adli check-run olarak App installation token'iyla PR `head_sha` uzerine yazilir. Branch protection zorunlu check'i `context=agentos-gate`, `app_id=<ozel app id>` yapilir; eski `gate` zorunlulugu kaldirilir ya da golgeye alinir.
6. App JWT uretimi icin stdlib/Python + runner'daki `openssl` kullanilabilir; paket kurulmaz. Alternatif olarak pinlenmis GitHub-resmi olmayan action KULLANILMAZ.

## Tehdit modeli

1. Ayni adli PR job'u: Actions'in kendi app id'si ozel app id degildir; `app_id` bagli required check taklidi reddeder. Kapanir, operator app id'yi dogru girerse.
2. PR workflow'unu bosaltma: trusted `workflow_run` master tanimindan kosar ve harness diff'i fail sayar. Kapanir; `harness_diff` kapsami ortak `review_harness.py` tanimidir (CI/gate/review_*/registry/protected-path/yetki belgeleri).
3. PR kodu calistirma: trusted workflow yalniz master kodunu calistirir; PR dosyalari yalniz veri olarak diff/API uzerinden okunur. Checkout edilirse tehdit yeniden acilir, yasak.
4. App private key sizmasi: saldirgan istedigi head'e yesil check yazar; tam bypass. Azaltma: environment yalniz master, en dar izinler, key rotation, audit log. Private/Free'de environment protection yoksa fail-closed/GAP.
5. Fork PR: check-run base repo uzerinde fork head SHA icin yazilabiliyor mu resmi belge acik degil; negatif kabul testi UNVERIFIED. Yazilamazsa fork PR fail-closed kalir.
6. HEAD yarisi: check-run mutlaka guncel `head_sha` uzerine yazilir; eski SHA check'i yeni head'i acmamali. Branch protection strict/up-to-date ayari ve gercek davranis kabul testi UNVERIFIED.
7. API/429/timeout: sonuc yazilamazsa check yok/RED kalir; fail-closed.
8. App uninstall/id degisimi: zorunlu check hic uretilemez, merge kilitlenir; rollback operatorun eski `gate` context'ini gecici zorunlu yapmasi veya app'i yeniden kurmasi.

## Negatif test plani (uygulama kararinda)

1. PR `verify.yml` icinde ayni adli sahte yesil `agentos-gate` uretir -> merge RED.
2. `GITHUB_TOKEN` ile ayni adli check-run yazma denemesi -> yetki/app id nedeniyle RED ya da required check'i karsilamaz.
3. Eski `head_sha` icin yesil check varken yeni push -> yeni head RED/bekliyor.
4. App key silinir/bozulur -> API hatasi, fail-closed.
5. Fork PR -> head check yazimi ve branch protection sonucu olculur.
6. `workflow_run` icinde PR kodu checkout/calistirma denemesi statik yasak/test ile reddedilir.
7. `app_id` bos/`-1` birakilirsa ayni-ad taklidi hala mumkun; bu yapilandirma hatasi negatif kontrolle yakalanir.
8. Operator approval bootstrap gerekiyorsa: onay yok, baska kullanici, eski SHA, DISMISSED, API hatasi -> FAIL.

## Operator kurulum adimlari (taslak)

1. GitHub Settings -> Developer settings -> GitHub Apps -> New GitHub App.
2. Webhook kapali ya da gizli/dummy URL; repo permissions yalniz yukaridaki dort izin.
3. App'i yalniz `rubicanjr/AGENT-OS` icin Install.
4. Private key uret; Settings -> Environments -> `gate` -> secret olarak ekle; deployment branch yalniz `master`.
5. App ID'yi repo variable ya da master'daki guvenilir config'e yaz.
6. Branch protection required check'i `agentos-gate` + o App ID ile degistir.
7. Ilk PR'da sahte yesil ve eski-SHA negatiflerini kosmadan enforcement KAPANDI yazilmaz.

## Karar

0 USD/public repo icin mimari belge-duzeyinde mumkun gorunuyor ve D-281 icinde kodlandi; ancak gercek kisisel repo davranisi, workflow_dispatch ile uretilen App check-run zorunlu kontrolu karsilama davranisi, concurrency kuyrugu ve branch protection app-id secimi UNVERIFIED. Kurulum/negatif kabul testleri bitmeden bu taslak KAPANDI sayilmaz.
