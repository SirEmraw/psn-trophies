# PSN trophy library

## Chat lookup contract
- `games_index.json`: authoritative PSN overview, profile, progress, platinum dates and per-game detail paths. Sort non-null `platinum_earned_at` chronologically for milestones.
- `trophy_details/<NPWR>_00.json`: authoritative individual trophies, earned dates and DLC groups. Check `detail_status` before answering.
- `igdb_metadata.json`: supplemental game metadata, joined by exact NPWR ID. Shared lists may have multiple platform records. Never infer purchased SKU or played console from shared lists.
- `confirmed_editions.json`: explicit user confirmations.
- `edition_review_queue.json`: historical targeted exceptions; not a live completeness guarantee.

Always report data freshness from `generated_at`; do not infer missing data. PSN takes precedence over third-party counts. Completed lists need no repeated external review unless a concrete conflict appears.

## Maintenance
PSN three times daily (06:00, 12:00 and 18:00 Europe/Amsterdam); IGDB weekly. Secrets stay in GitHub Actions. Historical review artifacts are preserved on branch `backup-before-cleanup`. Guide research is on demand only. The legacy `trophies.json` export is retired; canonical storage is the index and individual details. Inspect original guide sources when needed, in order PSNProfiles, PowerPyx, PlayStationTrophies, TrueAchievements; match PSN platform and requirements. If no guide exists, use relevant community experience and clearly distinguish inference from verified facts.

`trophy_report_state.json` stores the last reported trophy baseline for manual trophy progress reports. ChatGPT maintenance and reporting are performed on request only; scheduled GitHub synchronization remains active.

## Community context (separate from guides)
Reddit is an optional on-demand source for player experiences, platinum enjoyment, difficulty, grind, bugs and alternative strategies. Cite actual relevant threads, distinguish anecdotes from verified facts, check platform/version and date, and do not imply consensus from isolated comments. Reddit is not a fifth guide provider. No bulk collection or scheduled Reddit monitoring is required.

## Personal gamer profile
Read `gamer_profile.json` for stable explicit preferences. Read live PSN and IGDB data for recommendations; do not infer enjoyment solely from completion. Keep confirmed tastes separate from inferred patterns.

Edition mapping configuration lives in `edition_overrides.json`. Historical candidate searches are no longer part of routine IGDB synchronization. Platform coverage is still checked in `metadata_audit.json`.

## Manual sync commands
GitHub Sync: update `psn_sync_request.json` with a unique request ID using its current SHA. Record the resulting commit SHA and find the PSN workflow run with that exact head SHA. Wait for successful completion and verify fresh, complete games_index.json data; never report success from a queued run. GPT Sync: compare current PSN index and changed trophy details against trophy_report_state.json and report new trophies, then update the baseline after a complete reliable report. GPT Sync must first check the latest PSN workflow status; if synchronization is pending, running or failed, report that status and preserve the baseline. The two commands are separate; no combined Manual Sync command. No scheduled ChatGPT tasks.
