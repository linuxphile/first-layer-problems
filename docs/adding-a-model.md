# Adding a model

## Folder

Create `<category>/<model>/`. Use an existing category when one fits; otherwise add one. Names are lowercase with hyphens.

| Path | Required | Contents |
|---|---|---|
| `README.md` | Yes | Sections listed below |
| `preview.png` | Yes | Rendered view of the assembled model. A section view, if any, is `preview_section.png` |
| `ASSEMBLY.md` | When the model has more than one part or needs hardware | Bill of materials, then numbered steps |
| `stl/` | Yes | One STL per part, in print orientation, millimeters. A 3MF project is optional |
| `source/` | Yes | Generator, tests, `README.md` with build commands, `docs/design.md`, `docs/plan.md` |

## README sections

1. Title and a one-paragraph description, followed by `preview.png`.
2. **Status.** What has been printed and tested, and what has only passed software checks. Known defects are listed here.
3. **Why.** The problem the model solves and the requirements that shaped it.
4. **Files.** Table of the parts in `stl/`.
5. **Printing.** Material, slicer settings, orientation and quantity per part.
6. **How an LLM was used.** The tools and model names, what the agent produced, what a person decided, and what the agent got wrong.
7. **License.**

## Before publishing

- Remove third-party models and anything derived from them unless their license allows redistribution.
- Check 3MF and other bundled files for local file paths.
- Add the model to the table in the root `README.md`.
