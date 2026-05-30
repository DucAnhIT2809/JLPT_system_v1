import logging
import random
import re
import time

import httpx

from app.core.config import settings
from app.schemas.ml import GenerateResponse

logger = logging.getLogger(__name__)

LABELS = ("prefix", "suffix", "compound_verb")

LABEL_TO_TEST_PURPOSE = {
    "prefix": "wordformation_prefix",
    "suffix": "wordformation_suffix",
    "compound_verb": "wordformation_compound_verb",
}

TEST_PURPOSE_TO_LABEL = {
    "wordformation_prefix": "prefix",
    "wordformation_suffix": "suffix",
    "wordformation_compound_verb": "compound_verb",
}

DEFAULT_SEEDS: dict[str, dict[str, str]] = {
    "prefix": {"word": "文化", "affix": "文", "root": "化"},
    "suffix": {"word": "世代", "affix": "代", "root": "世"},
    "compound_verb": {"word": "話す", "affix": "込", "root": "話"},
}

_ANSWER_TAG_RE = re.compile(r"<answer>(.*?)(?:</answer>|<answer>)", re.DOTALL)
_generate_disabled_until = 0.0


def _ml_headers() -> dict[str, str]:
    return {
        "accept": "application/json",
        "Content-Type": "application/json",
        "ngrok-skip-browser-warning": "1",
    }


def normalize_question_text(text: str) -> str:
    """Chuẩn hóa câu hỏi để hiển thị và gửi classify."""
    out = _ANSWER_TAG_RE.sub("（　）", text)
    out = re.sub(r"[＿_]{2,}", "（　）", out)
    out = re.sub(r"〔[^〕]*〕", "（　）", out)
    out = re.sub(r"[（(]\s*[）)]", "（　）", out)
    return out.strip()


def extract_answer_from_question(text: str) -> str | None:
    match = _ANSWER_TAG_RE.search(text)
    return match.group(1).strip() if match else None


def _map_remote_label(remote_label: str) -> str:
    if remote_label in LABELS:
        return remote_label
    mapped = TEST_PURPOSE_TO_LABEL.get(remote_label)
    if mapped:
        return mapped
    if remote_label.startswith("wordformation_"):
        return remote_label.replace("wordformation_", "")
    return "suffix"


def _level_to_api(level: str) -> str:
    lv = level.strip().upper()
    if lv.startswith("N") and len(lv) == 2:
        return lv.lower()
    return level.strip().lower()


def _mock_classify(question_text: str) -> tuple[str, float]:
    text = question_text
    if "食べ" in text or "続" in text:
        return "compound_verb", 0.88
    if "文化" in text:
        return "prefix", 0.82
    return "suffix", 0.80


def _mock_generate(target_label: str) -> GenerateResponse:
    fallback = {
        "prefix": ("（　）文化に触れる機会が増えた。", ["異", "集", "化", "者"], 0),
        "suffix": ("この大学は進学（　）が高い。", ["率", "面", "集", "化"], 0),
        "compound_verb": ("この魚は骨が多くて食べ（　）。", ["づらい", "集", "率", "名"], 0),
    }
    q, choices, idx = fallback.get(target_label, fallback["suffix"])
    return GenerateResponse(
        question_text=q,
        choices=choices,
        correct_index=idx,
        predicted_label=target_label if target_label in LABELS else "suffix",
        confidence=0.9,
    )


def classify_wf_label(question_text: str, answer: str | None = None) -> tuple[str, float]:
    question = normalize_question_text(question_text)
    resolved_answer = (answer or extract_answer_from_question(question_text) or "").strip()
    if not resolved_answer:
        logger.warning("classify without answer; using mock fallback")
        return _mock_classify(question)

    base = settings.ml_service_base_url.rstrip("/")
    if not base:
        return _mock_classify(question)

    try:
        with httpx.Client(timeout=settings.ml_classify_timeout_seconds) as client:
            res = client.post(
                f"{base}/ml/classify",
                headers=_ml_headers(),
                json={"question": question, "answer": resolved_answer},
            )
            res.raise_for_status()
            data = res.json()
        return _map_remote_label(data.get("label", "suffix")), float(data.get("confidence", 0.0))
    except Exception as exc:
        logger.exception("ML classify failed: %s", exc)
        return _mock_classify(question)


def _parse_generate_payload(data: dict, target_label: str) -> GenerateResponse | None:
    if data.get("status") != "ok":
        return None
    q = data.get("question") or {}
    sentence = q.get("sentence") or ""
    if not sentence:
        return None

    correct = (q.get("correct_answer_display") or q.get("correct_answer") or "").strip()
    wrong = [w.get("wrong_answer_display", "") for w in (q.get("wrong_answers") or [])]
    wrong = [w.strip() for w in wrong if w.strip()]
    if not correct or len(wrong) < 3:
        return None

    choices = [correct, *wrong[:3]]
    random.shuffle(choices)
    correct_index = choices.index(correct)
    purpose = q.get("test_purpose") or LABEL_TO_TEST_PURPOSE.get(target_label, "wordformation_suffix")
    predicted = _map_remote_label(purpose)
    confidence = 0.95 if q.get("qc_guarantee_passed") else 0.85

    return GenerateResponse(
        question_text=normalize_question_text(sentence),
        choices=choices,
        correct_index=correct_index,
        predicted_label=predicted,
        confidence=confidence,
    )


def generation_seed(target_label: str, affix: str | None = None, root: str | None = None, word: str | None = None) -> dict[str, str]:
    base = DEFAULT_SEEDS.get(target_label, DEFAULT_SEEDS["suffix"]).copy()
    if word:
        base["word"] = word
    if affix:
        base["affix"] = affix
    if root:
        base["root"] = root
    return base


def generate_question(
    target_label: str,
    target_level: str,
    *,
    word: str | None = None,
    affix: str | None = None,
    root: str | None = None,
) -> GenerateResponse:
    global _generate_disabled_until

    seed = generation_seed(target_label, affix=affix, root=root, word=word)
    test_purpose = LABEL_TO_TEST_PURPOSE.get(target_label, "wordformation_suffix")
    base = settings.ml_service_base_url.rstrip("/")
    if not base:
        return _mock_generate(target_label)
    if time.monotonic() < _generate_disabled_until:
        return _mock_generate(target_label)

    payload = {
        "word": seed["word"],
        "affix": seed["affix"],
        "root": seed["root"],
        "test_purpose": test_purpose,
        "level": _level_to_api(target_level),
    }
    try:
        with httpx.Client(timeout=settings.ml_generate_timeout_seconds) as client:
            res = client.post(f"{base}/ml/generate", headers=_ml_headers(), json=payload)
            res.raise_for_status()
            parsed = _parse_generate_payload(res.json(), target_label)
        if parsed:
            return parsed
    except Exception as exc:
        _generate_disabled_until = time.monotonic() + 60
        logger.warning("ML generate failed; using fallback for 60s: %s", exc)
    return _mock_generate(target_label)
