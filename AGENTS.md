# Inequality Lab development rules

- The v0.2.0 economic model is frozen after Phase 2A. Preserve the archived
  Phase 1B baseline and the uniform-ownership regression. Phase 2B or any
  additional economic mechanism requires explicit user authorization.
- Maintain the typed parameter registry and its generated reference. Keep
  analytical categories independent of behavior and verify trajectory invariance.
- Write code, identifiers and technical documentation in English. Use Russian
  for the UI and separate labels for later localization.
- Use the existing Conda installation and named inequality-lab environment,
  Python 3.12. Never change base or other environments. Add dependencies only
  when used. Keep environment.yml and the osx-arm64 explicit spec synchronized.
  Avoid system changes, global installs and alternate managers. Request access
  when required. Preserve user files and avoid destructive Git operations.
- Read docs/MODEL_SPECIFICATION.md and docs/ACCOUNTING.md before changing rules.
  Document assumptions, sources, adaptations, units, limits and changes to
  timing. Keep docs/PARAMETERS.md, docs/VALIDATION.md and docs/ROADMAP.md current.
  Flag unresolved methodological decisions. Never silently change a treatment.
- Preserve double-entry settlement, ownership, real goods and closed cash totals.
  Use dated information only. Stop on failed invariants and expose diagnostics.
  Keep identities, measurement conventions and behavioral hypotheses distinct.
- No imposed inequality-to-growth relationship, immutable social class, fixed
  mobility mechanism, LLM decisions, fabricated data or unsupported empirical claims.
  Use configurable disputed effects and document what each switch leaves active.
- Keep the engine independent of UI and storage. Target CPU-only Apple Silicon
  with 8 GiB. Prefer vectorized arrays, sparse claims and bounded snapshots.
  Measure time and peak memory. Avoid premature infrastructure and empty modules.
- Preserve paired seeds, model and environment versions and run metadata.
  Start with small fixtures. Run `conda run -n inequality-lab python -m pytest -q`
  after each stage, report failures, and add checks for new rules. Technical
  verification alone cannot validate a real economy.
- Maintain bidirectional parameter and equation references. The equation explorer
  must use the engine rules. Apply changes to the draft explicitly.
- Store runs as immutable local records. Confirm the full scenario before
  execution. Keep unsupported settings unavailable and missing data explicit.
- Keep ownership columns nonnegative, normalized and fixed within a run.
  Separate changes to cash, fixed claims, their rank dependence and fixed
  individual book wealth. Report targets, realized values and failed setups.
