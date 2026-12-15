# Evaluation and error analysis
Metric: decision accuracy against labels set by scenario construction (`data/generate.py`).

Policy 2.0 (grade-based limits): baseline 46/100, system 100/100 on dev.

Under policy 1.0 the system first scored 97/100: all 3 errors were bills with two different
totals, approved using the first one. The reader now flags them (R7). Dev then reached 100/100, which is
optimistic because one author wrote the generator, reader and rules.

Test (46 claims, seed 2024): not run yet. Run it once, after the reader and LLM work is finished.

Earlier 35-claim test set (since replaced): 26/35; 8 errors from an unknown bill layout, 1 wrong
approval of a duplicate whose first copy was unreadable. That weakness remains.

Hand test of an unseen layout (one bill): the offline reader returned needs_info (R0); with gemini-3.1-flash-lite added it was approved (R1), which is correct under policy 2.0.
