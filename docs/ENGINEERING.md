# Engineering and provenance policy

Owner requirement, 2026-12-14: independently implement compatibility with Windows applications; maintain readable, professional, maintainable source. No claim of zero legal risk or human-only authorship.

## Implementation and source provenance
- Implement behavior from publicly documented interfaces and independently authored specifications/tests. Keep a source record for each new API family: URL, access date, relevant behavior, supported profile, unresolved differences, implementation commit and test. Do not copy prose or sample code unless the rights and license are verified and recorded.
- Do not use leaked, confidential or proprietary Windows source, binaries, assets, fonts, keys or activation code as implementation material. Do not incorporate Wine/ReactOS or other compatibility implementations without explicit owner approval and license review. Existing ordinary build/test dependencies are not automatically proprietary code or part of WinStyle's own runtime; inventory distribution and transitive licenses separately.
- No circumvention of activation, DRM or application licensing. Test with legally obtained software and data. Do not publish proprietary Windows DLLs or application installers.
- Preserve API names and signatures necessary for interoperability; do not copy private implementation or branding. No claim of Microsoft affiliation. Before public distribution, review trademarks (including WinStyle and WinInt), patents, licenses, copyright, contributions, third-party notices and distribution jurisdictions with qualified counsel.
- No assertion that previous code has passed a legal/provenance audit. Historical source and dependency inventory are still required. Do not backfill invented source records or claim a clean-room procedure that did not occur. Where needed use a documented separation between behavioral specification and implementation. No decompilation without separate legal review.

Legal reference (EU): Directive 2009/24/EC, arts. 1, 5 and 6 https://eur-lex.europa.eu/eli/dir/2009/24/oj/eng ; CJEU C-406/10 SAS Institute v World Programming https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=celex%3A62010CJ0406 . Functionality and expression are distinct; exceptions are conditional, not a blanket license. These references are not legal clearance.

## Code quality
- Prefer descriptive, consistent names, explicit units and typed interfaces. Public Win32 names remain unchanged; internal identifiers should express intent. Avoid generic abbreviations, dense one-line logic, unnecessary macros and unexplained numeric constants.
- Separate policy, transport, platform adapter, runtime and test fixtures. Reuse shared implementations; gradually remove historical duplication only with regression tests. No cosmetic mass renaming or risky wholesale rewrite.
- Document invariants, ownership, errors, concurrency and security boundaries rather than restating syntax. Keep functions focused and error handling explicit. Tests must assert positive and negative outcomes, cleanup and supported API semantics.
- Every change: review diff, verify imports/build, run targeted and full regression CI, retain real logs, record known limitations. Existing sanitizer results cover historical probes only; expand actual new-code sanitizer coverage before release.
- Before first release: establish consistent C/Python formatting and static analysis, dependency/SBOM inventory, license and provenance audit, reviewer sign-off and reproducible build instructions. No claim that these gates already pass.
- AI-assisted work is not hidden or misrepresented. Quality is measured by review, design, tests and maintainability, not by whether someone can identify the authoring method. Owner may review and edit source directly.
