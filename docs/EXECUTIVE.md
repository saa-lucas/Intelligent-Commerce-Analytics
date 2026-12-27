# Decision brief · historical marketplace operations

**Prioritize a service diagnostic in RJ while retaining SP in the capacity plan.** RJ accounts for 1,453 late deliveries out of 11,587 timed orders. SP accounts for 1,532 out of 37,235. Smaller states can have higher rates and fewer failures. Revisit this prioritization if business costs or service targets differ. [State evidence](../evidence/states.csv)

**Review timing is operationally important.** Among late rated orders, 4,291 responses preceded receipt and 3,475 of those were negative. For late orders answered at or after receipt, 342 of 1,702 were negative. For on-time orders answered at or after receipt the share was 9.36%. A pre-receipt service intervention is worth testing. Collect communication history and randomize an update message among comparable at-risk orders before claiming an effect. Do not apply the observed differences as expected uplift. [Timing](../evidence/Q17.csv)

**Separate growth from service quality.** November 2017 reached the highest delivered merchandise value in this window at BRL 987,765.37, up 52.37% month over month. March 2018 recorded 1,328 late orders on a base of 7,003. Review capacity and promise setting for that month. The data cannot identify the responsible carrier, prove a holiday effect or establish financial loss. [Months](../evidence/monthly.csv)

**Seller exposure.** The top 503 of 2,793 active sellers reached 80% of delivered GMV using a deterministic item-level ordering. A seller's contribution to sales is measurable. Blaming an individual seller for a multi-seller order's arrival time requires shipment-level evidence. [Concentration](../evidence/Q08.csv)

### 60-second walkthrough

Start with state counts and rates. Show how aggregating items and payments independently protects the GMV total. Open Q17 and compare the two response windows. Close by demonstrating the negative control in rollback.txt and the reproducible build hashes. State explicitly that these findings describe an anonymized historical sample. No business impact has been observed from implementing the recommendations.
