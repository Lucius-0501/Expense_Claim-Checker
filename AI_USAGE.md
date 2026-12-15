# AI usage
Claude (Anthropic) generated the first version of the code, data generator, policy and docs.

Mistakes and how they were caught:
1. An empty "Bill No:" line was read as a value. Caught by two wrong decisions on the dev set.
2. A claim returned as needs_info would be rejected as a duplicate when resubmitted. Caught by the
   AI reviewing its own duplicate check; a test now covers it.
3. The AI suggested the model `gemini-3.8-flash`, which failed with an HTTP error and a timeout on
   our key. Caught by hand-testing an unseen bill; we switched to `gemini-3.1-flash-lite`.
