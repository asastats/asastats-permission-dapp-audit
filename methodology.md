# Method

1. Read all of `contract.py`, its TEAL, the scripts beside it, and the website's code that
   reads the boxes.
2. Compiled the contract fresh and compared bytes with both deployed apps.
3. Replayed every call ever made to both apps and compared the result with today's boxes.
4. Compared the votes on chain with the project's files, and the files with the DAO's
   public updates.
5. Wrote each suspicion as an attack on the compiled program and ran it on a private
   node. A suspicion that could not be demonstrated was dropped.
6. Asked a public node what the real apps would answer to the same calls (`simulate`:
   nothing is signed, sent or kept).
7. Stated the writer's rule as a property and let `hypothesis` pick the texts.
8. Broke the contract 26 ways to see whether the project's tests, and these, notice.
9. Ran the website's own code on a throwaway database for what it does with a box, and its
   update loop for what it does with an error.

**Scope.** In: permission-dapp [`bbc5204`](https://github.com/asastats/permission-dapp/commit/bbc5204)
and its deployed apps; how the website reads a box and runs the service (frontend
[`5ab42d3`](https://github.com/asastats/frontend/commit/5ab42d3)); on Subtopia, only what P3 and
P13 depend on. Out: see [REPORT.md §6](REPORT.md#6-not-verified).

**Reading the checks.** A test named `weakness` passes while the weakness exists, so a
green run doesn't mean a safe contract. After a fix, invert the test.
