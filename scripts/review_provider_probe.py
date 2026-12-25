#!/usr/bin/env python3
"""Gercek review saglayicisi icin yerel deneme (anahtar yalniz env'den).

Kucuk deneme:
  REVIEWER_API_KEY=... python3 scripts/review_provider_probe.py

Dort gercek dal uctan uca (collect -> call -> combine -> validator kurallari):
  REVIEWER_API_KEY=... python3 scripts/review_provider_probe.py --e2e --repo /path/to/AGENT-OS

`--repo` trusted/master checkout olmali ve dal nesnelerini icermeli. Anahtar ve ham
model icerigi hicbir ciktiya yazilmaz. Ozel olcum icin `--pair D-264 <base> <head>` tekrarlanabilir; `--out DIZIN` verilirse her parcanin ham model metni o dizine yazilir.
"""
import hashlib, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_runner as rr

SCHEMA_VERSION = 6

DEFAULT_PAIRS = [
    ("D-260", "cc824d7114ec894a5fc11d957cd7669bc4106391", "c5ea5681632ca0acf26c5c9db643947d4143d07e"),
    ("D-259", "c5ea5681632ca0acf26c5c9db643947d4143d07e", "c99b097adc6e2393276b64640b91b3d2718733d5"),
    ("D-264", "c99b097adc6e2393276b64640b91b3d2718733d5", "cb9653413d41c21a3a7073c502d56607462f5348"),
    ("D-267", "7fad6d72c9c09dcbd83d6992ad7c1c7c25b2b0e2", "04d4a75ccaef190568ba64a1a76434e3ac28f535"),
]

def resolve(cwd, ref):
    p = rr.git_out(cwd, "rev-parse", ref)
    if p.returncode != 0: raise rr.ReviewError("ref cozulemedi: " + ref)
    return p.stdout.decode().strip()

def payload_for(prompt, model, max_tokens):
    return {"model": model, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": "Bagimsiz kod inceleyicisi. Yalniz rapor uret."},
                         {"role": "user", "content": prompt}]}

def small_probe(key, url, model, max_tokens):
    if "--prompt-file" in sys.argv:
        i = sys.argv.index("--prompt-file")
        if i + 1 >= len(sys.argv): raise rr.ReviewError("--prompt-file deger eksik")
        prompt = open(sys.argv[i + 1], "r", encoding="utf-8").read()
    else:
        prompt = "Bu bir baglanti denemesidir. Son satira tam olarak 'YUKSEK: 0 ORTA: 0 DUSUK: 0' yaz."
    text = rr.call_reviewer(url, key, payload_for(prompt, model, max_tokens), label="kucuk-deneme")
    raw = text.encode("utf-8", "replace")
    print("PASS bytes=%d sha256=%s verdict_line=%s" % (len(raw), hashlib.sha256(raw).hexdigest(), bool(rr.verdict_line_counts(text))))
    return 0 if rr.verdict_line_counts(text) else 1

def parse_args():
    repo, pairs, outdir = ".", list(DEFAULT_PAIRS), None
    if "--repo" in sys.argv:
        i = sys.argv.index("--repo")
        if i + 1 >= len(sys.argv): raise rr.ReviewError("--repo deger eksik")
        repo = sys.argv[i + 1]
    if "--out" in sys.argv:
        i = sys.argv.index("--out")
        if i + 1 >= len(sys.argv): raise rr.ReviewError("--out deger eksik")
        outdir = sys.argv[i + 1]
    if "--pair" in sys.argv:
        pairs = []
        for i, x in enumerate(sys.argv):
            if x == "--pair":
                if i + 3 >= len(sys.argv): raise rr.ReviewError("--pair D-NNN base head ister")
                pairs.append((sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3]))
    return repo, pairs, outdir

def e2e(repo, key, url, model, max_tokens):
    brief_path = os.path.join(repo, "superagent/00_charter/REVIEW_BRIEF_TEMPLATE.md")
    brief = open(brief_path, "rb").read() if os.path.exists(brief_path) else b""
    contract = rr.gate_contract(repo)
    failures = []
    _, pairs, outdir = parse_args()
    if outdir: os.makedirs(outdir, exist_ok=True)
    for decision, bref, href in pairs:
        try:
            bsha, sha = resolve(repo, bref), resolve(repo, href)
            mb = rr.merge_base(repo, bsha, sha)
            files = rr.changed_files(repo, mb, sha)
            parts, policies = rr.build_context_parts(repo, mb, sha, decision)
            if not parts: raise rr.ReviewError("substantive parca yok")
            manifest = rr.cross_part_manifest(repo, mb, sha, files, parts, policies)
            vfacts = rr.verifier_template_facts(repo, sha, files)
            vlines = "".join("VERIFIER_SABLON_ESITLIK %s byte_equal=%s sha256=%s\n" % (rr.jpath(x["path"]), str(x["byte_equal"]).lower(), x["sha256"]) for x in vfacts).encode()
            hook = None
            if outdir:
                def hook(part, text, decision=decision):
                    name = "%s-parca-%d.md" % (decision, part["index"])
                    with open(os.path.join(outdir, name), "w", encoding="utf-8") as fh: fh.write(text)
            builder, builder_model = rr.builder_identity(repo, decision, sha)
            model_text, infos = rr.review_parts(parts, policies, brief, contract, manifest, vlines, sha, bsha, mb, url, key, model, max_tokens, part_hook=hook, builder_model=builder_model)
            evrows = rr.evidence(repo, mb, sha)
            report = rr.compose_report(model_text, evrows, builder_model, model).encode("utf-8", "replace")
            rerr = rr.report_rules_error(report, sha, evrows)
            if rerr: raise rr.ReviewError("rapor kurallari: " + rerr)
            prov = {"schema": SCHEMA_VERSION, "merge_base": mb, "reviewed_sha": sha, "context_policy": policies, "parts": infos,
                    "builder": builder, "builder_model": builder_model, "reviewer_model": model,
                    "gate_contract_sha256": hashlib.sha256(contract).hexdigest(), "cross_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
                    "verifier_template_facts": vfacts}
            perr = rr.provenance_rules_error(repo, prov, report)
            if perr: raise rr.ReviewError("provenance kurallari: " + perr)
            print("E2E PASS %s parts=%d prompt_bytes=%s verdict=%s report_sha256=%s" %
                  (decision, len(parts), ",".join(str(x["prompt_bytes"]) for x in infos),
                   ",".join("%d/%d/%d" % (x["yuksek"], x["orta"], x["dusuk"]) for x in infos), hashlib.sha256(report).hexdigest()))
        except Exception as x:
            failures.append(decision)
            print("E2E FAIL %s %s: %s" % (decision, type(x).__name__, str(x)[:240]))
    return 1 if failures else 0

def self_test():
    bad, cur = rr.provenance_rules_error(".", {"schema": 5}, b""), rr.provenance_rules_error(".", {"schema": SCHEMA_VERSION}, b"")
    ok = bad == "schema 6 degil" and cur != "schema 6 degil" and SCHEMA_VERSION == 6
    print(("[OK]   " if ok else "[FAIL] ") + "P1 probe schema 6 kullanir; schema 5 validatorca reddedilir")
    return 0 if ok else 1

def main():
    if "--self-test" in sys.argv:
        return self_test()
    key = os.environ.get("REVIEWER_API_KEY", "")
    if not key:
        print("HATA: REVIEWER_API_KEY ortam degiskeni yok")
        return 2
    url = os.environ.get("REVIEWER_API_URL", "https://100milionseek.top/v1/chat/completions")
    model = os.environ.get("REVIEWER_MODEL", "deepseek-v4.1-flash-free")
    max_tokens = int(os.environ.get("REVIEWER_MAX_TOKENS") or "32768")
    try:
        if "--e2e" in sys.argv:
            repo, _, _ = parse_args()
            return e2e(repo, key, url, model, max_tokens)
        return small_probe(key, url, model, max_tokens)
    except Exception as e:
        print("FAIL", type(e).__name__, str(e)[:240])
        return 1


if __name__ == "__main__":
    sys.exit(main())
