"""python -m _core.selftest <vertical_dir>  : checks exact failure rates, mode coverage and span integrity, no network."""
import importlib.util, sys, collections, random
from pathlib import Path
from . import engine

def main(vdir):
    vdir = Path(vdir).resolve(); sys.path.insert(0, str(vdir))
    spec = importlib.import_module("vertical")
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    assert len(spec.QUERY_BANK) >= 20, "need >=20 questions"
    for i, q in enumerate(spec.QUERY_BANK):
        assert q["question"] and q["answer"] and q["tool_calls"], f"row {i} incomplete"
        for t in q["tool_calls"]: assert {"name", "input", "output"} <= set(t), f"row {i} tool shape"
    for i in spec.SUGGESTED: assert 0 <= i < len(spec.QUERY_BANK)
    for ver, rate in engine.FAIL_RATES.items():
        sc = engine.build_scenarios(spec, 200, 1, ver)
        n = sum(s["failed"] for s in sc); assert n == round(200 * rate), (ver, n)
        modes = collections.Counter(s["fail_mode"] for s in sc if s["failed"])
        print(f"{ver}: {n}/200 failures", dict(modes))
        for s in sc:
            if not s["failed"]: assert s["final_answer"] == s["row"]["answer"]
            else: assert s["final_answer"] != s["row"]["answer"], "failure equals real answer"
    for seed in range(1, 41):
        for ver, rate in engine.FAIL_RATES.items():
            sc = engine.build_scenarios(spec, 200, seed, ver)
            assert sum(s["failed"] for s in sc) == round(200 * rate), (seed, ver)
            seen = {s["fail_mode"] for s in sc if s["failed"]}
            for m in getattr(spec, "EXTRA_MODES", {}):
                elig = any(engine.mode_allowed(spec, r, m) for r in spec.QUERY_BANK)
                assert (m in seen) or not elig, f"mode {m} missing (seed {seed}, {ver})"
            for s in sc:
                if s["failed"]: assert engine.mode_allowed(spec, s["row"], s["fail_mode"]), "mode on ineligible row"
    print("coverage: every extra mode present across 40 seeds x 2 versions")
    exp = InMemorySpanExporter(); prov = TracerProvider(); prov.add_span_processor(SimpleSpanProcessor(exp))
    tr = prov.get_tracer("t"); random.seed(1)
    for s in engine.build_scenarios(spec, 30, 2): engine.create_trace(spec, tr, s, "session_x")
    spans = exp.get_finished_spans(); roots = [s for s in spans if s.parent is None]
    assert len(roots) == 30
    byid = {s.context.span_id: s for s in spans}
    for s in spans:
        assert s.status.status_code.name == "OK" and s.end_time >= s.start_time
        if s.parent: p = byid[s.parent.span_id]; assert p.start_time <= s.start_time and s.end_time <= p.end_time, s.name
        assert not any(k.startswith("eval") for k in s.attributes)
    assert all(r.attributes["http.status_code"] == 200 for r in roots)
    d = sorted((r.end_time - r.start_time) / 1e6 for r in roots); print(f"root latency ms p50={d[15]:.0f} max={d[-1]:.0f}")
    print("selftest OK:", spec.COMPANY)

if __name__ == "__main__":
    main(sys.argv[1])
