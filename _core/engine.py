"""
Shared engine for the vertical demo apps. A vertical supplies a spec module (see retail_fernhill/vertical.py);
everything else lives here:

  * OpenInference single-agent trace tree with realistic span timings and token counts
  * HTTP 200 + OK status on every span, no eval.* attributes, root output == final answer
  * scenario builder: the failure rate depends on the prompt version (v1.0 ~20%, v2.0 ~5%), exact counts
  * dataset / Prompt Hub assets built from the spec's question bank
"""
import csv
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAIL_RATES = {"v1.0": 0.20, "v2.0": 0.05}
GENERIC_MODES = ["deflect", "off_topic", "generic", "clarify", "false_refusal"]
_KIND, _TEXT, _JSON = "openinference.span.kind", "text/plain", "application/json"


def load_env(vertical_dir):
    from dotenv import load_dotenv
    for p in (Path(vertical_dir) / ".env", ROOT / ".env", ROOT / "acme_bank_support" / ".env"):
        if p.exists():
            load_dotenv(p)


# ─── spec helpers ────────────────────────────────────────────────────────────

def context_text(row, limit=2400):
    """Flatten tool outputs into the {context} prompt variable. Truncates on whole tool outputs, never mid-JSON."""
    parts, total = [], 0
    for t in row["tool_calls"]:
        p = f"{t['name']}: {json.dumps(t['output'])}"
        if parts and total + len(p) + 3 > limit:
            break
        parts.append(p)
        total += len(p) + 3
    return " | ".join(parts)


def system_prompt(spec, version):
    return spec.PROMPT_VERSIONS[version]["system"]


def all_modes(spec):
    return GENERIC_MODES + list(getattr(spec, "EXTRA_MODES", {}))


def mode_allowed(spec, row, mode):
    extra = getattr(spec, "EXTRA_MODES", {}).get(mode)
    return True if extra is None else bool(extra["applies"](row))


def non_answer(spec, row, mode, rng):
    if mode == "deflect":
        return spec.DEFLECT
    if mode == "off_topic":
        return rng.choice([q for q in spec.QUERY_BANK if q is not row])["answer"]
    if mode == "generic":
        return spec.GENERIC
    if mode == "clarify":
        return spec.CLARIFY
    if mode == "false_refusal":
        return spec.FALSE_REFUSAL
    extra = spec.EXTRA_MODES[mode]["text"]
    return extra(row) if callable(extra) else extra


def build_scenarios(spec, count, seed, version="v1.0"):
    """Exactly round(count*rate) failures. Every failure mode appears at least once per run when eligible rows
    exist (vertical-specific modes first), then the rest are balanced across the modes each failing row allows."""
    rng = random.Random(seed)
    n_fail = round(count * FAIL_RATES[version])
    fail_idx = set(rng.sample(range(count), n_fail))
    rows = [spec.QUERY_BANK[i % len(spec.QUERY_BANK)] for i in range(count)]
    rng.shuffle(rows)
    modes = all_modes(spec)
    extras = [m for m in modes if m not in GENERIC_MODES]
    assign = {}
    for m in extras + [m for m in modes if m in GENERIC_MODES]:
        free = [i for i in fail_idx if i not in assign]
        if not free:
            break
        cand = [i for i in free if mode_allowed(spec, rows[i], m)]
        if not cand:  # swap a failing row for an eligible non-failing one so the mode can appear
            elig = [i for i in range(count) if i not in fail_idx and mode_allowed(spec, rows[i], m)]
            if not elig:
                continue
            fail_idx.discard(rng.choice(free))
            pick = rng.choice(elig)
            fail_idx.add(pick)
            cand = [pick]
        assign[rng.choice(cand)] = m
    used = {m: 0 for m in modes}
    for m in assign.values():
        used[m] += 1
    out = []
    for i, row in enumerate(rows):
        failed = i in fail_idx
        mode = ""
        if failed:
            if i in assign:
                mode = assign[i]
            else:
                allowed = [m for m in modes if mode_allowed(spec, row, m)]
                best = min(used[m] for m in allowed)
                mode = rng.choice([m for m in allowed if used[m] == best])
                used[mode] += 1
        out.append({"row": row, "failed": failed, "fail_mode": mode, "prompt_version": version,
                    "final_answer": non_answer(spec, row, mode, rng) if failed else row["answer"],
                    "user_id": f"{spec.USER_PREFIX}_{rng.randint(10000, 99999)}"})
    return out


# ─── tracing ─────────────────────────────────────────────────────────────────

def register_tracer(project_name):
    from arize.otel import register
    return register(space_id=os.environ["ARIZE_SPACE_ID"], api_key=os.environ["ARIZE_API_KEY"], project_name=project_name)


def _io(span, inp=None, out=None):
    for key, val in (("input", inp), ("output", out)):
        if val is None:
            continue
        if isinstance(val, str):
            span.set_attribute(f"{key}.value", val)
            span.set_attribute(f"{key}.mime_type", _TEXT)
        else:
            span.set_attribute(f"{key}.value", json.dumps(val))
            span.set_attribute(f"{key}.mime_type", _JSON)


def _span(tracer, name, start_ns):
    return tracer.start_as_current_span(name, start_time=start_ns, end_on_exit=False)


def create_trace(spec, tracer, scenario, session_id):
    """HTTP 200 root -> agent -> plan LLM -> tool spans -> respond LLM. Always OK status.
    Span timestamps are simulated (durations of a real agent run) and laid out in the past so the trace ends 'now'."""
    from opentelemetry.trace.status import Status, StatusCode
    OK = Status(StatusCode.OK)
    ms = 1_000_000
    row, final, ver = scenario["row"], scenario["final_answer"], scenario["prompt_version"]
    sysmsg = system_prompt(spec, ver)
    ctx = context_text(row)
    tools = ", ".join(t["name"] for t in row["tool_calls"])

    plan_d = random.randint(380, 1100) * ms
    tool_d = [random.randint(60, 420) * ms for _ in row["tool_calls"]]
    resp_d = random.randint(700, 2400) * ms
    gap = 8 * ms
    agent_d = plan_d + sum(tool_d) + resp_d + gap * (len(tool_d) + 3)
    root_d = agent_d + 12 * ms
    t0 = time.time_ns() - root_d
    session_attr = ("session.id", session_id)

    with _span(tracer, spec.ROOT_NAME, t0) as root:
        root.set_attribute(_KIND, "CHAIN")
        root.set_attribute("http.method", "POST")
        root.set_attribute("http.route", spec.ROUTE)
        root.set_attribute("http.status_code", 200)
        root.set_attribute("user.id", scenario["user_id"])
        root.set_attribute(*session_attr)
        root.set_attribute("llm.prompt_template.version", ver)
        _io(root, row["question"], None)
        rid, tid = format(root.get_span_context().span_id, "016x"), format(root.get_span_context().trace_id, "032x")
        t = t0 + 6 * ms
        with _span(tracer, f"agent_run [{spec.AGENT_NAME}]", t) as agent:
            agent.set_attribute(_KIND, "AGENT")
            agent.set_attribute("agent.name", spec.AGENT_NAME)
            agent.set_attribute(*session_attr)
            _io(agent, row["question"], None)

            def llm(start, dur, user_msg, out_msg, variables, template):
                with _span(tracer, "ChatCompletion", start) as s:
                    s.set_attribute(_KIND, "LLM")
                    s.set_attribute("llm.model_name", spec.LLM_MODEL)
                    s.set_attribute("llm.provider", "openai")
                    s.set_attribute("llm.system", "openai")
                    for i, (role, content) in enumerate((("system", sysmsg), ("user", user_msg))):
                        s.set_attribute(f"llm.input_messages.{i}.message.role", role)
                        s.set_attribute(f"llm.input_messages.{i}.message.content", content)
                    s.set_attribute("llm.output_messages.0.message.role", "assistant")
                    s.set_attribute("llm.output_messages.0.message.content", out_msg)
                    _io(s, user_msg, out_msg)
                    pt = len(sysmsg) // 4 + len(user_msg) // 4 + random.randint(-8, 12)
                    ct = max(12, len(out_msg) // 4 + random.randint(-5, 10))
                    s.set_attribute("llm.token_count.prompt", pt)
                    s.set_attribute("llm.token_count.completion", ct)
                    s.set_attribute("llm.token_count.total", pt + ct)
                    s.set_attribute("llm.prompt_template.template", template)
                    s.set_attribute("llm.prompt_template.version", ver)
                    s.set_attribute("llm.prompt_template.variables", json.dumps(variables))
                    s.set_attribute(*session_attr)
                    s.set_status(OK)
                    s.end(end_time=start + dur)

            t += gap
            llm(t, plan_d, spec.USER_LABEL.format(user_input=row["question"]),
                f"Plan: call {tools} to gather the facts needed to respond.",
                {"user_input": row["question"]}, spec.USER_LABEL)
            t += plan_d + gap
            for tc, d in zip(row["tool_calls"], tool_d):
                with _span(tracer, tc["name"], t) as s:
                    s.set_attribute(_KIND, "TOOL")
                    s.set_attribute("tool.name", tc["name"])
                    _io(s, tc["input"], tc["output"])
                    s.set_attribute(*session_attr)
                    s.set_status(OK)
                    s.end(end_time=t + d)
                t += d + gap
            llm(t, resp_d, spec.USER_TEMPLATE.format(user_input=row["question"], context=ctx), final,
                {"user_input": row["question"], "context": ctx[:500]}, spec.USER_TEMPLATE)
            t += resp_d + gap
            _io(agent, None, final)
            agent.set_status(OK)
            agent.end(end_time=t)
        _io(root, None, final)
        root.set_status(OK)
        root.end(end_time=t0 + root_d)
    return {"trace_id": tid, "root_span_id": rid}


# ─── Arize assets ────────────────────────────────────────────────────────────

def _ax(*args):
    print("  $", " ".join(args))
    subprocess.run(["ax", *args], check=True, text=True)


def build_dataset(spec, vdir, upload):
    path = Path(vdir) / "dataset.csv"
    rows = [{"user_input": q["question"], "context": context_text(q), "expected_output": q["answer"]} for q in spec.QUERY_BANK]
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["user_input", "context", "expected_output"])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows -> {path.name}")
    space = os.environ.get("ARIZE_SPACE_ID", "")
    if upload:
        _ax("datasets", "create", "--name", spec.DATASET_NAME, "--space", space, "--file", str(path))
    else:
        print(f'Upload with: ax datasets create --name "{spec.DATASET_NAME}" --space "{space}" --file dataset.csv')


def build_prompts(spec, vdir, upload):
    pdir = Path(vdir) / "prompts"
    pdir.mkdir(exist_ok=True)
    files = {}
    for ver, v in spec.PROMPT_VERSIONS.items():
        p = pdir / f"{spec.PROMPT_NAME}_{ver}.json"
        p.write_text(json.dumps([{"role": "SYSTEM", "content": v["system"]},
                                 {"role": "USER", "content": spec.USER_TEMPLATE}], indent=2))
        files[ver] = p
        print(f"Wrote prompts/{p.name}")
    if upload:
        space = os.environ.get("ARIZE_SPACE_ID", "")
        common = ["--space", space, "--provider", "OPEN_AI", "--input-variable-format", "F_STRING", "--model", spec.LLM_MODEL]
        _ax("prompts", "create", "--name", spec.PROMPT_NAME, *common, "--messages", str(files["v1.0"]),
            "--commit-message", spec.PROMPT_VERSIONS["v1.0"]["commit"])
        _ax("prompts", "create-version", spec.PROMPT_NAME, *common, "--messages", str(files["v2.0"]),
            "--commit-message", spec.PROMPT_VERSIONS["v2.0"]["commit"])


def write_ground_truth(path, results):
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)


def main(spec, vdir):
    """Headless CLI: python generator.py traces|dataset|prompts|all"""
    import argparse
    load_env(vdir)
    ap = argparse.ArgumentParser(description=f"{spec.COMPANY} synthetic demo generator")
    ap.add_argument("action", choices=["traces", "dataset", "prompts", "all"])
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--version", default="v1.0", choices=list(FAIL_RATES))
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--project-name", default=spec.PROJECT_NAME)
    a = ap.parse_args()
    if a.action in ("traces", "all"):
        for var in ("ARIZE_SPACE_ID", "ARIZE_API_KEY"):
            if not os.environ.get(var):
                sys.exit(f"Error: {var} is not set (see .env.example).")
        provider = register_tracer(a.project_name)
        from opentelemetry import trace
        tracer = trace.get_tracer(spec.SLUG)
        random.seed(a.seed)
        rng, results, session, left = random.Random(a.seed + 1), [], None, 0
        for sc in build_scenarios(spec, a.count, a.seed, a.version):
            if left == 0:
                session, left = f"session_{rng.randint(100000, 999999)}", rng.randint(2, 4)
            left -= 1
            res = create_trace(spec, tracer, sc, session)
            results.append({**res, "session_id": session, "question": sc["row"]["question"], "http_status": 200,
                            "answered": not sc["failed"], "fail_mode": sc["fail_mode"], "prompt_version": a.version})
        provider.force_flush(timeout_millis=120000)
        write_ground_truth(Path(vdir) / "trace_ground_truth.csv", results)
        print(f"{len(results)} traces -> '{a.project_name}', non-answers {sum(not r['answered'] for r in results)}")
    if a.action in ("dataset", "all"):
        build_dataset(spec, vdir, a.upload or a.action == "all")
    if a.action in ("prompts", "all"):
        build_prompts(spec, vdir, a.upload or a.action == "all")
