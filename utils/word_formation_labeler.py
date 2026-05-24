"""
Word-Formation Question Labeler.

Detects whether a JLPT question is a word-formation (語形成) question and
assigns a sub-label: "prefix" (接頭辞), "suffix" (接尾辞), or
"compound_verb" (複合動詞).

Detection strategy
------------------
1. Compound-verb check: ≥2 answers end with a known compound-verb auxiliary.
2. Morpheme-list check: ≥3 of the 4 answers are in the known prefix or suffix set.
3. Context analysis: use blank position in the question sentence to infer label
   (blank before kanji → prefix; blank after kanji → suffix; blank after kana
   with kana answers → compound_verb).
4. Short-answer heuristic: fallback when no question text is available.

Usage
-----
    from utils.word_formation_labeler import WordFormationLabeler
    labeler = WordFormationLabeler()
    label = labeler.detect(["集", "族", "部", "団"])                      # → "suffix"
    label = labeler.detect(["づらい", "いたい", "おそい", "ぐるしい"])     # → "compound_verb"
    label = labeler.detect(["差", "違", "離", "異"], question="（　）文化に触れ") # → "prefix"
    label = labeler.detect(["込み", "付き", "伴い", "連れ"], question="家族（　）") # → "suffix"
    label = labeler.detect(["弱点", "過失", "飢饉", "落第"])               # → None (not WF)
"""

from __future__ import annotations
import re
from typing import Sequence


# ---------------------------------------------------------------------------
# Known morpheme lists (N1–N5 scope)
# ---------------------------------------------------------------------------

# Prefixes (接頭辞): elements that attach to the FRONT of a stem
PREFIXES: frozenset[str] = frozenset({
    # negation / absence
    "不", "無", "非", "未", "反", "否", "抗",
    # scale / degree
    "大", "小", "超", "極", "微", "激", "最",
    # temporal / ordinal
    "新", "旧", "前", "後", "元", "初", "再",
    # honorific / style
    "お", "ご", "御", "真", "本", "全", "各",
    # number-like
    "半", "多", "一", "両", "諸", "毎",
    # directional / relational
    "副", "準", "共", "相", "互", "自", "同", "対",
    # character or name prefix
    "名", "高", "低", "生", "空", "片", "長",
    # misc common N1-N2
    "過", "亜", "仮", "末", "逆", "純", "総", "内", "外",
    # degree / quality (N2/N1)
    "弱", "強", "短", "遠", "近", "早", "若", "古", "好", "悪",
    # quantity / completeness
    "複", "単", "数", "少", "多様",
    # difference / foreign (N2 common: 異文化, 異国, 異常)
    "異",
    # legal / public / private
    "違", "公", "私",
})

# Suffixes (接尾辞): elements that attach to the END of a stem
SUFFIXES: frozenset[str] = frozenset({
    # abstract / conceptual
    "的", "性", "感", "観", "論", "主義", "化", "力",
    # quantifiers / measures
    "度", "率", "量", "額", "費", "数", "本",
    # collections / categories
    "集", "類", "群", "系", "族", "部", "団", "組",
    # people / roles
    "者", "員", "家", "師", "士", "手", "長",
    # institutions / places
    "社", "所", "場", "館", "室", "局", "省", "庁", "院", "会",
    # style / type
    "風", "型", "式", "制", "法", "別", "用", "向け",
    # results / products
    "品", "物", "語", "文", "学", "科", "産", "製",
    # misc relational
    "権", "代", "様", "状", "策",
    # location / domain (N2/N1 common)
    "街", "界", "面", "域", "圏", "地", "帯", "側",
    # outcome / result
    "済み", "中", "向き", "次第", "がち", "ぎみ",
})

# Compound-verb auxiliaries (複合動詞 / 補助動詞):
# elements that attach to a verb STEM (e.g., 食べ + づらい)
COMPOUND_VERB_ENDINGS: frozenset[str] = frozenset({
    # difficulty / ease
    "づらい", "にくい", "やすい",
    # redo / correct
    "直す", "直る",
    # start / continue / finish
    "始める", "始まる", "続ける", "続く", "終わる", "終える",
    # outward / exhaustive
    "だす", "出す", "きる", "切る", "ぬく", "抜く",
    # inward / completion
    "込む", "入れる", "込める",
    # attach / open / meet
    "つける", "かける", "合う", "合わせる", "会う",
    # exceed / remain
    "すぎる", "過ぎる", "残す", "残る",
    # miss / forget
    "そびれる", "忘れる", "そこなう", "損なう",
    # up / down motion
    "上がる", "上げる", "下がる", "下げる",
    # pass through
    "通す", "通る", "渡す", "渡る", "抜ける",
    # want (adjective form)
    "たい",
    # possible
    "きれる", "ぬける",
})

# Regex: kanji-only string (common for single-char morphemes)
_RE_KANJI = re.compile(r"^[一-鿿]+$")
# Regex: kana (hiragana + katakana) string
_RE_KANA = re.compile(r"^[぀-ヿ]+$")
# Regex: mixed (exactly 1 kanji followed by 1 or more kana)
_RE_MIXED = re.compile(r"^[一-鿿][぀-ヿ]+$")


class WordFormationLabeler:
    """Detect and label word-formation questions from their answer choices and question text."""

    # Threshold: how many of the 4 answers must match a morpheme list
    MATCH_THRESHOLD = 3

    def detect(self, answers: Sequence[str], question: str = "") -> str | None:
        """Return the word-formation label or None.

        Args:
            answers:  List of 4 answer choice strings (plain text, no HTML).
            question: The question sentence containing the blank (e.g. '（　）文化に触れ').
                      When provided, blank position is used to infer prefix/suffix/compound_verb.

        Returns:
            "prefix"          – question tests a prefix morpheme
            "suffix"          – question tests a suffix morpheme
            "compound_verb"   – question tests a compound-verb auxiliary
            "word_formation"  – answers look like morphemes but sub-type unknown
            None              – not a word-formation question
        """
        if not answers or len(answers) < 2:
            return None

        # 1. Compound-verb check (highest priority)
        if self._has_compound_verb_pattern(answers):
            return "compound_verb"

        # 2. Known-morpheme list matching
        prefix_hits = sum(1 for a in answers if a in PREFIXES)
        suffix_hits = sum(1 for a in answers if a in SUFFIXES)

        if prefix_hits >= self.MATCH_THRESHOLD:
            return "prefix"
        if suffix_hits >= self.MATCH_THRESHOLD:
            return "suffix"

        # 3. Context analysis: use blank position in the question sentence.
        if question and self._all_short_morphemes(answers):
            context_label = self._guess_from_context(question, answers)
            if context_label:
                return context_label
            return "word_formation"

        # 4. Short-answer heuristic fallback (no question text available)
        combined_hits = sum(1 for a in answers if a in PREFIXES or a in SUFFIXES)
        if combined_hits >= self.MATCH_THRESHOLD:
            return "word_formation"

        if self._all_short_morphemes(answers):
            return "word_formation"

        return None

    def label_record(self, record: dict) -> dict:
        """Add a 'label' key to an existing question record dict (in-place)."""
        answers  = record.get("answers", [])
        question = record.get("question", "")
        label = self.detect(answers, question)
        if label:
            record["label"] = label
        return record

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _guess_from_context(self, question: str, answers: Sequence[str]) -> str | None:
        """Infer prefix/suffix/compound_verb from blank position in the sentence.

        Normalises the blank marker to `()`, then:
          - `()kanji`  → prefix   (e.g. （　）文化 → prefix)
          - `kanji()`  → suffix   (e.g. 作品（　） → suffix)
          - `kana()`   → compound_verb when ≥2 answers are pure kana, else suffix
        """
        # Normalise all blank-marker variants to "()"
        q_norm = re.sub(r"[(（][\s　]*[)）]|_+", "()", question)

        # Blank immediately before kanji → prefix (e.g. ()文化)
        if re.search(r"\(\)[一-鿿]", q_norm):
            return "prefix"

        # Blank immediately after kanji → suffix (e.g. 作品())
        if re.search(r"[一-鿿]\(\)", q_norm):
            return "suffix"

        # Blank immediately after hiragana → compound_verb or suffix
        if re.search(r"[ぁ-ゖ]\(\)", q_norm):
            pure_kana = sum(1 for a in answers if _RE_KANA.match(a))
            if pure_kana >= 2:
                return "compound_verb"
            return "suffix"

        return None

    def _has_compound_verb_pattern(self, answers: Sequence[str]) -> bool:
        """True if ≥2 answers end with a known compound-verb auxiliary."""
        hits = 0
        for ans in answers:
            if ans in COMPOUND_VERB_ENDINGS:
                hits += 1
                continue
            for ending in COMPOUND_VERB_ENDINGS:
                if ans.endswith(ending) and len(ans) > len(ending):
                    hits += 1
                    break
        return hits >= 2

    def _all_short_morphemes(self, answers: Sequence[str]) -> bool:
        """True when answers look like single morphemes rather than full words.

        Single morphemes are:
          - 1-char kanji  (e.g. 集, 族, 名, 的)
          - Pure kana ≤5 chars (e.g. づらい, やすい) — compound-verb endings
          - Mixed kana+kanji ≤4 chars where the kanji part is 1 char
            (e.g. 直す, 込む, 付き, 伴い)

        2-char jukugo like 弱点, 過失 are compound WORDS, not morphemes — they
        fail the 1-char kanji test and should return False.
        """
        single_kanji = sum(1 for a in answers if _RE_KANJI.match(a) and len(a) == 1)
        pure_kana    = sum(1 for a in answers if _RE_KANA.match(a) and len(a) <= 5)
        mixed_short  = sum(1 for a in answers if _RE_MIXED.match(a) and len(a) <= 4)

        # ≥3 of 4 answers must be single-char kanji, short pure kana, or short mixed morphemes
        return (single_kanji + pure_kana + mixed_short) >= self.MATCH_THRESHOLD


# Convenience singleton
_default_labeler = WordFormationLabeler()


def detect_word_formation_label(answers: Sequence[str], question: str = "") -> str | None:
    """Module-level shortcut for WordFormationLabeler().detect(answers, question)."""
    return _default_labeler.detect(answers, question)

