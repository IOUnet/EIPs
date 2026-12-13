# MDFFT publication review

Revision 0.2, checked 2026-12-13. **Self-review**, not an independent review,
security audit, editor decision, or official validation result.

## Result

The document is a useful **unnumbered working paper**, not yet ready for an
upstream ERC submission. Its structural and local encoding checks pass, but
confirmed authorship and a real discussion URL are absent. An editor assigns the
proposal number; lack of a number is normal before assignment, not a reason to
invent one. Publishing this branch in IOUnet/EIPs does not publish an official ERC.

## Publication rules and observed state

| Check | Result | Evidence or remaining work |
| --- | --- | --- |
| Classification | Pass | Standards Track / ERC, application-layer token interfaces; no consensus change |
| Official target | Confirmed | New ERCs go to ethereum/ERCs, not ethereum/EIPs; IOUnet/EIPs is the author's requested working repository |
| Title | Pass | 40 characters, limit 44; accepted working name preserved |
| Description | Pass after editorial edit | 129 characters, limit 140; sentence case |
| Header ordering | Pass locally | Follows upstream order; no invented eip field |
| Author | **Blocked** | Explicit placeholder; confirm at least one author with GitHub username |
| discussions-to | **Blocked** | Explicit placeholder; requires a real Ethereum Magicians topic, not a GitHub PR |
| Number and created date | Pending editor | Retain local drafting date provisionally; reconcile created with actual number assignment per EIP-1 |
| Sections | Pass locally | All nine template sections in order; substantive Rationale and Security Considerations |
| Normative language | Pass locally | Capitalized BCP 14 keywords confined to Specification |
| Dependencies | Pass | requires: 20, 165; both Final; other proposals discussed only in Rationale |
| Copyright | Template-aligned | Exact current ERC template waiver linking ../LICENSE.md; author's dedication remains to be confirmed |
| Proposal links | Corpus-dependent | ./eip-N.md follows upstream merged-corpus convention; personal ERCS staging folder does not contain those aliases |
| Assets | Pass locally | Four linked normative/test assets exist under assets/eip-draft_mdfft; all companion scripts supplied |
| Naming after assignment | Pending editor | Rename document and asset directory using the assigned number and then-current editor instructions |
| Solidity ABI | Static check passes | 26 function declarations across 8 interfaces match canonical signatures and calculated interface IDs |
| Official eipw and repository CI | **Not executed locally** | eipw absent; no claim that private checks equal official validation |
| Solidity/EVM/security tests | **Not executed** | Declaration-only ABI, no token implementation; not a mandatory initial ERC reference-implementation section, but essential before deploying funds |

## Changes from the supplied v0.1

The agreed name, single ERC, ERC-20 + ERC-165 basis, Q/F/S/B boundaries, native-only
assessment burns, and fully collateralized positions are preserved. No new token,
registry, scoring algorithm, clearing engine, or project-specific dependency was
introduced. These are proposed clarifications for author review, not changes to a
published standard.

| Finding | Change | Kind |
| --- | --- | --- |
| Description was a noun phrase | Reworded within the 140-character limit | Editorial |
| Draft-process HTML comment mixed into proposal | Moved readiness context to this report | Editorial |
| Working assets used a generic directory | Relocated to assets/eip-draft_mdfft and updated links | Packaging |
| Verifier return-data length not explicit | Exactly 32 bytes and a nonzero receipt key | Normative clarification |
| Sender-side collateral fees could escape a received-only balance check | Require exact sender debit and custody credit | Normative clarification |
| Transfer return-data acceptance not fully specified | Nonempty return is exactly canonical ABI true; explicit failure otherwise | Normative clarification |
| Zero-address collateral support query unspecified | Explicit false | Normative clarification |
| Resolution evidence commitment algorithm implicit | Nonzero hash is Keccak-256 of exact evidence bytes | Normative clarification |
| Version change could be read as an escape from existing rights | Changed interfaces require distinct IDs; preserve historical interpretation and escrow entitlements | Normative clarification |

Contract-level scenarios F03 and S02 were strengthened; S10, S11 and I03 were
added. There are now **29 planned contract scenarios**, not 29 executed EVM tests.

## Checks actually executed

Environment: Python 3.13.5, standard library for the delivered checks.

```bash
python assets/eip-draft_mdfft/test_encoding.py
# Exit 0: Ran 38 tests, OK.

python mdfft/preflight.py
# Exit 1: metadata readiness BLOCKED, as intended.
```

The 38 tests cover known Keccak answers, ABI word encoding, schema/configuration
hashes, sorting/limits, domain separation, selectors, header lengths and sections.
The preflight separately derives the simple Solidity declaration signatures from
the actual interface file rather than trusting only the manually maintained list.
It checks assets, dependencies, interface IDs, section/header order and metadata.
Its output is in preflight-results.json. It is not a full Solidity parser or an
alternative official linter. Explicit-placeholder unit tests verify honesty of the
working draft, not readiness for publication. Fixtures generated by the same
encoding helper are not independent cryptographic validation.

Additional local inspection parsed the Markdown with installed markdown-it-py.
A container network probe failed DNS resolution; solc, forge and eipw were absent
from PATH. No compiler or validator was silently replaced with a claimed result.

## Current upstream verification sources

Checked with connected GitHub tools and the official EIP website on 2026-12-13.
The SHA column records fetched **Git blob identities**, not commit identifiers.

| Source | Blob SHA |
| --- | --- |
| [ERC template](https://github.com/ethereum/ERCs/blob/master/erc-template.md) | 4f57a9d07f0677d461e57967e5d4567f9ac811d0 |
| [ERC README](https://github.com/ethereum/ERCs/blob/master/README.md) | f27235fd98471578111bccf07c16e4727afb1848 |
| [ERC validator configuration](https://github.com/ethereum/ERCs/blob/master/config/eipw.toml) | b63862d22b2b54de022841238f08c1f9d393173a |
| [ERC CI workflow](https://github.com/ethereum/ERCs/blob/master/.github/workflows/ci.yml) | 1fb1d1574ab57f80d4d00cfa1d84cee3757f0373 |
| [Target contribution rules](https://github.com/IOUnet/EIPs/blob/master/CONTRIBUTING.md) | c80b2da65a5386db5ecae58da10658d661036962 |
| [Target CI workflow](https://github.com/IOUnet/EIPs/blob/master/.github/workflows/ci.yml) | aab2a07b0dbfbce427e32937f0d25eff15aa8fca |
| [Authoring skill](https://github.com/stanta/skills_superset/blob/main/atomic-skills/ethereum-eip-erc/SKILL.md) | ee8107526d04b428a30565fbaa87a50256bd4c81 |
| [Review/submission guide](https://github.com/stanta/skills_superset/blob/main/atomic-skills/ethereum-eip-erc/references/05-review-submission.md) | 4dc5339d9bf244d08f652ae1bb90ba2588016e93 |

Process sources: [EIP-1](https://eips.ethereum.org/EIPS/eip-1) and
[EIP-5757](https://eips.ethereum.org/EIPS/eip-5757). Referenced official pages were
reopened: ERC-20, ERC-165, ERC-1155, ERC-3525, ERC-6909 and ERC-5679 are Final;
ERC-7508 and ERC-8004 are Draft; ERC-4974 is Stagnant. Only 20 and 165 are dependencies.
No new claim of exhaustive prior-art research or novelty is made in this review.

The live ERC template prescribes ../LICENSE.md; the rendered EIP-1 explanatory
example uses /LICENSE. This working paper follows the current target template.
The template accepts an unnumbered working filename; the numbered corpus lints
require an eip field. This distinction is recorded, not bypassed with a fake number.

## CI and cross-reference limitations

ERC upstream CI merges ethereum/EIPs and ethereum/ERCs, producing eip-N aliases
for references, then runs the pinned ethereum/eipw-action with its ERC options.
All nine cross-proposal links require that corpus; they were checked against
actual official pages but are not claimed to resolve inside this small staging
folder. Keep aliases out of the committed proposal rather than copying or
inventing unrelated numbered documents.

IOUnet/EIPs is a fork of ethereum/EIPs. Its inherited CI is not identical to the
ERC target: HTMLProofer explicitly checks out ethereum/EIPs, and the Markdown
changed-file filter targets numbered EIPS paths. A skipped check or a green
unrelated build cannot establish validation of this unnumbered ERCS draft.
No CI settings, branch protections, upstream proposals or existing files are
changed to hide expected failures.

## Before an official submission

1. Confirm author metadata and CC0 dedication.
2. Publish and discuss a real Ethereum Magicians topic; replace discussions-to.
3. Prepare the focused submission against ethereum/ERCs with the actual current
   template and merged-corpus validators; keep reviewer notes out of the proposal.
4. Obtain an editor-assigned number, reconcile created date, rename document and
   assets, and rerun eipw, Markdown, link, spelling and rendering checks.
5. Keep compiler, EVM, independent implementation, audit and deployment evidence
   separate from document-publication checks.

**Conclusion: reviewed working draft with explicit submission blockers.**
