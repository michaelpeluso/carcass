# Carcass app (front end)

The browser side of the localhost dating app (DEC-047). It displays what the Python server returns and computes
nothing about the model. React + TypeScript + Vite; the 3D brain uses react-three-fiber.

    .venv/Scripts/python scripts/app/serve.py     # API on 127.0.0.1:8765 (from the repo root)
    npm --prefix app run dev                      # UI on 127.0.0.1:5173, /api proxied to the server
    npm --prefix app test                         # Vitest

- Pages (hash routes, `src/App.tsx` `pageOf`): `#/` Home (`src/pages/Home.tsx`, an abstract-style opening (`Hero`: summary, facts,
  Figure 1 from `public/home/`, made by `scripts/app/make_home_figure.py`), then a full newcomer explainer in 11 sections
  with a contents rail; glossary terms marked with `T`; Figs. 2-6 (`HOME_FIGS`: encounter, stage strip, model neuron,
  Marr levels, results) in one Home style, PNGs per page style in `public/home/` made by `scripts/app/make_stage_images.py`
  and `scripts/app/make_home_figures.py` (`results/app/home_figures.json` names the encounter's run); its live numbers
  are the headline results read from `/api/mind` by `headline()` and the neuron settings from the ledger; the encounter's
  seed and song onset and §4's brain sizes are written in the text, the seed and onset checked against the manifest by a
  test; ends with a card per page), `#/dashboard`, `#/mind`, `#/circuit` (`src/pages/Circuit.tsx`: the diagram, cell
  groups as four stage blocks with colour bars and stage images from `public/circuit/`, cell counts, reachability from
  `/api/reachability`), `#/limits` (`src/pages/Limits.tsx`: scaffolds, issues, fitted numbers from the server),
  `#/ledger/<key>` (`src/pages/Ledger.tsx`: every model number, grouped, with its kind and sources), `#/sources`. The
  phone (`src/components/Phone.tsx`) is a swipe-style dating app with Carcass's own mark and icons: ↺ / → change the
  profile, ✕ / ♥ are the visitor's guess (store `guess`); under it the fly picker (`WhoPicker`) and the Meet button,
  which runs the meeting.
  Profile photos (AI-generated illustrations, one per fly) are in `public/profiles/` (`profiles.ts`
  `photos`, `blurb` for the picker). The eye module's "Illustration" tab (`src/components/HisView.tsx`, `flyPose`) is
  one generated scene for every fly; "Model input" is flyvis. A decision shows only for its fly (store `ranCues`).
- `#/dating` (`src/pages/Dating.tsx`, label "Speed dating" until named; DEC-059): a messenger, dark in every page
  style. Her photos and face rating set her scent step (left); the crowd as a list and the chat with one male (middle);
  his brain traces, chance per try, the mood x scent heatmap, push against brake and the crowd chart (right,
  `src/components/dating/`). Every rate comes from `/api/dating/table` (the saved grid, `components/dating/table.ts`);
  the page computes none. His lines and her typed replies go through the server's chat model (DEC-060, DEC-061).
- `src/api.ts`, `src/types.ts`: the server's JSON. `src/store.ts`: knobs, cues, the latest encounter (stale replies
  ignored), playback. `src/playback.ts`: frame timing. `src/savedLookup.ts`: finds the saved 200-tap cell for a fly.
- `src/sources.ts`: every source the screen cites, in one place: `HELP` (one entry per panel, each item linked to
  its source), `CLAIMS` (each sentence about the fly, with where in the paper it was checked: the local PDF or, for a paper not
  in the library, its open full text; or "not checked"),
  `ROLES` (each study group's plain label and, once checked, its role sentence), `sourceHref`.
- `src/centroids.ts`: each study group's left and right soma centroid (MaleCNS somaSide), for the leaders.
- `src/components/`: Brain3D (soma cloud + firing layer; projects the group centroids to screen each frame; click
  to inspect), BrainStage (the core: the phone scaled to the core's height, the brain centred beside it at a camera
  distance that fits it (`brainDistance`), the flow chart in a column at the right with This meeting at its foot, or
  under the phone when the stage is too short), FlowChart (Sense / Weigh / Decide / Act, the study's documented routes with their sources on hover,
  leaders to the real centroids), Verdict (This meeting: a fixed-height card, the answer, the saved rate and its interval, a reserved model-error
  line; setup, n, file and the quick rate in a "Setup & details" popover),
  CaptionBar (the caption written from this run's spikes, and the timeline), Phone and DrawnFly (the profile card;
  fiction), RightColumn (activity over time, go vs brake, decision-centre raster, transmitters), InspectCard (a
  clicked neuron), PanelHelp (the one "?" per panel, linking into the Sources page; `PopButton`, a button
  that opens a popover the same way), Glossary (searchable, grouped; terms in `src/glossary.ts`; a clicked word opens it at its entry), Term (`Glossed`
  marks each glossary word once per page, `T` marks one by hand, `NoGloss` keeps a phrase unmarked; DEC-055), Tip (the
  one hover box, beside the pointer and following it: `HoverTip`, and `TipG` for chart groups; DEC-055), Cite (IEEE `[n]`
  citations and ledger keys with hover tips; `CiteText` turns "(Author et al. Year)" and catalogue keys in stored
  sentences into `[n]`, DEC-052), BodyMap, EyeWindow
  (both compound eyes and the scene picker, from `scripts/app/export_eye.py`), Panels (her signals, his brain state,
  playback, messengers), Module (a plate: figure code, title, subtitle, one "?"), controls (TickSlider on the
  ledger's levels, Segmented, Toggles: controls that never change size).
  `src/components/mind/`: the Mind page's figures, one per file, sharing `figkit.tsx` (colours, scales, labels). Rates,
  intervals, counts and the H1 predictions all come from `/api/mind` (ISS-031); `fixture.json` is that payload
  without the per-seed lists.
- `src/pages/Dashboard.tsx`: the main page, round 10 (DEC-047): one screen that never scrolls. A header (question +
  live state), input modules in a left rail, output modules in a right rail, the core between; under 1100 px a dock
  of tabbed plates, under 760 px three screens (Meet / His brain / Details). `src/layout10.ts`: `modeFor`,
  `coreGeometry` and `brainDistance`, the sizes behind it. Round 14: a line whose words follow a setting keeps one
  size (always rendered, one line or a fixed line count), so changing a setting never moves the layout. `src/pages/Mind.tsx`: "Mind of the fly", hypotheses H0-H5 in number order
  with figures read from `/api/mind` (DEC-049). `src/pages/Sources.tsx`: every paper as a numbered IEEE reference (DOI, "Used for", checked claims), ledger value (its source
  papers), saved result file (raw rows) and this session's run manifest; `#/sources/<kind>/<key>` highlights one
  entry. Page styles (Journal light, Instrument dark; picker in the nav) are CSS variables in `src/theme.css` and
  data colours in `src/theme.ts`. The dashboard follows them too: its roles are set in one `html[data-theme] .r10`
  block per style (`src/theme.test.ts` checks no other dashboard rule holds a colour), and `Palette.stage` says how
  the brain cloud glows on its page (added light on Instrument, paper-to-colour on Journal); the eye views and the
  decision-cell raster stay dark imaging insets in both.
  Scroll bars are one soft style everywhere (a 6 px rounded bar in `--line`, `--muted` on hover, no track or
  buttons); `scrollbar-width`/`scrollbar-color` live only in the Firefox block, since Chrome and Edge skip the
  WebKit rules wherever they are set (`src/theme.test.ts`).
