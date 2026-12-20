import json
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import (
    Answer,
    Evaluation,
    Interview,
    InterviewReport,
    Question,
    Recommendation,
    Resume,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)

QUESTION_BANK = [
    # ---------- PYTHON ----------
    {
        "category": "Python",
        "topic": "Data Types",
        "difficulty": "easy",
        "question_text": "What is the difference between a list and a tuple in Python?",
        "reference_concepts": ["mutable", "immutable", "syntax", "performance", "memory"],
        "sample_answer": "A list is mutable (elements can be modified, added, or removed) and uses square brackets [], whereas a tuple is immutable (cannot be changed after creation) and uses parentheses (). Tuples are slightly faster, use less memory, and can be used as dictionary keys because they are hashable.",
    },
    {
        "category": "Python",
        "topic": "Basics",
        "difficulty": "easy",
        "question_text": "What is Python and why is it widely used for AI and backend development?",
        "reference_concepts": ["interpreted", "dynamically typed", "readable", "libraries", "ecosystem"],
        "sample_answer": "Python is a high-level, interpreted, dynamically typed programming language known for clean, readable syntax. It is widely used for AI and backends because of its huge library ecosystem (like NumPy, PyTorch, FastAPI, Django) and rapid development speed.",
    },
    {
        "category": "Python",
        "topic": "Functions",
        "difficulty": "medium",
        "question_text": "Explain Python decorators and give a practical use case.",
        "reference_concepts": ["higher-order", "wrapper", "function", "logging", "authentication"],
        "sample_answer": "A decorator is a higher-order function that takes another function as input, adds extra behavior via an inner wrapper function, and returns it using the @decorator syntax. Common use cases include logging, timing execution, caching, and checking authentication in FastAPI/Flask routes.",
    },
    {
        "category": "Python",
        "topic": "Memory & Iterators",
        "difficulty": "medium",
        "question_text": "How do generators differ from regular functions returning a list in Python?",
        "reference_concepts": ["yield", "lazy evaluation", "memory", "iterator", "stream"],
        "sample_answer": "A generator uses the yield keyword to produce items one at a time on demand (lazy evaluation), maintaining its execution state between calls. Unlike returning a full list, generators use very little memory, making them ideal for large files or data streams.",
    },
    {
        "category": "Python",
        "topic": "Internals",
        "difficulty": "hard",
        "question_text": "Explain the Global Interpreter Lock (GIL) in CPython and how you would handle CPU-bound vs I/O-bound concurrency.",
        "reference_concepts": ["gil", "thread", "cpu-bound", "multiprocessing", "asyncio"],
        "sample_answer": "The GIL is a mutex in CPython that allows only one native thread to execute Python bytecode at a time to protect memory management. For I/O-bound tasks (APIs, DB calls), threading or asyncio works well because the GIL is released during I/O. For CPU-bound tasks, use multiprocessing or C-extensions to achieve true parallelism.",
    },
    {
        "category": "Python",
        "topic": "Decorators Internals",
        "difficulty": "hard",
        "question_text": "How do decorators work internally in Python, including closures and functools.wraps?",
        "reference_concepts": ["closure", "first-class", "metadata", "functools.wraps", "callable"],
        "sample_answer": "Because functions are first-class objects, @dec above def f passes f into dec(f) at definition time and binds the name f to the returned wrapper. The wrapper forms a closure capturing the original function reference. Using @functools.wraps preserves the original function's __name__, __doc__, and signature metadata.",
    },

    # ---------- DBMS ----------
    {
        "category": "DBMS",
        "topic": "Normalization",
        "difficulty": "easy",
        "question_text": "What is normalization in DBMS and why is it important?",
        "reference_concepts": ["redundancy", "anomalies", "1nf", "2nf", "3nf"],
        "sample_answer": "Normalization is the process of organizing database tables into normal forms (1NF, 2NF, 3NF, BCNF) to minimize data redundancy and prevent insertion, update, and deletion anomalies while improving data integrity.",
    },
    {
        "category": "DBMS",
        "topic": "Keys",
        "difficulty": "easy",
        "question_text": "What is the difference between a primary key and a foreign key?",
        "reference_concepts": ["unique", "not null", "relationship", "reference", "integrity"],
        "sample_answer": "A primary key uniquely identifies each row in a table and cannot contain NULL values. A foreign key is a column in one table that references the primary key of another table, enforcing referential integrity between related tables.",
    },
    {
        "category": "DBMS",
        "topic": "Transactions",
        "difficulty": "medium",
        "question_text": "Explain the ACID properties of database transactions with a brief example.",
        "reference_concepts": ["atomicity", "consistency", "isolation", "durability", "rollback"],
        "sample_answer": "ACID stands for Atomicity (all-or-nothing execution), Consistency (database moves from one valid state to another), Isolation (concurrent transactions don't interfere), and Durability (committed changes survive crashes). For example, in a bank transfer, debiting one account and crediting another must both succeed or both roll back.",
    },
    {
        "category": "DBMS",
        "topic": "Indexing",
        "difficulty": "medium",
        "question_text": "How does database indexing improve query performance, and what are its tradeoffs?",
        "reference_concepts": ["b-tree", "lookup", "write overhead", "storage", "select"],
        "sample_answer": "An index (commonly a B-Tree) creates a sorted lookup structure so the database can locate rows in O(log n) instead of scanning the entire table. The tradeoff is extra disk storage and slower INSERT/UPDATE/DELETE operations because indexes must also be updated.",
    },
    {
        "category": "DBMS",
        "topic": "Concurrency",
        "difficulty": "hard",
        "question_text": "Explain database isolation levels and anomalies like dirty reads, non-repeatable reads, and phantom reads.",
        "reference_concepts": ["dirty read", "phantom", "repeatable read", "serializable", "lock"],
        "sample_answer": "SQL defines four isolation levels: Read Uncommitted (allows dirty reads), Read Committed (prevents dirty reads but allows non-repeatable reads), Repeatable Read (prevents non-repeatable reads but may allow phantoms depending on engine), and Serializable (prevents all anomalies via strict locking or MVCC, at lower concurrency).",
    },

    # ---------- SQL ----------
    {
        "category": "SQL",
        "topic": "Joins",
        "difficulty": "easy",
        "question_text": "Explain the difference between INNER JOIN and LEFT JOIN in SQL.",
        "reference_concepts": ["matching", "null", "left table", "rows", "join"],
        "sample_answer": "INNER JOIN returns only the rows where there is a match in both tables. LEFT JOIN returns all rows from the left table along with matching rows from the right table; if no match exists, NULL values are returned for the right table's columns.",
    },
    {
        "category": "SQL",
        "topic": "Filtering",
        "difficulty": "easy",
        "question_text": "What is the difference between the WHERE clause and the HAVING clause in SQL?",
        "reference_concepts": ["group by", "aggregate", "before", "after", "filter"],
        "sample_answer": "WHERE filters individual rows before grouping takes place and cannot directly use aggregate functions like SUM or COUNT. HAVING filters grouped rows after GROUP BY and is used with aggregate conditions like HAVING COUNT(*) > 5.",
    },
    {
        "category": "SQL",
        "topic": "Subqueries & CTE",
        "difficulty": "medium",
        "question_text": "How would you find the second highest salary from an Employees table in SQL?",
        "reference_concepts": ["distinct", "order by", "limit", "subquery", "max"],
        "sample_answer": "You can use: SELECT MAX(salary) FROM employees WHERE salary < (SELECT MAX(salary) FROM employees); or use SELECT DISTINCT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1. Using DENSE_RANK() also handles duplicate top salaries cleanly.",
    },
    {
        "category": "SQL",
        "topic": "Window Functions",
        "difficulty": "hard",
        "question_text": "Compare ROW_NUMBER(), RANK(), and DENSE_RANK() in SQL window functions and when you would use each.",
        "reference_concepts": ["tie", "gap", "partition by", "order by", "ranking"],
        "sample_answer": "ROW_NUMBER() assigns unique sequential numbers with no ties. RANK() assigns the same rank to tied values but leaves gaps (1, 1, 3). DENSE_RANK() assigns the same rank to ties without gaps (1, 1, 2). Use DENSE_RANK() for queries like 'top 3 distinct scores per department' with PARTITION BY.",
    },

    # ---------- OOP ----------
    {
        "category": "OOP",
        "topic": "Pillars",
        "difficulty": "easy",
        "question_text": "What is polymorphism in OOP? Explain with a simple example.",
        "reference_concepts": ["many forms", "overriding", "overloading", "interface", "same method"],
        "sample_answer": "Polymorphism means 'many forms'—a single interface or method name can behave differently depending on the object type. For example, a speak() method on a base Animal class can be overridden in Dog and Cat classes to print different sounds at runtime (method overriding).",
    },
    {
        "category": "OOP",
        "topic": "Encapsulation",
        "difficulty": "easy",
        "question_text": "Explain encapsulation and abstraction, and how they differ.",
        "reference_concepts": ["hiding", "bundling", "data", "implementation", "interface"],
        "sample_answer": "Encapsulation bundles data and methods together in a class and restricts direct access (e.g., private fields with getters/setters). Abstraction hides complex internal implementation details and exposes only essential features to the user (e.g., abstract classes or interfaces).",
    },
    {
        "category": "OOP",
        "topic": "Design Principles",
        "difficulty": "medium",
        "question_text": "What is the difference between composition and inheritance? When should you prefer composition?",
        "reference_concepts": ["is-a", "has-a", "coupling", "flexible", "reuse"],
        "sample_answer": "Inheritance models an 'is-a' relationship and tightly couples subclasses to parents. Composition models a 'has-a' relationship by combining smaller objects. Prefer composition when you want loose coupling, runtime flexibility, and to avoid deep fragile inheritance hierarchies.",
    },
    {
        "category": "OOP",
        "topic": "SOLID",
        "difficulty": "hard",
        "question_text": "Explain the SOLID principles briefly and describe how Dependency Inversion helps in testable backend systems.",
        "reference_concepts": ["single responsibility", "open-closed", "liskov", "interface segregation", "dependency inversion"],
        "sample_answer": "SOLID comprises Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, and Dependency Inversion. Dependency Inversion states high-level modules should depend on abstractions rather than concrete implementations, allowing you to inject mock databases or services during unit testing.",
    },

    # ---------- DSA ----------
    {
        "category": "DSA",
        "topic": "Complexity",
        "difficulty": "easy",
        "question_text": "What is the difference between an array and a linked list in terms of memory and time complexity?",
        "reference_concepts": ["contiguous", "pointer", "o(1)", "o(n)", "insertion"],
        "sample_answer": "Arrays store elements in contiguous memory, giving O(1) random access by index but O(n) insertion/deletion in the middle. Linked lists store nodes connected by pointers, giving O(1) insertion/deletion when you have the node reference, but O(n) access/search time.",
    },
    {
        "category": "DSA",
        "topic": "Hash Maps",
        "difficulty": "medium",
        "question_text": "How does a hash map achieve O(1) average lookup, and how are collisions handled?",
        "reference_concepts": ["hash function", "bucket", "chaining", "open addressing", "load factor"],
        "sample_answer": "A hash function maps each key to an array bucket index, enabling O(1) average lookup. Collisions happen when two keys map to the same index and are resolved using separate chaining (linked list/tree per bucket) or open addressing (probing). Resizing when load factor grows keeps operations fast.",
    },
    {
        "category": "DSA",
        "topic": "Graphs & Trees",
        "difficulty": "hard",
        "question_text": "Compare BFS and DFS, and explain how you would detect a cycle in a directed graph.",
        "reference_concepts": ["queue", "stack", "recursion", "visited", "shortest path"],
        "sample_answer": "BFS uses a queue to explore level by level and finds the shortest path in unweighted graphs. DFS uses a stack/recursion to go deep first. To detect a cycle in a directed graph, run DFS tracking three states (unvisited, visiting/in-stack, visited); encountering a 'visiting' node indicates a cycle. Kahn's topological sort algorithm also works.",
    },

    # ---------- WEB ----------
    {
        "category": "Web",
        "topic": "REST & Auth",
        "difficulty": "easy",
        "question_text": "What is a REST API and what are the most common HTTP methods used in CRUD operations?",
        "reference_concepts": ["get", "post", "put", "delete", "stateless"],
        "sample_answer": "REST is a stateless architectural style where resources are exposed via URLs and manipulated using HTTP verbs: GET (read), POST (create), PUT/PATCH (update), and DELETE (remove), returning standard status codes like 200, 201, 400, 401, and 404.",
    },
    {
        "category": "Web",
        "topic": "Security",
        "difficulty": "medium",
        "question_text": "How does JWT authentication work, and where should tokens be handled safely?",
        "reference_concepts": ["header", "payload", "signature", "stateless", "expiration"],
        "sample_answer": "A JWT has three Base64-encoded parts: header, payload (claims like user ID and role), and a cryptographic signature. After login, the server signs and issues the JWT; the client sends it in the Authorization header. Always use short expiry, HTTPS, and avoid storing sensitive data in the payload since it is encoded, not encrypted.",
    },

    # ---------- HR ----------
    {
        "category": "HR",
        "topic": "Introduction",
        "difficulty": "easy",
        "question_text": "Tell me about yourself and why you are interested in a software engineering role.",
        "reference_concepts": ["education", "skills", "project", "goal", "interest"],
        "sample_answer": "Structure it as Present–Past–Future: mention your current branch/year and core tech stack, highlight one or two impactful projects or internships, and connect your strengths to why you want to grow with the company.",
    },
    {
        "category": "HR",
        "topic": "Self-Awareness",
        "difficulty": "easy",
        "question_text": "What are your greatest strength and one area you are actively improving?",
        "reference_concepts": ["strength", "example", "weakness", "improving", "action"],
        "sample_answer": "Name one genuine strength backed by a short real example (e.g., debugging systematically). For the weakness, pick a real non-critical skill gap (like rushing design docs) and describe the concrete habit you are building to improve it.",
    },
    {
        "category": "HR",
        "topic": "Teamwork",
        "difficulty": "medium",
        "question_text": "Tell me about a time you faced a conflict or disagreement in a team project. How did you handle it?",
        "reference_concepts": ["situation", "listening", "compromise", "communication", "result"],
        "sample_answer": "Use the STAR method: describe the disagreement objectively, listen to your teammate's reasoning, propose a data- or prototype-based compromise, and end with the positive project outcome and what you learned about teamwork.",
    },
    {
        "category": "HR",
        "topic": "Pressure & Failure",
        "difficulty": "medium",
        "question_text": "Describe a challenging deadline or failure you experienced during college and what you learned from it.",
        "reference_concepts": ["challenge", "ownership", "action", "learned", "result"],
        "sample_answer": "Take ownership without blaming others. Explain what went wrong, the concrete recovery steps you took (prioritizing scope, asking for help early, testing incrementally), and how that lesson improved your future work.",
    },
    {
        "category": "HR",
        "topic": "Leadership & Ethics",
        "difficulty": "hard",
        "question_text": "Imagine your team discovers a serious bug right before a major client or placement demo. How do you decide what to do?",
        "reference_concepts": ["impact", "transparency", "prioritize", "fix", "communicate"],
        "sample_answer": "Assess severity and user impact immediately, communicate transparently with stakeholders rather than hiding the issue, apply a safe targeted fix or temporary feature flag if time is short, document the root cause, and add a regression test afterward.",
    },

    # ---------- PROJECTS ----------
    {
        "category": "Projects",
        "topic": "Final Year Project",
        "difficulty": "easy",
        "question_text": "Explain your favorite academic or final-year project from start to finish.",
        "reference_concepts": ["problem", "tech stack", "architecture", "role", "outcome"],
        "sample_answer": "Start with the real-world problem and target users, outline the architecture and tools used, clearly state your personal contribution, and finish with results, testing, or future improvements.",
    },
    {
        "category": "Projects",
        "topic": "Challenges",
        "difficulty": "medium",
        "question_text": "What was the hardest bug or technical challenge you faced in your project, and how did you debug it?",
        "reference_concepts": ["challenge", "root cause", "debugging", "fix", "learned"],
        "sample_answer": "Explain the symptom, how you isolated the root cause using logs/breakpoints/tests, the fix you applied, and what preventive practice you adopted afterward.",
    },
]

BASE_SKILLS = [
    ("Python", "Programming"),
    ("Java", "Programming"),
    ("C++", "Programming"),
    ("JavaScript", "Programming"),
    ("SQL", "Database"),
    ("MySQL", "Database"),
    ("DBMS", "Core CS"),
    ("OOP", "Core CS"),
    ("DSA", "Core CS"),
    ("React", "Web"),
    ("FastAPI", "Web"),
    ("Node.js", "Web"),
    ("Machine Learning", "AI/ML"),
    ("NLP", "AI/ML"),
    ("Git", "Tools"),
    ("Communication", "Soft Skill"),
]


def seed_database(db: Session) -> None:
    # 1. Seed skills
    existing_skills = {s.skill_name: s for s in db.query(Skill).all()}
    for name, cat in BASE_SKILLS:
        if name not in existing_skills:
            sk = Skill(skill_name=name, category=cat)
            db.add(sk)
            existing_skills[name] = sk
    db.commit()

    # 2. Seed question bank
    existing_q_texts = {q.question_text for q in db.query(Question).all()}
    for item in QUESTION_BANK:
        if item["question_text"] not in existing_q_texts:
            db.add(
                Question(
                    category=item["category"],
                    topic=item["topic"],
                    difficulty=item["difficulty"],
                    question_text=item["question_text"],
                    reference_concepts=json.dumps(item["reference_concepts"]),
                    sample_answer=item["sample_answer"],
                    is_dynamic=False,
                )
            )
    db.commit()

    # 3. Seed demo users only if empty
    if db.query(User).count() > 0:
        return

    all_skills = {s.skill_name: s for s in db.query(Skill).all()}
    all_questions = {q.topic: q for q in db.query(Question).all()}
    q_list = db.query(Question).all()

    # Placement Officer
    officer = User(
        name="Dr. Ramesh Nair",
        email="officer@college.edu",
        password_hash=hash_password("officer123"),
        role="officer",
    )
    db.add(officer)
    db.flush()

    # Demo students with varied performance profiles
    demo_students = [
        {
            "name": "Arjun Reddy",
            "email": "arjun@college.edu",
            "roll": "22CSE041",
            "branch": "CSE",
            "cgpa": 8.4,
            "year": 2027,
            "role_target": "Full Stack & AI Engineer",
            "skills": [("Python", 85), ("FastAPI", 78), ("React", 80), ("SQL", 72), ("DBMS", 68), ("OOP", 76)],
            "projects": [
                {"title": "AI Mock Interview Platform", "description": "Built an adaptive interview platform using FastAPI, React, NLP rubric evaluation, and voice STT.", "technologies": ["Python", "FastAPI", "React", "SQL"]},
                {"title": "Smart Attendance Tracker", "description": "Automated college attendance analytics dashboard using Python and MySQL.", "technologies": ["Python", "MySQL"]},
            ],
            "interviews": [
                ("technical", "text", 62.0, {"Python": 7.0, "DBMS": 5.5, "SQL": 6.0}, 18, (6.0, 6.6, 5.8, 6.4)),
                ("mixed", "text", 73.5, {"Python": 7.9, "OOP": 7.2, "HR": 7.5}, 10, (7.4, 7.6, 6.9, 7.5)),
                ("mixed", "voice", 81.2, {"Python": 8.6, "SQL": 7.6, "Projects": 8.4, "HR": 7.9}, 3, (8.2, 8.3, 7.8, 8.1)),
            ],
        },
        {
            "name": "Priya Sharma",
            "email": "priya@college.edu",
            "roll": "22CSE018",
            "branch": "CSE",
            "cgpa": 9.1,
            "year": 2027,
            "role_target": "Backend Software Engineer",
            "skills": [("Java", 90), ("SQL", 86), ("DBMS", 88), ("DSA", 85), ("OOP", 90), ("Git", 80)],
            "projects": [
                {"title": "Distributed Expense Splitter", "description": "RESTful backend handling multi-user balances and transaction consistency.", "technologies": ["Java", "SQL", "DBMS"]},
            ],
            "interviews": [
                ("technical", "text", 84.0, {"DBMS": 8.5, "SQL": 8.4, "OOP": 8.3}, 12, (8.5, 8.4, 8.1, 8.5)),
                ("mixed", "voice", 88.5, {"DSA": 8.8, "DBMS": 9.0, "HR": 8.7}, 4, (8.9, 8.8, 8.6, 9.0)),
            ],
        },
        {
            "name": "Rohan Kulkarni",
            "email": "rohan@college.edu",
            "roll": "22IT027",
            "branch": "IT",
            "cgpa": 7.1,
            "year": 2027,
            "role_target": "Python Developer",
            "skills": [("Python", 60), ("SQL", 48), ("HTML", 65), ("Git", 55)],
            "projects": [
                {"title": "College Notice Board App", "description": "Web portal for department circulars and notifications.", "technologies": ["Python", "SQL"]},
            ],
            "interviews": [
                ("technical", "text", 48.0, {"Python": 5.5, "DBMS": 4.2, "SQL": 4.6}, 14, (4.5, 5.2, 4.4, 5.4)),
                ("mixed", "text", 54.5, {"Python": 6.0, "OOP": 5.0, "HR": 5.6}, 5, (5.2, 5.8, 4.9, 6.0)),
            ],
        },
        {
            "name": "Sneha Patel",
            "email": "sneha@college.edu",
            "roll": "22CSE063",
            "branch": "CSE",
            "cgpa": 8.7,
            "year": 2027,
            "role_target": "ML / Data Engineer",
            "skills": [("Python", 88), ("Machine Learning", 82), ("NLP", 78), ("SQL", 74), ("DSA", 72)],
            "projects": [
                {"title": "Resume Skill Extractor", "description": "NLP pipeline parsing PDF resumes and matching them to job descriptions.", "technologies": ["Python", "NLP", "SQL"]},
            ],
            "interviews": [
                ("technical", "text", 76.0, {"Python": 8.4, "SQL": 7.1, "DBMS": 7.0}, 9, (7.7, 7.6, 7.2, 7.9)),
                ("hr", "voice", 79.0, {"HR": 8.0, "Projects": 7.8}, 2, (7.8, 8.1, 7.6, 8.2)),
            ],
        },
        {
            "name": "Karthik Verma",
            "email": "karthik@college.edu",
            "roll": "22ECE012",
            "branch": "ECE",
            "cgpa": 7.4,
            "year": 2027,
            "role_target": "Software Trainee",
            "skills": [("Python", 58), ("C++", 62), ("OOP", 55), ("DBMS", 45)],
            "projects": [
                {"title": "IoT Weather Monitor", "description": "Sensor data collection and dashboard reporting.", "technologies": ["Python", "C++"]},
            ],
            "interviews": [
                ("technical", "text", 51.0, {"OOP": 5.4, "DBMS": 4.4, "SQL": 4.9}, 11, (4.8, 5.5, 4.8, 5.6)),
            ],
        },
        {
            "name": "Ananya Iyer",
            "email": "ananya@college.edu",
            "roll": "22IT009",
            "branch": "IT",
            "cgpa": 8.2,
            "year": 2027,
            "role_target": "Frontend Engineer",
            "skills": [("JavaScript", 84), ("React", 86), ("SQL", 64), ("OOP", 70), ("Communication", 88)],
            "projects": [
                {"title": "Campus Placement UI", "description": "Responsive dashboard for placement preparation tracking.", "technologies": ["JavaScript", "React"]},
            ],
            "interviews": [
                ("mixed", "voice", 72.0, {"OOP": 6.8, "SQL": 6.2, "HR": 8.2, "Web": 7.8}, 7, (7.0, 7.5, 6.9, 8.0)),
            ],
        },
    ]

    now = datetime.now(timezone.utc)
    for st in demo_students:
        user = User(
            name=st["name"],
            email=st["email"],
            password_hash=hash_password("student123"),
            role="student",
        )
        db.add(user)
        db.flush()

        db.add(
            StudentProfile(
                user_id=user.user_id,
                roll_number=st["roll"],
                branch=st["branch"],
                cgpa=st["cgpa"],
                graduation_year=st["year"],
                target_role=st["role_target"],
                bio=f"Final-year {st['branch']} student preparing for {st['role_target']} roles.",
                certifications_text=json.dumps(["Python Programming Certificate", "SQL Foundations"]),
            )
        )

        # Resume snapshot
        skill_names = [s[0] for s in st["skills"]]
        db.add(
            Resume(
                user_id=user.user_id,
                filename=f"{st['name'].lower().replace(' ', '_')}_resume.pdf",
                file_path="seeded_demo",
                extracted_text=f"{st['name']} - {st['branch']} ({st['cgpa']} CGPA). Skills: {', '.join(skill_names)}.",
                extracted_name=st["name"],
                extracted_education=json.dumps([f"B.Tech {st['branch']}, Class of {st['year']} — CGPA {st['cgpa']}"]),
                extracted_skills=json.dumps(skill_names),
                extracted_languages=json.dumps([s for s in skill_names if s in ("Python", "Java", "C++", "JavaScript", "SQL")]),
                extracted_projects=json.dumps(st["projects"]),
                extracted_internships=json.dumps(["Summer Software Engineering Intern — Campus Tech Lab"]),
                extracted_certifications=json.dumps(["SQL Foundations", "Git & GitHub Essentials"]),
                summary=f"Identified {len(skill_names)} skills and {len(st['projects'])} project(s).",
            )
        )

        # Student skills
        for sk_name, prof in st["skills"]:
            if sk_name in all_skills:
                db.add(
                    StudentSkill(
                        user_id=user.user_id,
                        skill_id=all_skills[sk_name].skill_id,
                        proficiency=prof,
                        source="resume",
                    )
                )

        # Seeded interviews
        for idx, (itype, mode, total_score, subj_scores, days_ago, (c_avg, r_avg, comp_avg, cl_avg)) in enumerate(st["interviews"]):
            started = now - timedelta(days=days_ago, minutes=20)
            completed = now - timedelta(days=days_ago)
            interview = Interview(
                user_id=user.user_id,
                interview_type=itype,
                mode=mode,
                status="completed",
                total_questions=len(subj_scores),
                focus_topics=json.dumps(list(subj_scores.keys())),
                current_difficulty="hard" if total_score >= 80 else ("medium" if total_score >= 60 else "easy"),
                use_resume=True,
                audio_consent=(mode == "voice"),
                ai_provider="hybrid_local",
                overall_score=total_score,
                started_at=started,
                completed_at=completed,
            )
            db.add(interview)
            db.flush()

            tech_vals = [v for k, v in subj_scores.items() if k not in ("HR",)]
            hr_vals = [v for k, v in subj_scores.items() if k == "HR"]
            strengths = [f"Strong grasp of {k} ({v:.1f}/10)" for k, v in subj_scores.items() if v >= 7.0]
            weaknesses = [f"Needs deeper practice in {k} ({v:.1f}/10)" for k, v in subj_scores.items() if v < 6.5]

            # Add sample Q&A records for each subject in the report
            for seq, (subj, score10) in enumerate(subj_scores.items(), start=1):
                matched_q = next((q for q in q_list if q.category.lower() == subj.lower()), q_list[seq % len(q_list)])
                ans = Answer(
                    interview_id=interview.interview_id,
                    question_id=matched_q.question_id,
                    sequence_no=seq,
                    difficulty_asked="medium" if score10 >= 6.5 else "easy",
                    next_difficulty="hard" if score10 >= 7.5 else ("medium" if score10 >= 5.0 else "easy"),
                    adaptation_reason=f"Score {score10:.1f}/10 → Adaptive difficulty adjusted accordingly.",
                    answer_text=f"Sample response demonstrating {subj} concepts with practical reasoning.",
                    transcript_source="browser_stt" if mode == "voice" else "typed",
                    answered_at=completed,
                )
                db.add(ans)
                db.flush()
                db.add(
                    Evaluation(
                        answer_id=ans.answer_id,
                        correctness=round(min(10.0, score10 + 0.1), 1),
                        relevance=round(min(10.0, score10 + 0.3), 1),
                        completeness=round(max(1.0, score10 - 0.3), 1),
                        clarity=round(min(10.0, score10 + 0.2), 1),
                        weighted_score=round(score10, 1),
                        feedback=f"Evaluated {subj} answer clearly against core placement rubric criteria.",
                        missing_concepts=json.dumps([] if score10 >= 7.5 else ["edge cases", "real-world example"]),
                        improved_answer=matched_q.sample_answer,
                        mistake_explanation="No major technical errors identified." if score10 >= 7.5 else "Expand with deeper examples and trade-offs.",
                        communication_note="Voice transcript evaluated on content only." if mode == "voice" else "Clear written structure.",
                        evaluator_source="hybrid_rubric",
                    )
                )

            db.add(
                InterviewReport(
                    interview_id=interview.interview_id,
                    total_score=total_score,
                    technical_score=round(sum(tech_vals) / len(tech_vals) * 10, 1) if tech_vals else None,
                    hr_score=round(sum(hr_vals) / len(hr_vals) * 10, 1) if hr_vals else None,
                    correctness_avg=c_avg,
                    relevance_avg=r_avg,
                    completeness_avg=comp_avg,
                    clarity_avg=cl_avg,
                    strengths=json.dumps(strengths or ["Completed structured interview session"]),
                    weaknesses=json.dumps(weaknesses or ["Continue practicing hard-level follow-up questions"]),
                    subject_scores=json.dumps(subj_scores),
                    summary=f"Overall readiness score {total_score:.1f}/100 across {len(subj_scores)} evaluated topics.",
                    generated_at=completed,
                )
            )

        # Recommendations for weakest areas
        weak_skills = sorted(st["skills"], key=lambda x: x[1])[:2]
        for sk_name, prof in weak_skills:
            db.add(
                Recommendation(
                    user_id=user.user_id,
                    recommended_topic=sk_name,
                    reason=f"Current proficiency ({prof}%) indicates room to strengthen {sk_name} fundamentals before placement drives.",
                    priority="high" if prof < 60 else "medium",
                )
            )

    db.commit()
