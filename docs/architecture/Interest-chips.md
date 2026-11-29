# Interest chips

Each interest chip is **one career type only**. Tapping a chip filters matches to that type. Selecting more than one chip includes each selected type (OR).

This is a fixed catalog, not a list scraped from overlapping JSON tags. Soft tags such as `Problem solving` or `Helping people` on a career record do **not** control who appears in the list. Those tags only nudge ranking after a career has already passed the filter.

## Chip → career type

| Chip | Shows only (`career_field` or named career) | Also matches if the user types |
| --- | --- | --- |
| Health | Health | health, medicine, medical, nursing, doctor, clinical |
| Engineering | Engineering | engineering, engineer |
| Science | Natural Sciences | science, sciences, geology |
| Technology | Software Engineer plus Technology-field careers (Cyber Security, IT, Network Engineer, IT Support, Data Analyst) | technology, tech, software, computing, it |
| Business | Business | business, finance, accounting, commerce |
| Economics | Economist (Business field; still appears under Business) | economics, economist |
| Agriculture | Agriculture | agriculture, farming, veterinary |
| Teaching | Education | teaching, teacher, education |
| Law | Legal | law, legal, justice, lawyer |
| Arts and Design | Arts, plus Architect | art, arts, arts and design, design, photography, architecture, architect |
| Media & Communications | Media | writing, media, journalism, communications |
| Hospitality | Hospitality | hospitality, tourism, hotel, travel |
| Aviation | Aviation (pilot, aircraft maintenance, air traffic) | aviation, pilot, flying, aircraft, zasti, air traffic |
| Trades | Trades (TEVET skill courses) | trades, skills, tevet, trade, vocational, electrician, plumbing |
| Helping people | Social Sciences | helping people, social work, community |

Example: **Engineering** returns Mining, Civil, Mechanical, Electrical, Software, Architect, and Quantity Surveyor. It does not return Medical Doctor or Geologist. **Arts and Design** also returns Architect (still an Engineering-field card), plus Graphic Designer and Photographer.

## How a tap is resolved

1. The chip label (or a typed alias) is looked up in `INTEREST_CATALOG`.
2. A career is included only if its `career_field` is in that chip’s `fields`, or its name is in that chip’s `careers`.
3. Unknown typed text (via **Other**) matches a career name as a **whole word** (for example `mining` → Mining Engineer), or an exact field name. It does not use loose substring matching.

If grades are already entered, tapping a chip refreshes matches immediately.

## Keeping the mapping accurate

- Give every new career the correct `career_field` in `data/zambian_careers.json`.
- Add or change chips only in `INTEREST_CATALOG` in `career_guidance/services/career_data.py`.
- One chip should map to one field, or to one named career (as Technology does).
- Do not reuse cross-cutting tags for filtering.

Source of truth: `career_guidance/services/career_data.py` (`INTEREST_CATALOG`). Filter logic: `career_guidance/services/career_engine.py` (`career_matches_interests`).

Related: [UML and architecture](UML_AND_ARCHITECTURE.md) · [Design and testing](../testing/DESIGN_AND_TESTING.md)
