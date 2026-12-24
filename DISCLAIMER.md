# Disclaimer

**This audit was produced by an AI system**: a large language model read the code,
wrote the attacks, ran them and wrote these documents. **No human with Algorand
smart-contract experience has reviewed it.**

The part that matters most, the rule that keeps the writer away from votes, was written
the same day with the help of the same AI system, and so were the fixes of the findings. A
model that checks its own work has the same blind spots both times. Two things were done about
that: the contract's rules are stated a second time, independently of it, and 2,500 generated
texts are compared with them; and the real applications were asked, not only the source.

A claim in the report is either a command in [verification/](verification/) or is listed as
unverified in [REPORT.md §6](REPORT.md#6-not-verified). That rule paid off here. The name of
a box on Subtopia was first written down from memory. Checking it on the deployed program
confirmed it, and turned up [P13](findings/P13-retired-key.md), which a complete first pass
had missed. Something else may have been missed too.

This is not a guarantee, not a substitute for a professional audit, and not a review of
Subtopia, of the engine that measures holdings, of the rest of the website or of any wallet.
