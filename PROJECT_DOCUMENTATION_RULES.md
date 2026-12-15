# PROJECT_DOCUMENTATION_RULES (12 niyam)

Har AI aur insaan in niyamon ko maane. `scripts/validate_docs.py` inme se kai jaanchta hai.

1. **Pehle padho.** Kaam se pehle `AI_HANDOVER.md`. Phir levels: L2 `MASTER_PROJECT_DOCUMENTATION.md`
   ka ek section, L3 `DOCUMENTATION/MODULES/<x>.md`, L4 sirf zaroori source lines.
2. **Code badla = docs badle.** Code ka koi bhi badlaav us module doc me usi kaam me likho.
   Docs updated hue bina task "done" mat bolo.
3. **Function index auto hai.** `python scripts/gen_function_index.py` chalao. `DOCUMENTATION/FUNCTION_INDEX.md`
   haath se mat likho.
4. **Line numbers sirf FUNCTION_INDEX me.** Module docs me function ka naam (backticks me, `()` ke saath) aur file likho,
   line number nahi (wo jaldi purana hota hai).
5. **Sach likho.** Jo padha nahi ya verify nahi kiya, use "andaza" ya "jaancha nahi" likho.
   Coverage report me 100% tabhi jab sach me jaancha ho.
6. **Append-only history.** `DOCUMENTATION/CHANGELOG.md` aur `DOCUMENTATION/DEVELOPMENT_HISTORY.md`
   me sirf neeche jodo. Purani line kabhi mat badlo ya mitao.
7. **Secrets kabhi nahi.** Docs me key, token, password ki value nahi. Sirf variable ka naam.
8. **Har code file kisi module doc me.** Nayi `.py`/`.js`/`.yml`/`.sql` file ho to uska naam
   (poora path, backticks me) sahi module doc ki files table me daalo.
9. **Path aur naam sahi.** Docs me likha har path repo me ho, har function naam source me ho, har link
   chale. Jo file sirf PC par hai (git-ignored) wo chal jaati hai.
10. **Chhota rakho.** `CLAUDE.md` ~60 lines, `AI_HANDOVER.md` 300 lines tak. Detail neeche ke levels me.
11. **Handover update.** Har session ke baad `AI_HANDOVER.md` ke "Latest update", "Pending",
    "Known bugs" update karo; adhoora docs kaam `DOCUMENTATION/PROGRESS.md` me.
12. **Aakhri jaanch.** Kaam ke ant me `python scripts/validate_docs.py` (0 errors). Last reply me
    `Docs updated: <files>` line.
