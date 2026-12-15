# Reimbursement policy (synthetic company)

Rules are applied in the order listed. The first rule that fails decides the claim.

## General
- **R0 Complete bill.** A bill must show vendor, bill number, date, category and total. Otherwise: needs more info.
- **R7 Consistent amounts.** Where items and GST are shown, items + GST must equal the total (within Rs 1). If they do not, or two readers disagree on the total: needs more info.
- **R4 No duplicates.** A bill with the same vendor, bill number, date and amount as one already approved or paid is rejected. A claim that was returned for more information may be resubmitted.
- **R9 Look-alike bills.** A bill with the same vendor, date and amount as one already approved for the same employee, but a different bill number: needs more info.
- **R5 Within travel dates.** The bill date must fall within the trip's start and end dates. Otherwise: rejected.
- **R8 Submit on time.** Claims submitted more than 60 days after the bill date are rejected.

## Categories
- **R1 Meals.** Approved meals are capped per employee per day: G1 Rs 1,125, G2 Rs 1,250, G3 Rs 1,500. A meal that takes the day past the cap is rejected in full.
- **R2 Cabs.** Reimbursed only for trips at or after 21:00, or to or from an airport. A missing time on a non-airport trip: needs more info.
- **R3 Hotels.** A night costing more than the grade limit (G1 Rs 2,813, G2 Rs 5,625, G3 Rs 9,375) needs prior approval (stated on the claim form). Without it: needs more info. A missing number of nights counts as one.
- **R6 Train.** Allowed classes: G1 SL, 3A or 2A; G2 and G3 also 1A. A higher class is rejected. A missing class: needs more info.

Any other category: needs more info (R0).

## Basis
This is a synthetic company policy. G1, G2 and G3 borrow limits from Government of India pay levels 9-11, 12-13 and 14+:
- Meals, hotels and train class: Ministry of Finance OM 19030/1/2017-E.IV (7th CPC travel allowance), with meal and hotel limits raised 25% from January 2024.
- 60-day claim window: GFR 2017 Rule 290.
- Cab rule: from the hackathon brief's example, not a government rule.
- The government pays food as a fixed daily amount and allows premium trains separately; this policy reimburses against bills.

## Pages
This policy fits within two printed pages. The limits live in `rules.yaml`.
