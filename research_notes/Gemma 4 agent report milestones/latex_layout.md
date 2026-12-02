# LaTeX layout: reproducing the Gemma 4 technical report style

How these notes were made. The PDF was copied to `/private/tmp/claude-501/gemma4pdf/pdf/` and
measured with `pdfplumber` (fonts, sizes, colours, rule widths, text-block coordinates) and
rendered to PNG with `pypdfium2` for visual inspection (poppler and TeX are **not installed** on
this machine). The arXiv LaTeX source of the same report (and of Gemma 3) was then downloaded,
which contains the actual class file `googledeepmind.cls`; the measurements and the class agree,
so the numbers below are exact rather than estimated. Nothing was compiled: there is no
`pdflatex`, `latexmk`, `tectonic` or `kpsewhich` on the machine, so the skeleton in Q4 is
**untested**.

Source shorthand used below:
- **[PDF]** = measurements of `/Users/taikiinomata/Downloads/Gemma4.pdf` (arXiv 2607.02770v2) — [arXiv abs](https://arxiv.org/abs/2607.02770)
- **[CLS]** = `googledeepmind.cls` from the arXiv source tarball — [arXiv source 2607.02770](https://arxiv.org/src/2607.02770) (identical file in [Gemma 3 source 2503.19786](https://arxiv.org/src/2503.19786))
- **[MAIN]** = `main.tex` / `contributions.tex` / `00README.json` from the same tarball — [arXiv source 2607.02770](https://arxiv.org/src/2607.02770)

---

## Q1. Anatomy of the reference PDF

### Takeaway
The look comes from a house class built on `extarticle`, set in 11 pt **XCharter** (a Charter
clone) with matching `newtxmath` math and Latin Modern Mono code. Margins are 22 mm left and right
and 30 mm top and bottom on A4, with two columns 15 pt apart. Section headings are 13 pt bold and
numbered "1."; captions sit below and read "Table 1 | ...". Links are plain blue, header and footer
rules are 1 pt gray, tables use booktabs, and citations are author-year (natbib + `abbrvnat`). Only
the title/abstract block and `figure*`/`table*` floats span both columns. The contributor lists
and the appendix switch to one column with `\onecolumn`.

### Cited Findings

**Document class, engine, page**
- The root is `\documentclass[11pt, a4paper, logo, twocolumn, copyright]{googledeepmind}`, and the class loads `extarticle` underneath — [MAIN](https://arxiv.org/src/2607.02770), [CLS](https://arxiv.org/src/2607.02770)
- The report is compiled with **pdflatex** on TeX Live 2025: `00README.json` says `"compiler": "pdflatex"` and the PDF banner reads "pdfTeX ... TeX Live 2025" — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Page size is 595.28 × 841.89 pt, which is **A4**. The PDF has 17 pages — [PDF](https://arxiv.org/abs/2607.02770)
- The class header says the template is released under **CC BY-SA 4.0**. Its options are `10/11/12pt, a4paper, twocolumn, logo, address, copyright, nonumbering, internal` — [CLS](https://arxiv.org/src/2607.02770)

**Margins and grid (measured, and set exactly in the class)**
- Class geometry: `left=2.2cm, right=2.2cm, top=3cm, bottom=3cm, headheight=40pt, headsep=20pt, a4paper`, plus `\columnsep=15pt` — [CLS](https://arxiv.org/src/2607.02770)
- Measured: full-width rules run from x = 62.4 to 532.9 pt, so `\textwidth` ≈ 470.5 pt = 166 mm (210 mm minus 2 × 22 mm). A rule in the left column runs from 62.5 to 290.1 pt, so `\columnwidth` ≈ 227.7 pt ≈ 80.3 mm ≈ 3.16 in. The right column starts at x ≈ 305, which gives a gap of about 15 pt — [PDF](https://arxiv.org/abs/2607.02770)
- Measured body baseline-to-baseline distance is **13.55 pt** (the standard 11 pt `\baselineskip` of 13.6 pt), which gives about 49 lines per column — [PDF](https://arxiv.org/abs/2607.02770)
- Paragraph spacing: `\parskip = 0.5\baselineskip`, with the normal paragraph indent kept, so a paragraph is marked both by indentation and by half a line of space — [CLS](https://arxiv.org/src/2607.02770)

**Fonts (measured with pdfplumber; class lines quoted)**
- Body: `XCharter-Roman` / `-Italic` / `-Bold` at 10.91 pt (11 pt nominal); about 31.5k of the roughly 37k glyphs in the PDF are XCharter. The class loads `\RequirePackage{XCharter}` and `\RequirePackage[xcharter,bigdelims,vvarbb]{newtxmath}` (fonts `XCharterMathMI`, `txsys`) — [PDF](https://arxiv.org/abs/2607.02770), [CLS](https://arxiv.org/src/2607.02770)
- Typewriter: `LMMono9/10-Regular` comes from `\RequirePackage[scaled=1.1]{zlmtt}`, which scales Latin Modern Mono up to match Charter's x-height — [CLS](https://arxiv.org/src/2607.02770)
- Figure-internal labels use Google Sans (the figures are vector PDFs with their own fonts), so figure text is sans-serif while the body is serif — [PDF](https://arxiv.org/abs/2607.02770)
- Custom sizes defined in the class match the measurements exactly:

| Element | Class definition | Measured |
|---|---|---|
| Title | `\bfseries\fontsize{21}{23}` | XCharter-Bold 20.92 pt |
| Author line | `\bfseries\fontsize{9}{13}` (authblk `\Authfont`) | Bold 8.97 pt |
| Abstract | `\bfseries\linespread{1.2}\fontsize{10}{12}` | Bold 9.96 pt, 14.35 pt leading (= 12 × 1.2) |
| Section heading | `\bfseries\fontsize{13}{14}` | Bold 12.95 pt |
| Subsection | `\bfseries` at body size | Bold 10.91 pt |
| Subsubsection | `\bfseries\itshape` | (not used in Gemma 4) |
| Running header / footer / page number / date | `\fontsize{8}{10}` (date italic) | Roman/Italic 7.97 pt |

  — [CLS](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Tables are mostly set at body size. Dense ones use `\footnotesize` or `\resizebox{\textwidth}{!}{...}`, which explains the odd measured sizes of 9.69, 9.25 and 8.97 pt — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)

**Title block (page 1, full width)**
- The Google DeepMind logo sits at top left, 90 pt wide (measured image box 65–155 × 49–61 pt). The date is at top right in italic 8 pt **ISO format** (YYYY-MM-DD), fixed with `\renewcommand{\today}{...}`. A 1 pt gray rule runs under the header — [PDF](https://arxiv.org/abs/2607.02770), [CLS](https://arxiv.org/src/2607.02770), [MAIN](https://arxiv.org/src/2607.02770)
- The title is left-aligned and ragged-right. The author line ("Gemma Team, Google DeepMind" with a superscript 1) follows, then a single **bold** abstract paragraph running the full text width. All of this sits inside `\twocolumn[ ... ]`, the standard trick for a full-width block above the two columns. The title and author are in an `adjustwidth` with a 24 pt right indent — [CLS](https://arxiv.org/src/2607.02770)
- The abstract has no "Abstract" heading. It is a bold paragraph that, unusually, is written **in the preamble** (`\begin{abstract}...\end{abstract}` before `\begin{document}`). The class captures it and prints it inside `\maketitle`, and it forbids nested `\begin...\end` inside the abstract — [MAIN](https://arxiv.org/src/2607.02770), [CLS](https://arxiv.org/src/2607.02770)
- The first-page footer (left) carries the author footnote text in 8 pt (pointer to the contributions section and a contact address) and a "© year Google DeepMind. All rights reserved" line from the `copyright` option. There is no page number on page 1 — [PDF](https://arxiv.org/abs/2607.02770), [CLS](https://arxiv.org/src/2607.02770)
- The vertical gray "arXiv:2607.02770v2 [cs.CL] ..." stamp in the left margin is added by arXiv (Times-Roman, 50 % gray). It is not part of the template — [PDF](https://arxiv.org/abs/2607.02770)

**Running header and footer (pages 2+)**
- The header shows the document title centred in 8 pt, with a **1 pt gray rule** below (measured width 0.996 pt, stroke gray 0.5). The footer has a 1 pt gray rule above and the page number at the right in 8 pt. This is done with `fancyhdr`: `\headrulewidth=\footrulewidth=1pt`, and the rules are recoloured with `\color{gray}` — [PDF](https://arxiv.org/abs/2607.02770), [CLS](https://arxiv.org/src/2607.02770)

**Sections**
- Numbering looks like "1. Introduction", "2.1. Vision modality" (a trailing period after the number, then a 0.5 em gap), via `titlesec`. Spacing: section `3ex plus4pt minus3pt` before and `5pt` after; subsection `2.5ex plus3pt minus2pt` / `2pt`; subsubsection `2ex plus2.5pt minus1.5pt` / `2pt` — [CLS](https://arxiv.org/src/2607.02770)
- Below subsection level, the report uses **run-in bold lead-ins** (`\noindent\textbf{Training data.}` and similar) and one `\paragraph{...}`, rather than deeper numbered levels. Bullet lists use `itemize[itemsep=1pt,leftmargin=10pt]` with bold lead phrases — [MAIN](https://arxiv.org/src/2607.02770)
- "References" and "Appendix" are unnumbered (`\section*{Appendix}`) and use the same 13 pt bold style — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)

**Figures and tables**
- **Captions sit below** both tables and figures, in the format "Table 1 | text" and "Figure 2 | text". The label is not bold, and the caption is at body size and left-aligned even when it is short. The class does this with `\DeclareCaptionLabelSeparator{pipe}{ $\vert$ }` and `\captionsetup{labelfont={}, labelsep=pipe, singlelinecheck=off}` — [CLS](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Tables use **booktabs**. Measured rule widths are 0.868 pt top/bottom (`\toprule`/`\bottomrule`), 0.542 pt mid (`\midrule`) and 0.325 pt partial (`\cmidrule`), which are booktabs' default 0.08/0.05/0.03 em. There are no vertical rules. Group rows are separated by `\midrule`, and the model names in the first column are bold — [PDF](https://arxiv.org/abs/2607.02770)
- Placement in the source: results tables wider than a column use `table*` with `[t]`/`[th!]` (they land at the top of a page). Small tables use in-column `table` with `[h!]` or `[t!]`. The single in-column figure uses `figure[t]`. Appendix floats use `[H]` (from `float`) because the appendix is one-column. Spacing is tuned per table with `\setlength{\tabcolsep}{4–7pt}` — [MAIN](https://arxiv.org/src/2607.02770)
- Colour inside content: two rows of the Arena leaderboard table are dark blue (0,0,0.7), and the chat-template table colours tokens with CMYK colours in monospace — [PDF](https://arxiv.org/abs/2607.02770)
- Algorithms use `algorithm` + `algpseudocode` (the "Algorithm 1" ruled box, with right-aligned ▷ comments in the appendix) — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)

**Links and colour**
- `hyperref` is loaded with `colorlinks=true, allcolors=blue`, so citations, cross-reference numbers and URLs are pure RGB blue (0,0,1) with no boxes. The PDF has 90 internal links and 6 URI links, all with border [0 0 0]. These are the only accent colours in the body — [CLS](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)

**References**
- Citations are **author-year in round parentheses**: `\usepackage[authoryear, sort&compress, round]{natbib}` with `\bibliographystyle{abbrvnat}`, used through `\citep`/`\citet`. In the bibliography, names are abbreviated to initials-first ("J. L. Ba, J. R. Kiros, and G. E. Hinton"), entries have hanging indents, venues are italic, entries are at body size, and the list is two-column — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Long URLs in references break anywhere because the report loads `xurl` (visible on page 9 as URLs split mid-word) — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- The last references page (p. 12) is **unbalanced**: only the left column holds 5 lines and the rest of the page is empty. The cause is that `contributions.tex` begins with `\onecolumn`, which forces a page break — [PDF](https://arxiv.org/abs/2607.02770), [MAIN](https://arxiv.org/src/2607.02770)

**Back matter order**
- Order: §6 Discussion and Conclusion → References (pp. 9–12) → Contributions (pp. 13–15: `\onecolumn`, a bold "Core contributors" / "Contributors" label, then names in `multicols{3}`) → Appendix (pp. 16–17, one column, `\section*{Appendix}` with run-in bold paragraphs, then tables, a figure and an algorithm) — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Other packages loaded in the preamble: `todonotes, graphicx, makecell, booktabs, array, multirow, tikz, xcolor, float, algorithm, algpseudocode, amsmath, amssymb, enumitem, multicol, xspace, tabu, verbatimbox, xurl`. The class itself loads `microtype` (tracking=smallcaps), `babel`, `amsthm`, `hyperref`, `xcolor[dvipsnames]`, `colortbl`, `booktabs`, `changepage`, `enumitem` (noitemsep), `tabularx`, `datetime`, `fancyhdr`, `lastpage`, `titlesec[explicit]`, `bibentry`, `mdframed`, `caption`, `needspace`, `authblk` — [MAIN](https://arxiv.org/src/2607.02770), [CLS](https://arxiv.org/src/2607.02770)

### Inferences
- In the `twocolumn` option, standard `article` turns on `\flushbottom` (columns are stretched to equal height). Combined with the class's rigid `\parskip`, this can produce stretched vertical gaps and "Underfull \vbox" warnings. Adding a little stretch (`0.5\baselineskip plus 2pt`) is a safe deviation.
- The look is almost entirely five decisions: the Charter font, 22/30 mm margins with a 15 pt gutter, 13 pt bold numbered headings, pipe captions below floats, and gray 1 pt header and footer rules. Getting those right reproduces about 90 % of the visual identity.
- The `logo` and `copyright` options print Google DeepMind's logo and a "© Google DeepMind" line. A hackathon participant's report **must not** use them, because that would misrepresent affiliation. Copy the typography, not the branding.

### Gaps
- Exact `\parindent` was not measured. Visually it is the extarticle 11 pt default (about 1.5 em), and the first paragraph after a heading is not indented.
- I did not inspect the `.bbl` to confirm every bibliography formatting detail; the description is from the rendered pages.

---

## Q2. Section outline of the Gemma 4 report (template for an outline)

### Takeaway
The report has six numbered sections plus unnumbered back matter. The structure goes from
what the model is, to how it was trained, to how it was evaluated, to risks, to conclusion. It
keeps the main text to about 8 pages and pushes reference material (formats, extra tables,
algorithms) into a one-column appendix.

### Cited Findings
Heading order (page numbers from the PDF; headings only) — [PDF](https://arxiv.org/abs/2607.02770), [MAIN](https://arxiv.org/src/2607.02770):
1. **Introduction** (p1): context paragraph, then a bulleted list of bold-led contributions, then a "this report outlines" paragraph. Table 1 (parameter counts, `table*`) is the first float.
2. **Model Architecture** (p2): 2.1 Vision modality · 2.2 Audio modality · 2.3 Encoder-free architecture · 2.4 Pre-training (run-in heads: Training data, Tokenizer, Filtering) · 2.5 Quantization-Aware Training · 2.6 Multi-Token Prediction Drafter (with a `\paragraph`) · 2.7 Compute Infrastructure
3. **Instruction Tuning** (p5): run-in heads Data filtering, PT versus IT formatting
4. **Evaluation of final models** (p6): 4.1 Human evaluation · 4.2 Static benchmarks
5. **Responsibility, Safety, Security** (p6): 5.1 Governance & Assessment · 5.2 Safety Policies and Train-Time Mitigations · 5.3 Safety Evaluations · 5.4 Ethical Considerations and Risk Mitigation · 5.5 Our Approach to Responsible Open Models
6. **Discussion and Conclusion** (p8)
- References (p9, unnumbered) → Contributions (p13, one column, three-column name lists) → Appendix (p16, one column, unnumbered: conversation format, vision details, Tables 10–12, Figure 2, Algorithm 1)

### Inferences
A mapping of the same skeleton onto this project's report (a suggestion, not from the source):
1. **Introduction**: the problem (SWE-bench-style issue fixing under a single-model, offline, budgeted harness), and the contributions as bold-led bullets (V1 single-agent prompting, V2 sub-agents, V3 LoRA, the trace-analysis methodology).
2. **Task and Harness**: 2.1 Task format and scoring (resolved = FAIL_TO_PASS + PASS_TO_PASS) · 2.2 Constraints (Gemma 4 31B QAT w4a16, 32k context, tool and time budgets, declarative YAML bundle) · 2.3 Local dev set (129 tasks, env-broken tasks, `rate_solvable`).
3. **Agent Design**: 3.1 Single-agent prompting (V1) · 3.2 Multi-agent sub-agents (V2) · 3.3 LoRA fine-tuning (V3: data, recipe, adapter check).
4. **Experimental Setup**: runs, one-variable-per-run lineage, paired flips and McNemar.
5. **Results**: a main results table (`table*`), then per-version subsections.
6. **Analysis of Trajectories**: failure modes, timeouts, compactions, gold-file coverage (the debrief-style mechanisms).
7. **Limitations** (in place of Gemma's Responsibility section) → 8. **Conclusion**.
- References → Acknowledgements (short `\section*`) → Appendix in one column (prompts, bundle YAML excerpts, per-task tables).

### Gaps
- None material.

---

## Q3. Recommended LaTeX approach (class, packages, public templates)

### Takeaway
Two workable routes. **(A)** Vendor `googledeepmind.cls`, which is CC BY-SA 4.0 and available from
the arXiv source, but never pass `logo`/`copyright`, and keep its attribution and share-alike
license. **(B, recommended)** Use plain `article` with `twocolumn` and a small, readable
`agentreport.sty` of your own that sets the same measured values. A beginner can read and change
B line by line, and it carries no Google branding or quirks such as the abstract-in-preamble
rule. No official public Overleaf "Google DeepMind" template was found. The class circulates
inside individual papers' arXiv sources.

### Cited Findings
- `googledeepmind.cls` ships inside the arXiv sources of Gemma 3 and Gemma 4 (byte-identical in both) and declares CC BY-SA 4.0 — [arXiv src 2607.02770](https://arxiv.org/src/2607.02770), [arXiv src 2503.19786](https://arxiv.org/src/2503.19786)
- Its quirks: the abstract must be in the preamble with no nested environments; the class header notes that `todonotes` does not work in the abstract; it loads `hyperref` itself (so `cleveref` must come after the class); it reads the logo from `assets/Google_DeepMind_Logo_rgb_3320x512px.png` — [CLS](https://arxiv.org/src/2607.02770)
- arXiv build logs of other 2026 papers show `googledeepmind.cls` being supplied with each paper's source ("Can't find binding for class googledeepmind"), not installed from a distribution — [arXiv stdout log](https://arxiv.org/html/2603.09786v1/__stdout.txt), [search result log](https://arxiv.org/html/2603.14050v1/__stdout.txt)
- Overleaf hosts a different "Google LaTeX template" (`\documentclass[...twocolumn, confidential, copyright, goog]{google}`). It is a Google-branded corporate class, not the DeepMind one — [Overleaf Google template](https://www.overleaf.com/latex/templates/google-latex-template/pjqvvqhynxcz)
- The package set that produces the look (all in TeX Live): `XCharter` + `newtxmath[xcharter]` + `zlmtt` (fonts), `microtype`, `geometry`, `fancyhdr`, `titlesec`, `caption`, `booktabs`, `natbib` (+`abbrvnat`), `hyperref` (colorlinks blue), `xurl`, `enumitem`, `multicol`, `algorithm`/`algpseudocode`, `float` — [CLS](https://arxiv.org/src/2607.02770), [MAIN](https://arxiv.org/src/2607.02770)

### Inferences
- **Font alternatives** if XCharter is missing (for example on a minimal BasicTeX): `\usepackage{charter}` plus `newtxmath` gives a close look. `newtxtext` + `newtxmath` (Times) is the common ML-paper look. `mathpazo` gives Palatino. The class lists Charter, Helvetica, Bookman, Times and Palatino as commented alternatives. Stay with XCharter to match the reference.
- **Load order rules** a beginner needs: `amsmath` before `newtxmath`; `hyperref` near the end of the preamble; `cleveref` after `hyperref`; `\label` after `\caption`.
- **natbib vs biblatex**: keep natbib + `abbrvnat`, which is what the reference uses and works with pdflatex + bibtex with zero configuration. Use `\citet{key}` for "Author (2024)" and `\citep{key}` for "(Author, 2024)".
- **Full-width abstract**: `\twocolumn[{...}]` (what the class does) is simpler and more robust than wrapping the whole document in `multicols`. Use it.
- **Document class**: `article` with `[11pt,a4paper,twocolumn]` is enough. `extarticle` is only needed for 8, 9, 14, 17 or 20 pt body sizes. The 11 pt sizes match.

### Gaps
- I did not compile the original class locally (no TeX installed), so whether it builds cleanly on a non-2025 TeX Live is unverified.
- Whether Kaggle hackathon writeups have their own format requirements was not in scope or checked.

---

## Q4. Project layout, `agentreport.sty`, and `main.tex` skeleton

### Takeaway
Keep **layout in one `.sty`** and **structure in `main.tex`**, with **prose in `sections/*.tex`**,
**generated tables in `tables/*.tex`**, and **vector figures in `figures/*.pdf`**. Then build
continuously with `latexmk -pvc` into `build/`. The skeleton below is **untested**: no TeX
distribution exists on this machine. The user has to install one (MacTeX or BasicTeX via
Homebrew, or `tectonic`) or upload the folder to Overleaf.

### Cited Findings
- Values copied into the `.sty` below (margins, gutter, parskip, font commands, heading formats and spacing, caption separator, header/footer rules, ISO date, abstract font, link colour) all come from the class and were confirmed against the PDF measurements in Q1 — [CLS](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- The reference splits its back matter into a separate `contributions.tex` pulled in with `\input`, and switches to one column with `\onecolumn` — [MAIN](https://arxiv.org/src/2607.02770)

### Inferences

**Directory layout** (suggested location: `report/` at the repo root; add `report/build/` to `.gitignore`)

```
report/
├── main.tex            # structure only: class, \usepackage, metadata, \input order
├── agentreport.sty     # ALL layout decisions (fonts, margins, headings, captions, header/footer)
├── references.bib      # BibTeX database
├── latexmkrc           # build settings (pdflatex, out_dir=build, bibtex)
├── Makefile            # make / make watch / make clean
├── sections/
│   ├── 00_abstract.tex
│   ├── 01_introduction.tex
│   ├── 02_harness.tex
│   ├── 03_agent_design.tex
│   ├── 04_setup.tex
│   ├── 05_results.tex
│   ├── 06_analysis.tex
│   ├── 07_limitations_conclusion.tex
│   ├── 98_acknowledgements.tex
│   └── A_appendix.tex
├── tables/             # *.tex generated from the parquet logs (never hand-edit numbers)
├── figures/            # *.pdf exported from notebooks (vector)
└── build/              # all aux/log/pdf output (gitignored)
```

Why each split helps fast iteration:
- **`.sty` vs `main.tex`**: when the user is learning layout, every layout knob lives in one
  file with comments, and none of it is mixed with prose. Changing the font or margins is a
  one-line edit there.
- **`sections/*.tex` with `\input`**: small files make diffs and git history readable. To speed
  up a build, comment out `\input` lines. Do **not** use `\include`/`\includeonly`: `\include`
  forces a `\clearpage`, which breaks two-column flow.
- **`tables/*.tex` generated**: results change after every run. Regenerating `tables/main_results.tex`
  from the notebook (for example pandas `Styler.to_latex(hrules=True)` emits booktabs rules)
  removes copy errors. The section file only does `\input{tables/main_results}` inside a
  `table` environment, so the caption and placement stay hand-controlled.
- **`figures/*.pdf`**: vector output stays sharp and searchable. Size figures to the real column:
  `\columnwidth` ≈ 3.16 in and `\textwidth` ≈ 6.53 in, with 8–9 pt fonts in matplotlib so text in
  figures matches the 11 pt body after scaling (Gemma's figures use a sans font inside, which
  is fine).
- **`build/`**: keeps the folder clean, and `latexmk -C` wipes it.

**`latexmkrc`**
```perl
$pdf_mode = 1;              # build PDF with pdflatex (same engine as the reference)
$out_dir  = 'build';        # put .aux/.log/.pdf in build/
$bibtex_use = 2;            # run bibtex when needed; clean .bbl with -C
@default_files = ('main.tex');
# Mac: open the PDF in Skim, which auto-reloads on change (or use VS Code LaTeX Workshop)
$pdf_previewer = 'open -a Skim';
```

**`Makefile`** (one-line rule form, so no tab characters are needed)
```make
.PHONY: pdf watch clean
pdf:   ; latexmk main.tex
watch: ; latexmk -pvc main.tex
clean: ; latexmk -C
```

**`agentreport.sty`** (clean-room re-implementation of the measured style; no logo or branding)
```latex
% agentreport.sty -- two-column technical-report layout.
% Values mirror the measured layout of the Gemma 4 technical report
% (googledeepmind.cls, CC BY-SA 4.0) without its logo/copyright branding.
\NeedsTeXFormat{LaTeX2e}
\ProvidesPackage{agentreport}[2026/12/02 v0.1 two-column tech report]

%% ---------------------------------------------------------------- 1. FONTS
% T1 encoding = proper hyphenation of accented words and copy-pastable PDF text.
\RequirePackage[T1]{fontenc}
% amsmath must come BEFORE newtxmath (newtxmath patches some of its symbols).
\RequirePackage{amsmath,amssymb,amsthm}
% Body text: XCharter (Bitstream Charter clone). Sturdy, readable in narrow columns.
\RequirePackage{XCharter}
% Math in matching Charter-style glyphs (otherwise math would be Computer Modern).
\RequirePackage[xcharter,bigdelims,vvarbb]{newtxmath}
% Code/monospace: Latin Modern Mono scaled 1.1 to match Charter's x-height.
\RequirePackage[scaled=1.1]{zlmtt}
% microtype: tiny font expansion + protrusion -> far fewer overfull lines in
% narrow columns. Biggest single quality win for two-column layouts.
\RequirePackage[tracking=smallcaps]{microtype}

%% ------------------------------------------------------- 2. PAGE GEOMETRY
% A4, 22 mm side margins, 30 mm top/bottom. headheight/headsep make room for
% the running header (and an optional logo on page 1).
\RequirePackage[a4paper,left=2.2cm,right=2.2cm,top=3cm,bottom=3cm,
                headheight=40pt,headsep=20pt]{geometry}
% Gap between the two columns.
\setlength{\columnsep}{15pt}
% Half a blank line between paragraphs (indent is kept too, as in the reference).
% The small "plus 2pt" stretch avoids Underfull \vbox warnings, because
% two-column article uses \flushbottom (columns are stretched to equal height).
\setlength{\parskip}{0.5\baselineskip plus 2pt}

%% ------------------------------------------------------------- 3. COLOURS
\RequirePackage[dvipsnames]{xcolor}
\RequirePackage{graphicx}

%% --------------------------------------------------- 4. FONT SHORTCUTS
\newcommand{\AR@titlefont}{\normalfont\bfseries\fontsize{21}{23}\selectfont}
\newcommand{\AR@authorfont}{\normalfont\bfseries\fontsize{9}{13}\selectfont}
\newcommand{\AR@absfont}{\normalfont\bfseries\linespread{1.2}\fontsize{10}{12}\selectfont}
\newcommand{\AR@smallfont}{\normalfont\fontsize{8}{10}\selectfont}
\newcommand{\AR@headingfont}{\normalfont\bfseries\fontsize{13}{14}\selectfont}

%% --------------------------------------------- 5. TITLE-BLOCK METADATA
% Plain \def (not \newcommand) so the \ifx...\@empty tests below work.
\def\AR@abstract{}
\def\AR@runningtitle{}
\def\AR@firstfoot{}
\def\AR@logo{}
\def\AR@date{\the\year-\two@digits{\month}-\two@digits{\day}}% ISO date
\newcommand{\abstracttext}[1]{\def\AR@abstract{#1}}
\newcommand*{\runningtitle}[1]{\def\AR@runningtitle{#1}}
\newcommand{\firstpagefooter}[1]{\def\AR@firstfoot{#1}}
\newcommand*{\reportlogo}[1]{\def\AR@logo{#1}}% optional: path to YOUR OWN logo
\newcommand*{\reportdate}[1]{\def\AR@date{#1}}

%% ------------------------------------------------- 6. HEADER AND FOOTER
\RequirePackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}                                          % clear all fields
\fancyhead[C]{\AR@smallfont\AR@runningtitle}        % centred title, 8 pt
\fancyfoot[R]{\AR@smallfont\thepage}                % page number bottom right
\renewcommand{\headrulewidth}{1pt}                  % 1 pt rules...
\renewcommand{\footrulewidth}{1pt}
\let\AR@headrule\headrule
\let\AR@footrule\footrule
\renewcommand{\headrule}{\color{gray}\AR@headrule}  % ...in 50% gray
\renewcommand{\footrule}{\textcolor{gray}{\AR@footrule}}
% Page 1: logo left (only if you set one), date right, note in the footer.
\fancypagestyle{firstpage}{%
  \fancyhf{}%
  \fancyhead[L]{\ifx\AR@logo\@empty\else\includegraphics[width=90pt]{\AR@logo}\fi}%
  \fancyhead[R]{\AR@smallfont\itshape\AR@date}%
  \fancyfoot[L]{\AR@smallfont\AR@firstfoot}%
}

%% ---------------------------------------------- 7. TITLE + ABSTRACT BLOCK
% \twocolumn[ ... ] typesets its argument ONCE across the full page width,
% then continues in two columns. The extra { } protect any ] inside.
\renewcommand{\maketitle}{%
  \twocolumn[{%
    \begin{flushleft}
      {\AR@titlefont\@title\par}\vskip11pt
      {\AR@authorfont\@author\par}\vskip20pt
    \end{flushleft}
    \ifx\AR@abstract\@empty\else
      {\AR@absfont\noindent\AR@abstract\par}\vskip20pt
    \fi
  }]%
  \thispagestyle{firstpage}%
}

%% ------------------------------------------------------- 8. HEADINGS
% "1. Introduction" (13 pt bold), "2.1. Sub" (bold), "2.1.1. Subsub" (bold italic).
\RequirePackage{titlesec}
\titleformat{\section}{\AR@headingfont}{\thesection.}{0.5em}{}
\titleformat{\subsection}{\normalfont\bfseries}{\thesubsection.}{0.5em}{}
\titleformat{\subsubsection}{\normalfont\bfseries\itshape}{\thesubsubsection.}{0.5em}{}
\titlespacing*{\section}{0pt}{3ex plus 4pt minus 3pt}{5pt}
\titlespacing*{\subsection}{0pt}{2.5ex plus 3pt minus 2pt}{2pt}
\titlespacing*{\subsubsection}{0pt}{2ex plus 2.5pt minus 1.5pt}{2pt}
% Below that, use run-in heads:  \paragraph{Training data.} text...

%% ------------------------------------------------------- 9. CAPTIONS
% "Table 1 | caption text", plain label, left-aligned even if short.
\RequirePackage{caption}
\DeclareCaptionLabelSeparator{pipe}{ $\vert$ }
\captionsetup{labelfont={},labelsep=pipe,singlelinecheck=off}

%% ----------------------------------------------- 10. TABLES, LISTS, URLS
\RequirePackage{booktabs}   % \toprule \midrule \cmidrule \bottomrule; never | rules
\RequirePackage{multirow}
\RequirePackage{makecell}   % \makecell{two\\lines} inside a cell
\RequirePackage{tabularx}   % X columns that wrap text to a fixed table width
\RequirePackage{array}
\RequirePackage{enumitem}
\setlist[itemize]{noitemsep}
\setlist[enumerate]{noitemsep}
\RequirePackage{xurl}       % URLs may break anywhere (essential in narrow columns)
\RequirePackage{multicol}   % for a 3-column list (e.g. contributions)

%% --------------------------------------------------- 11. BIBLIOGRAPHY
% Author-year, round brackets: \citet -> Author (2024); \citep -> (Author, 2024).
\RequirePackage[authoryear,round,sort&compress]{natbib}

\endinput
```

**`main.tex`**
```latex
% main.tex -- structure only. Layout lives in agentreport.sty; text in sections/.
\documentclass[11pt,a4paper,twocolumn]{article}
\usepackage{agentreport}

% ---- content packages (add here, BEFORE hyperref) ----
\usepackage{algorithm}        % floating "Algorithm 1" box (also defines algorithm*)
\usepackage{algpseudocode}    % \State \If \For ... inside algorithmic
\usepackage{float}            % [H] placement -- only use it in one-column parts
\usepackage{balance}          % optional: \balance to even out the last 2-col page

% ---- your macros ----
\newcommand{\todo}[1]{\textcolor{red}{[TODO: #1]}}
\newcommand{\model}{Gemma~4 31B}

% ---- hyperref LAST, then cleveref ----
\usepackage[colorlinks=true,allcolors=blue]{hyperref}  % blue, unboxed links
\usepackage[capitalise,noabbrev]{cleveref}            % \Cref{tab:x} -> "Table 3"

% ---- title block ----
\title{Title of the Agent Report}
\runningtitle{Short Running Title}                     % shown in page headers
\author{Author Name\textsuperscript{1}}
\reportdate{2026-12-02}                                % omit for today's date
\firstpagefooter{\textsuperscript{1}Contact / code link: \url{https://example.org}}
\abstracttext{\input{sections/00_abstract}}            % plain paragraph, bold, full width

\begin{document}
\maketitle

\input{sections/01_introduction}
\input{sections/02_harness}
\input{sections/03_agent_design}
\input{sections/04_setup}
\input{sections/05_results}
\input{sections/06_analysis}
\input{sections/07_limitations_conclusion}
\input{sections/98_acknowledgements}   % \section*{Acknowledgements}

\bibliographystyle{abbrvnat}
\bibliography{references}

\onecolumn          % forces a page break; everything below is one column
\appendix           % sections now number A, B, C ...
\input{sections/A_appendix}
\end{document}
```

**Example section file** (`sections/05_results.tex`), showing every float pattern
```latex
\section{Results}\label{sec:results}

% Full-width table: table* ALWAYS goes to the top of a later page ([t]) or a float page.
\begin{table*}[t]
  \centering
  \setlength{\tabcolsep}{6pt}
  \input{tables/main_results}   % generated: \begin{tabular}...\toprule...\bottomrule\end{tabular}
  \caption{Resolution rate by agent version on the 129-task dev set.}
  \label{tab:main_results}      % \label AFTER \caption
\end{table*}

As \Cref{tab:main_results} shows, ... \citep{jimenez2024swebench}.

% Column-width table: small, [t] (top of a column) is the most predictable.
\begin{table}[t]
  \centering\small
  \begin{tabular}{@{}lrr@{}}
    \toprule
    Run & Resolved & Rate \\
    \midrule
    \textbf{V1} & 00 & 0.00 \\
    \textbf{V2} & 00 & 0.00 \\
    \bottomrule
  \end{tabular}
  \caption{Paired comparison (placeholder numbers).}
  \label{tab:paired}
\end{table}

% Column-width figure; export at 3.16in wide so fonts are not rescaled.
\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/tool_calls_hist.pdf}
  \caption{Tool calls per task.}
  \label{fig:toolcalls}
\end{figure}

\paragraph{Timeouts.} Run-in bold heading, like the reference's lead-ins.
```

**Abstract file** (`sections/00_abstract.tex`): one plain paragraph and nothing else (no
environments). It is printed bold at 10 pt across the full width.

**`references.bib` starter** (check the fields before submitting)
```bibtex
@inproceedings{jimenez2024swebench,
  title     = {{SWE}-bench: Can Language Models Resolve Real-World {GitHub} Issues?},
  author    = {Jimenez, Carlos E. and Yang, John and Wettig, Alexander and Yao, Shunyu
               and Pei, Kexin and Press, Ofir and Narasimhan, Karthik},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024}
}
@inproceedings{hu2022lora,
  title     = {{LoRA}: Low-Rank Adaptation of Large Language Models},
  author    = {Hu, Edward J. and Shen, Yelong and Wallis, Phillip and Allen-Zhu, Zeyuan
               and Li, Yuanzhi and Wang, Shean and Wang, Lu and Chen, Weizhu},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2022}
}
@misc{gemma4report,
  title         = {Gemma 4 Technical Report},
  author        = {{Gemma Team}},
  year          = {2026},
  eprint        = {2607.02770},
  archivePrefix = {arXiv}
}
```
(Double braces `{{Gemma Team}}` stop BibTeX from parsing the team as a first and last name.
Braces around `{SWE}` and `{GitHub}` keep the capitals.)

**Tables from the parquet logs** (sketch for a notebook):
```python
sty = df.style.format(precision=3).hide(axis="index")
open("report/tables/main_results.tex", "w").write(
    sty.to_latex(hrules=True, column_format="lrrr"))   # hrules=True -> booktabs rules
```

**Matplotlib figure sizing** (so figure text matches the body):
```python
import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(3.16, 2.0))      # column width; use 6.53 for figure*
fig.savefig("report/figures/x.pdf", bbox_inches="tight")
```

**Getting a TeX engine** (the user has to run this; nothing was installed): full MacTeX
(`brew install --cask mactex-no-gui`, several GB, has everything above). BasicTeX plus
`tlmgr install latexmk xcharter newtx zlmtt titlesec ...` as packages turn up missing.
`tectonic`, which fetches packages on demand. Or upload `report/` to Overleaf (pdflatex,
TeX Live 2025 is the reference's own setup).

**Beginner layout-debugging switches** (temporary):
- `\usepackage[...,showframe]{geometry}` draws the text block, header and footer boxes.
- `\setlength{\overfullrule}{5pt}` puts a black bar on every line that sticks into the margin.
- `\the\columnwidth` / `\the\textwidth` typed in the body prints the real values.

### Gaps
- **Not compiled.** No TeX distribution is installed, so the `.sty` and `main.tex` above have
  not been through a build. Two lines to check first if there is an error: the `\headrule`/`\footrule`
  recolouring (copied from the reference class, which builds on TeX Live 2025) and the `\balance`
  line, if used.
- The exact `\parindent` was not measured, and the `adjustwidth` 24 pt right indent of the
  title was deliberately dropped as cosmetic.

---

## Q5. Common two-column pitfalls and how to handle them

### Takeaway
Most two-column pain comes from floats (`figure*`/`table*` only go to the top of a later page),
content wider than about 80 mm (tables, URLs, code, long equations) and the switch back to one
column (`\onecolumn` forces a page break and leaves the last page unbalanced). Plan for these and
keep float specifiers simple (`[t]`).

### Cited Findings
- By default LaTeX puts `figure*`/`table*` only at the **top of a page or on a float page**, even if `[htbp]` is requested. `stfloats` and `dblfloatfix` allow `[b]`, `nidanfloat` supports bottom placement, and `midfloat` approximates `[h]`. With `stfloats`/`dblfloatfix` the float can slip to the page after it is specified and float numbering can become scrambled — [TeX FAQ: two-column floats](https://texfaq.org/FAQ-2colfloat)
- Balancing the last page: `multicol` balances by default but forbids in-column floats. `flushend` patches the output routine at the end of the document but is risky and may need manual adjustment. `balance` patches more carefully. All of them can be confused by floats — [TeX FAQ: balancing columns](https://texfaq.org/FAQ-balance)
- The reference itself shows the unbalanced-last-page effect (p. 12, refs in the left column only), caused by `\onecolumn` at the start of the contributions file — [PDF](https://arxiv.org/abs/2607.02770), [MAIN](https://arxiv.org/src/2607.02770)
- The reference handles wide tables with `table*` plus `\resizebox{\textwidth}{!}{...}` and `\footnotesize` / reduced `\tabcolsep`. This yields font sizes of 8.97–9.69 pt that do not match anything else — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Long URLs: the reference loads `xurl`, which lets URLs break at any character (visible in the references) — [MAIN](https://arxiv.org/src/2607.02770), [PDF](https://arxiv.org/abs/2607.02770)
- Code-heavy material (the chat-template example) is put in a full-width `table*` in the one-column appendix rather than in a column — [MAIN](https://arxiv.org/src/2607.02770)
- Algorithms: the reference's one algorithm is in the one-column appendix (full width) — [MAIN](https://arxiv.org/src/2607.02770)

### Inferences
Pitfall → fix (practical rules for this report):
1. **`figure*`/`table*` will not appear "here".** Put the environment in the source *before* the
   paragraph that first cites it (about a column earlier), and use `[t]`. Accept that it lands at the
   top of the next page. Avoid `[h!]`, which LaTeX ignores for starred floats.
2. **Floats drift to the end or pile up.** Use `[t]` or `[tb]` for column floats, and don't use
   `[h]` alone, which often triggers "`h' float specifier changed to `ht'". Keep floats smaller than
   about 70 % of a column. If many queue up, add `\clearpage` at a section boundary to flush them.
3. **Wide tables.** In order of preference: (a) redesign (fewer columns, transpose, abbreviate
   headers, units in the caption); (b) `\small` or `\footnotesize` plus `\setlength{\tabcolsep}{4pt}`;
   (c) `table*` at full width; (d) `tabularx` with `X` columns for text-heavy cells. Use `\resizebox`
   only as a last resort, because it gives arbitrary font sizes and uneven line weights.
4. **Long URLs, file paths and identifiers** (`tests/test_foo.py::test_bar`, YAML keys): `xurl`
   handles `\url`. For inline code use `\path{...}` or `\url`-like breaking. `\texttt` never
   hyphenates and runs into the margin. Long tool names in tables go in an `X` column.
5. **Prompts, YAML, traces** (multi-line code): put them in the **one-column appendix** (`listings`
   or `verbatim` with `\small`). In the main text, a 3–6 line excerpt in a column at most. `\begin{verbatim}`
   does not wrap lines.
6. **Algorithms in a column.** `algorithm` is column-width. Keep lines short, or use `algorithm*`
   for full width (it then behaves like `figure*`, top of page). In one-column parts, `[H]` is
   fine because `float` is loaded.
7. **Equations wider than about 80 mm.** Break them with `multline` or `aligned`. Don't shrink the font.
8. **Unbalanced last page before `\onecolumn` / end of document.** Option A: accept it (the
   reference does). Option B: `\usepackage{balance}` and put `\balance` in the text of the last
   two-column page, for example just before `\bibliography`. Test it, and remove it if floats misbehave.
   Option C: `flushend` (end of document only).
9. **The abstract and title must fit on page 1 inside `\twocolumn[...]`.** A very long abstract
   pushes everything down, and the block cannot break across pages. Keep the abstract to about 150–200 words.
10. **Footnotes** sit at the bottom of their column. Keep them rare and short.
11. **Overfull `\hbox` warnings** are much more common in 80 mm columns. `microtype` fixes most.
    For the rest, rephrase, add `\-` hyphenation hints for odd words, or use `\sloppy` locally
    (article already applies `\sloppy` in two-column mode).
12. **`\include` vs `\input`.** `\include` forces `\clearpage`. Use `\input` for sections in
    two-column documents.
13. **Cross-reference order.** `hyperref` must load after nearly everything and `cleveref` after
    `hyperref`. `\label` must come after `\caption`, or references point to the section number
    instead of the float.

### Gaps
- `balance`'s interaction with an immediately following `\onecolumn` was not tested (no TeX
  available). The FAQ warns that all balancing packages can be confused by floats.
