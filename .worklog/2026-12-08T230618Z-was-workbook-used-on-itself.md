# Was Workbook used on its own development?

## Their words

Did you use Workbook itself during its own development, as we originally discussed, or only during the separate evaluation and dogfooding sessions?

I remember you mentioning `.workbook` entries in the chat, but I couldn't find them in the repository. Where were they actually stored?

## What I did

- I checked the repository, its git history and my own session transcript. There is no `.workbook/` folder in the repository, and none was ever committed. My working session never ran with the plugin loaded (D18), and I never ran `wb remember` on this repository. The transcript only shows code edits that contain the text "wb remember".
- I found where the dogfooding entries were actually stored: in throwaway clones of the repository under the container's temp folder, made by `evals/field.py`. Each clone holds 2 entries. Copies of those entries are in the committed field-trial reports (`evals/results/20261208T14*-field-workbook-empty/report.md`).
- I answered plainly: Workbook was used only in the separate headless dogfooding and eval sessions. `WORKBOOK.md` has been kept by hand throughout, so the C4 exit criterion "plugin manages this Workbook" was not met as written, although `WORKBOOK.md` marks C4 done. I offered options and changed nothing.

## Files changed

- This entry only.

## Where it stands

Waiting for them: whether to start using the plugin on this repository for the rest of C5, and whether to correct the C4 line in `WORKBOOK.md`.
