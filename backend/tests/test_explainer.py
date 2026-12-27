"""Gemini behaviour with stubs; no real model is called."""
from services.migration.explainer import ModelResponse, call_with_backoff
from services.migration.report_builder import build_report

SOURCE = "import acme\nacme.drop_param(1, legacy=True)\n"


class ApiError(Exception):
    def __init__(self, code, delay=None):
        self.code = code
        self.details = {"error": {"details": [{"retryDelay": delay}] if delay else []}}


class Stub:
    model = "stub"

    def __init__(self, *answers):
        self.answers, self.calls, self.prompts = list(answers), 0, []

    def generate_structured(self, prompt, schema):
        self.calls += 1
        self.prompts.append(prompt)
        answer = self.answers[min(self.calls, len(self.answers)) - 1]
        if isinstance(answer, Exception):
            raise answer
        return schema.model_validate(answer(prompt) if callable(answer) else answer)


def answer(code="acme.drop_param(1)", evidence=None, rule=None, imports=()):
    def build(prompt):
        import json
        data = json.loads(prompt.split("DATA:\n", 1)[1])
        return {"results": [{
            "rule_id": rule or r["rule_id"], "explanation": "The parameter is gone.",
            "evidence_ids": evidence if evidence is not None else [r["evidence"][0]["id"]],
            "occurrences": [{
                "occurrence_id": o["occurrence_id"], "replacement": code,
                "required_imports": list(imports), "manual_review": False,
                "assumptions": "legacy was unused", "behaviour_preservation": "Same result."}
                for o in r["occurrences"]]} for r in data]}
    return build


def run(repo, llm, source=SOURCE, naps=None):
    result = build_report(repo({"a.py": source}), "acme-tools", "1.0.0", "2.0.0", llm=llm)
    (rule,) = [r for r in result["rules"] if r["status"] == "signature_changed"]
    return result, rule, rule["occurrences"][0]


def test_valid_answer_and_cache(repo, pypi, notes):
    llm = Stub(answer())
    _, rule, occurrence = run(repo, llm)
    assert occurrence["replacement_code"] == "acme.drop_param(1)"
    assert rule["explanation"] == "The parameter is gone." and not occurrence["manual_review"]
    run(repo, llm)
    assert llm.calls == 1  # identical code, rule and evidence


def test_malformed_answer_keeps_deterministic_report(repo, pypi, notes):
    result, _, occurrence = run(repo, Stub({"nonsense": True}))
    assert occurrence["replacement_code"] is None and occurrence["manual_review"]
    assert any("failed" in w for w in result["warnings"])


def test_unknown_ids_are_rejected(repo, pypi, notes):
    for stub in (Stub(answer(rule="r-made-up")), Stub(answer(evidence=["e-made-up"]))):
        result, _, occurrence = run(repo, stub)
        assert occurrence["replacement_code"] is None
        assert any("unknown" in w for w in result["warnings"])


def test_invalid_code_is_dropped(repo, pypi, notes, tmp_path):
    for code, imports in (("acme.drop_param(1", ()), ("acme.invented(1)", ()),
                          ("acme.drop_param(1, legacy=True)", ()), ("acme.gone()", ()),
                          ("acme.drop_param(1)", ("import requests",))):
        cache_free = SOURCE + f"# {code} {imports}\n"
        _, _, occurrence = run(repo, Stub(answer(code, imports=imports)), cache_free)
        assert occurrence["replacement_code"] is None, code
        assert occurrence["manual_review"] and "discarded" in occurrence["notes"]


def test_one_generic_replacement_for_different_shapes_is_dropped(repo, pypi, notes):
    source = "import acme\nacme.drop_param(1, legacy=True)\nacme.drop_param({}, legacy=True)\n"
    _, rule, _ = run(repo, Stub(answer("acme.drop_param(x)")), source)
    assert all(o["replacement_code"] is None for o in rule["occurrences"])


def test_429_is_retried_with_the_server_delay():
    naps = []
    llm = Stub(ApiError(429, "7s"), {"results": []})
    assert call_with_backoff(llm, "p", naps.append).results == []
    assert llm.calls == 2 and naps[0] >= 7


def test_quota_exhaustion_returns_the_report_with_a_warning(repo, pypi, notes):
    llm = Stub(ApiError(429, "3600s"))
    result, _, occurrence = run(repo, llm)
    assert llm.calls == 1 and occurrence["replacement_code"] is None
    assert any("quota" in w for w in result["warnings"])


def test_schema_serializes_for_the_installed_sdk(monkeypatch):
    from services.llm_service import LLMService
    sent = {}

    class Models:
        def generate_content(self, **kwargs):
            from google import genai
            from google.genai import types, _transformers
            config = types.GenerateContentConfig(**kwargs["config"])
            client = genai.Client(api_key="x")._api_client
            sent["schema"] = _transformers.t_schema(client, config.response_schema)
            return type("R", (), {"text": '{"results": []}'})()

    service = LLMService(model="m")
    service.client = type("C", (), {"models": Models()})()
    assert service.generate_structured("p", ModelResponse).results == []
    assert sent["schema"] is not None
