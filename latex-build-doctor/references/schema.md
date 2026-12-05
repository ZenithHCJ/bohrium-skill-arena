
# LaTeX build helper: inputs, outputs and failure interpretation

The CLI consumes a real `.tex` main file and a fresh output directory. It writes
`build.json`, one `pass-N.log` per TeX pass and the actual PDF only when the
engine produced one. Existing PDFs in the output directory are rejected so a
stale artifact cannot be mistaken for a new build.

## Status meanings

| `status` | Meaning | What the Agent must still do |
|-|-|-|
| `success` | exit 0, `%PDF-` header present, no unresolved reference, glyph or error line | Render the PDF and inspect formulas, tables and floats |
| `partial` | a PDF exists but references, glyphs or reruns are unresolved, or no engine was available | Report the unresolved item; never present the PDF as the finished deliverable |
| `failed` | no usable PDF (`missing_main_file`, `output_directory_contains_existing_pdf_use_fresh_directory`, non-zero exit) | Fix the root error in a new attempt directory |

`pdf_header_valid` only means the first five bytes are `%PDF-`. It does not mean
the page content is correct.

## Engine selection

1. An explicit `--engine` always wins.
2. With `--engine auto`, a main-file declaration `% !TeX program = xelatex`
   (or `latexmk`, `tectonic`, `pdflatex`, `lualatex`) is honored; an unavailable
   declared engine returns `partial` with `reason: tex_engine_unavailable`
   instead of silently switching engines.
3. With no declaration, `auto` tries `latexmk`, `tectonic`, `pdflatex` in that
   order and reports which one actually ran in `engine`.

## Diagnostic classes in `build.json`

`passes[].diagnostics` separates five classes. Only the first blocks success:

- `error` — TeX `!` errors, `LaTeX Error:`, `Emergency stop`, and `file:line:`
  messages that are not package/class/LaTeX warnings and not over/underfull box
  notices. `Package hyperref Warning: ...` is deliberately not an error.
- `undefined_reference`, `rerun_needed`, `missing_character` — block `success`
  even when exit code is 0; they are real defects in the artifact.
- `overfull_box` — reported, does not block; inspect the rendered page.

## Handling a bibliography

The direct-engine loop does not run BibTeX/Biber. If `.bcf`/`.aux` shows pending
bibliography work, run the project's own backend in the build directory and
rerun TeX. Do not delete citations to silence warnings.

## Minimal synthetic example (illustrative, not a case answer)

`main.tex` with `Equation~\ref{eq:x}` and `\begin{equation}x=1\label{eq:x}\end{equation}`:
build once, then verify the reference resolves in the rendered PDF. Add a
misspelled command to demonstrate a genuinely failing build, repair it and
rebuild in a different output directory.
