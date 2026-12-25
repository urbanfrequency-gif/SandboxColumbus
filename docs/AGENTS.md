# Agent system (orchestrator + specialists)

Orchestrator plans and checks; specialists do the work; the owner decides.

Roles: Data steward (parcels, footprints, data files) · Calculations (zoning, size, rent; every number sourced and dated) · Web builder (phone-first page, private preview first) · Content (posts) · QA verifier (fresh agent; checks facts, arithmetic and the page at phone size; blocks on failure).

Rules: nothing goes public without the owner's approval. `main` is the live site, so work on a branch. Never merge neighboring lots in the data; visitors combine up to 10 themselves. No highlighted sites. Rent is annual, per sf. Missing inputs go in a short "needs from you" list. Keep private and work-related notes out of this public repo. Log each version in docs/BUILD_LOG.md.

To add a city, follow docs/ADD_A_CITY.md.
