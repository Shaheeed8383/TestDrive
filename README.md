# Test Drive

Three private Fly Sprites try five note lookups against identical data. A local Potion embedding model ranks pages for browser verification. No model subscription required. [Interactive demo](https://showcase--td-tiddly--default--mohammed-shaheed-pasha.sprites.app/) · [Recorded walkthrough](public/demo.mp4)

Open public/index.html from a checkout to browse the recorded synthetic run without credentials. It contains 15 screenshots. The live app links and deletion controls are available only in the operator workflow.

![Test Drive comparison](preview.png)

## What happened in the recorded run

The public planner ranks 25 fictional notes on demand. The browser evidence below it is recorded. Each private app completed all five tasks three times on the same Box snapshot. On the watering and reading tasks, all three apps needed a second candidate page. All tied on accuracy. Browser timings exclude ranking and do not measure native search speed.

## Optional semantic mode

After installing the apps, grant Box access and configure the folder IDs as described below. The controller Sprite needs uv. Change personal if needed.

```sh
fly sprites exec -o personal -s td-tiddly --stdin -- bash -s < planner-install.sh
python3 rerun.py --semantic
```

The pinned Potion model receives only goals and note titles plus up to 3,500 characters per note. The replay uses five natural-language goals paired with the expected answers in Box tasks.json. Enter auto as a dashboard search phrase to enable semantic ranking on a custom row. The browser opens up to three ranked candidates and advances when it cannot verify the answer. The checker sees expected answers. The planner does not. This mode supports retrieval, with no arbitrary browser actions or editing.

## Use the existing deployment

On the controller machine, run Python 3.11+ with authenticated Fly CLI (Sprites 2). Work from this folder. Default FLY_ORG is personal. The original owner already has td-otter, td-tiddly and td-silver. Do not reinstall them.

Run `python3 dashboard.py` and open http://127.0.0.1:8765. New test drive lets you enter a Box folder ID and five rows (task, phrase to search, expected visible answer). Click Run on three Sprites. Allow about a minute. The hosted report and downloaded HTML work offline for evidence and offer plan export. Run downloaded plans with `python3 drive.py run plan.json`. Run `python3 drive.py run sample.json` for the bundled synthetic example.

Use a dedicated folder of 1–30 trusted, non-sensitive .txt or .md notes directly inside it. Maximum 100 items, 200 KB each. Use UTF-8 or UTF-16 with BOM. Avoid active wiki content, scripts, remote images, secrets and real credentials. Fly’s Box connector requires read/write authorization even for downloads. The selected folder ID is an application setting, not a connector permission boundary. Use a separate Box account with synthetic files and grant access only to td-tiddly. The comparison uses GET only. The optional archive command writes results to Box. One Sprite downloads the snapshot through the connector. The controller receives note text in memory over Fly exec and forwards it to the three Sprites. All three imports must have matching hashes. Files are copied, never moved. Safe title normalization and collision suffixes handle incompatible filenames. Unsupported files are skipped. Other import errors stop the run.

Each run switches the private app services to new storage. Old data remains on disk. Avoid concurrent runs and save edits first. A failed service switch can leave different runs active. Re-run to resynchronize. Browser cache may require reopening a fresh private tab. current.html and reports/ include screenshots and task names. Treat them as private. The optional `bash publish-report.sh` updates the private snapshot on td-tiddly. Older hosted scores do not refresh automatically.

## Fresh deployment

Use a dedicated Fly organization with available quota. Compute and persistent storage can incur charges. Set FLY_ORG if needed. Run `python3 drive.py install` once to create the three fixed-name private Sprites and install dependencies. Run python3 drive.py run sample.json before using the dashboard to create current.html. Installation uses Ubuntu packages, Playwright Chromium, TiddlyWiki 5.4.1, SilverBullet 2.12.1 in single-space mode and An Otter Wiki 2.28.2. Keep URL auth private. These are personal workspaces with no additional app authentication.

## Interpreting results

Each Sprite runs Chromium locally. Otter and TiddlyWiki open their first full-text result. SilverBullet scans imported pages through the browser in a circular order starting at three different offsets. This measures a fallback scan, not native search speed. Otter requires a match inside article.page. Timing starts at navigation and includes browser waits. Screenshots follow the measured step. New runs test apps sequentially. Each lookup runs three times. All three attempts must succeed for the row to pass. Row times are medians. Equal pass counts tie regardless of timing. Page order, caching and browser waits affect the timings. An expected substring is a check, not semantic validation. Long or ambiguous pages can give false negatives. This version tests retrieval only, not arbitrary editing or migrations.

## Keep and clean up

Keep app saves a preference in the browser. The local dashboard offers a separate typed approval for destroying the two other Sprites. The CLI is an alternative. Removing td-tiddly takes its hosted reports and demo offline. Back up anything you want from the other apps, including the scorecard if removing td-tiddly. Run `python3 drive.py clean otter` (or silver or tiddly) only in the correct Fly organization. Verify the URLs and type the requested phrase to destroy the other two Sprites including every prior run and checkpoint. No deletion happens just by clicking. After cleanup, a three-way trial requires restoring the missing environments.

## Verification

`python3 -m unittest -v` checks parsing, normalization, connector mocks and plan validation. With the local dashboard running and Playwright plus Chromium installed, `python3 smoke.py` checks the evidence viewer, mobile width and plan export. Set CHROMIUM to your browser path. No credentials are included.

## Box reproducibility

For the bundled demonstration put the files in m1/fixture inside a dedicated Box input folder. Create another folder for reports. Save m1/config.json locally with string keys input and runs containing their numeric IDs as strings. Never commit this configuration. Grant td-tiddly the Box connector and run `python3 rerun.py` to require a matching snapshot. The replay downloads tasks.json from the same Box folder. Ordinary dashboard runs use your own task rows. Run `python3 archive.py` once per run to upload current.html and the result JSON into runs and verify byte equality on download.

The rule-based importer handles BOM encodings, unsafe filenames, reserved titles and collisions. It stops if content changes or if the app cannot be started. A failed lookup is recorded with a screenshot. There is no LLM or general-purpose task planner. Use only trusted sample files.

## QA and demo publishing

Install NumPy and run `python3 -m unittest -v`. To replicate the Otter regression, use a disposable environment with port 8080 available and install otterwiki==2.28.2, gunicorn and playwright. Run `python3 -m playwright install --with-deps chromium`, then `python3 qa_otter.py`. This uses a temporary wiki with Router and Ceramics, no Home, and no Box or Fly credentials.

With Chromium and FFmpeg installed, `python3 build_demo.py` rebuilds the static comparison and walkthrough from the already public recorded evidence. The import summary shows the recorded digest and upload responses. It is not a recording of a new Box transfer. The build deliberately never reads private current.html. The bundled demo-recording.json contains only synthetic evidence.

After installing the semantic model on td-tiddly, review the generated files, authenticate flyctl, then run `bash publish-demo.sh`. This replaces the showcase service and makes only its demo routes public. Confirm `curl -I -H 'Range: bytes=0-99' "$SHOWCASE_URL/demo.mp4"` returns 206 and Content-Range. The hosted page can differ from a branch until deployed. The offline snapshot only shows evidence. The hosted planner accepts sample questions in memory and has no Box integration on the public request path. A real trial requires your own authenticated controller.

## Optional private report tools

The private Fly report can transcribe a goal, remember an app preference for a trial and retrieve preferences from past trials by semantic similarity. This is separate from the public fictional demo. The report still requires Fly administrator access. WorkOS adds identity for partner requests, not access control for the report HTML. Without WorkOS, authorized Fly administrators share one workspace memory namespace. Enabling WorkOS switches to separate per-user namespaces and does not migrate previous entries.

1. Use the semantic model installation above on td-tiddly. Ensure current.html exists on the controller and Node.js and npm are available.
2. Configure Fly's Pinecone connector for td-tiddly with vector query/upsert and index discovery permissions. Use a dedicated dense index named test-drive, dimension 256, cosine similarity. Set PINECONE_INDEX during deployment to override the name. Saving replaces the authenticated profile's choice for the current run. Metadata contains app name, number of passes and save time. The run ID is the vector ID. Embeddings can reveal sensitive information. Use fictional goals only. New vectors may take a few seconds to appear.
3. Configure the Deepgram Fly connector for td-tiddly. Fly's connection checks and audio processing can be billable. Record up to 15 seconds in a supported browser. Transcribe explicitly sends the clip to Deepgram Nova-3. Review the result before saving or searching. The server does not save audio.
4. Optional WorkOS AuthKit uses the public browser client and PKCE. Configure the private report origin for CORS and its root URL including the trailing slash for redirects and sign-out. Use the public client ID only. The backend verifies the signed WorkOS session JWT via the client-specific JWKS and issuer. No WorkOS API secret is required. This integration is direct, not a native Fly connector.
5. For staging without a same-site custom auth domain, run `WORKOS_STAGING=1 WORKOS_CLIENT_ID=client_REPLACE_ME bash publish-report.sh`. The staging SDK stores refresh tokens in browser local storage. Use a trusted browser and sign out when finished. For production configure a same-site auth domain and secure refresh cookies, and set WORKOS_STAGING=0. Omit the variable for Fly-only setup. An existing client ID is preserved on redeploy. The report service uses port 8181. Keep it private. Refresh after connector setup to recheck availability. A connected indicator means the Fly gateway is available, not that an index or API request succeeded.

Test with `python3 -m pip install 'PyJWT[crypto]>=2.12,<3'` and `python3 -m unittest partners.test_partners`. These tests mock provider responses. Check the deployed browser interface with `fly sprites exec -o personal -s td-tiddly --stdin -- drive/env/bin/python - < partners/check_report.py`.
