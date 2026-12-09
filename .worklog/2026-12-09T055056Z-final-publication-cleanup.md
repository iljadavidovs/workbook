# Final publication cleanup

## Their words

Complete the final publication cleanup.

Remove docs/release/submission.md from the current repository tree. It is internal production material, not product documentation. Update any references to it in WORKBOOK.md and elsewhere.

Keep only "The next shift" as the primary demonstration in the README, using the hosted video URL I provide.

"I told it once" is a separate product-launch asset. Remove its README reference and preserve the video outside the repository.

Once the video backups and hosted demonstration are verified, remove all MP4 files from the current repository tree. Preserve the existing Git history, demo fixture, reproducibility instructions and relevant evidence.

Keep the implementation and benchmark results unchanged.

Run the final checks, commit and push. No further development or presentation iterations.

(Answers to my two questions.) Hosted URL: https://youtu.be/p8c5V10zTyQ?si=7gMDrPZg-mJ4Set7. Backups: "Yes, both backed up".

## What I did

- **Removed `docs/release/submission.md`** from the tree, and the references to it in WORKBOOK.md (map, current state, next steps). Nothing else referred to it.
- **README demo section.** It now has only "The next shift", linked to the hosted video. I dropped the `si` tracking parameter from the link. The "I told it once" reference and the sentence about the first cuts are gone.
- **Asked for the missing details.** The URL wasn't in the message, so I asked for it, and asked whether both videos were backed up. The owner gave the URL and confirmed both videos are backed up outside the repository.
- **Checked the hosted video.** YouTube's public oEmbed endpoint returns the video "Workbook — The Next Shift" (HTTP 200). I didn't watch it end to end, so I haven't checked its length or content.
- **Checked history before removing anything.** All four MP4 blobs are on `origin/main` and match the local files byte for byte.
- **Removed the four MP4s** from the tree with `git rm`. History keeps them, last at `671528a`.
- **Kept** `demo/video/take-events.jsonl` (the take's timeline), the Harbor fixture, `new-take`, `rehearse.py` and the runbook.
- **Updated the runbook.** It now says where the cuts live: in history, with A at the hosted URL, and C kept outside the repository.
- **Changed nothing else.** The plugin and the benchmark results are unchanged.
- **Final checks:** unit tests OK; `./check` all good.

## Files changed

- `README.md`, `WORKBOOK.md`, `docs/demo/recording-runbook.md`
- removed: `docs/release/submission.md`, `demo/video/*.mp4` (four files; in git history)
- this entry

## Where it stands

Done. The repository stays private until the owner authorizes publication. After that, the marketplace install from GitHub is still to be tested.
