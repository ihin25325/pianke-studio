# Changelog

## Unreleased — clearer production workspace

- New 30-second real-browser workbench recording with fictional product data,
  actual FFmpeg export and verified MP4 download; README GIF and full MP4 are
  public documentation assets, excluded from Windows runtime bundles.

- Public quick-start guide now distinguishes source vs historical binaries,
  manual/local vs required-DeepSeek shortcuts, original logos, Chinese subtitles,
  direct MP4 downloads and the actual local/cloud verification scope.

- Smart rendering searches Google Images for original brand artwork, with Bing,
  official-site/media-kit and source-frame fallbacks. OCR name matching or an
  explicit logo declaration on a curated official site verifies candidates; white
  transparent artwork gets contrast-aware OCR. Missing originals stop smart
  production instead of silently substituting generated type. Provenance is saved.
- Offline speech and Chinese translation were tested in the private Python 3.14
  runtime with Whisper base and Qwen3-4B. PCM WAV array input avoids PyAV 19's
  removed metadata decoder argument; verified local model reuse is supported.
  Models and private runtime data are not included in the source repository.
- Chinese subtitle mode now removes an additional original-language SRT line and
  rejects untranslated sentences; product names may remain Latin. It cannot erase
  captions already burned into source footage. Local speech/translation models remain required.

- Template page now shares workbench navigation and styling, with persistent
  3:4/9:16/1:1/16:9 canvas and contain/center-crop settings used by both preview
  and export. Missing demo media falls back to an explicitly labeled local graphic.

- Single and batch UI downloads now deliver MP4 attachments directly; batches
  skip unavailable products, keep unique filenames and retain per-video receipts.

- Persistent failure alerts and actionable local explanations without navigating
  away; opted-in DeepSeek text diagnosis for unknown worker errors, with redaction,
  existing call limits, usage accounting and offline fallback.
- Windows builds now require and bundle all 22 selectable font files with hashes
  and OFL notices, instead of exposing styles whose fonts are absent.

- Desktop tool sidebar, compact import area and actionable next-step guidance.
- Persistent batch actions, search shortcut (`/`), Enter-to-add and mobile product cards.
- Subtle dialog, progress and view transitions with reduced-motion support.
- Existing generation settings, APIs and task data are unchanged.
- Local brand-text logo localization, soft-edge transparent cutouts and automatic
  video-frame scanning; candidates retain source records and require adoption.
- Synido official homepage preset; blocked websites retain the existing fallback.
- Missing selected fonts are now checked before saving a style, queueing a render
  or invoking source analysis, with an actionable error instead of a late export failure.

## 0.2.0-preview.1 — Windows launcher preview

- User-level Windows launcher, private runtime, filtered portable ZIP and Inno
  Setup installer recipe; existing source launchers are unchanged.
- Explicit first-run consent for verified media/font downloads, health-gated
  browser opening, per-install process ownership and safe idle-only shutdown.
- Models remain optional; full model compatibility with the desktop Python
  runtime is not claimed. No user queue, credentials or media are bundled.

## 0.1.0 — first source release candidate

- Windows local product-video workbench: CSV/XLSX queue, source discovery,
  manual review, batch jobs, redo and versioned outputs.
- Public multi-site URL extraction/download attempts with local yt-dlp and an
  optional opt-in SnapAny fallback; neither universal download success nor
  commercial rights are implied.
- FFmpeg 1080×1440 product layout, editable text, clip ranges, subtitles,
  local wordmarks, reusable brand assets and a one-second ending fade.
- Optional offline speech/translation/visual analysis; optional DeepSeek review.
- MIT source license, local installer, dependency checks, synthetic offline
  demo, clean-release checks, test workflow and filtered source ZIP packaging.
- No original business table, credentials, downloaded videos, models or binary
  toolchains included. Existing local settings and originals remain untouched.
- Portable UI/help text without a fixed project drive; reviewed base/premium
  font guides included in source releases. Generated font specimen notes stay
  in local outputs and do not overwrite the published guides.

Known limits: Windows only; third-party sites and downloads may fail; optional
model/API features need separate setup; no hosted multi-user service, arbitrary
watermark removal, guarantee of correct SKU matching or 100-item live end-to-end
certification.
