# Scientific chart regression suite

Run in a disposable checkout with Python 3.10+, Matplotlib >=3.7,<4, Pillow, NumPy, PyMuPDF and Node 20+. For the independent SVG renderer install @resvg/resvg-wasm 2.6.2 and set RESVG_WASM_DIR to its directory containing index.mjs and index_bg.wasm.

    python test_chart.py
    python test_panels.py
    python test_audit.py

The tests generate synthetic CSV files, SVG/PNG/PDF outputs and JSON reports. The Chinese font check runs when Microsoft YaHei is available. To reproduce the diagnostic comparison, set CHART_BASELINE to a separate scripts directory from commit 0b5fdb2. Without that directory the current assertions still run.

evals.json contains additional agent prompts and observable criteria following the [Agent Skills evaluation guide](https://github.com/agentskills/agentskills/blob/main/docs/skill-creation/evaluating-skills.mdx) and [Anthropic skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator). Supply the matching synthetic tables from test_audit.py when running these prompts. Compare the same input, model, tools and budget in fresh sessions with and without the Skill. Record elapsed time, intervention count, artifact checks and visual judgment separately. The Python tests measure helper behavior only. They do not run agents or estimate competition scores.
