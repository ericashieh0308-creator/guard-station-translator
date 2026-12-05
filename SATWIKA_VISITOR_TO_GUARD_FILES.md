# Satwika Kancharana — Visitor-to-Guard Contribution

**Project:** Multilingual Guard Station Communication Assistant (NYU SPS Capstone)  
**Contributor:** Satwika Kancharana  
**Assigned workstream:** **Visitor-to-Guard** (visitor speech / text → guard-facing English)  
**Status:** Component prototype and preliminary six-language pilot; integration pending

This index identifies Satwika's code and reports. Filenames follow the same snake_case / UPPERCASE_README style as the teammate's **Guard-to-Visitor** modules, while using the **visitor_to_guard** prefix to prevent ambiguity or broken imports.

| File | Ownership / purpose |
|---|---|
| `visitor_to_guard.py` | **Satwika — Visitor-to-Guard:** Faster Whisper small, automatic language detection, M2M100 to English |
| `visitor_to_guard_gradio.py` | **Satwika — Visitor-to-Guard:** standalone Gradio audio and typed-input demonstration |
| `visitor_batch_evaluate.py` | **Satwika — Visitor-to-Guard:** CSV-driven batch audio testing |
| `visitor_to_guard_demo.ipynb` | **Satwika — Visitor-to-Guard:** Colab pilot notebook |
| `VISITOR_TO_GUARD_README.md` | **Satwika — Visitor-to-Guard:** setup, usage, integration API |
| `Visitor_to_Guard_Pilot_Report.md` | **Satwika — Visitor-to-Guard:** 8-recording six-language observations and limitations |
| `visitor_to_guard_requirements.txt` | **Satwika — Visitor-to-Guard:** component dependencies |

**Team boundary:** The `guard_to_visitor*.py` files and related guard-facing UI belong to the teammate's Guard-to-Visitor workstream (see their separate PRs). Satwika's PR does not replace or claim ownership of those files. The end-to-end combined application is shared integration work.

**Note:** These files exist on the `visitor-to-guard-pilot-evaluation` branch and in **PR #1** until the team merges that PR into `main`. The standalone Gradio file and full end-to-end integration still need acceptance testing.
