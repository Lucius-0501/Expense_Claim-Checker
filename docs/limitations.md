# Known limitations
- Offline reader only knows a few label styles. Scanned images are not supported.
- LLM path untested. It sends bill text to an outside service; use synthetic data only.
- Near-duplicates (changed bill number) are not detected.
- Meal cap counts approved meals only, in order of submission.
- Cab time and travel class are read from the bill; airport trips are detected from the purpose text.
- No authentication or rate limiting.
- History date range returns at most 500 rows.

- Hotel and meal limits depend on grade only, not on the city.
- No login: anyone who can reach the app can submit or review claims, and the reviewer name is not verified.
- Bill photos and text go to the LLM provider. Use synthetic bills only.
- A reviewer can approve a claim that goes past a limit; this is a deliberate override.
- The explanation check only confirms the rule ID is named, not that every sentence is correct.
- The LLM paths are tested with a stand-in; their accuracy is not measured.
- R9 can hold two genuine purchases of the same price from one vendor on one day.
