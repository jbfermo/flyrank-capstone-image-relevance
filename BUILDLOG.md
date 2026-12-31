# Build log

AI used: Claude.

## What AI did
- Wrote the application code, tests, design doc and README.
- Drafted the 20 blog posts, after it had seen the image captions, which may make matching easier.
- Suggested the eval method and helped assemble EVIDENCE.md.
- Added tenant isolation late: API keys, per-tenant filtering and a migration.

## What I did
- Chose and downloaded 50 Pexels images and recorded their sources.
- Labelled the correct image for each eval post before seeing match results.
- Ran the system, tests and evaluation, and checked the review API and tenant keys.
- Updated the README, evidence and design doc with my own results.

## Where AI was wrong or unclear
- It suggested a short Pexels page link that it had not verified.
- Its image and source-link instructions were confusing, and it wrote several
  scripts before settling on one that used my existing files.
- It first left the images in `.gitignore`, so my fresh clone had no photos.
- It left tenant isolation out of the first build, although the brief requires it.

## Problems and fixes
- My API key ended up in `.env.example`. GitHub push protection blocked it;
  I rewrote the unpushed commits and replaced the key.
- The eval file had `"null"` as text instead of `null`; a path check caught it.
- A blurred wolf was classified as a dog (confidence 0.45). The low-confidence
  flag stopped it from being used.
- A deer-folder photo was labelled "nyala" (an antelope). I kept it, as the model may be right.
- The photos were 144 MB, so I resized them to 640 px before committing.
  The script overwrote the originals.

## Results and limits
- Committed images: tune 4/7 and test 4/7 (0.57), correct refusals 3/3 on both.
- An earlier run on full-size images scored 5/7 (0.71) on test.
- Every miss showed the right animal but a different photo from my label.
- The eval set is small, and the subject check depends on an author-supplied
  post subject.