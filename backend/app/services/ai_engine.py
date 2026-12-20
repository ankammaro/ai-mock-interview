import json
import re
from typing import Dict, List, Optional, Tuple
import httpx

from app.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    RUBRIC_WEIGHTS,
)

STOPWORDS = {
    "the", "is", "are", "was", "were", "a", "an", "and", "or", "in", "on", "at",
    "to", "for", "of", "with", "as", "by", "from", "that", "this", "it", "be",
    "can", "will", "would", "could", "should", "have", "has", "had", "do", "does",
    "did", "not", "but", "if", "so", "than", "then", "also", "very", "into", "we",
    "i", "you", "they", "my", "our", "your", "their", "what", "which", "how", "why",
    "when", "where", "used", "using", "use", "like", "more", "some", "such", "about",
    "thing", "stuff", "just", "really", "means", "mean", "called", "basically",
}

FILLER_WORDS = ["um", "uh", "like", "basically", "actually", "you know", "sort of", "kind of"]

# Synonym / Related-phrase map so paraphrased answers get fair credit!
CONCEPT_SYNONYMS: Dict[str, List[str]] = {
    "mutable": ["change", "modify", "edit", "update", "add", "remove", "alter", "changeable", "modifiable", "append", "editable"],
    "immutable": ["cannot change", "can't change", "not change", "unchangeable", "fixed", "read only", "readonly", "constant", "not modify", "cannot modify", "can't modify", "cannot edit"],
    "syntax": ["bracket", "brackets", "square", "round", "parentheses", "parenthesis", "curly", "[]", "()"],
    "performance": ["fast", "faster", "speed", "quick", "quicker", "efficient", "efficiency", "time", "optimize"],
    "memory": ["space", "ram", "size", "lightweight", "less space", "less memory", "storage"],
    "redundancy": ["duplicate", "duplicates", "duplication", "repeat", "repeated", "repetition", "extra copies", "same data", "unnecessary data"],
    "anomalies": ["anomaly", "error", "inconsistency", "inconsistent", "conflict", "problem", "issue", "update problem", "delete problem", "insert problem"],
    "1nf": ["first normal", "atomic", "single value", "normal form", "normal forms"],
    "2nf": ["second normal", "partial dependency", "normal form"],
    "3nf": ["third normal", "transitive", "normal form", "bcnf"],
    "unique": ["different", "distinct", "no duplicate", "no duplicates", "uniquely", "one of a kind", "identity", "identifier"],
    "not null": ["no null", "cannot be null", "can't be null", "never null", "not empty", "mandatory", "required", "no blank", "not blank"],
    "relationship": ["link", "links", "connect", "connects", "relate", "relates", "related", "mapping", "between tables", "two tables"],
    "reference": ["refers", "points", "parent table", "other table", "another table", "foreign"],
    "integrity": ["consistent", "consistency", "valid", "accurate", "accuracy", "correctness", "rule"],
    "matching": ["match", "matches", "common", "both tables", "same value", "equal"],
    "null": ["empty", "blank", "missing", "none", "no value"],
    "left table": ["first table", "all rows", "entire left", "everything from left"],
    "rows": ["records", "entries", "tuples", "data"],
    "group by": ["grouping", "groups", "grouped", "group"],
    "aggregate": ["sum", "count", "avg", "average", "max", "min", "total", "calculation"],
    "before": ["prior", "earlier", "first", "individual"],
    "after": ["later", "following", "then", "post"],
    "filter": ["filters", "filtering", "condition", "select", "restrict", "check"],
    "many forms": ["multiple forms", "different forms", "different behavior", "different ways", "multiple ways", "same name"],
    "overriding": ["override", "redefine", "child class", "subclass", "runtime"],
    "overloading": ["overload", "same name different parameters", "compile time"],
    "interface": ["common method", "contract", "blueprint", "abstract"],
    "hiding": ["hide", "hides", "restrict", "protect", "private", "secure", "control access", "hidden"],
    "bundling": ["bundle", "wrap", "wrapping", "group", "combine", "together", "inside class", "capsule"],
    "implementation": ["internal", "details", "complexity", "working", "logic", "how it works", "background"],
    "atomicity": ["atomic", "all or nothing", "completely", "rollback", "either all"],
    "consistency": ["valid state", "rules", "accurate", "consistent"],
    "isolation": ["separate", "independent", "no interference", "concurrent", "one by one"],
    "durability": ["permanent", "saved", "crash", "survive", "disk", "persist"],
    "rollback": ["undo", "revert", "cancel", "fail"],
    "b-tree": ["tree", "sorted", "data structure", "binary tree", "index structure"],
    "lookup": ["search", "find", "retrieve", "read", "query", "fetch", "access"],
    "write overhead": ["slower insert", "slow write", "update slow", "extra cost", "overhead", "tradeoff"],
    "contiguous": ["continuous", "adjacent", "side by side", "continuous memory", "next to each other", "fixed block"],
    "pointer": ["pointers", "node", "nodes", "address", "link", "reference", "next"],
    "o(1)": ["constant time", "instant", "direct access", "index access", "fast access"],
    "o(n)": ["linear", "sequential", "traverse", "loop", "scan"],
    "insertion": ["insert", "add", "delete", "remove", "shift", "shifting"],
    "queue": ["fifo", "first in first out", "level by level", "level"],
    "stack": ["lifo", "last in first out", "deep", "depth", "backtrack"],
    "recursion": ["recursive", "function calls itself"],
    "visited": ["mark", "track", "seen", "explored", "state"],
    "shortest path": ["minimum distance", "shortest", "least steps"],
    "hash function": ["hashing", "hash", "formula", "maps key"],
    "bucket": ["slot", "index", "array index", "position"],
    "chaining": ["linked list", "chain", "list in bucket"],
    "open addressing": ["probing", "linear probing", "next slot", "find empty"],
    "higher-order": ["takes function", "passes function", "returns function", "function as argument", "another function"],
    "wrapper": ["wrap", "wraps", "inner function", "extra feature", "extra behavior", "without changing", "modify behavior"],
    "logging": ["log", "logs", "timing", "debug", "track"],
    "authentication": ["auth", "login", "permission", "security", "token", "verify"],
    "yield": ["pause", "one at a time", "one by one", "lazy"],
    "lazy evaluation": ["on demand", "when needed", "one at a time", "not all at once"],
    "interpreted": ["line by line", "no compilation", "script", "runtime"],
    "dynamically typed": ["no type declaration", "dynamic", "auto type", "don't declare type"],
    "readable": ["easy", "simple", "clean", "english", "beginner", "understandable"],
    "libraries": ["library", "packages", "modules", "frameworks", "numpy", "pandas", "fastapi", "django", "pytorch", "tensorflow"],
    "problem": ["issue", "goal", "purpose", "solves", "solve", "need", "pain point", "challenge"],
    "solution": ["built", "created", "developed", "approach", "system", "app", "website", "platform", "fix", "solved"],
    "role": ["my part", "responsibility", "worked on", "i did", "i built", "contribution", "handled"],
    "architecture": ["design", "flow", "structure", "frontend", "backend", "database", "api", "layers", "modules", "workflow"],
    "result": ["outcome", "impact", "output", "achieved", "worked", "improved", "saved", "users", "accuracy"],
    "challenge": ["problem", "bug", "error", "issue", "difficulty", "hard", "struggle", "stuck", "bottleneck"],
    "debugging": ["debug", "logs", "check", "investigate", "test", "found root cause", "fix", "fixed"],
    "tradeoff": ["pros and cons", "advantage", "disadvantage", "better", "compared", "because", "reason"],
    "alternatives": ["other option", "instead of", "compared to", "django", "flask", "mysql", "mongodb", "java", "node"],
    "example": ["instance", "sample", "like", "suppose", "real world", "case", "project"],
    "strength": ["good at", "strong", "confident", "skill", "best", "positive"],
    "weakness": ["improve", "improving", "working on", "weak", "area", "learning", "struggle"],
    "teamwork": ["team", "teammates", "group", "collaborate", "together", "helped"],
    "stateless": ["no state", "no session", "independent", "each request"],
}

# Explicit misconception / contradiction checks: (question_keywords, wrong_regex, explanation)
MISCONCEPTION_RULES: List[Tuple[List[str], str, str]] = [
    (
        ["list", "tuple"],
        r"\btuples?\s+(?:is|are|can\s+be)\s+(?:mutable|changeable|modified|editable)\b",
        "You mentioned tuples are mutable — that is incorrect. Tuples are **immutable** (cannot be changed after creation).",
    ),
    (
        ["list", "tuple"],
        r"\blists?\s+(?:is|are)\s+(?:immutable|unchangeable|cannot\s+be\s+changed|fixed)\b",
        "You mentioned lists are immutable — that is incorrect. Lists are **mutable** (elements can be added, edited, or removed).",
    ),
    (
        ["where", "having"],
        r"\bwhere\s+(?:clause\s+)?(?:is\s+used\s+|filters?\s+)?after\s+group\s+by\b|\bwhere\s+(?:can\s+|is\s+used\s+)?with\s+aggregate\b",
        "WHERE runs **before** GROUP BY and cannot filter directly on aggregate functions like COUNT() or SUM() — use **HAVING** after GROUP BY.",
    ),
    (
        ["where", "having"],
        r"\bhaving\s+(?:clause\s+)?(?:is\s+used\s+|filters?\s+)?before\s+group\s+by\b",
        "HAVING runs **after** GROUP BY to filter aggregated groups, whereas **WHERE** filters individual rows before grouping.",
    ),
    (
        ["primary key", "foreign key"],
        r"\bprimary\s+key\s+(?:can\s+(?:be|have|contain)|allows?)\s+(?:null|duplicates?|repeated)\b",
        "A primary key **cannot** contain NULL values or duplicates — it must uniquely identify every row.",
    ),
    (
        ["primary key", "foreign key"],
        r"\bforeign\s+key\s+cannot\s+(?:be|have|contain)\s+(?:null|duplicates?)\b",
        "A foreign key **can** normally contain duplicates (many-to-one) and may allow NULL values unless NOT NULL is added.",
    ),
    (
        ["inner join", "left join"],
        r"\binner\s+join\s+returns?\s+all\s+rows\b",
        "INNER JOIN returns **only matching rows** from both tables. Returning all rows from the left table (with NULLs for non-matches) is **LEFT JOIN**.",
    ),
    (
        ["inner join", "left join"],
        r"\bleft\s+join\s+returns?\s+only\s+matching\b",
        "LEFT JOIN returns **all rows from the left table** plus matches from the right (NULL if unmatched). Returning only matching rows is **INNER JOIN**.",
    ),
    (
        ["bfs", "dfs"],
        r"\bbfs\s+(?:uses?|works?\s+(?:with|on))\s+(?:a\s+)?(?:stack|lifo)\b",
        "BFS uses a **Queue (FIFO)** to explore level by level — not a Stack.",
    ),
    (
        ["bfs", "dfs"],
        r"\bdfs\s+(?:uses?|works?\s+(?:with|on))\s+(?:a\s+)?(?:queue|fifo)\b",
        "DFS uses a **Stack (LIFO) or recursion** to explore deeply — not a Queue.",
    ),
    (
        ["array", "linked list"],
        r"\blinked\s+list\s+(?:has|gives?|uses?)\s+(?:contiguous|o\(1\)\s+(?:random\s+)?access)\b",
        "Linked lists use **non-contiguous nodes connected by pointers** and take **O(n)** time for random access — contiguous O(1) access is an **Array** property.",
    ),
    (
        ["array", "linked list"],
        r"\barray\s+(?:has|gives?|uses?)\s+(?:non[- ]contiguous|o\(n\)\s+access)\b",
        "Arrays store elements in **contiguous memory** and provide **O(1)** random access by index.",
    ),
    (
        ["normalization"],
        r"\bnormalization\s+(?:increases?|adds?|creates?)\s+redundancy\b",
        "Normalization **reduces** (minimizes) data redundancy and anomalies rather than increasing it.",
    ),
    (
        ["row_number", "dense_rank"],
        r"\bdense_rank\s+(?:leaves?|skips?|creates?)\s+gaps?\b",
        "DENSE_RANK() does **not** leave gaps after ties (1, 1, 2). **RANK()** leaves gaps (1, 1, 3).",
    ),
    (
        ["encapsulation", "abstraction"],
        r"\bencapsulation\s+is\s+(?:only\s+)?about\s+inheritance\b",
        "Encapsulation bundles data and methods inside a class and restricts direct access — it is different from inheritance.",
    ),
    (
        ["acid"],
        r"\batomicity\s+means\s+partial\s+(?:execution|update|save)\b",
        "Atomicity means **all-or-nothing** execution — partial updates are rolled back completely.",
    ),
]


def active_ai_provider() -> str:
    if GEMINI_API_KEY:
        return f"gemini ({GEMINI_MODEL})"
    if OPENAI_API_KEY:
        return f"openai ({OPENAI_MODEL})"
    return "hybrid_local"


def _extract_json_block(raw: str) -> Optional[dict]:
    if not raw:
        return None
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
    return None


def _call_llm_json(prompt: str) -> Tuple[Optional[dict], str]:
    """Call Gemini or OpenAI REST API if keys are configured."""
    if GEMINI_API_KEY:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.35, "responseMimeType": "application/json"},
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, params={"key": GEMINI_API_KEY}, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                parsed = _extract_json_block(text)
                if parsed:
                    return parsed, "gemini"
        except Exception:
            pass

    if OPENAI_API_KEY:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
        payload = {
            "model": OPENAI_MODEL,
            "temperature": 0.35,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are a fair, encouraging technical & HR interviewer. Accept paraphrased/related answers with partial credit, explicitly catch factual mistakes, and always provide the correct answer in JSON."},
                {"role": "user", "content": prompt},
            ],
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                parsed = _extract_json_block(text)
                if parsed:
                    return parsed, "openai"
        except Exception:
            pass

    return None, "hybrid_local"


def _tokenize(text: str) -> List[str]:
    words = re.findall(r"[a-zA-Z0-9+#()\[\]]+", (text or "").lower())
    return [w for w in words if len(w) > 1 and w not in STOPWORDS]


def _clamp10(val: float) -> float:
    return round(max(0.0, min(10.0, float(val))), 1)


def _compute_weighted(correctness: float, relevance: float, completeness: float, clarity: float) -> float:
    score = (
        correctness * RUBRIC_WEIGHTS["correctness"]
        + relevance * RUBRIC_WEIGHTS["relevance"]
        + completeness * RUBRIC_WEIGHTS["completeness"]
        + clarity * RUBRIC_WEIGHTS["clarity"]
    )
    return _clamp10(score)


def _concept_matches(concept: str, ans_lower: str, ans_tokens: set) -> Tuple[bool, str]:
    """
    Checks exact match first, then related synonym/paraphrase match.
    Returns (is_matched, match_kind: 'exact' | 'related' | 'none').
    """
    c_lower = concept.lower().strip()
    if c_lower in ans_lower:
        return True, "exact"

    c_words = _tokenize(c_lower)
    if c_words:
        # Stem-like prefix overlap (e.g., 'mutability' <-> 'mutable', 'normalized' <-> 'normalization')
        hits = 0
        for cw in c_words:
            if cw in ans_tokens:
                hits += 1
            elif len(cw) >= 5 and any(at.startswith(cw[:4]) or cw.startswith(at[:4]) for at in ans_tokens if len(at) >= 4):
                hits += 1
        if hits >= max(1, len(c_words) * 0.6):
            return True, "exact"

    # Synonym / related phrase check (accepts student's own words!)
    synonyms = CONCEPT_SYNONYMS.get(c_lower, [])
    for syn in synonyms:
        if syn in ans_lower:
            return True, "related"
        syn_words = _tokenize(syn)
        if syn_words and all(sw in ans_tokens for sw in syn_words):
            return True, "related"

    return False, "none"


def _detect_misconceptions(question_text: str, answer_text: str) -> List[str]:
    q_low = (question_text or "").lower()
    a_low = (answer_text or "").lower()
    errors: List[str] = []

    for q_keys, pattern, explanation in MISCONCEPTION_RULES:
        if all(k in q_low for k in q_keys):
            if re.search(pattern, a_low, flags=re.IGNORECASE):
                errors.append(explanation)
    return errors


def _build_communication_note(answer_text: str, transcript_source: str) -> str:
    lower = (answer_text or "").lower()
    words = answer_text.split()
    word_count = len(words)
    filler_hits = sum(len(re.findall(rf"\b{re.escape(f)}\b", lower)) for f in FILLER_WORDS)

    notes = []
    if word_count < 12:
        notes.append("Response is brief — 2–4 simple sentences with an example works even better.")
    elif word_count <= 95:
        notes.append("Good concise response length for a real interview.")
    else:
        notes.append("Detailed answer — keep the main takeaway near the beginning.")

    if transcript_source in ("browser_stt", "whisper"):
        notes.append(
            f"Voice transcript ({transcript_source}): evaluated on transcribed content only; "
            "tone/confidence is not judged automatically."
        )
    if filler_hits >= 3:
        notes.append(f"Detected ~{filler_hits} filler phrase(s) — brief pauses sound sharper.")
    return " ".join(notes)


def evaluate_answer(
    question_text: str,
    category: str,
    difficulty: str,
    answer_text: str,
    reference_concepts: List[str],
    sample_answer: str,
    transcript_source: str = "typed",
) -> Dict[str, object]:
    """
    Fair Rubric Evaluator that:
    1. Detects wrong claims / factual misconceptions and explains them clearly + gives exact correct answer.
    2. Accepts related / paraphrased answers (via synonym concept matching) even without exact textbook keywords!
    3. Flags completely off-topic answers honestly and teaches the right answer.
    """
    clean_answer = (answer_text or "").strip()
    model_answer = sample_answer or "Provide a clear definition, how it works, and one practical example."

    if not clean_answer or len(clean_answer) < 4:
        return {
            "correctness": 0.5,
            "relevance": 0.5,
            "completeness": 0.0,
            "clarity": 1.0,
            "weighted_score": 0.5,
            "verdict": "incorrect",
            "verdict_label": "No Answer Provided",
            "detected_errors": ["No meaningful answer was given."],
            "matched_concepts": [],
            "feedback": "No worries! Here is the correct answer so you can learn it and try the next question.",
            "missing_concepts": reference_concepts[:5],
            "improved_answer": model_answer,
            "correct_answer": model_answer,
            "mistake_explanation": "Answer was empty or too short to evaluate.",
            "communication_note": _build_communication_note(clean_answer, transcript_source),
            "evaluator_source": "hybrid_rubric",
        }

    # Optional LLM evaluation when API key is configured
    if GEMINI_API_KEY or OPENAI_API_KEY:
        prompt = f"""Evaluate this student mock interview answer fairly and helpfully.
IMPORTANT RULES:
1. If the student explains the concept in their own simple or RELATED words (without exact textbook terms), ACCEPT it and award fair partial/good credit!
2. If the student states something factually WRONG or off-topic, clearly identify the mistake in `detected_errors` and always give the exact `improved_answer`.

Rubric (0-10 each):
- correctness (40%): factual accuracy (give credit for related/paraphrased right ideas)
- relevance (25%): addresses the question topic
- completeness (20%): depth & example
- clarity (15%): readability

Question ({category}, {difficulty}): {question_text}
Expected Concepts: {json.dumps(reference_concepts)}
Reference Answer: {model_answer}
Student Answer: {clean_answer}

Return ONLY JSON:
{{
  "correctness": float,
  "relevance": float,
  "completeness": float,
  "clarity": float,
  "verdict": "correct" | "related" | "incorrect",
  "verdict_label": "Exact / Strong Answer" | "Related Answer Accepted" | "Incorrect / Misconception Detected",
  "detected_errors": [string],
  "matched_concepts": [string],
  "missing_concepts": [string],
  "feedback": string,
  "improved_answer": string,
  "mistake_explanation": string
}}"""
        parsed, provider = _call_llm_json(prompt)
        if parsed and all(k in parsed for k in ("correctness", "relevance", "completeness", "clarity")):
            c = _clamp10(parsed["correctness"])
            r = _clamp10(parsed["relevance"])
            comp = _clamp10(parsed["completeness"])
            cl = _clamp10(parsed["clarity"])
            imp = str(parsed.get("improved_answer", model_answer)).strip()
            verdict = str(parsed.get("verdict", "related")).lower()
            if verdict not in ("correct", "related", "incorrect"):
                verdict = "correct" if c >= 7 else ("related" if c >= 4.5 else "incorrect")
            return {
                "correctness": c,
                "relevance": r,
                "completeness": comp,
                "clarity": cl,
                "weighted_score": _compute_weighted(c, r, comp, cl),
                "verdict": verdict,
                "verdict_label": str(parsed.get("verdict_label", "Evaluated")),
                "detected_errors": list(parsed.get("detected_errors", []))[:4],
                "matched_concepts": list(parsed.get("matched_concepts", []))[:6],
                "feedback": str(parsed.get("feedback", "")).strip(),
                "missing_concepts": list(parsed.get("missing_concepts", []))[:6],
                "improved_answer": imp,
                "correct_answer": imp,
                "mistake_explanation": str(parsed.get("mistake_explanation", "")).strip(),
                "communication_note": _build_communication_note(clean_answer, transcript_source),
                "evaluator_source": provider,
            }

    # --- Smart Local Synonym-Aware Evaluator + Misconception Detector ---
    ans_lower = clean_answer.lower()
    ans_tokens = set(_tokenize(clean_answer))
    q_tokens = set(_tokenize(question_text))
    ref_tokens = set(_tokenize(model_answer))
    word_count = len(clean_answer.split())

    # 1. Detect factual misconceptions / contradictions first!
    detected_errors = _detect_misconceptions(question_text, clean_answer)

    # 2. Match concepts using BOTH exact keywords AND related/synonym phrases!
    exact_matches: List[str] = []
    related_matches: List[str] = []
    missing_concepts: List[str] = []

    for concept in reference_concepts:
        ok, kind = _concept_matches(concept, ans_lower, ans_tokens)
        if ok:
            if kind == "exact":
                exact_matches.append(concept)
            else:
                related_matches.append(concept)
        else:
            missing_concepts.append(concept)

    matched_concepts = exact_matches + related_matches
    # Related/paraphrased matches earn 90% of an exact match credit! (Fair & encouraging)
    weighted_concept_hits = len(exact_matches) + 0.90 * len(related_matches)
    concept_ratio = (weighted_concept_hits / len(reference_concepts)) if reference_concepts else 0.5

    ref_overlap = (len(ans_tokens & ref_tokens) / max(1, min(len(ref_tokens), 16))) if ref_tokens else 0.4
    q_overlap = len(ans_tokens & q_tokens) / max(1, len(q_tokens))

    # Fuzzy / partial stem overlap for general related words
    stem_hits = sum(
        1 for at in ans_tokens
        if len(at) >= 4 and any(rt.startswith(at[:4]) or at.startswith(rt[:4]) for rt in ref_tokens if len(rt) >= 4)
    )
    fuzzy_ref_ratio = min(1.0, stem_hits / max(1, min(len(ref_tokens), 12)))

    idk_phrases = ["i don't know", "idk", "no idea", "not sure", "skip", "pass", "don't remember", "teleedu", "teliyadu"]
    is_idk = any(p in ans_lower for p in idk_phrases) and word_count < 18

    # Is the answer completely off-topic?
    is_off_topic = (
        not is_idk
        and not detected_errors
        and len(matched_concepts) == 0
        and ref_overlap < 0.08
        and fuzzy_ref_ratio < 0.12
        and q_overlap < 0.15
    )

    has_example = any(k in ans_lower for k in ["example", "for instance", "e.g", "like when", "suppose", "consider", "project"])
    has_structure = any(k in ans_lower for k in ["first", "second", "because", "therefore", "however", "whereas", "while", "advantage", "difference", "helps", "prevents", "allows", "means"])
    sentence_count = max(1, len([s for s in re.split(r"[.!?]+", clean_answer) if len(s.strip()) > 3]))

    if is_idk:
        correctness = 1.5
        relevance = 2.0
        completeness = 1.0
        clarity = 4.0
        verdict = "incorrect"
        verdict_label = "Incorrect / Unanswered"
        detected_errors = ["You indicated you weren't sure — review the correct answer below so you remember it next time."]
    elif is_off_topic:
        correctness = 1.8
        relevance = 1.5
        completeness = 1.5
        clarity = 4.5
        verdict = "incorrect"
        verdict_label = "Off-Topic / Incorrect Answer"
        detected_errors = [
            f"Your response did not match the core topic of this {category} question. Review the correct answer below."
        ]
    elif detected_errors:
        # Factual error caught! Keep credit fair if other parts were right, but penalize correctness & explain clearly
        base_c = 1.8 + min(3.2, concept_ratio * 3.5)
        correctness = max(1.0, min(4.2, base_c))
        relevance = max(4.5, min(8.0, 4.5 + q_overlap * 2.5 + concept_ratio * 2.0))
        completeness = max(2.5, min(6.5, 2.5 + concept_ratio * 3.2))
        clarity = 5.5 + (1.2 if sentence_count >= 2 else 0.0)
        verdict = "incorrect"
        verdict_label = "Incorrect / Misconception Detected"
    elif category.lower() in ("hr", "projects", "resume skills"):
        star_hits = sum(
            1 for cue in ["situation", "task", "action", "result", "learned", "challenge", "built", "team", "implemented", "improved", "project", "solved", "decided", "used", "worked", "helped", "developed"]
            if cue in ans_lower
        )
        correctness = 4.8 + min(4.2, concept_ratio * 2.8 + fuzzy_ref_ratio * 1.4 + star_hits * 0.42) + (0.5 if has_example else 0.0)
        relevance = 5.0 + min(3.8, q_overlap * 2.5 + concept_ratio * 2.0 + (0.8 if word_count >= 16 else 0.0))
        completeness = 3.5 + min(5.8, (word_count / 45.0) * 3.8 + concept_ratio * 1.8 + (0.9 if has_example else 0.0))
        clarity = 5.2 + (1.5 if sentence_count >= 2 else 0.0) + (1.2 if has_structure else 0.0) + (0.7 if 18 <= word_count <= 140 else 0.0)
        verdict = "correct" if correctness >= 7.2 else "related"
        verdict_label = "Strong Answer" if verdict == "correct" else "Related Answer Accepted"
    else:
        # Technical question — generous fair credit for related/paraphrased understanding!
        semantic_blend = max(concept_ratio, fuzzy_ref_ratio * 0.85)
        correctness = 2.8 + (semantic_blend * 5.6) + (ref_overlap * 1.8) + (0.5 if has_example else 0.0)
        relevance = 4.0 + (q_overlap * 2.2) + (semantic_blend * 3.2) + (ref_overlap * 1.0)
        length_factor = min(1.0, word_count / (36.0 if difficulty == "hard" else 24.0))
        completeness = 2.2 + (semantic_blend * 4.5) + (length_factor * 2.4) + (0.9 if has_example else 0.0)
        clarity = 4.8 + (1.5 if sentence_count >= 2 else 0.0) + (1.3 if has_structure else 0.0) + (1.0 if 12 <= word_count <= 130 else 0.0)

        if len(exact_matches) >= max(2, len(reference_concepts) * 0.55) and correctness >= 7.0:
            verdict = "correct"
            verdict_label = "Exact / Strong Answer"
        elif len(matched_concepts) >= 1 or fuzzy_ref_ratio >= 0.25 or correctness >= 4.5:
            verdict = "related"
            verdict_label = "Related Answer Accepted (Good Idea!)"
        else:
            verdict = "incorrect"
            verdict_label = "Incorrect / Needs Review"
            detected_errors = ["Answer did not cover the expected technical meaning — check the correct answer below."]

    # Keep short answers realistic, but don't unfairly crush a concise related reply!
    if word_count < 6 and verdict != "incorrect":
        completeness = min(completeness, 4.5)
        correctness = min(correctness, 6.2)

    correctness = _clamp10(correctness)
    relevance = _clamp10(relevance)
    completeness = _clamp10(completeness)
    clarity = _clamp10(clarity)
    weighted = _compute_weighted(correctness, relevance, completeness, clarity)

    # Clear human-friendly feedback matching the verdict
    if verdict == "correct":
        feedback = (
            f"Excellent! Your answer is accurate and covered {len(matched_concepts)}/{max(1, len(reference_concepts))} key ideas"
            + (f" (including related phrasing for {', '.join(related_matches[:2])})." if related_matches else ".")
        )
        mistake = (
            f"Optional polish: also mention {', '.join(missing_concepts[:2])}."
            if missing_concepts
            else "No technical mistakes detected!"
        )
    elif verdict == "related":
        feedback = (
            "Good related explanation — ACCEPTED! You didn't need the exact textbook wording to capture the idea"
            + (f" (credited for {', '.join(matched_concepts[:3])})." if matched_concepts else ".")
            + " Adding the key terms below will make your answer even stronger."
        )
        mistake = (
            f"You're on the right track! Just refine with: {', '.join(missing_concepts[:3])}."
            if missing_concepts
            else "Good direction — compare with the refined model answer below."
        )
    else:
        feedback = (
            detected_errors[0]
            if detected_errors
            else f"This answer missed the core concept for this {difficulty} {category} question."
        )
        mistake = (
            "Please review the **Correct Answer** shown below carefully — "
            + (f"key ideas to remember: {', '.join(missing_concepts[:3])}." if missing_concepts else "you'll nail it next time!")
        )

    return {
        "correctness": correctness,
        "relevance": relevance,
        "completeness": completeness,
        "clarity": clarity,
        "weighted_score": weighted,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "detected_errors": detected_errors,
        "matched_concepts": matched_concepts[:6],
        "feedback": feedback,
        "missing_concepts": missing_concepts[:5],
        "improved_answer": model_answer,
        "correct_answer": model_answer,
        "mistake_explanation": mistake,
        "communication_note": _build_communication_note(clean_answer, transcript_source),
        "evaluator_source": "hybrid_rubric",
    }


def generate_resume_question(
    projects: List[dict],
    skills: List[str],
    internships: List[str],
    difficulty: str,
    already_asked_texts: List[str],
    certifications: Optional[List[str]] = None,
) -> Optional[Dict[str, object]]:
    """
    Generate a personalized interview question grounded strictly in the student's uploaded resume
    (projects, internships, certifications, and extracted skills).
    Uses LLM API if available; falls back to a rich contextual resume-aware question builder.
    """
    certs = certifications or []
    if not projects and not skills and not internships and not certs:
        return None

    asked_lower = {t.lower().strip() for t in already_asked_texts}

    if GEMINI_API_KEY or OPENAI_API_KEY:
        prompt = f"""Generate ONE personalized {difficulty}-difficulty mock interview question based strictly on this student's resume.
Projects: {json.dumps(projects[:4])}
Skills: {json.dumps(skills[:12])}
Internships/Experience: {json.dumps(internships[:4])}
Certifications: {json.dumps(certs[:4])}
Avoid repeating: {json.dumps(already_asked_texts[:10])}

Return ONLY JSON with keys:
category ("Projects" or a matching skill like "Python"),
topic (short string),
difficulty ("{difficulty}"),
question_text (specific question referencing their exact project, skill, or internship),
reference_concepts (array of 4-5 key expected concepts),
sample_answer (concise model answer, 2-4 sentences)."""
        parsed, _ = _call_llm_json(prompt)
        if parsed and parsed.get("question_text"):
            return {
                "category": str(parsed.get("category", "Projects"))[:50],
                "topic": str(parsed.get("topic", "Resume Project"))[:90],
                "difficulty": difficulty,
                "question_text": str(parsed["question_text"]).strip(),
                "reference_concepts": list(parsed.get("reference_concepts", ["architecture", "tech stack", "challenges", "impact"]))[:6],
                "sample_answer": str(parsed.get("sample_answer", "")).strip(),
                "is_dynamic": True,
            }

    candidates: List[Dict[str, object]] = []

    for idx, proj in enumerate(projects[:4]):
        title = (proj.get("title") or f"Project {idx + 1}").strip()
        techs = proj.get("technologies") or skills[:3] or ["your tech stack"]
        tech_str = ", ".join(techs[:3])
        primary_tech = techs[0] if techs else "your primary technology"

        candidates.extend(
            [
                {
                    "category": "Projects",
                    "topic": f"Resume Project: {title[:55]}",
                    "difficulty": "easy",
                    "question_text": f"On your resume you listed '{title}'. Can you explain what problem it solves, how it works end-to-end, and your exact role in building it?",
                    "reference_concepts": ["problem", "solution", "role", "architecture", "result"],
                    "sample_answer": f"Briefly describe the real-world problem '{title}' solves, outline its workflow using {tech_str}, clearly state your personal contribution, and share the outcome.",
                    "is_dynamic": True,
                },
                {
                    "category": "Projects",
                    "topic": f"Tech Stack: {title[:55]}",
                    "difficulty": "medium",
                    "question_text": f"In your project '{title}', you used {tech_str}. Why did you choose {primary_tech} over alternatives, and what was the toughest technical bug or challenge you solved?",
                    "reference_concepts": ["tradeoff", "alternatives", "challenge", "debugging", "solution"],
                    "sample_answer": f"Compare {primary_tech} with an alternative (performance, ecosystem, or ease of development), explain a specific technical obstacle in '{title}', and describe how you fixed it.",
                    "is_dynamic": True,
                },
                {
                    "category": "Projects",
                    "topic": f"Architecture & Scaling: {title[:48]}",
                    "difficulty": "hard",
                    "question_text": f"Suppose '{title}' has to support 100x more users tomorrow. Which component ({tech_str}) would become the bottleneck first, and how would you redesign or optimize it?",
                    "reference_concepts": ["bottleneck", "indexing", "caching", "scaling", "monitoring"],
                    "sample_answer": "Pinpoint the primary bottleneck (database queries, API latency, or single-instance compute), then propose concrete scaling steps like indexing, caching, load balancing, async queues, and logging.",
                    "is_dynamic": True,
                },
                {
                    "category": "Projects",
                    "topic": f"Testing & Quality: {title[:52]}",
                    "difficulty": "medium",
                    "question_text": f"How did you test '{title}' before demoing it, and if you had two more weeks, what security, accuracy, or feature improvement would you add first?",
                    "reference_concepts": ["testing", "validation", "edge cases", "security", "improvement"],
                    "sample_answer": f"Mention unit/integration testing or manual edge-case checks you performed on '{title}', and explain one high-impact improvement (security, automated tests, or UX).",
                    "is_dynamic": True,
                },
            ]
        )

    for intern in internships[:3]:
        clean_intern = str(intern).strip()[:100]
        if clean_intern:
            candidates.append(
                {
                    "category": "Projects",
                    "topic": "Resume Experience",
                    "difficulty": "medium",
                    "question_text": f"Your resume mentions: '{clean_intern}'. What was your most impactful contribution there, and which technical skills did you apply in real work?",
                    "reference_concepts": ["contribution", "impact", "tools", "teamwork", "learned"],
                    "sample_answer": "Use the STAR method: describe the task, exact technical actions and tools used, collaboration with mentors/teammates, and the measurable result.",
                    "is_dynamic": True,
                }
            )

    for cert in certs[:2]:
        clean_cert = str(cert).strip()[:90]
        if clean_cert:
            candidates.append(
                {
                    "category": "Resume Skills",
                    "topic": f"Certification: {clean_cert[:50]}",
                    "difficulty": "easy",
                    "question_text": f"You listed the certification '{clean_cert}' on your resume. What is one key concept from it that you have actually applied in a project?",
                    "reference_concepts": ["concept", "applied", "project", "example", "learned"],
                    "sample_answer": f"Pick one practical concept from '{clean_cert}', explain how it works briefly, and describe how you used it inside a real project or assignment.",
                    "is_dynamic": True,
                }
            )

    for sk in skills[:8]:
        sk_clean = str(sk).strip()
        if not sk_clean:
            continue
        candidates.append(
            {
                "category": sk_clean[:40],
                "topic": f"Resume Skill: {sk_clean}",
                "difficulty": "easy" if len(candidates) % 3 == 0 else ("medium" if len(candidates) % 3 == 1 else "hard"),
                "question_text": f"You listed {sk_clean} in your resume skills. Can you explain a core concept of {sk_clean} and give a real example of where you used it?",
                "reference_concepts": [sk_clean.lower(), "concept", "example", "project", "advantage"],
                "sample_answer": f"Define a core strength or mechanism of {sk_clean}, explain why it matters, and connect it to a real project, lab, or internship task you worked on.",
                "is_dynamic": True,
            }
        )
        candidates.append(
            {
                "category": sk_clean[:40],
                "topic": f"Best Practices: {sk_clean}",
                "difficulty": "hard",
                "question_text": f"What common mistake or performance pitfall do developers run into when using {sk_clean} in real-world projects, and how do you avoid it?",
                "reference_concepts": ["mistake", "performance", "best practice", "debugging", "tradeoff"],
                "sample_answer": f"Name a realistic pitfall in {sk_clean} (e.g., inefficiency, security gap, poor design), explain its impact, and describe the best practice you follow to prevent it.",
                "is_dynamic": True,
            }
        )

    for c in candidates:
        if c["difficulty"] == difficulty and c["question_text"].lower().strip() not in asked_lower:
            return c
    for c in candidates:
        if c["question_text"].lower().strip() not in asked_lower:
            c["difficulty"] = difficulty
            return c
    return None
