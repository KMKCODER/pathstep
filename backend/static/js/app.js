/**
 * PathStep landing-page client logic.
 * Handles theme, manual/OCR grade entry, career match rendering,
 * HELSB checker, PDF report download, and the in-page chat panel.
 */

// --- Shared session state (used across match, report, and chat) ---
let currentGrades = {};
let currentMatches = [];
let currentInterests = [];
let currentEczSummary = null;

const GRADE_BANDS = {
    0: "Absent",
    1: "Distinction",
    2: "Distinction",
    3: "Merit",
    4: "Merit",
    5: "Credit",
    6: "Credit",
    7: "Satisfactory",
    8: "Unsatisfactory",
    9: "Fail",
};

const GRADE_CHOICES = [
    [1, "1 - Distinction"],
    [2, "2 - Distinction"],
    [3, "3 - Merit"],
    [4, "4 - Merit"],
    [5, "5 - Credit"],
    [6, "6 - Credit"],
    [7, "7 - Satisfactory"],
    [8, "8 - Unsatisfactory (pass)"],
    [9, "9 - Fail"],
    [0, "ABS - Absent"],
];

const COMMON_SUBJECTS = [
    "English",
    "Mathematics",
    "Biology",
    "Chemistry",
    "Physics",
    "Science",
    "Civic Education",
    "Geography",
];

const DEFAULT_ENTRY_HINT = "Choose a subject, then tap its grade.";

/** Ordered list of entered { subject, grade } rows for manual entry. */
let enteredGrades = [];
let availableSubjects = [];
let subjectGroups = [];

// --- Interests (gentle match boost) ---
const MAX_CUSTOM_INTERESTS = 5;

function collectInterests() {
    return [...document.querySelectorAll('.interest-chip[aria-pressed="true"]')]
        .map((chip) => (chip.dataset.interest || "").trim())
        .filter(Boolean);
}

function setInterestHint(message, kind = "") {
    const hint = document.getElementById("interest-other-hint");
    if (!hint) return;
    hint.textContent = message || "";
    hint.classList.toggle("is-error", kind === "error");
    hint.classList.toggle("is-success", kind === "success");
}

function setOtherInterestOpen(open) {
    const btn = document.getElementById("interest-other-btn");
    const form = document.getElementById("interest-other-form");
    const input = document.getElementById("interest-other-input");
    if (!btn || !form) return;
    form.classList.toggle("d-none", !open);
    btn.setAttribute("aria-pressed", String(open));
    btn.setAttribute("aria-expanded", String(open));
    if (open) {
        input?.focus();
    } else if (input) {
        input.value = "";
    }
}

function addCustomInterest(rawValue) {
    const value = String(rawValue || "").trim().replace(/\s+/g, " ");
    if (value.length < 2) {
        setInterestHint("Type at least 2 characters.", "error");
        return false;
    }
    if (value.length > 40) {
        setInterestHint("Keep a custom interest to 40 characters.", "error");
        return false;
    }

    const chips = document.getElementById("interest-chips");
    const otherBtn = document.getElementById("interest-other-btn");
    if (!chips) return false;

    const existing = [...chips.querySelectorAll(".interest-chip[data-interest]")];
    const match = existing.find(
        (chip) => chip.dataset.interest.toLowerCase() === value.toLowerCase()
    );
    if (match) {
        match.setAttribute("aria-pressed", "true");
        setInterestHint(`${match.dataset.interest} is already in the list - selected.`, "success");
        currentInterests = collectInterests();
        return true;
    }

    const customCount = chips.querySelectorAll(".interest-chip.is-custom").length;
    if (customCount >= MAX_CUSTOM_INTERESTS) {
        setInterestHint(`You can add up to ${MAX_CUSTOM_INTERESTS} custom interests.`, "error");
        return false;
    }

    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "interest-chip is-custom";
    chip.dataset.interest = value;
    chip.setAttribute("aria-pressed", "true");
    chip.innerHTML = `${escapeHtml(value)} <span class="interest-chip-remove" aria-hidden="true">×</span>`;
    chips.insertBefore(chip, otherBtn);
    setInterestHint(`${value} added.`, "success");
    currentInterests = collectInterests();
    const input = document.getElementById("interest-other-input");
    if (input) input.value = "";
    return true;
}

function clearCustomInterests() {
    document.querySelectorAll(".interest-chip.is-custom").forEach((chip) => chip.remove());
    setOtherInterestOpen(false);
    setInterestHint("");
}

(function initInterestChips() {
    const chips = document.getElementById("interest-chips");
    const addBtn = document.getElementById("interest-other-add");
    const input = document.getElementById("interest-other-input");

    chips?.addEventListener("click", (event) => {
        const chip = event.target.closest(".interest-chip");
        if (!chip || !chips.contains(chip)) return;

        if (chip.id === "interest-other-btn") {
            const open = chip.getAttribute("aria-expanded") !== "true";
            setOtherInterestOpen(open);
            if (open) setInterestHint("Type a specific interest, then click Add.");
            return;
        }

        if (chip.classList.contains("is-custom")) {
            const label = chip.dataset.interest;
            chip.remove();
            setInterestHint(`${label} removed.`);
            currentInterests = collectInterests();
            return;
        }

        const pressed = chip.getAttribute("aria-pressed") === "true";
        chip.setAttribute("aria-pressed", String(!pressed));
        currentInterests = collectInterests();
    });

    addBtn?.addEventListener("click", () => addCustomInterest(input?.value));
    input?.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            addCustomInterest(input.value);
        }
    });
})();

// --- Theme (localStorage key: pathstep-theme) ---
function applyTheme(theme, persist = true) {
    const isDark = theme === "dark";
    document.documentElement.dataset.theme = theme;

    const toggle = document.getElementById("theme-toggle");
    if (toggle) {
        const nextLabel = isDark ? "Switch to light mode" : "Switch to dark mode";
        toggle.setAttribute("aria-pressed", String(isDark));
        toggle.setAttribute("aria-label", nextLabel);
        toggle.setAttribute("title", nextLabel);
        const label = toggle.querySelector(".theme-toggle-label");
        if (label) label.textContent = isDark ? "Light mode" : "Dark mode";
    }

    const themeMeta = document.getElementById("theme-color-meta");
    if (themeMeta) themeMeta.content = isDark ? "#0f1c2e" : "#167d8d";
    if (persist) localStorage.setItem("pathstep-theme", theme);
}

(function initThemeToggle() {
    const toggle = document.getElementById("theme-toggle");
    const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
    const savedTheme = localStorage.getItem("pathstep-theme");

    applyTheme(
        savedTheme || (systemTheme.matches ? "dark" : "light"),
        false
    );

    toggle?.addEventListener("click", () => {
        const nextTheme =
            document.documentElement.dataset.theme === "dark" ? "light" : "dark";
        applyTheme(nextTheme);
    });

    systemTheme.addEventListener("change", (event) => {
        if (!localStorage.getItem("pathstep-theme")) {
            applyTheme(event.matches ? "dark" : "light", false);
        }
    });
})();

// --- Manual grade entry builder ---
function collectGrades() {
    const grades = {};
    enteredGrades.forEach(({ subject, grade }) => {
        grades[subject] = grade;
    });
    return grades;
}

function setEntryHint(message, kind = "") {
    const hint = document.getElementById("grade-entry-hint");
    if (!hint) return;
    hint.textContent = message || "";
    hint.classList.toggle("is-error", kind === "error");
    hint.classList.toggle("is-success", kind === "success");
}

function remainingSubjects() {
    const taken = new Set(enteredGrades.map((entry) => entry.subject));
    return availableSubjects.filter((subject) => !taken.has(subject));
}

function gradeOptionHtml(selected) {
    const selectedValue = Number(selected);
    return GRADE_CHOICES.map(([value, label]) => {
        const isSelected = selectedValue === value ? " selected" : "";
        return `<option value="${value}"${isSelected}>${label}</option>`;
    }).join("");
}

function refreshSubjectQuick() {
    const wrap = document.getElementById("subject-quick");
    if (!wrap) return;

    const taken = new Set(enteredGrades.map((entry) => entry.subject));
    const current = document.getElementById("entry-subject")?.value || "";
    const subjects = COMMON_SUBJECTS.filter((subject) => availableSubjects.includes(subject));

    wrap.innerHTML = subjects
        .map((subject) => {
            const used = taken.has(subject);
            const selected = current === subject;
            const label = subject === "English" ? "English *" : escapeHtml(subject);
            return `<button type="button" class="subject-quick-btn${selected ? " is-selected" : ""}"
                data-quick-subject="${escapeHtml(subject)}"
                ${used ? "disabled" : ""}
                aria-pressed="${selected && !used}">${label}</button>`;
        })
        .join("");
}

function syncGradePicks() {
    const gradeSelect = document.getElementById("entry-grade");
    const remaining = remainingSubjects();
    const current = gradeSelect?.value ?? "";
    document.querySelectorAll(".grade-pick").forEach((btn) => {
        btn.classList.toggle("is-selected", btn.getAttribute("data-grade") === current);
        btn.disabled = remaining.length === 0;
    });
}

function refreshSubjectDropdown() {
    const select = document.getElementById("entry-subject");
    if (!select) return;

    const remaining = remainingSubjects();
    const current = select.value;
    const remainingSet = new Set(remaining);

    select.innerHTML = '<option value="">Select a subject…</option>';

    const grouped = new Set();
    subjectGroups.forEach((group) => {
        const options = (group.subjects || []).filter((subject) => remainingSet.has(subject));
        if (!options.length) return;
        const optgroup = document.createElement("optgroup");
        optgroup.label = group.name;
        options.forEach((subject) => {
            const option = document.createElement("option");
            option.value = subject;
            option.textContent = subject === "English" ? `${subject} *` : subject;
            optgroup.appendChild(option);
            grouped.add(subject);
        });
        select.appendChild(optgroup);
    });

    remaining.forEach((subject) => {
        if (grouped.has(subject)) return;
        const option = document.createElement("option");
        option.value = subject;
        option.textContent = subject === "English" ? `${subject} *` : subject;
        select.appendChild(option);
    });

    if (remaining.includes(current)) {
        select.value = current;
    }

    select.disabled = remaining.length === 0;
    const gradeSelect = document.getElementById("entry-grade");
    if (gradeSelect) {
        gradeSelect.disabled = remaining.length === 0;
    }

    refreshSubjectQuick();
    syncGradePicks();

    if (!remaining.length) {
        setEntryHint("All available subjects have been added.");
    }
}

function renderEnteredGradesList() {
    const list = document.getElementById("entered-grades-list");
    const countEl = document.getElementById("selected-subject-count");
    if (!list) return;

    if (countEl) {
        countEl.textContent = `${enteredGrades.length} subject${enteredGrades.length === 1 ? "" : "s"}`;
    }

    if (!enteredGrades.length) {
        list.innerHTML = `
            <li class="entered-grades-empty" id="entered-grades-empty">
                No subjects added yet. Choose a subject, then tap a grade.
            </li>`;
        refreshSubjectDropdown();
        updateChatContext();
        return;
    }

    list.innerHTML = enteredGrades
        .map(
            (entry, index) => `
            <li class="entered-grade-item" data-subject="${escapeHtml(entry.subject)}">
                <div class="entered-grade-main">
                    <span class="entered-grade-index">${index + 1}</span>
                    <span class="entered-grade-subject">
                        ${escapeHtml(entry.subject)}
                        ${entry.subject === "English" ? '<span class="required-mark">*</span>' : ""}
                    </span>
                </div>
                <label class="entered-grade-value">
                    <span class="visually-hidden">Grade for ${escapeHtml(entry.subject)}</span>
                    <select class="form-select entered-grade-edit" data-edit-subject="${escapeHtml(entry.subject)}">
                        ${gradeOptionHtml(entry.grade)}
                    </select>
                </label>
                <button type="button" class="entered-grade-remove" data-remove-subject="${escapeHtml(entry.subject)}"
                        aria-label="Remove ${escapeHtml(entry.subject)}">
                    Remove
                </button>
            </li>`
        )
        .join("");

    refreshSubjectDropdown();
    updateChatContext();
}

function addGradeEntry(subject, grade) {
    const normalizedSubject = String(subject || "").trim();
    const normalizedGrade = parseInt(grade, 10);

    if (!normalizedSubject) {
        setEntryHint("Choose a subject from the list.", "error");
        return false;
    }
    if (Number.isNaN(normalizedGrade) || normalizedGrade < 0 || normalizedGrade > 9) {
        setEntryHint("Choose a grade for this subject.", "error");
        return false;
    }
    if (enteredGrades.some((entry) => entry.subject === normalizedSubject)) {
        setEntryHint(`${normalizedSubject} is already on your list.`, "error");
        return false;
    }
    if (!availableSubjects.includes(normalizedSubject)) {
        setEntryHint("That subject is not available.", "error");
        return false;
    }

    enteredGrades.push({ subject: normalizedSubject, grade: normalizedGrade });
    // Keep English near the top when present
    enteredGrades.sort((a, b) => {
        if (a.subject === "English") return -1;
        if (b.subject === "English") return 1;
        return a.subject.localeCompare(b.subject);
    });
    renderEnteredGradesList();
    setEntryHint(`${normalizedSubject} added.`, "success");
    hideGradeFeedback("grade-feedback");
    return true;
}

function removeGradeEntry(subject) {
    enteredGrades = enteredGrades.filter((entry) => entry.subject !== subject);
    renderEnteredGradesList();
    setEntryHint(enteredGrades.length ? `${subject} removed.` : DEFAULT_ENTRY_HINT);
    hideGradeFeedback("grade-feedback");
}

function updateGradeEntry(subject, grade) {
    const entry = enteredGrades.find((row) => row.subject === subject);
    const normalizedGrade = parseInt(grade, 10);
    if (!entry || Number.isNaN(normalizedGrade) || normalizedGrade < 0 || normalizedGrade > 9) {
        return false;
    }
    entry.grade = normalizedGrade;
    const row = Array.from(document.querySelectorAll(".entered-grade-item")).find(
        (item) => item.getAttribute("data-subject") === subject
    );
    const band = row?.querySelector("em");
    if (band) band.textContent = GRADE_BANDS[normalizedGrade] || "";
    updateChatContext();
    hideGradeFeedback("grade-feedback");
    setEntryHint(`${subject} updated to ${normalizedGrade === 0 ? "ABS" : normalizedGrade}.`, "success");
    return true;
}

function parseEnteredGrade(value) {
    if (value == null) return NaN;
    const text = String(value).trim().toLowerCase();
    if (text === "abs" || text === "absent") return 0;
    return parseInt(value, 10);
}

function setEnteredGradesFromObject(grades) {
    enteredGrades = Object.entries(grades || {})
        .map(([subject, grade]) => ({
            subject: String(subject).trim(),
            grade: parseEnteredGrade(grade),
        }))
        .filter((entry) => entry.subject && entry.grade >= 0 && entry.grade <= 9);

    // Prefer catalog names when casing differs
    enteredGrades = enteredGrades.map((entry) => {
        const match = availableSubjects.find(
            (subject) => subject.toLowerCase() === entry.subject.toLowerCase()
        );
        return match ? { subject: match, grade: entry.grade } : entry;
    });

    // Drop duplicates, keep first
    const seen = new Set();
    enteredGrades = enteredGrades.filter((entry) => {
        if (seen.has(entry.subject)) return false;
        seen.add(entry.subject);
        return true;
    });

    enteredGrades.sort((a, b) => {
        if (a.subject === "English") return -1;
        if (b.subject === "English") return 1;
        return a.subject.localeCompare(b.subject);
    });

    renderEnteredGradesList();
}

// --- Client-side ECZ certificate gate (mirrors grade_rules.py) ---
const ECZ_PASS_MAX = 8;
const ECZ_CREDIT_MAX = 6;

function classifyEczResults(grades) {
    // Mirror grade_rules.py so the form can block GCE/fail sittings before POST.
    const sitting = Object.entries(grades || {})
        .map(([subject, grade]) => [subject, parseEnteredGrade(grade)])
        .filter(([, grade]) => grade >= 0 && grade <= 9);
    const passed = sitting.filter(([, grade]) => grade >= 1 && grade <= ECZ_PASS_MAX);
    const credits = sitting.filter(([, grade]) => grade >= 1 && grade <= ECZ_CREDIT_MAX);
    const english = sitting.find(([subject]) => subject.toLowerCase() === "english");
    const englishGrade = english ? english[1] : null;
    const englishPassed = englishGrade != null && englishGrade >= 1 && englishGrade <= ECZ_PASS_MAX;
    const allAbsent = sitting.length > 0 && sitting.every(([, grade]) => grade === 0);
    const pathA = passed.length >= 5 && englishPassed && credits.length >= 2;
    const pathB = passed.length >= 6 && englishPassed && credits.length >= 1;
    const universityEligible = pathA || pathB;

    let status = "fail";
    let label = "Fail";
    let summary = "Enter your ECZ grades to classify this sitting.";
    if (allAbsent) {
        status = "absent";
        label = "Absent";
        summary = "You were recorded as absent in every subject. Universities cannot consider this sitting.";
    } else if (sitting.length && !passed.length) {
        status = "fail";
        label = "Fail";
        summary = "No subject was passed (grade 8 or better). This sitting is a Fail and universities will not consider it.";
    } else if (universityEligible) {
        status = "school_certificate";
        label = "School Certificate";
        summary = pathA
            ? "School Certificate: 5 or more subjects passed including English, with at least 2 credits. Universities can consider this sitting; they still apply their own programme cut-offs."
            : "School Certificate: 6 or more subjects passed including English, with at least 1 credit, in one sitting. Universities can consider this sitting; they still apply their own programme cut-offs.";
    } else if (passed.length) {
        status = "gce";
        label = "General Certificate of Education (GCE)";
        summary = "These results meet GCE (at least one subject passed) but not a full School Certificate. Zambian universities generally will not consider an application until you have a School Certificate.";
    }

    let englishDetail = "English was not entered. A School Certificate requires a pass in English.";
    if (englishGrade === 0) {
        englishDetail = "English is marked absent, so it does not count as a pass.";
    } else if (englishGrade === 9) {
        englishDetail = "English is grade 9 (Fail). A School Certificate requires English at grade 8 or better.";
    } else if (englishPassed) {
        englishDetail = `English grade ${englishGrade} is a pass.`;
    }

    const checks = [
        { ok: englishPassed, label: "English passed", detail: englishDetail },
        {
            ok: passed.length >= 5,
            label: "Subjects passed",
            detail: `${passed.length} subject${passed.length === 1 ? "" : "s"} passed at grade 8 or better. School Certificate needs 5 passes with 2 credits, or 6 passes with 1 credit.`,
        },
        {
            ok: (passed.length >= 6 && credits.length >= 1) || (passed.length >= 5 && credits.length >= 2),
            label: "Credits",
            detail: `${credits.length} credit${credits.length === 1 ? "" : "s"} (grade 6 or better). Need 2 credits with 5 passes, or 1 credit with 6 passes.`,
        },
        {
            ok: universityEligible,
            label: "University consideration",
            detail: universityEligible
                ? "School Certificate sitting - universities can consider these results."
                : "Universities generally require a School Certificate.",
        },
    ];

    return {
        status,
        label,
        university_eligible: universityEligible,
        summary,
        checks,
    };
}

function validateMatchingGrades(grades) {
    // School Certificate gate: matching API will reject the same cases.
    const count = Object.keys(grades || {}).length;

    if (!count) {
        return {
            ok: false,
            error: "Enter your ECZ grades to get career matches.",
            issues: ["No grades selected yet."],
            checks: [],
        };
    }

    const certificate = classifyEczResults(grades);
    if (certificate.university_eligible) {
        return {
            ok: true,
            error: "",
            issues: [],
            checks: certificate.checks,
            certificate,
        };
    }

    return {
        ok: false,
        error: certificate.summary,
        issues: certificate.checks.filter((check) => !check.ok).map((check) => check.detail),
        checks: certificate.checks,
        certificate,
    };
}

function hideGradeFeedback(targetId) {
    const panel = document.getElementById(targetId || "grade-feedback");
    if (!panel) return;
    panel.classList.add("d-none");
    panel.innerHTML = "";
}

function showGradeFeedback(result, targetId) {
    const panel = document.getElementById(targetId || "grade-feedback");
    if (!panel) return;

    const checks = result.checks || [];
    const checkRows = checks
        .map(
            (check) => `
            <li class="grade-check ${check.ok ? "is-ok" : "is-fail"}">
                <span class="grade-check-mark" aria-hidden="true">${check.ok ? "✓" : "!"}</span>
                <span class="grade-check-body">
                    <strong>${escapeHtml(check.label)}</strong>
                    <span>${escapeHtml(check.detail)}</span>
                </span>
            </li>`
        )
        .join("");

    panel.innerHTML = `
        <div class="grade-feedback-inner">
            <p class="grade-feedback-title mb-0">${escapeHtml(result.error || "Matching requirements not met yet.")}</p>
            <ul class="grade-check-list">${checkRows}</ul>
        </div>`;
    panel.classList.remove("d-none");
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// --- Results rendering (ECZ summary + match cards) ---
const ECZ_IDLE_HTML =
    '<p class="matches-empty-hint mb-0">Your points, award, and counted subjects appear here after you get matches.</p>';
const OVERVIEW_IDLE_HTML =
    '<p class="matches-empty-hint mb-0">Fit counts by strength show up after matching.</p>';

function renderEczSummary(summary) {
    const card = document.getElementById("ecz-summary-card");
    if (!card) return;
    if (!summary || summary.points == null) {
        card.className = "ecz-summary-card ecz-summary-idle";
        card.innerHTML = ECZ_IDLE_HTML;
        return;
    }

    const strength = summary.strength || {};
    const subjects = summary.subjects || [];
    const subjectRows = subjects
        .map((s) => {
            const name = escapeHtml(s.subject || "");
            const grade = escapeHtml(s.grade ?? "-");
            const band = escapeHtml(s.band || "");
            return `
            <li class="ecz-subject-pill">
                <span class="ecz-subject-name">${name}</span>
                <span class="ecz-subject-grade">
                    <strong>${grade}</strong>
                    ${band ? `<em>${band}</em>` : ""}
                </span>
            </li>`;
        })
        .join("");

    const ticks = ["Developing", "Moderate", "Strong", "Very Strong", "Excellent", "Outstanding"]
        .map((label, index) => {
            const active = index === (strength.level ?? 0);
            return `<span class="ecz-scale-tick${active ? " is-active" : ""}">${label}</span>`;
        })
        .join("");

    const certificate = summary.certificate || {};
    const certEligible = Boolean(certificate.university_eligible);
    const certBanner = certificate.label
        ? `
        <div class="ecz-certificate ${certEligible ? "is-eligible" : "is-blocked"}">
            <p class="ecz-kicker">ECZ award</p>
            <p class="ecz-certificate-label">${escapeHtml(certificate.label)}</p>
            <p class="ecz-certificate-meta">
                ${certEligible ? "Universities can consider this sitting" : "Not typically considered by universities"}
                · ${escapeHtml(certificate.sitting_note || "Assessed as one sitting from the grades you entered.")}
            </p>
            <p class="ecz-certificate-summary">${escapeHtml(certificate.summary || "")}</p>
        </div>`
        : "";

    card.className = `ecz-summary-card strength-${(strength.label || "developing")
        .toLowerCase()
        .replace(/\s+/g, "-")}`;
    card.innerHTML = `
        ${certBanner}
        <div class="ecz-summary-top">
            <div class="ecz-points-block">
                <p class="ecz-kicker">ECZ points score</p>
                <p class="ecz-points-value">${summary.points}</p>
                <p class="ecz-points-meta">
                    ${summary.subjects_counted} subject${summary.subjects_counted === 1 ? "" : "s"} counted
                    · ${summary.method || "Best 6 subjects including English"}
                </p>
            </div>
            <div class="ecz-strength-block">
                <p class="ecz-kicker">Score strength</p>
                <p class="ecz-strength-label">${strength.label || "-"}</p>
                <p class="ecz-strength-desc">${strength.description || ""}</p>
                <div class="ecz-scale" role="img"
                     aria-label="Score strength: ${strength.label || "unknown"}">
                    <div class="ecz-scale-track">
                        <div class="ecz-scale-fill" style="width: ${strength.percent || 0}%"></div>
                        <span class="ecz-scale-marker" style="left: ${strength.percent || 0}%"></span>
                    </div>
                    <div class="ecz-scale-labels">${ticks}</div>
                </div>
            </div>
        </div>
        <div class="ecz-subjects-block">
            <h3>Subjects counted</h3>
            <ul class="ecz-subject-list">${subjectRows}</ul>
            <p class="ecz-disclaimer">${summary.disclaimer || ""}</p>
        </div>
    `;
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;");
}

function normalizeChatMarkdown(text) {
    return String(text || "")
        .replace(/\r\n/g, "\n")
        .replace(/(\|[^\n]*?)\s+(\|(?:\s*:?-{3,}:?\s*\|)+)\s+(?=\|)/g, "$1\n$2\n");
}

function splitTableCells(line) {
    let trimmed = String(line || "").trim();
    if (trimmed.startsWith("|")) trimmed = trimmed.slice(1);
    if (trimmed.endsWith("|")) trimmed = trimmed.slice(0, -1);
    return trimmed.split("|").map((cell) => cell.trim());
}

function isPipeRow(line) {
    const trimmed = String(line || "").trim();
    return trimmed.includes("|") && (trimmed.startsWith("|") || /\|.+\|/.test(trimmed));
}

function isSeparatorRow(line) {
    const cells = splitTableCells(line);
    return cells.length >= 2 && cells.every((cell) => /^:?-{3,}:?$/.test(cell.replace(/\s+/g, "")));
}

function renderMarkdownInline(text) {
    return String(text || "")
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, "$1<em>$2</em>")
        .replace(
            /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g,
            '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
        );
}

function consumeMarkdownTable(lines, start) {
    const rows = [];
    let index = start;
    while (index < lines.length && isPipeRow(lines[index])) {
        rows.push(lines[index]);
        index += 1;
    }
    const separatorAt = rows.findIndex(isSeparatorRow);
    if (rows.length < 2 || separatorAt < 1) return null;

    const headers = splitTableCells(rows[0]);
    const body = rows.slice(separatorAt + 1).map(splitTableCells);
    const head = headers.map((cell) => `<th>${renderMarkdownInline(cell)}</th>`).join("");
    const bodyHtml = body
        .map((cells) => {
            const padded = headers.map((_, col) => cells[col] || "");
            return `<tr>${padded.map((cell) => `<td>${renderMarkdownInline(cell)}</td>`).join("")}</tr>`;
        })
        .join("");
    return {
        html: `<div class="chat-md-table-wrap"><table>${`<thead><tr>${head}</tr></thead>`}<tbody>${bodyHtml}</tbody></table></div>`,
        next: index,
    };
}

function consumeMarkdownList(lines, start) {
    const unordered = /^[-*]\s+/.test(lines[start]);
    const pattern = unordered ? /^[-*]\s+(.*)$/ : /^\d+\.\s+(.*)$/;
    const items = [];
    let index = start;
    while (index < lines.length) {
        const match = lines[index].match(pattern);
        if (!match) break;
        items.push(`<li>${renderMarkdownInline(match[1])}</li>`);
        index += 1;
    }
    if (!items.length) return null;
    const tag = unordered ? "ul" : "ol";
    return { html: `<${tag}>${items.join("")}</${tag}>`, next: index };
}

function isMarkdownBlockStart(lines, index) {
    const line = lines[index] || "";
    if (/^#{1,3}\s+\S/.test(line)) return true;
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(line.trim())) return true;
    if (/^[-*]\s+/.test(line) || /^\d+\.\s+/.test(line)) return true;
    if (isPipeRow(line) && index + 1 < lines.length && isSeparatorRow(lines[index + 1])) return true;
    return false;
}

function renderChatMarkdown(raw) {
    // Conservative subset: headings, lists, tables, bold/italic - no raw HTML.
    const escaped = escapeHtml(normalizeChatMarkdown(raw));
    const lines = escaped.split("\n");
    const html = [];
    let index = 0;

    while (index < lines.length) {
        const line = lines[index];
        if (!line.trim()) {
            index += 1;
            continue;
        }

        const heading = line.match(/^(#{1,3})\s+(.+)$/);
        if (heading) {
            const level = heading[1].length + 2;
            html.push(`<h${level} class="chat-md-h">${renderMarkdownInline(heading[2])}</h${level}>`);
            index += 1;
            continue;
        }

        if (/^(-{3,}|\*{3,}|_{3,})$/.test(line.trim())) {
            html.push('<hr class="chat-md-hr">');
            index += 1;
            continue;
        }

        if (isPipeRow(line)) {
            const table = consumeMarkdownTable(lines, index);
            if (table) {
                html.push(table.html);
                index = table.next;
                continue;
            }
        }

        const list = consumeMarkdownList(lines, index);
        if (list) {
            html.push(list.html);
            index = list.next;
            continue;
        }

        const paragraph = [line];
        index += 1;
        while (index < lines.length && lines[index].trim() && !isMarkdownBlockStart(lines, index)) {
            paragraph.push(lines[index]);
            index += 1;
        }
        html.push(`<p>${renderMarkdownInline(paragraph.join(" "))}</p>`);
    }

    return html.join("");
}

function renderMatchSummary(matches) {
    const summaryEl = document.getElementById("match-summary");
    if (!summaryEl) return;

    if (!matches.length) {
        summaryEl.className = "match-summary match-summary-idle";
        summaryEl.innerHTML = OVERVIEW_IDLE_HTML;
        return;
    }

    const order = ["Excellent", "Strong", "Good", "Fair", "Weak"];
    const counts = {};
    matches.forEach((m) => {
        const label = m.strength?.label || "Fair";
        counts[label] = (counts[label] || 0) + 1;
    });

    const breakdown = order
        .filter((label) => counts[label])
        .map(
            (label) =>
                `<span class="match-stat is-${label.toLowerCase()}">${counts[label]} ${label}</span>`
        )
        .join("");

    const filterNote = currentInterests.length
        ? `<p class="match-summary-filter">Showing ${escapeHtml(currentInterests.join(", "))} careers</p>`
        : "";

    summaryEl.innerHTML = `
        <div class="match-summary-copy">
            <p class="match-summary-count mb-0">
                <strong>${matches.length}</strong> career match${matches.length === 1 ? "" : "es"}
            </p>
            <p class="match-summary-breakdown">${breakdown}</p>
            ${filterNote}
            <p class="match-req-legend">
                Green chips meet that career’s bar; red chips do not.
                Each bar is <strong>your ECZ grade versus the career’s maximum allowed grade</strong>.
                <strong>Lower numbers are stronger</strong> (1 Distinction … 9 Fail), so a bar of 4 means Merit or better.
            </p>
        </div>
    `;
    summaryEl.className = "match-summary";
}

function formatReqGrade(value) {
    if (value == null || value === "") return "-";
    const numeric = Number(value);
    if (numeric === 0) return "ABS";
    return String(value);
}

function gradeBandLabel(value) {
    if (value == null || value === "") return "";
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) return "";
    return GRADE_BANDS[numeric] || "";
}

function formatGradeWithBand(value) {
    const shown = formatReqGrade(value);
    if (shown === "-" || shown === "ABS") {
        return shown === "ABS" ? "ABS (Absent)" : shown;
    }
    const band = gradeBandLabel(value);
    return band ? `${shown} (${band})` : shown;
}

function interpretRequirement(item) {
    const subject = item.subject || "This subject";
    const required = Number(item.required_max);
    const student = item.student_grade;
    const via =
        item.source && item.source !== item.subject
            ? ` PathStep used your ${item.source} mark for this.`
            : "";
    const needBand = gradeBandLabel(required);
    const needText = Number.isFinite(required)
        ? `${required} or better${needBand ? ` (${needBand})` : ""}`
        : "the listed bar";

    if (student == null || student === "") {
        return `${subject}: not on your slip. This career asks for ${needText}.${via}`;
    }
    if (Number(student) === 0) {
        return `${subject}: recorded as Absent, so this bar is not met. This career asks for ${needText}.${via}`;
    }
    const yours = formatGradeWithBand(student);
    if (item.met) {
        return `${subject}: your ${yours} meets the bar of ${needText}.${via}`;
    }
    return `${subject}: your ${yours} is weaker than ${needText}.${via}`;
}

function requirementOverview(match) {
    const details = match.requirement_details || [];
    if (!details.length) return "";
    const met = details.filter((item) => item.met).length;
    const total = details.length;
    const missed = details.filter((item) => !item.met).map((item) => item.subject).filter(Boolean);
    if (!missed.length) {
        return `You meet every subject bar PathStep uses for this career (${met} of ${total}).`;
    }
    const list =
        missed.length <= 3
            ? missed.join(", ")
            : `${missed.slice(0, 2).join(", ")} and ${missed.length - 2} more`;
    return `You meet ${met} of ${total} subject bars. Still short on ${list}.`;
}

function requirementChipLabel(item) {
    const required = formatReqGrade(item.required_max);
    const student = item.student_grade == null ? "-" : formatReqGrade(item.student_grade);
    let verb = "misses";
    if (item.met) verb = "meets";
    else if (item.student_grade == null || item.student_grade === "") verb = "needs";
    return `${item.subject || "Subject"} ${student} ${verb} ${required}+`;
}

function requirementChips(details) {
    if (!details || !details.length) {
        return "";
    }
    const chips = details
        .map((item) => {
            const metClass = item.met ? "is-met" : "is-missed";
            const title = interpretRequirement(item);
            return `<li class="match-req-item req-chip ${metClass}" title="${escapeHtml(title)}">${escapeHtml(requirementChipLabel(item))}</li>`;
        })
        .join("");
    return `<ul class="match-reqs match-req-chips" aria-hidden="true">${chips}</ul>`;
}

function requirementBlock(match) {
    const details = match.requirement_details || [];
    if (!details.length) return "";
    const overview = requirementOverview(match);
    const explains = details
        .map((item) => {
            const metClass = item.met ? "is-met" : "is-missed";
            return `<li class="${metClass}">${escapeHtml(interpretRequirement(item))}</li>`;
        })
        .join("");
    return `
        <div class="match-req-block">
            <p class="match-req-kicker">What the requirements mean</p>
            <p class="match-req-overview">${escapeHtml(overview)}</p>
            ${requirementChips(details)}
            <ul class="match-req-explain" aria-label="Requirement interpretations">${explains}</ul>
        </div>`;
}

function fitScorePercent(match) {
    if (Number.isFinite(Number(match?.score_percent))) {
        return Math.max(0, Math.min(100, Math.round(Number(match.score_percent))));
    }
    const n = Number(match?.score);
    if (!Number.isFinite(n)) return null;
    return Math.max(0, Math.min(100, Math.round(n * 100)));
}

function formatFitScore(match) {
    const percent = fitScorePercent(match);
    return percent == null ? "-" : `${percent}%`;
}

const MATCHES_EMPTY_IDLE = {
    title: "No career matches yet.",
    hint: "Enter your grades above, then click Get Career Matches.",
};

const MATCHES_EMPTY_NONE = {
    title: "No matches found.",
    hint: "Try adding more subjects or adjusting your grades.",
};

function showMatchesEmpty({ title, hint } = MATCHES_EMPTY_IDLE) {
    const list = document.getElementById("matches-list");
    if (!list) return;
    list.innerHTML = `
        <div class="matches-empty">
            <p class="matches-empty-title">${escapeHtml(title)}</p>
            <p class="matches-empty-hint">${escapeHtml(hint)}</p>
        </div>`;
}

function renderMatches(matches, eczSummary) {
    // Ranked career cards + ECZ summary; keeps currentMatches for chat context.
    const section = document.getElementById("results-section");
    const list = document.getElementById("matches-list");
    const downloadBtn = document.getElementById("download-report-btn");
    list.innerHTML = "";

    currentEczSummary = eczSummary || null;
    renderEczSummary(eczSummary);
    renderMatchSummary(matches);

    if (downloadBtn) {
        downloadBtn.hidden = !matches.length;
    }

    if (!matches.length) {
        if (currentInterests.length) {
            showMatchesEmpty({
                title: "No careers in that area.",
                hint: "Try another interest, or clear interests to see all matches for your grades.",
            });
        } else {
            showMatchesEmpty(MATCHES_EMPTY_NONE);
        }
    } else {
        matches.forEach((m, index) => {
            const strength = m.strength || {};
            const strengthClass = (strength.label || "fair").toLowerCase();
            const percent = fitScorePercent(m) ?? 0;
            const scorePercent = Math.max(8, percent);
            const scoreLabel = formatFitScore(m);
            const reqsMet = escapeHtml(m.requirements_met || "-");
            const institutions = (m.institutions || [])
                .map((inst) => {
                    const name = escapeHtml(inst.name || inst);
                    const fullName = escapeHtml(inst.full_name || name);
                    const website = escapeHtml(inst.website || "");
                    const logo = escapeHtml(inst.logo_url || "");
                    const label = fullName || name;

                    if (logo && website) {
                        return `
                            <a class="uni-logo-btn"
                               href="${website}"
                               target="_blank"
                               rel="noopener noreferrer"
                               title="${label}"
                               aria-label="Visit ${label} website">
                                <img src="${logo}" alt="" width="44" height="44" loading="lazy">
                                <span>${name}</span>
                            </a>`;
                    }
                    if (logo) {
                        return `
                            <span class="uni-logo-btn is-static" title="${label}">
                                <img src="${logo}" alt="" width="44" height="44" loading="lazy">
                                <span>${name}</span>
                            </span>`;
                    }
                    if (website) {
                        return `<a class="uni-link" href="${website}" target="_blank" rel="noopener noreferrer">${name}</a>`;
                    }
                    return `<span class="uni-link">${name}</span>`;
                })
                .join("");

            list.innerHTML += `
                <article class="match-card match-card-row strength-${strengthClass}"
                         style="--match-i: ${index}">
                    <div class="match-card-media">
                        <span class="match-rank" aria-label="Rank ${index + 1}">${String(index + 1).padStart(2, "0")}</span>
                        <img src="${escapeHtml(m.image_url || "")}"
                             alt="${escapeHtml(m.image_alt || m.career || "Career")}"
                             loading="lazy"
                             onerror="this.classList.add('is-fallback'); this.removeAttribute('src');">
                        <div class="match-card-media-fallback" aria-hidden="true">${escapeHtml((m.career_field || m.career || "C").slice(0, 1))}</div>
                    </div>
                    <div class="match-card-body">
                        <div class="match-card-top">
                            <div class="match-card-heading">
                                <p class="match-field">${escapeHtml(m.career_field || "Career pathway")}</p>
                                <h3 class="match-title">${escapeHtml(m.career)}</h3>
                            </div>
                            <p class="match-strength">${escapeHtml(strength.label || "Fair")}</p>
                        </div>

                        <div class="match-score-row" aria-label="Fit score ${escapeHtml(scoreLabel)}">
                            <div class="match-score-meta">
                                <span>Fit score</span>
                                <strong>${escapeHtml(scoreLabel)}</strong>
                            </div>
                            <div class="match-score-track">
                                <div class="match-score-fill" style="width: ${scorePercent}%"></div>
                            </div>
                            <span class="match-req">${reqsMet} subject bars</span>
                        </div>

                        <p class="match-description">${escapeHtml(m.description || "")}</p>
                        ${requirementBlock(m)}

                        <dl class="match-facts">
                            <div>
                                <dt>Salary (advisory)</dt>
                                <dd>${escapeHtml(m.salary_range_zmw || "Varies")}</dd>
                            </div>
                            <div>
                                <dt>HELSB</dt>
                                <dd>
                                    <span class="match-helsb ${m.helsb_eligible ? "is-yes" : "is-maybe"}">
                                        ${escapeHtml(m.helsb_label || (m.helsb_eligible ? "Likely HELSB-supported" : "Confirm HELSB coverage"))}
                                    </span>
                                </dd>
                            </div>
                            <div class="match-unis">
                                <dt>Universities</dt>
                                <dd class="uni-logo-list">${institutions || "-"}</dd>
                            </div>
                        </dl>
                        ${m.minimum_grade ? `<p class="match-note">${escapeHtml(m.minimum_grade)}</p>` : ""}
                    </div>
                </article>`;
        });
    }

    section.classList.remove("d-none");
    section.scrollIntoView({ behavior: "smooth", block: "start" });
    updateChatContext();
}

function clearMatches() {
    currentMatches = [];
    currentEczSummary = null;

    const section = document.getElementById("results-section");
    const card = document.getElementById("ecz-summary-card");
    const summaryEl = document.getElementById("match-summary");
    const downloadBtn = document.getElementById("download-report-btn");

    if (card) {
        card.className = "ecz-summary-card ecz-summary-idle";
        card.innerHTML = ECZ_IDLE_HTML;
    }
    if (summaryEl) {
        summaryEl.className = "match-summary match-summary-idle";
        summaryEl.innerHTML = OVERVIEW_IDLE_HTML;
    }
    if (downloadBtn) downloadBtn.hidden = true;
    showMatchesEmpty(MATCHES_EMPTY_IDLE);
    section?.classList.remove("d-none");
    section?.scrollIntoView({ behavior: "smooth", block: "start" });
    updateChatContext();
}

// --- Chat panel ---
const CHAT_WELCOME =
    "Hi - ask about careers, university options, or HELSB student loans. I write in plain language for students and guardians. If you already entered grades, I can use them here.";

function updateChatContext() {
    // Status line under the panel: grades/matches sent with the next question.
    const el = document.getElementById("chat-context");
    if (!el) return;
    const grades = typeof collectGrades === "function" ? collectGrades() : currentGrades;
    const gradeCount = Object.keys(grades || {}).length;
    const matchCount = Array.isArray(currentMatches) ? currentMatches.length : 0;
    if (gradeCount && matchCount) {
        el.textContent = `Using ${gradeCount} subjects and ${matchCount} career matches`;
    } else if (gradeCount) {
        el.textContent = `Using ${gradeCount} subjects`;
    } else {
        el.textContent = "Add grades to personalize answers";
    }
}

function setChatPending(on) {
    const container = document.getElementById("chat-messages");
    const existing = document.getElementById("chat-pending");
    if (!on) {
        existing?.remove();
        return;
    }
    if (!container || existing) return;

    const div = document.createElement("div");
    div.id = "chat-pending";
    div.className = "chat-bubble assistant chat-pending";

    const label = document.createElement("span");
    label.className = "chat-bubble-label";
    label.textContent = "PathStep";
    div.appendChild(label);

    const dots = document.createElement("div");
    dots.className = "chat-pending-dots";
    dots.setAttribute("aria-label", "PathStep is answering");
    for (let i = 0; i < 3; i += 1) {
        dots.appendChild(document.createElement("span"));
    }
    div.appendChild(dots);
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function citationSourceHost(source) {
    const url = String(source || "").trim();
    if (!url) return "";
    try {
        return new URL(url).hostname.replace(/^www\./, "");
    } catch {
        return url;
    }
}

function formatVerifiedDate(value) {
    const match = String(value || "").trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!match) return String(value || "").trim();
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const month = months[Number(match[2]) - 1];
    if (!month) return match[0];
    return `${Number(match[3])} ${month} ${match[1]}`;
}

function prefersChatTyping() {
    return typeof prefersReducedMotion === "function" ? !prefersReducedMotion() : true;
}

const chatTyping = {
    timer: 0,
    body: null,
    bubble: null,
    full: "",
    citations: null,
};

function stopChatTyping(complete) {
    if (chatTyping.timer) {
        window.clearTimeout(chatTyping.timer);
        chatTyping.timer = 0;
    }
    const body = chatTyping.body;
    const bubble = chatTyping.bubble;
    const full = chatTyping.full;
    const citations = chatTyping.citations;
    chatTyping.body = null;
    chatTyping.bubble = null;
    chatTyping.full = "";
    chatTyping.citations = null;
    if (!body) return;
    body.classList.remove("is-typing");
    body.removeAttribute("aria-busy");
    if (complete && full) {
        body.innerHTML = renderChatMarkdown(full);
        if (citations && bubble && !citations.isConnected) {
            bubble.appendChild(citations);
        }
    }
}

function startChatTyping(body, bubble, text, citationsEl, container) {
    const full = String(text || "");
    stopChatTyping(true);
    if (!full || !prefersChatTyping()) {
        body.innerHTML = renderChatMarkdown(full);
        if (citationsEl) bubble.appendChild(citationsEl);
        container.scrollTop = container.scrollHeight;
        return;
    }
    const units = full.match(/\S+\s*|\s+/g) || [full];
    const targetMs = Math.min(2400, Math.max(450, full.length * 6));
    const stepMs = 18;
    const perTick = Math.max(1, Math.ceil(units.length / (targetMs / stepMs)));
    let index = 0;
    chatTyping.body = body;
    chatTyping.bubble = bubble;
    chatTyping.full = full;
    chatTyping.citations = citationsEl || null;
    body.classList.add("is-typing");
    body.setAttribute("aria-busy", "true");
    const tick = () => {
        if (chatTyping.body !== body) return;
        index = Math.min(units.length, index + perTick);
        body.innerHTML = renderChatMarkdown(units.slice(0, index).join(""));
        container.scrollTop = container.scrollHeight;
        if (index < units.length) {
            chatTyping.timer = window.setTimeout(tick, stepMs);
            return;
        }
        stopChatTyping(true);
        container.scrollTop = container.scrollHeight;
    };
    tick();
}

function buildChatCitations(citations) {
    if (!Array.isArray(citations) || !citations.length) return null;
    const box = document.createElement("aside");
    box.className = "chat-citations";
    box.setAttribute("aria-label", "Sources");

    const kicker = document.createElement("p");
    kicker.className = "chat-citations-kicker";
    kicker.textContent = "Sources";
    box.appendChild(kicker);

    const list = document.createElement("ul");
    list.className = "chat-citations-list";
    citations.slice(0, 3).forEach((citation) => {
        const item = document.createElement("li");
        item.className = "chat-citation";
        const title = citation.title || citation.source || "Source";
        const source = String(citation.source || "").trim();
        const host = citationSourceHost(source);

        if (source) {
            const link = document.createElement("a");
            link.className = "chat-citation-title";
            link.href = source;
            link.textContent = title;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            item.appendChild(link);
        } else {
            const name = document.createElement("span");
            name.className = "chat-citation-title";
            name.textContent = title;
            item.appendChild(name);
        }

        const meta = document.createElement("span");
        meta.className = "chat-citation-source";
        const verified = formatVerifiedDate(citation.last_verified);
        const bits = [];
        if (host) bits.push(host);
        if (verified) bits.push(`checked ${verified}`);
        meta.textContent = bits.join(" · ");
        item.appendChild(meta);
        list.appendChild(item);
    });
    box.appendChild(list);
    return box;
}

function addChatMessage(role, text, citations, options) {
    // Assistant bubbles may include a Sources block (title + host) from /api/chat.
    const container = document.getElementById("chat-messages");
    if (!container) return;
    const animate = Boolean(options && options.animate) && role === "assistant";
    const div = document.createElement("div");
    div.className = `chat-bubble ${role}`;

    const label = document.createElement("span");
    label.className = "chat-bubble-label";
    label.textContent = role === "user" ? "You" : "PathStep";
    div.appendChild(label);

    const body = document.createElement("div");
    body.className = "chat-bubble-text";
    const citationsEl = role === "assistant" ? buildChatCitations(citations) : null;
    if (role === "assistant") {
        body.classList.add("chat-md");
        div.appendChild(body);
        container.appendChild(div);
        if (animate) {
            startChatTyping(body, div, text, citationsEl, container);
            return;
        }
        body.innerHTML = renderChatMarkdown(text);
        if (citationsEl) div.appendChild(citationsEl);
    } else {
        body.textContent = text;
        div.appendChild(body);
        container.appendChild(div);
    }
    container.scrollTop = container.scrollHeight;
}

function clearChat() {
    stopChatTyping(false);
    const container = document.getElementById("chat-messages");
    if (container) container.innerHTML = "";
    const input = document.getElementById("chat-input");
    if (input) input.value = "";
    addChatMessage("assistant", CHAT_WELCOME);
    input?.focus();
}

async function restoreChatHistory() {
    const container = document.getElementById("chat-messages");
    if (!container) return;
    stopChatTyping(false);
    try {
        const res = await fetch("/api/chat");
        if (!res.ok) throw new Error("chat history unavailable");
        const data = await res.json();
        const messages = Array.isArray(data.messages) ? data.messages : [];
        if (!messages.length) {
            addChatMessage("assistant", CHAT_WELCOME);
            return;
        }
        container.innerHTML = "";
        messages.forEach((item) => {
            const role = item.role === "user" ? "user" : "assistant";
            addChatMessage(role, item.message || "", item.citations);
        });
    } catch (_err) {
        if (!container.children.length) {
            addChatMessage("assistant", CHAT_WELCOME);
        }
    }
}

function printChat() {
    const container = document.getElementById("chat-messages");
    if (!container || !container.children.length) {
        alert("There is no chat to print yet.");
        return;
    }
    stopChatTyping(true);
    const finish = () => {
        document.body.classList.remove("print-chat");
        window.removeEventListener("afterprint", finish);
    };
    window.addEventListener("afterprint", finish);
    document.body.classList.add("print-chat");
    window.print();
    window.setTimeout(finish, 1000);
}

function setChatOpen(_open) {
    const section = document.getElementById("chat-section");
    section?.scrollIntoView({ behavior: "smooth", block: "start" });
    document.getElementById("chat-input")?.focus();
}

// --- PDF report download ---
async function downloadMatchReport() {
    if (!currentMatches.length) {
        alert("Run a career match first to download a report.");
        return;
    }

    const btn = document.getElementById("download-report-btn");
    if (btn) {
        btn.disabled = true;
        btn.textContent = "Preparing PDF…";
    }

    try {
        const res = await fetch("/api/report", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                matches: currentMatches,
                ecz_summary: currentEczSummary,
                grades: currentGrades,
                interests: currentInterests,
            }),
        });

        if (!res.ok) {
            let message = "Could not generate the PDF report.";
            try {
                const data = await res.json();
                message = data.error || message;
            } catch (_) {
                /* ignore JSON parse errors */
            }
            alert(message);
            return;
        }

        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "pathstep-career-match-report.pdf";
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
    } catch (err) {
        alert("Could not download the PDF report. Please try again.");
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = "Download PDF report";
        }
    }
}

// --- HELSB checker UI ---
function listItems(items) {
    if (!items || !items.length) return "";
    return `<ul class="helsb-result-list">${items.map((item) => `<li>${item}</li>`).join("")}</ul>`;
}

function renderHelsbResult(data) {
    const box = document.getElementById("helsb-result");
    if (!box) return;
    const title =
        data.status === "likely"
            ? "Likely eligible to apply"
            : data.status === "possible"
              ? "Possibly eligible - verify details"
              : "Not likely eligible yet";

    box.className = `helsb-result status-${data.status}`;
    box.innerHTML = `
        <p class="helsb-result-kicker">Advisory result</p>
        <h3 class="helsb-result-title">${title}</h3>
        <p>${data.summary}</p>
        ${data.blockers?.length ? `<p class="helsb-result-label">Blockers</p>${listItems(data.blockers)}` : ""}
        ${data.warnings?.length ? `<p class="helsb-result-label">Warnings</p>${listItems(data.warnings)}` : ""}
        ${data.reasons?.length ? `<p class="helsb-result-label">What looks good</p>${listItems(data.reasons)}` : ""}
        ${data.next_steps?.length ? `<p class="helsb-result-label">Next steps</p>${listItems(data.next_steps)}` : ""}
        <p class="disclaimer mb-0">${data.disclaimer || ""}</p>
    `;
    box.classList.remove("d-none");
}

async function loadRankingsDisclaimer() {
    try {
        const res = await fetch("/api/universities");
        if (!res.ok) return;
        const data = await res.json();
        const el = document.getElementById("rankings-disclaimer");
        if (el && data.disclaimer && !el.textContent.trim()) {
            el.textContent = data.disclaimer;
        }
    } catch (_err) {
        /* server-rendered table is enough */
    }
}

// --- Form submit handlers ---
let matchRequestId = 0;

async function requestCareerMatches({ fromForm = false } = {}) {
    // POST /api/manual-entry; fromForm shows inline errors on the grade form.
    currentGrades = collectGrades();
    currentInterests = collectInterests();
    hideGradeFeedback("upload-grade-feedback");

    const check = validateMatchingGrades(currentGrades);
    if (!check.ok) {
        if (fromForm) {
            showGradeFeedback(check, "grade-feedback");
        }
        return;
    }
    hideGradeFeedback("grade-feedback");

    const requestId = ++matchRequestId;
    const res = await fetch("/api/manual-entry", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ grades: currentGrades, interests: currentInterests }),
    });
    if (requestId !== matchRequestId) return;

    let data = {};
    try {
        data = await res.json();
    } catch (_err) {
        data = { error: "Server error while matching. Try again." };
    }

    if (!res.ok) {
        if (fromForm) {
            showGradeFeedback(
                {
                    error: data.error || "Submission failed",
                    checks: data.checks || check.checks,
                    issues: data.issues || [],
                },
                "grade-feedback"
            );
        }
        return;
    }

    currentMatches = data.matches;
    renderMatches(currentMatches, data.ecz_summary);
}

document.getElementById("manual-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    await requestCareerMatches({ fromForm: true });
});

document.getElementById("upload-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fileInput = document.getElementById("slip-file");
    const status = document.getElementById("upload-status");

    if (!fileInput.files.length) {
        setUploadStatus("Please select a file.", "error");
        return;
    }

    const selected = fileInput.files[0];
    const localError = validateUploadFile(selected);
    if (localError) {
        setUploadStatus(localError, "error");
        document.getElementById("upload-scan-btn").disabled = true;
        return;
    }

    const formData = new FormData();
    formData.append("file", selected);
    setUploadStatus("Scanning your results slip…", "busy");
    document.getElementById("upload-scan-btn").disabled = true;

    const res = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
        setUploadStatus(data.error || "Upload failed", "error");
        document.getElementById("upload-scan-btn").disabled = false;
        return;
    }

    currentGrades = data.grades;
    setEnteredGradesFromObject(currentGrades);

    const extractedCount = Object.keys(currentGrades).length;
    setUploadStatus(
        `Extracted ${extractedCount} subject${extractedCount === 1 ? "" : "s"}. Review them on the Manual tab, then click Get Career Matches.`,
        "success"
    );
    document.getElementById("upload-scan-btn").disabled = false;

    // US-B1: review OCR grades before matching - switch to manual entry
    const manualTab = document.getElementById("manual-tab");
    if (manualTab && window.bootstrap?.Tab) {
        window.bootstrap.Tab.getOrCreateInstance(manualTab).show();
    } else {
        manualTab?.click();
    }

    const gradeHint = document.getElementById("grade-entry-hint");
    if (gradeHint) {
        setEntryHint(
            "OCR grades loaded. Check each subject, edit if needed, then get matches.",
            "success"
        );
    }

    document.getElementById("manual-form")?.scrollIntoView({
        behavior: "smooth",
        block: "start",
    });
});

// --- Upload dropzone helpers ---
function setUploadStatus(message, kind) {
    const status = document.getElementById("upload-status");
    status.textContent = message || "";
    status.className = "upload-status";
    if (kind === "error") status.classList.add("is-error");
    if (kind === "success") status.classList.add("is-success");
    if (kind === "busy") status.classList.add("is-busy");
}

function getMaxUploadBytes() {
    const form = document.getElementById("upload-form");
    const mb = Number(form?.dataset?.maxUploadMb || 5);
    return (Number.isFinite(mb) && mb > 0 ? mb : 5) * 1024 * 1024;
}

function getMaxUploadMb() {
    return Math.round(getMaxUploadBytes() / (1024 * 1024));
}

function validateUploadFile(file) {
    if (!file) {
        return "Please select a file.";
    }
    const allowed = [".jpg", ".jpeg", ".png", ".pdf", ".tiff", ".bmp"];
    const name = String(file.name || "").toLowerCase();
    const ext = name.includes(".") ? `.${name.split(".").pop()}` : "";
    if (!allowed.includes(ext)) {
        return `Unsupported file type: ${ext || "unknown"}. Use JPG, PNG, PDF, TIFF, or BMP.`;
    }
    if (file.size > getMaxUploadBytes()) {
        return `File is too large (${formatBytes(file.size)}). Maximum size is ${getMaxUploadMb()} MB for photos and PDFs.`;
    }
    return "";
}

function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function clearUploadSelection() {
    const fileInput = document.getElementById("slip-file");
    const dropzone = document.getElementById("upload-dropzone");
    fileInput.value = "";
    document.getElementById("upload-idle").classList.remove("d-none");
    document.getElementById("upload-preview").classList.add("d-none");
    dropzone.classList.remove("has-file", "is-dragover");
    document.getElementById("upload-scan-btn").disabled = true;
    document.getElementById("upload-thumb").style.backgroundImage = "";
    document.getElementById("upload-thumb").textContent = "";
    setUploadStatus("", "");
}

function showSelectedFile(file) {
    if (!file) {
        clearUploadSelection();
        return;
    }

    const sizeError = validateUploadFile(file);
    if (sizeError) {
        clearUploadSelection();
        setUploadStatus(sizeError, "error");
        return;
    }

    const dropzone = document.getElementById("upload-dropzone");
    const thumb = document.getElementById("upload-thumb");
    document.getElementById("upload-idle").classList.add("d-none");
    document.getElementById("upload-preview").classList.remove("d-none");
    document.getElementById("upload-file-name").textContent = file.name;
    document.getElementById("upload-file-size").textContent = formatBytes(file.size);
    document.getElementById("upload-scan-btn").disabled = false;
    dropzone.classList.add("has-file");
    setUploadStatus(`Ready to scan (max ${getMaxUploadMb()} MB).`, "success");

    const ext = (file.name.split(".").pop() || "").toUpperCase();
    thumb.textContent = "";
    thumb.style.backgroundImage = "";

    if (file.type.startsWith("image/")) {
        const url = URL.createObjectURL(file);
        thumb.style.backgroundImage = `url("${url}")`;
    } else {
        thumb.textContent = ext || "FILE";
    }
}

(function initUploadDropzone() {
    const dropzone = document.getElementById("upload-dropzone");
    const fileInput = document.getElementById("slip-file");
    if (!dropzone || !fileInput) return;

    fileInput.addEventListener("change", () => {
        showSelectedFile(fileInput.files[0]);
    });

    document.getElementById("upload-clear").addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        clearUploadSelection();
    });

    ["dragenter", "dragover"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add("is-dragover");
        });
    });

    ["dragleave", "drop"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove("is-dragover");
        });
    });

    dropzone.addEventListener("drop", (e) => {
        const files = e.dataTransfer?.files;
        if (!files?.length) return;
        const transfer = new DataTransfer();
        transfer.items.add(files[0]);
        fileInput.files = transfer.files;
        showSelectedFile(fileInput.files[0]);
    });
})();

(function initManualSubjectEntry() {
    const subjectSelect = document.getElementById("entry-subject");
    const gradeSelect = document.getElementById("entry-grade");
    const clearBtn = document.getElementById("clear-grades");
    const list = document.getElementById("entered-grades-list");
    const dataEl = document.getElementById("manual-subjects-data");
    const groupsEl = document.getElementById("manual-subject-groups-data");
    const quickWrap = document.getElementById("subject-quick");
    const gradePicks = document.getElementById("grade-picks");
    if (!subjectSelect || !gradeSelect || !dataEl) return;

    try {
        availableSubjects = JSON.parse(dataEl.textContent);
    } catch (_err) {
        availableSubjects = [];
    }

    try {
        subjectGroups = groupsEl ? JSON.parse(groupsEl.textContent) : [];
    } catch (_err) {
        subjectGroups = [];
    }

    function resetPickers() {
        subjectSelect.value = "";
        gradeSelect.value = "";
        refreshSubjectQuick();
        syncGradePicks();
        subjectSelect.focus();
    }

    function tryAddFromPickers() {
        if (!subjectSelect.value || gradeSelect.value === "") return false;
        const added = addGradeEntry(subjectSelect.value, gradeSelect.value);
        if (added) resetPickers();
        return added;
    }

    function chooseSubject(subject) {
        if (!subject) {
            refreshSubjectQuick();
            return;
        }
        subjectSelect.value = subject;
        refreshSubjectQuick();
        if (gradeSelect.value !== "") {
            tryAddFromPickers();
            return;
        }
        setEntryHint("Now tap a grade to add it.");
    }

    function chooseGrade(grade) {
        gradeSelect.value = String(grade);
        syncGradePicks();
        if (subjectSelect.value) {
            tryAddFromPickers();
            return;
        }
        setEntryHint("Now choose a subject.");
    }

    subjectSelect.addEventListener("change", () => {
        chooseSubject(subjectSelect.value);
    });

    subjectSelect.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            tryAddFromPickers();
        }
    });

    quickWrap?.addEventListener("click", (event) => {
        const btn = event.target.closest("[data-quick-subject]");
        if (!btn || btn.disabled) return;
        chooseSubject(btn.getAttribute("data-quick-subject"));
    });

    gradePicks?.addEventListener("click", (event) => {
        const btn = event.target.closest("[data-grade]");
        if (!btn || btn.disabled) return;
        chooseGrade(btn.getAttribute("data-grade"));
    });

    list?.addEventListener("click", (event) => {
        const btn = event.target.closest("[data-remove-subject]");
        if (!btn) return;
        removeGradeEntry(btn.getAttribute("data-remove-subject"));
    });

    list?.addEventListener("change", (event) => {
        const select = event.target.closest("[data-edit-subject]");
        if (!select) return;
        updateGradeEntry(select.getAttribute("data-edit-subject"), select.value);
    });

    clearBtn?.addEventListener("click", () => {
        enteredGrades = [];
        renderEnteredGradesList();
        resetPickers();
        setEntryHint("All subjects cleared.");
        hideGradeFeedback("grade-feedback");
        document.querySelectorAll(".interest-chip[data-interest]").forEach((chip) => {
            chip.setAttribute("aria-pressed", "false");
        });
        clearCustomInterests();
        currentInterests = [];
    });

    renderEnteredGradesList();
    setEntryHint(DEFAULT_ENTRY_HINT);
})();

document.getElementById("helsb-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
        is_zambian_citizen: document.getElementById("helsb-citizen").value === "true",
        has_admission_offer: document.getElementById("helsb-admission").value === "true",
        institution: document.getElementById("helsb-institution").value,
        credits_count: parseInt(document.getElementById("helsb-credits").value, 10),
        english_grade: parseInt(document.getElementById("helsb-english").value, 10),
        household_income_band: document.getElementById("helsb-income").value,
        already_funded: document.getElementById("helsb-funded").value === "true",
    };

    const res = await fetch("/api/helsb-check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
        alert(data.error || "HELSB check failed");
        return;
    }
    renderHelsbResult(data);
});

async function askChatQuestion(question) {
    // Send question plus current grades/matches so RAG stays consistent with the cards.
    const text = String(question || "").trim();
    if (!text) return;

    const input = document.getElementById("chat-input");
    const sendBtn = document.querySelector("#chat-form .chat-send");
    stopChatTyping(true);
    addChatMessage("user", text);
    if (input) input.value = "";
    if (sendBtn) sendBtn.disabled = true;
    setChatPending(true);

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                question: text,
                grades: currentGrades,
                matches: currentMatches,
            }),
        });
        const data = await res.json();
        setChatPending(false);
        addChatMessage(
            "assistant",
            data.answer || data.error || "No response.",
            data.citations,
            { animate: true }
        );
    } catch (_err) {
        setChatPending(false);
        addChatMessage("assistant", "Could not reach chat. Try again.", null, { animate: true });
    } finally {
        if (sendBtn) sendBtn.disabled = false;
        input?.focus();
    }
}

document.getElementById("chat-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("chat-input");
    await askChatQuestion(input?.value);
});

document.getElementById("chat-samples")?.addEventListener("click", async (e) => {
    const button = e.target.closest("[data-chat-sample]");
    if (!button) return;
    document.querySelectorAll(".chat-sample.is-asked").forEach((el) => el.classList.remove("is-asked"));
    button.classList.add("is-asked");
    document.getElementById("chat-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
    await askChatQuestion(button.getAttribute("data-chat-sample") || "");
});

function closeMobileNav() {
    const collapse = document.getElementById("pp-navbar");
    if (!collapse?.classList.contains("show")) return;
    const instance = window.bootstrap?.Collapse?.getInstance(collapse);
    if (instance) {
        instance.hide();
        return;
    }
    collapse.classList.remove("show");
}

function prefersReducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function hasCrossDocumentViewTransitions() {
    try {
        return CSS.supports("at-rule", "@view-transition");
    } catch (_err) {
        return false;
    }
}

function isInternalPageLink(anchor) {
    if (!anchor || anchor.target === "_blank" || anchor.hasAttribute("download")) return false;
    const raw = anchor.getAttribute("href");
    if (!raw || raw.startsWith("mailto:") || raw.startsWith("tel:") || raw.startsWith("javascript:")) {
        return false;
    }
    let url;
    try {
        url = new URL(anchor.href, window.location.href);
    } catch (_err) {
        return false;
    }
    if (url.origin !== window.location.origin) return false;
    if (url.pathname === window.location.pathname && url.search === window.location.search) {
        return false;
    }
    return url.protocol === "http:" || url.protocol === "https:";
}

function initPageTransitions() {
    if (prefersReducedMotion()) return;

    const nativeMpa = hasCrossDocumentViewTransitions();
    if (!nativeMpa) {
        document.documentElement.classList.add("pp-enter");
        window.setTimeout(() => document.documentElement.classList.remove("pp-enter"), 260);
    }

    window.addEventListener("pageshow", (event) => {
        if (event.persisted) document.documentElement.classList.remove("pp-leave");
    });

    if (nativeMpa) return;

    let leaving = false;
    document.addEventListener("click", (event) => {
        if (leaving || event.defaultPrevented || event.button !== 0) return;
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        const anchor = event.target.closest("a[href]");
        if (!isInternalPageLink(anchor)) return;
        event.preventDefault();
        leaving = true;
        closeMobileNav();
        document.documentElement.classList.add("pp-leave");
        const href = anchor.href;
        window.setTimeout(() => {
            window.location.href = href;
        }, 140);
    });
}

function initNavScroll() {
    const nav = document.querySelector(".navbar-pathstep");
    if (!nav) return;
    const links = [...nav.querySelectorAll(".nav-link[href^='#']")];
    const sections = links
        .map((link) => document.querySelector(link.getAttribute("href")))
        .filter(Boolean);

    const update = () => {
        nav.classList.toggle("is-scrolled", window.scrollY > 16);
        const mark = window.scrollY + 96;
        let currentId = "";
        let bestTop = -1;
        sections.forEach((section) => {
            if (section.offsetTop <= mark && section.offsetTop >= bestTop) {
                bestTop = section.offsetTop;
                currentId = section.id;
            }
        });
        links.forEach((link) => {
            const active = link.getAttribute("href") === `#${currentId}`;
            link.classList.toggle("is-active", active);
            if (active) link.setAttribute("aria-current", "true");
            else link.removeAttribute("aria-current");
        });
    };

    links.forEach((link) => {
        link.addEventListener("click", closeMobileNav);
    });
    window.addEventListener("scroll", update, { passive: true });
    update();
}

document.getElementById("open-chat-nav")?.addEventListener("click", () => {
    closeMobileNav();
    setChatOpen(true);
});
document.getElementById("print-chat")?.addEventListener("click", printChat);
document.getElementById("clear-chat")?.addEventListener("click", clearChat);
document.getElementById("clear-matches")?.addEventListener("click", clearMatches);
document.getElementById("download-report-btn")?.addEventListener("click", downloadMatchReport);

// --- Boot ---
initNavScroll();
initPageTransitions();
loadRankingsDisclaimer();
updateChatContext();
if (document.getElementById("chat-messages")) {
    restoreChatHistory();
}
