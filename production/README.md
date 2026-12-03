# Studio video renderer (TEST_ONLY)

PR #13 tests repeatable video assembly without merging or posting anything. A push
that changes production files on its existing test branch runs the fixed
Missing Medal fixture. Manual dispatch becomes available only if the workflow
is later approved and present on the default branch. No real scripts, PR
comments, or arbitrary URLs are accepted as inputs by this test.

The job fetches pinned, SHA-256 checked inputs, generates local Piper narration,
sets caption boundaries from each phrase's generated audio, overlays the
captions on Minecraft parkour, and verifies the full MP4 decodes. The output
must be vertical 720×1280 H.264/AAC with 32 ordered timed captions. The Actions
summary shows PASS_TEST or failure; the MP4 is not uploaded and is cleaned up.
This public repository must not be used to store private drafts or videos.

For a local copy, install Python 3.12, FFmpeg, DejaVu Sans, and
`piper-tts==1.8.0` in a virtual environment. From the repository root run
`bash production/smoke_render.sh`. It saves the MP4 and QC JSON in `output/`;
keep output and downloaded inputs untracked. See the script for pinned downloads.

- Script: independently approved synthetic fixture in [PR #12](https://github.com/victor12416/Studio/pull/12#issuecomment-6974520566).
- Gameplay: [GameplaysForFree #65](https://www.youtube.com/watch?v=XBIaqOm0RKQ),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cropped and excerpted;
  gameplay audio omitted. Credit is in the video and metadata.
- Automated format/timing checks do not replace human review of creative quality.
  Routing newly approved scripts, secure delivery of future renders, automated
  video review, and publishing are separate milestones. No merge or publication
  is authorized by this test.

## Private reviewed-script route

For an independently approved synthetic submission, the private runner calls
`bash production/smoke_render.sh <PR number> <full reviewed SHA> <review comment ID>`.
The intake re-fetches the same-repository worker PR, two exact approved text
files and review comment; verifies the owner identity, explicit PASS_TEST,
stable review key and unchanged SHA; and checks numbered captions reconstruct
the canon narration exactly. It never executes text from the script or comment.
The legacy PR #12 receipt is the sole compatibility exception. Keep the output
on the private runner; do not attach a video to GitHub or public Slack.
