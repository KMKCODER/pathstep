# PathStep - UML and Architecture

PathStep is a layered Django app: the browser talks to views, views call rule and RAG services, and those services read SQLite, curated JSON, and an optional Chroma corpus.

## System context

```mermaid
flowchart TB
    student["Grade 12 student"]
    guardian["Guardian"]
    counselor["Teacher / counselor"]
    ops["Ops / CI"]

    subgraph pathstep["PathStep"]
        app["Web UI + Django API"]
    end

    careers["zambian_careers.json"]
    unis["zambian_universities.json"]
    docs["Guidance corpus<br/>data/documents"]
    tesseract["Tesseract / pypdf"]
    openai["OpenAI API<br/>optional rewrite"]
    helsb["HELSB.gov.zm<br/>not integrated"]
    ranks["uniRank / EduRank<br/>cited, not live"]

    student -->|upload slip / enter grades / chat| app
    guardian -->|review matches and chat| app
    counselor -->|walk through same flows| app
    ops -->|GET /api/health| app

    app --> careers
    app --> unis
    app --> docs
    app --> tesseract
    app -.-> openai
    app -.->|advisory only| helsb
    app -.->|source citations| ranks
```

## Layered architecture

```mermaid
flowchart TB
    subgraph client["Presentation"]
        pages["Templates: index, /helsb, policy pages"]
        js["Bootstrap 5 + app.js<br/>tabs, match cards, chat panel"]
    end

    subgraph api["Django views / REST"]
        pagesAPI["GET / /helsb /privacy /terms /disclaimer"]
        matchAPI["POST /api/upload<br/>POST /api/manual-entry<br/>POST /api/report"]
        exploreAPI["GET /api/careers<br/>GET /api/subjects<br/>GET /api/universities"]
        helsbAPI["POST /api/helsb-check"]
        chatAPI["GET|POST /api/chat"]
        healthAPI["GET /api/health"]
    end

    subgraph services["Service layer"]
        ocr["OCRService"]
        rules["validate_matching_grades"]
        ecz["calculate_ecz_points"]
        engine["CareerRecommendationEngine"]
        helsbChk["HELSBEligibilityChecker"]
        rag["RAGService"]
        report["build_match_report_pdf"]
    end

    subgraph data["Data"]
        sqlite[("SQLite<br/>UserSession, OCRUpload,<br/>CareerResult, ChatHistory")]
        careerJSON[("zambian_careers.json")]
        uniJSON[("zambian_universities.json")]
        chroma[("ChromaDB optional")]
        corpus[("Markdown / PDF notes")]
    end

    subgraph external["External / optional"]
        tess["Tesseract + Pillow"]
        pypdf["pypdf"]
        llm["OpenAI gpt-4o-mini"]
    end

    pages --- js
    js --> matchAPI
    js --> exploreAPI
    js --> helsbAPI
    js --> chatAPI
    pagesAPI --> pages

    matchAPI --> ocr
    matchAPI --> rules
    matchAPI --> ecz
    matchAPI --> engine
    matchAPI --> report
    helsbAPI --> helsbChk
    chatAPI --> rag
    healthAPI --> rag

    ocr --> tess
    ocr --> pypdf
    ocr --> careerJSON
    engine --> careerJSON
    engine --> uniJSON
    helsbChk --> uniJSON
    rag --> corpus
    rag --> chroma
    rag -.-> llm
    chatAPI --> sqlite
    matchAPI --> sqlite
```

The rule engine is the source of truth for eligibility. RAG explains and answers follow-ups; it does not override match scores.

## UML class diagram

```mermaid
classDiagram
    direction TB

    class CareerGuidanceViews {
        +index()
        +helsb_page()
        +upload()
        +manual_entry()
        +helsb_check()
        +chat()
        +match_report()
        +careers_list()
        +subjects_list()
        +universities_list()
        +health()
    }

    class UserSession {
        +UUID session_id
        +datetime created_at
        +datetime updated_at
    }

    class OCRUpload {
        +str filename
        +str parsed_text
        +dict grades_json
        +datetime created_at
    }

    class CareerResult {
        +str career
        +float score
        +str institution
        +datetime created_at
    }

    class ChatHistory {
        +str role
        +str message
        +list citations_json
        +datetime timestamp
    }

    class OCRService {
        +validate_file(filename, size_bytes) str
        +extract_from_file(path) dict
        +extract_from_image(path) dict
        +extract_text_from_pdf(path) str
        +parse_grades_from_text(text) dict
    }

    class CareerRecommendationEngine {
        +recommend(grades, interests, top_n) list
        -_score_career(career, required, grades, interests) dict
    }

    class HELSBEligibilityChecker {
        +INCOME_BANDS
        +check(payload) dict
    }

    class RAGService {
        +str api_key
        +str model
        +is_configured() bool
        +has_corpus() bool
        +build_prompt(...) str
        +chat(question, grades, matches, history) dict
    }

    class CorpusChunk {
        +str doc_id
        +str title
        +str source
        +str text
        +str content_type
        +str last_verified
        +str institution
    }

    CareerGuidanceViews --> OCRService : uses
    CareerGuidanceViews --> CareerRecommendationEngine : uses
    CareerGuidanceViews --> HELSBEligibilityChecker : uses
    CareerGuidanceViews --> RAGService : uses
    CareerGuidanceViews --> UserSession : get_or_create
    CareerGuidanceViews ..> ChatHistory : persist turns

    UserSession "1" --> "*" OCRUpload : uploads
    UserSession "1" --> "*" CareerResult : career_results
    UserSession "1" --> "*" ChatHistory : chat_messages

    CareerRecommendationEngine ..> CareerRecord : scores
    RAGService --> CorpusChunk : retrieves
    RAGService ..> CareerRecommendationEngine : must not override matches
```

## UML data model

```mermaid
erDiagram
    UserSession ||--o{ OCRUpload : has
    UserSession ||--o{ CareerResult : has
    UserSession ||--o{ ChatHistory : has

    UserSession {
        uuid session_id PK
        datetime created_at
        datetime updated_at
    }

    OCRUpload {
        int id PK
        uuid session_id FK
        string filename
        text parsed_text
        json grades_json
        datetime created_at
    }

    CareerResult {
        int id PK
        uuid session_id FK
        string career
        float score
        string institution
        datetime created_at
    }

    ChatHistory {
        int id PK
        uuid session_id FK
        string role
        text message
        json citations_json
        datetime timestamp
    }

    CareerRecord {
        string career
        string career_field
        json required_subjects
        list subjects_required
        list interests
        list institutions
        bool helsb_eligible
        string salary_range_zmw
    }

    UniversityRecord {
        string name
        string short_name
        string location
        string type
        int unirank_rank
        int edurank_rank
        string website
    }
```

`CareerRecord` and `UniversityRecord` live in version-controlled JSON, not SQLite. Session tables are best-effort: matching, OCR, and chat still return if the database is unavailable.

## Use case diagram

```mermaid
flowchart LR
    student((Student))
    guardian((Guardian))
    counselor((Teacher / counselor))

    subgraph PathStep["PathStep"]
        direction TB
        uc01([UC-01 Upload results slip])
        uc02([UC-02 Enter grades and match])
        uc03([UC-03 View matches and rankings])
        uc04([UC-04 Ask RAG follow-up])
        uc05([UC-05 Check HELSB readiness])
        uc06([UC-06 Download match report])
        uc07([UC-07 Monitor health])
    end

    ops((Ops))

    student --- uc01
    student --- uc02
    student --- uc03
    student --- uc04
    student --- uc05
    student --- uc06
    guardian --- uc03
    guardian --- uc04
    counselor --- uc02
    counselor --- uc03
    counselor --- uc04
    counselor --- uc05
    ops --- uc07

    uc01 -.->|«include»| uc02
    uc02 -.->|«include»| uc03
    uc04 -.->|«extend»| uc03
    uc06 -.->|«extend»| uc03
```

| ID | Use case | Primary actor | Summary |
|----|----------|---------------|---------|
| UC-01 | Upload results slip | Student | Upload an ECZ slip; OCR extracts grades for review |
| UC-02 | Enter grades and match | Student, teacher | Submit grades and optional interests; rule engine ranks careers |
| UC-03 | View matches and rankings | Student, guardian, teacher | Inspect match cards, subject bars, salary, and university ranks |
| UC-04 | Ask RAG follow-up | Student, guardian, teacher | Ask a cited question grounded in guidance notes |
| UC-05 | Check HELSB readiness | Student, teacher | Run the advisory loan-readiness form |
| UC-06 | Download match report | Student | Download a text-only PDF of ranked matches |
| UC-07 | Monitor health | Ops | Check `/api/health` for liveness and RAG readiness |

**«include»** - UC-01 pre-fills grades that UC-02 always uses to produce UC-03.  
**«extend»** - Chat and the match-report download are optional after viewing results.

## Primary sequence - upload, match, chat

```mermaid
sequenceDiagram
    actor Student
    participant UI as Browser
    participant API as Django views
    participant OCR as OCRService
    participant Rules as grade_rules
    participant Engine as CareerRecommendationEngine
    participant RAG as RAGService
    participant Store as SQLite
    participant Notes as Corpus / Chroma

    Student->>UI: Upload results slip
    UI->>API: POST /api/upload
    API->>OCR: validate_file + extract_from_file
    OCR-->>API: subject-grade pairs
    API-->>UI: grades for review

    Student->>UI: Confirm grades + optional interests
    UI->>API: POST /api/manual-entry
    API->>Rules: validate_matching_grades
    API->>Engine: recommend(grades, interests)
    Engine-->>API: ranked matches + strength
    API-->>UI: matches + ecz_summary
    API->>Store: ensure UserSession

    Student->>UI: Ask a follow-up
    UI->>API: POST /api/chat
    API->>Store: recent ChatHistory
    API->>RAG: chat(question, grades, matches, history)
    RAG->>Notes: retrieve chunks
    Notes-->>RAG: cited passages
    Note over RAG: Extractive answer; OpenAI rewrite only if configured
    RAG-->>API: answer + citations
    API->>Store: persist user and assistant turns
    API-->>UI: cited reply
```

## Deployment

```mermaid
flowchart LR
    dev[Developers] --> gh[GitHub]
    gh --> gha[GitHub Actions<br/>Ruff + pytest 80% gate]
    gh --> render[Render Blueprint]
    render --> docker[Docker image<br/>Django 5 + Tesseract]
    docker --> sqlite[("SQLite")]
    docker --> chroma[("ChromaDB")]
    docker -.-> openai[OpenAI optional]
    student[Student browser] -->|HTTPS| docker
```
