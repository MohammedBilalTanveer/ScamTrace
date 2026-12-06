import pytest

from app.services import content_repo
from tests.conftest import make_client


def test_meta_contract_shape(client):
    m = client.get("/api/v1/meta").json()
    assert m["mode"] == "degraded_demo" and m["privacy"]["stores_content"] is False
    assert set(m["input_modes"]) == {"text", "url", "image", "email"}
    assert m["features"] == {"llm": False, "llm_provider": "none", "url_intel": False,
                             "ocr": False, "email_file": True,
                             "voice_transcription": False, "transcription_provider": "none"}
    assert m["limits"]["max_upload_bytes"] == 8 * 1024 * 1024 and "en" in m["languages"]
    assert m["limits"]["max_audio_bytes"] > 0 and m["limits"]["max_audio_seconds"] > 0
    assert m["privacy"]["transcription_disclosure"] is None


def test_ready_does_not_need_secrets(client):
    r = client.get("/health/ready").json()
    assert r["status"] == "ready" and r["checks"]["config"] is True


def test_scenarios_list_and_detail(client):
    items = client.get("/api/v1/scenarios").json()["scenarios"]
    assert {s["id"] for s in items} >= {"upfront-job-fee", "account-suspension-alert",
                                        "delivery-fee-trap"}
    detail = client.get("/api/v1/scenarios/upfront-job-fee").json()
    assert len(detail["evidence_items"]) >= 4 and detail["fictional_disclaimer"]
    assert any(c["classification"] == "safe" for c in detail["choices"])


def test_scenario_data_is_fictional_and_offsets_valid():
    for s in content_repo.scenarios().values():
        evidence = {e.id: e for e in s.evidence_items}
        for clue in s.clues:
            assert evidence[clue.evidence_id].content[clue.start:clue.end] == clue.excerpt
            assert clue.id in evidence[clue.evidence_id].clue_ids
        blob = " ".join(e.content for e in s.evidence_items).lower()
        import re
        for domain in re.findall(r"https?://([\w.-]+)", blob) + re.findall(r"@([\w.-]+)", blob):
            assert domain.split(".")[-1] in ("example", "invalid", "test"), (s.id, domain)
        assert len(s.evidence_items) >= 4 and len(s.clues) >= 4


@pytest.mark.parametrize("choice,expected", [("pay", "unsafe"), ("verify", "safe"),
                                             ("negotiate", "partial")])
def test_scenario_evaluate(client, choice, expected):
    r = client.post("/api/v1/scenarios/upfront-job-fee/evaluate",
                    json={"found_clue_ids": ["ev1_c1", "ev1_c1", "bogus"], "choice_id": choice})
    data = r.json()
    assert r.status_code == 200 and data["classification"] == expected
    assert data["clues_found"] == 1 and data["can_continue"] is True  # unsafe never blocks
    assert "ev1_c1" not in data["missed_clue_ids"] and data["debrief"]["takeaway"]


def test_scenario_evaluate_errors(client):
    assert client.post("/api/v1/scenarios/nope/evaluate",
                       json={"choice_id": "x"}).status_code == 404
    r = client.post("/api/v1/scenarios/upfront-job-fee/evaluate", json={"choice_id": "zzz"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "INVALID_INPUT"


@pytest.mark.parametrize("situation", ["received_only", "clicked_nothing_entered",
                                       "entered_password", "shared_otp", "shared_bank_card_upi",
                                       "paid_money", "installed_app_remote_access",
                                       "shared_identity_info", "unsure"])
def test_coach_covers_every_situation(client, situation):
    plan = client.post("/api/v1/coach/plan", json={"situation": situation, "region": "IN"}).json()
    assert plan["urgent_first"] and 3 <= len(plan["steps"]) <= 6
    assert plan["do_not"] and plan["preserve_evidence"]
    text = str(plan).lower()
    assert "guarantee" not in text.replace("cannot promise", "") or "cannot promise" in text
    for res in plan["resources"]:  # only sourced + dated resources
        assert res["source_url"].startswith("https://") and res["last_verified_at"]


def test_coach_otp_plan_is_correct_and_urgent(client):
    plan = client.post("/api/v1/coach/plan", json={"situation": "shared_otp"}).json()
    assert "bank" in plan["urgent_first"].lower()
    assert "Do not share any further codes" in [s["title"] for s in plan["steps"]]
    assert plan["steps"][0]["priority"] == "now"


def test_coach_resources_region_gated(client):
    generic = client.post("/api/v1/coach/plan", json={"situation": "paid_money"}).json()
    india = client.post("/api/v1/coach/plan",
                        json={"situation": "paid_money", "region": "IN"}).json()
    assert generic["resources"] == [] and india["resources"]


def test_coach_rejects_unknown_situation(client):
    assert client.post("/api/v1/coach/plan", json={"situation": "free text"}).status_code == 422


def test_radar_labelled_curated(client):
    data = client.get("/api/v1/radar/patterns").json()
    assert "Curated" in data["label"] and all(p["label"] == "Curated training example"
                                              for p in data["patterns"])


def test_family_summary_masks_personal_data(client):
    r = client.post("/api/v1/family/summary", json={
        "summary": "Call +91 98765 43210 or mail help@scam.example, pay to rahul@okbank, "
                   "account 123456789012, PAN ABCDE1234F, OTP 482913, visit https://bad.example/x",
        "findings_categories": ["otp_harvesting", "urgency_pressure"], "language": "en"})
    text = r.json()["text"]
    for leaked in ("98765", "help@scam", "rahul@okbank", "123456789012", "ABCDE1234F",
                   "482913", "bad.example"):
        assert leaked not in text
    assert r.json()["masked"] is True and "AI-generated" in text


def test_family_summary_hindi_and_fallback(client):
    hi = client.post("/api/v1/family/summary", json={
        "summary": "x", "findings_categories": ["otp_harvesting"], "language": "hi"}).json()
    assert hi["language"] == "hi" and "OTP" in hi["text"] and hi["translation_note"] is None
    ta = client.post("/api/v1/family/summary", json={
        "summary": "A scam", "findings_categories": [], "language": "ta"}).json()
    assert ta["language"] == "en" and ta["translation_note"]


def test_static_endpoints_not_affected_by_missing_providers():
    client = make_client()
    assert client.get("/api/v1/scenarios").status_code == 200
