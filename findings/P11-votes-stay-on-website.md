# P11: A seat that loses its votes keeps them on the website

**Info** · by design, with one side effect · website, `core/models.py:427` · check:
`test_web.py`

When the chain has no votes for an address whose profile had some, the website keeps both the
votes and the permission. That's on purpose and has a unit test: a wrong answer must not take
away what a governor has. No decision is affected, because the Voting dApp reads the chain.

**The side effect.** A governor changes the profile's address to one without a seat but with a
paid subscription. `save()` clears the permission and leaves the votes. From then on the rule
above stops every update, and the subscription never arrives.

**Fix:** in `Profile.save()`, set `votes` to 0 together with `permission` when the address
changes.
