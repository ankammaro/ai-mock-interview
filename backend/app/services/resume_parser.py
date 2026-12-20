import re
from pathlib import Path
from typing import Dict, List, Tuple

SKILL_TAXONOMY: Dict[str, Tuple[str, List[str]]] = {
    "Python": ("Programming", [r"\bpython\b", r"\bpy\b"]),
    "Java": ("Programming", [r"\bjava\b(?!script)"]),
    "C++": ("Programming", [r"\bc\+\+\b", r"\bcpp\b"]),
    "C": ("Programming", [r"\bc programming\b", r"\bc language\b", r"(?<![a-zA-Z+#])c(?=[,/|\s])"]),
    "JavaScript": ("Programming", [r"\bjavascript\b", r"\bjs\b", r"\bes6\b"]),
    "TypeScript": ("Programming", [r"\btypescript\b", r"\bts\b"]),
    "SQL": ("Database", [r"\bsql\b", r"\bqueries\b"]),
    "MySQL": ("Database", [r"\bmysql\b"]),
    "PostgreSQL": ("Database", [r"\bpostgresql\b", r"\bpostgres\b"]),
    "MongoDB": ("Database", [r"\bmongodb\b", r"\bmongo\b"]),
    "SQLite": ("Database", [r"\bsqlite\b"]),
    "DBMS": ("Core CS", [r"\bdbms\b", r"\bdatabase management\b", r"\bnormalization\b"]),
    "OOP": ("Core CS", [r"\boop\b", r"\boops\b", r"\bobject[- ]oriented\b"]),
    "DSA": ("Core CS", [r"\bdsa\b", r"\bdata structures\b", r"\balgorithms\b"]),
    "Operating Systems": ("Core CS", [r"\boperating systems?\b", r"\bos concepts\b", r"\bmultithreading\b"]),
    "Computer Networks": ("Core CS", [r"\bcomputer networks?\b", r"\btcp/ip\b", r"\bhttp\b"]),
    "React": ("Web", [r"\breact(?:\.js|js)?\b"]),
    "Next.js": ("Web", [r"\bnext(?:\.js|js)?\b"]),
    "Node.js": ("Web", [r"\bnode(?:\.js|js)?\b"]),
    "Express": ("Web", [r"\bexpress(?:\.js|js)?\b"]),
    "FastAPI": ("Web", [r"\bfastapi\b"]),
    "Django": ("Web", [r"\bdjango\b"]),
    "Flask": ("Web", [r"\bflask\b"]),
    "Spring Boot": ("Web", [r"\bspring boot\b", r"\bspring\b"]),
    "HTML": ("Web", [r"\bhtml5?\b"]),
    "CSS": ("Web", [r"\bcss3?\b"]),
    "Tailwind CSS": ("Web", [r"\btailwind\b"]),
    "REST API": ("Web", [r"\brest(?:ful)? apis?\b"]),
    "Git": ("Tools", [r"\bgit\b", r"\bgithub\b"]),
    "Docker": ("Tools", [r"\bdocker\b"]),
    "AWS": ("Cloud", [r"\baws\b", r"\bamazon web services\b"]),
    "Azure": ("Cloud", [r"\bazure\b"]),
    "Machine Learning": ("AI/ML", [r"\bmachine learning\b", r"\bml\b", r"\bscikit-learn\b", r"\bsklearn\b"]),
    "Deep Learning": ("AI/ML", [r"\bdeep learning\b", r"\btensorflow\b", r"\bpytorch\b", r"\bkeras\b"]),
    "NLP": ("AI/ML", [r"\bnlp\b", r"\bnatural language processing\b", r"\btransformers?\b", r"\bbert\b", r"\bllm\b"]),
    "Pandas": ("AI/ML", [r"\bpandas\b"]),
    "NumPy": ("AI/ML", [r"\bnumpy\b"]),
    "Power BI": ("Data", [r"\bpower bi\b"]),
    "Communication": ("Soft Skill", [r"\bcommunication\b", r"\bpresentation\b"]),
    "Leadership": ("Soft Skill", [r"\bleadership\b", r"\bteam lead\b"]),
}

PROGRAMMING_LANGUAGES = {"Python", "Java", "C++", "C", "JavaScript", "TypeScript", "SQL"}

SECTION_HEADERS = {
    "education": ["education", "academic background", "academics", "qualification"],
    "skills": ["skills", "technical skills", "core competencies", "technologies"],
    "projects": ["projects", "academic projects", "personal projects", "key projects"],
    "internships": ["internships", "internship", "experience", "work experience"],
    "certifications": ["certifications", "certificates", "achievements", "courses"],
}


def extract_text_from_file(file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        import fitz  # PyMuPDF

        doc = fitz.open(str(file_path))
        pages = [page.get_text("text") for page in doc]
        doc.close()
        return "\n".join(pages).strip()

    if ext == ".docx":
        from docx import Document

        doc = Document(str(file_path))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts).strip()

    if ext in (".txt", ".md"):
        return file_path.read_text(encoding="utf-8", errors="ignore").strip()

    raise ValueError(f"Unsupported file format: {ext}. Please upload PDF or DOCX.")


def _split_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        clean = re.sub(r"[:\-–|]+$", "", line).strip().lower()
        matched_section = None
        if len(clean) <= 35:
            for sec, aliases in SECTION_HEADERS.items():
                if clean in aliases:
                    matched_section = sec
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)

    return sections


def _extract_name(lines: List[str]) -> str:
    for line in lines[:5]:
        if any(tok in line.lower() for tok in ["@", "http", "linkedin", "github", "phone", "resume", "curriculum"]):
            continue
        cleaned = re.sub(r"[^A-Za-z\s.]", "", line).strip()
        words = cleaned.split()
        if 1 <= len(words) <= 4 and len(cleaned) >= 3:
            return cleaned.title()
    return ""


def _extract_skills(text: str) -> List[Dict[str, str]]:
    lower_text = text.lower()
    found: List[Dict[str, str]] = []
    seen = set()

    for skill_name, (category, patterns) in SKILL_TAXONOMY.items():
        for pattern in patterns:
            if re.search(pattern, lower_text, flags=re.IGNORECASE):
                if skill_name not in seen:
                    seen.add(skill_name)
                    found.append({"name": skill_name, "category": category})
                break

    return found


def _extract_projects(project_lines: List[str], all_skills: List[str]) -> List[Dict[str, object]]:
    projects: List[Dict[str, object]] = []
    current_title = ""
    current_desc: List[str] = []

    def flush():
        if current_title:
            desc_text = " ".join(current_desc).strip()
            combined = f"{current_title} {desc_text}".lower()
            techs = [s for s in all_skills if s.lower() in combined]
            projects.append(
                {
                    "title": current_title[:120],
                    "description": desc_text[:350] or "Technical project extracted from resume.",
                    "technologies": techs[:6],
                }
            )

    bullet_re = re.compile(r"^[\-•*▪◦]\s*")
    for line in project_lines:
        is_bullet = bool(bullet_re.match(line))
        clean = bullet_re.sub("", line).strip()
        looks_like_title = (
            not is_bullet
            and len(clean) <= 95
            and (
                "|" in clean
                or "—" in clean
                or " - " in clean
                or (len(clean.split()) <= 10 and not clean.endswith("."))
            )
        )
        if looks_like_title:
            if current_title:
                flush()
            current_title = clean.split("|")[0].strip()
            current_desc = [clean.split("|", 1)[1].strip()] if "|" in clean else []
        elif current_title:
            current_desc.append(clean)
        else:
            current_title = clean[:80]

    flush()
    return projects[:6]


def parse_resume(file_path: Path) -> Dict[str, object]:
    raw_text = extract_text_from_file(file_path)
    sections = _split_sections(raw_text)

    extracted_name = _extract_name(sections.get("header", []))
    skills_info = _extract_skills(raw_text)
    skill_names = [s["name"] for s in skills_info]
    languages = [s["name"] for s in skills_info if s["name"] in PROGRAMMING_LANGUAGES]

    education = [line[:200] for line in sections.get("education", [])[:6]]
    internships = [re.sub(r"^[\-•*▪◦]\s*", "", line)[:220] for line in sections.get("internships", [])[:8]]
    certifications = [re.sub(r"^[\-•*▪◦]\s*", "", line)[:180] for line in sections.get("certifications", [])[:8]]
    projects = _extract_projects(sections.get("projects", []), skill_names)

    summary_parts = []
    if skill_names:
        summary_parts.append(f"Identified {len(skill_names)} skills including {', '.join(skill_names[:6])}.")
    if projects:
        summary_parts.append(f"Found {len(projects)} project(s): {', '.join(p['title'] for p in projects[:3])}.")
    if internships:
        summary_parts.append(f"Extracted {len(internships)} experience/internship entry(ies).")
    if not summary_parts:
        summary_parts.append("Resume text extracted successfully. Add clear section headings for richer skill mapping.")

    return {
        "extracted_text": raw_text,
        "extracted_name": extracted_name,
        "skills": skills_info,
        "skill_names": skill_names,
        "languages": languages,
        "education": education,
        "projects": projects,
        "internships": internships,
        "certifications": certifications,
        "summary": " ".join(summary_parts),
    }
