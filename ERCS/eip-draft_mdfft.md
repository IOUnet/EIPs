---
title: Multidimensional Feedback Fungible Token
description: Extends fungible tokens with typed quality assessments, execution feedback, attribute stakes, guarantees, and irreversible burns.
author: <Author name and GitHub username to be confirmed>
discussions-to: <Ethereum Magicians topic to be created>
status: Draft
type: Standards Track
category: ERC
created: 2026-12-13
requires: 20, 165
---

## Abstract

The Multidimensional Feedback Fungible Token (MDFFT) extends fungible tokens with a shared representation of typed quality assessments. A configuration identifies an immutable vector of attribute values. Authored feedback binds that configuration to an execution context and evidence, optionally checked by a receipt verifier. The same assessment can receive conditional collateral, a performance guarantee, or an irreversible burn of the assessed token. These mechanisms preserve distinct meanings: an opinion, a checked interaction, capital at risk, a contingent payment, and destroyed token units are not interchangeable proofs of truth. The token remains fungible within its existing economic class. The proposal defines interfaces, encoding, discovery, observable state transitions, and accounting invariants; it does not prescribe a universal reputation score or a clearing algorithm.

## Motivation

Independent wallets, marketplaces, counterparties, and settlement applications need to distinguish what a token represents from how participants evaluate it. A single balance does not describe delivery quality, execution reliability, or the economic commitments associated with an assessment. Arbitrary metadata alone does not provide common semantics for identifying the exact configuration a reviewer endorsed, determining who controls escrow, or establishing whether a claimed burn actually reduced supply.

Consider three independently implemented applications. A buyer records feedback after delivery. A guarantor locks collateral against the same assessment under a disclosed resolution rule. A prospective counterparty reads both records before deciding whether to accept the token. These applications need shared identifiers, units, provenance, resolution states, and burn semantics, without sharing a scoring engine or a business application.

A particular problem is mutable targeting: an economic action addressed only to "the current quality" can appear to endorse a different proposition after that quality changes. Another is conflating escrow with burned funds, or feedback verification with proof that the author's opinion is correct.

## Specification

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in RFC 2119 and RFC 8174 when, and only when, they appear in all capitals.

### 1. Scope and conformance

A fully conforming MDFFT contract MUST implement [ERC-20](./eip-20.md), [ERC-165](./eip-165.md), and all four MDFFT interfaces: qualities, feedback, staking, and burning. These interfaces belong to this single proposal; they are not separately numbered proposals. `mdfftVersion()` MUST return `1` for the ABI and semantics defined here.

The assessed subject MUST be the fungible class represented by the MDFFT contract itself. Its global identity is `(chainId, tokenAddress)`. A `contextId` narrows an assessment to an application-defined interaction, obligation, observation window, or execution, but MUST NOT create different transfer rights for individual units of the class. Different economic rights require different asset classes outside this profile.

The existing asset's resource description, issuance policy, and economic rights are inputs to this proposal, not new token issuance rules. Feedback, staking, and resolution MUST NOT silently amend those rights or modify existing assessment values. Ordinary transfers MUST NOT create feedback, stakes, or assessment burns as a side effect. MDFFT accounting MUST use integer base units; token display decimals MUST NOT change their meaning.

A conforming v1 class MUST have non-rebasing, exact-amount balances for these operations. Transfer taxes or automatic balance adjustments that violate the accounting in sections 5 and 6 are incompatible with this profile.

Counterparty acceptance policies, graph discovery, multilateral settlement, cross-chain state transfer, financial valuation, reward issuance, off-chain scoring, and external-token burning are outside this version. Applications MAY use MDFFT records as inputs to those mechanisms, but MUST NOT represent MDFFT conformance as conformance to them.

### 2. Types, schemas, and canonical configurations

The complete ABI, including tuple field order and event indexing, is defined in [IMDFFT.sol](../assets/eip-draft_mdfft/IMDFFT.sol). Return types and field meanings in that file and in this Specification are normative. Storage layout and contract organization are not prescribed.

#### 2.1 Attribute schemas

An attribute schema has the following fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `key` | `bytes32` | Nonzero application-defined semantic key |
| `valueType` | `uint8` | `0` boolean, `1` signed integer, `2` unsigned integer, `3` opaque `bytes32` |
| `decimals` | `int8` | Numeric decimal scale; between -18 and 18 |
| `unit` | `bytes32` | Unit identifier; zero means dimensionless |
| `definitionHash` | `bytes32` | Nonzero Keccak-256 commitment to exact definition-document bytes |

For numeric attributes, the represented quantity MUST be `integerValue * 10^(-decimals)`. Non-numeric types MUST use `decimals = 0`. Signed values MUST use the 256-bit two's-complement representation. Boolean values MUST be the 32-byte encoding of zero or one; all other encodings MUST revert. Opaque values MAY identify a content commitment rather than a numeric quantity.

A definition document MUST describe the meaning, unit, applicable subject/context, interpretation of the value, and relevant observation window. Applications MUST treat an unavailable definition as unknown semantics, not as a trusted default. The contract is not required to interpret the definition document, enforce application-specific numeric ranges, or fetch it over a network.

Let `K` denote Ethereum Keccak-256, not NIST SHA3-256. Define:

```text
ATTRIBUTE_DOMAIN = K(UTF8("MDFFT_ATTRIBUTE_V1"))
CONFIG_DOMAIN    = K(UTF8("MDFFT_CONFIGURATION_V1"))
ASSESSMENT_DOMAIN = K(UTF8("MDFFT_ASSESSMENT_V1"))
STAKE_DOMAIN     = K(UTF8("MDFFT_STAKE_V1"))
BURN_DOMAIN      = K(UTF8("MDFFT_BURN_V1"))

attributeId = K(abi.encode(
    ATTRIBUTE_DOMAIN,
    schema.key,
    schema.valueType,
    schema.decimals,
    schema.unit,
    schema.definitionHash
))
```

Implementations MUST use the declared ABI types, including sign extension of a negative `int8`. They MUST NOT substitute packed encoding or a textual JSON encoding. `registerAttribute` MUST validate the schema, derive this ID, store the immutable schema, and emit `AttributeRegistered` on first registration. Any caller MAY register a valid schema. An identical registration MUST return the same ID without another event. Registration MUST NOT imply endorsement. Changing any schema field MUST produce a different schema identity rather than overwrite an existing one.

#### 2.2 Configurations

A `Quality` is `(bytes32 attributeId, bytes32 value)`. A configuration MUST contain 1 to 32 qualities ordered by strictly increasing unsigned numeric `attributeId`; duplicates and unsorted inputs MUST revert rather than be silently reordered. Every attribute MUST already be registered, and every value MUST have the canonical encoding required by its schema.

```text
configurationHash = K(abi.encode(CONFIG_DOMAIN, qualities))
```

Here `qualities` has ABI type `(bytes32,bytes32)[]`. The array is dynamic, including the ABI offset and array length. A one-attribute assessment uses this same format. The order constraint makes a semantically identical set have one serialization. All listed coordinates belong to one configuration; a missing coordinate is unspecified, not zero.

`registerConfiguration` MUST validate, store, and emit `ConfigurationRegistered` on first registration. Identical re-registration MUST be idempotent and emit no event. A configuration MUST NOT be modified or removed. `getConfiguration` MUST return the originally registered ordered values.

Configuration hashes are portable content identifiers; they do not themselves identify a token, chain, author, or context. Economic records MUST additionally bind an assessment in the domain of the token contract.

#### 2.3 Source-specific current qualities

`getQuality(source, attributeId)` MUST return the latest value submitted by that source through a successful `submitFeedback`, together with the assessment ID that supplied it. If that source has not submitted the attribute, it MUST return `(false, 0, 0)`; a real zero MUST return `exists = true`.

A new submission MUST update only its listed coordinates. Each changed projection MUST emit `QualityUpdated`, including when the value equals the preceding value but the assessment ID changes. No caller MAY update another source's projection. Registering a configuration, staking, resolving a stake, or burning MUST NOT update this projection.

This view is a source's latest expressed assessment, not an assertion of objectively observed truth or a universal aggregate. Readers MUST use its assessment ID to recover context. Coordinates from different contexts MUST NOT be presented as one jointly endorsed configuration unless they actually share that configuration and assessment. Aggregation MAY occur separately, with the evaluator and methodology disclosed.

### 3. Record identity and failure behavior

Each record family MUST maintain its own monotonically increasing `uint256` nonce, beginning at one. For each successfully created assessment, stake, or burn:

```text
recordId = K(abi.encode(
    familyDomain, uint256(block.chainid), address(this), uint256(nonce)
))
```

The nonce MUST be allocated once per successful record creation. Failed calls MUST NOT consume a nonce. Nonces MUST NOT wrap or be reused. This formula identifies records; it is not a signature authorization scheme. Forks sharing a chain ID and state can share historical identifiers.

All record getters, schema getters, and configuration getters MUST revert for unknown IDs, except `burnedForAssessment`, which MUST revert only if the assessment does not exist and MUST return zero for an existing assessment without burns. `latestReceiptAssessment` MUST return zero if no matching verified receipt series exists. The absent case of `getQuality` is defined in section 2.3. Revert data is implementation-defined; callers MUST NOT depend on specific custom-error selectors.

Any invalid input, unauthorized mutation, unsupported collateral, invalid transition, arithmetic overflow, or failed required external call MUST revert atomically. No partial record, transfer, nonce consumption, or log MAY survive a reverted call. Implementations MUST reject timestamp-dependent writes when `block.timestamp` cannot be represented as `uint64`.

### 4. Feedback and execution evidence

`submitFeedback(request, proof)` MUST create an immutable `Assessment` whose author is `msg.sender`, whose configuration already exists, and whose `recordedAt` is the current block timestamp. The request contains `configurationHash`, `contextId`, `evidenceHash`, `previousAssessmentId`, and `verifier`.

`evidenceHash`, when nonzero, MUST commit to exact evidence bytes with Keccak-256. Zero MUST mean no evidence commitment; it MUST NOT mean successful execution. A `contextId` is opaque to the token and zero denotes no specific interaction. Applications SHOULD domain-separate context IDs by their execution system and original record identifier.

There are two verification modes:

| Mode | Required behavior |
| --- | --- |
| `verifier = address(0)` | `proof` MUST be empty; stored `receiptKey` MUST be zero; feedback is unverified |
| Nonzero verifier | It MUST be a contract; `contextId` MUST be nonzero; the token MUST invoke `verifyFeedback` by `STATICCALL` with the exact token, author, context, configuration, evidence hash, and supplied proof |

Proofs longer than 4096 bytes MUST revert. The verifier response MUST contain exactly 32 bytes encoding a nonzero `bytes32` receipt key. A verifier revert, any other response length, or a zero receipt key MUST revert the submission. A nonzero returned key MUST identify a particular execution receipt under that verifier. For that receipt, the verifier MUST return the same key across rating changes; it MUST NOT derive a new receipt key merely from changed rating values. The verifier MUST check the author's entitlement to give execution-linked feedback, the execution context, and completion under its disclosed verification rules.

The token MUST store the verifier and returned key. Verification attests only to the rules checked by that verifier. It MUST NOT be represented as verification of every opinion in the configuration, legal discharge of an obligation, or independence of the author. A verifier provided by the author is not automatically trustworthy.

For verified feedback, `(author, verifier, receiptKey)` defines one receipt series. The first submission MUST use zero `previousAssessmentId`. Each further submission in that series MUST name its current latest assessment, preserve the context, and then advance `latestReceiptAssessment`. A stale previous ID MUST revert. For unverified feedback, a nonzero previous ID MUST name an existing unverified assessment by the same author with the same context. Repeated unverified submissions MAY create separate records and MUST NOT be interpreted as separate verified executions.

A previous-record link expresses a later opinion; it MUST NOT erase, revoke, transfer, or mutate the preceding assessment or any economic record attached to it. This rule also applies when the preceding assessment has a burn.

On success the token MUST emit `FeedbackSubmitted`, persist the assessment, and update the source-specific quality projection. It MUST NOT move tokens, create stake liability, burn supply, or mint rewards merely for submitting feedback. Consumers MUST be able to retrieve assessments and configurations without relying only on historical logs.

### 5. Conditional stakes and guarantees

#### 5.1 Terms and supported collateral

`stakeForAssessment(assessmentId, terms)` MUST bind a new escrow position to an existing assessment. Its funder is `msg.sender`; the funder MAY differ from the feedback author. The position MUST store the complete immutable `StakeTerms` and opening timestamp.

| Term | Required interpretation |
| --- | --- |
| `collateral` | Address of the token actually escrowed |
| `amount` | Strictly positive amount in that token's base units |
| `resolver` | Nonzero account authorized to issue the final outcome |
| `beneficiary` | Recipient of a forfeited stake or guarantee payment |
| `resolveAfter`, `resolveBy` | Inclusive interval for a final resolution |
| `termsHash` | Nonzero Keccak-256 hash of exact resolution-terms bytes |
| `kind` | `0` assessment stake; `1` performance guarantee |
| `against` | Whether an assessment stake takes the opposite side |

`block.timestamp < resolveAfter < resolveBy` MUST hold at opening. The beneficiary MUST be nonzero and MUST differ from the staker and the MDFFT contract. A guarantee MUST use `against = false`. Other kinds MUST revert.

The committed terms MUST specify the proposition, evidence requirements, observation window, resolver, interpretation of supported/refuted/inconclusive, and any dispute procedure completed before final resolution. For a guarantee they MUST additionally identify the protected obligation or performance, beneficiary, covered failure, and coverage limit. A numeric rating or probability alone MUST NOT be treated as a fully defined settlement condition. The committed document MUST agree with the stored fields and payout rules; it MUST NOT override this Specification. The contract commits to the terms; it is not required to parse them or establish their truth.

`isCollateralSupported(address(this))` MUST return true. A conforming implementation MAY support additional non-rebasing, exact-transfer fungible collateral. `isCollateralSupported(address(0))` MUST return false. Zero address is not collateral in this profile. Unsupported addresses MUST be rejected before attempting to open a position. Changes to support for new positions MUST NOT affect settlement or withdrawal of positions already funded.

For native MDFFT collateral the contract MUST move exactly `amount` from the caller to escrow at its own address, without using or consuming an allowance. For external collateral it MUST obtain the caller's authorized transfer of exactly `amount` to its own address. Both the caller's balance decrease and the custody balance increase MUST equal `amount`; any other delta MUST revert. Nonempty transfer return data MUST be exactly 32 bytes containing the canonical ABI encoding of boolean true. A revert, an explicit false return, or any other nonempty return data MUST revert. Empty return data MAY be accepted only after both actual balance changes are verified. Token callbacks MUST NOT enable reentrant creation, resolution, withdrawal, burning, or manipulation of the measured balance interval.

The contract MUST reserve each position's collateral exclusively for that position until its payout. It MUST NOT lend, restake, spend, or allocate the same collateral to another assessment, or permit an administrator to remove it. Direct token donations MUST NOT increase a position's recorded amount or its coverage. Native escrow MUST be segregated from burnable user balances. Per collateral asset, escrow liabilities MUST be no greater than the contract's available custody balance throughout successful observable state transitions.

Opening MUST preserve collateral total supply and emit the collateral transfer plus `StakeOpened`. It MUST NOT change the referenced assessment or current qualities.

#### 5.2 State machine

| State | Code | Allowed next state |
| --- | --- | --- |
| Absent | 0 | Active, by successful funding |
| Active | 1 | Resolved or Expired |
| Resolved | 2 | Withdrawn |
| Expired | 3 | Withdrawn |
| Withdrawn | 4 | None |

A newly funded position MUST have state Active, outcome `0` (unset), zero payout recipient, and zero resolution evidence hash. On an active position, only its stored resolver MAY call `resolveStake`. It MUST do so when `resolveAfter <= block.timestamp <= resolveBy`. Valid final outcomes are `1` (supported), `2` (refuted), and `3` (inconclusive); all other values MUST revert.

The entire configuration is one proposition under the committed terms. For ordinary support, all listed coordinates are asserted jointly. `against = true` disputes that joint proposition, not necessarily every individual coordinate. Tolerances, statistical windows, or specialized performance predicates MUST be specified in the terms and MUST NOT be inferred from capital amounts.

Payout recipient MUST be determined as follows:

| Position | Supported | Refuted | Inconclusive |
| --- | --- | --- | --- |
| Assessment stake, `against = false` | Staker | Beneficiary | Staker |
| Assessment stake, `against = true` | Beneficiary | Staker | Staker |
| Performance guarantee | Staker | Beneficiary | Staker |

Resolution MUST set state to Resolved, fix the outcome, evidence hash and payout recipient, and emit `StakeResolved`. A nonzero resolution evidence hash MUST be the Keccak-256 hash of the exact evidence bytes. It MAY be zero, denoting unavailable evidence, and MUST NOT then be described as proof. Resolution MUST NOT immediately call the payout recipient or transfer collateral. A resolver cannot alter the terms, change the beneficiary, select an arbitrary payout fraction, or change a final outcome.

Anyone MAY call `expireStake` only while the position is Active and `block.timestamp > resolveBy`. It MUST set state to Expired, keep outcome and resolution evidence hash zero, set the recipient to the staker, and emit `StakeExpired`. Expiry is unresolved timeout, not proof of success, failure, or completed performance. There is no early unilateral cancellation in this profile.

Anyone MAY call `withdrawStake` for a Resolved or Expired position. The call MUST pay exactly the recorded amount to the frozen payout recipient, not to the caller, and set state to Withdrawn once. Reentrancy MUST NOT permit a second payout. Successful payout MUST reduce custody balance by exactly the amount and increase the recipient balance by exactly the amount. An external transfer MUST follow the return-data acceptance rules used at funding. A failed transfer or incorrect exact-amount accounting MUST revert the withdrawal and leave the right to retry. Resolution and expiry records MUST remain retrievable after withdrawal.

No reward, interest, fee, partial release, transferable stake receipt, or pooled redistribution is defined here. A returned stake is not a newly earned reward. Inconclusive and timeout paths refund collateral; applications MUST NOT count them as successful guarantees. Additional financial arrangements MAY exist outside these positions, but MUST NOT silently reduce these escrow entitlements.

### 6. Burn-to-Assess

`burnForAssessment(assessmentId, amount)` MUST reference an existing immutable assessment authored by `msg.sender`. The amount MUST be strictly positive and the caller MUST have that much unencumbered native MDFFT balance. An allowance to transfer tokens MUST NOT authorize another account to burn them or attribute an assessment to their owner.

In one atomic operation the token MUST:

1. Reduce the caller's balance by exactly `amount`.
2. Reduce native token `totalSupply` by exactly `amount`.
3. Create a unique `BurnRecord` binding that amount, author, timestamp and assessment ID.
4. Increase `burnedForAssessment(assessmentId)` by exactly `amount`.
5. Emit `Transfer(author, address(0), amount)` and `AssessmentBurned`.

The burn MUST NOT be implemented only as a transfer to an inaccessible address while leaving supply unchanged. The operation MUST NOT mint compensating tokens, create a refund entitlement, spend stake reserves, or count an unrelated historical burn. Neither the burn record nor the original assessment/configuration MAY subsequently be revoked, reassigned, or edited. The native token MAY have an independent, disclosed issuance policy, but that policy MUST NOT be presented as reversal of this recorded burn.

A burn on one coordinate and a burn on a joint vector MUST use the same operation. Lower, higher, negative signed, boolean, and opaque quality values are all expressible when allowed by their schemas. Burn amount MUST NOT encode a rating direction or silently change the configuration. An explicit refutation MAY be represented by a separate properly defined attribute/configuration; a low numeric rating is not automatically a logical negation of another rating.

Multiple burns against one assessment are permitted, each with a fresh ID and actual supply reduction. Each burn amount belongs once to that assessment's complete configuration. An indexer MAY project it into per-coordinate views, but MUST NOT sum those projections as independent economic expenditure. Burns of different tokens MUST NOT be added as comparable economic value without a separately disclosed valuation method.

The irreversibility requirement concerns the historical action and record. It MUST NOT force future counterparties to accept the assessment, forbid alternative later opinions, or require infinite weight in reputation calculations. A later assessment MUST NOT undo the prior burn or retroactively change what it endorsed.

Only destruction of the assessed MDFFT token is specified in v1. External-token and cross-chain burns MUST NOT be reported as v1 burns. A receipt for burning is not a receipt for delivery, redemption, debt discharge, insurance coverage, or adjudicated truth.

### 7. Interface discovery and events

At the token address, `supportsInterface` MUST return true for all interface IDs below, and MUST satisfy the detection behavior and gas bound of ERC-165. It MUST return false for `0xffffffff` and unsupported IDs.

| Interface | Identifier |
| --- | --- |
| `IERC165` | `0x01ffc9a7` |
| Six-function `IERC20` interface in the supplied ABI | `0x36372b07` |
| `IMDFFTQualities` | `0xa9b0f5ff` |
| `IMDFFTFeedback` | `0x7cc9be67` |
| `IMDFFTStaking` | `0xa8543068` |
| `IMDFFTBurning` | `0x3fb52bfd` |
| `IMDFFT`, declaring `mdfftVersion()` | `0x8cbf51cd` |

Identifiers are XORs of selectors directly declared in each interface; inherited selectors are not included in the child interface identifier. A partial implementation MUST NOT advertise the full `IMDFFT` marker. The optional receipt-verifier interface has ID `0xecd9257b`; the token MUST NOT advertise it merely because it calls a verifier.

All named events MUST use the signatures and indexed fields in the ABI. A successful new registration, feedback, stake, resolution, expiry, withdrawal, or burn MUST emit its specified event exactly once. A repeated idempotent schema/configuration registration MUST NOT emit a new registration event. Reverted operations MUST emit no persistent events. Indexers MUST account for chain reorganizations and MUST NOT treat an unfinalized log as irreversible settlement.

### 8. Authorization, upgrades, and versioning

The base author and funder are the direct contract caller, including a smart-contract wallet calling on its own behalf. Implementations MUST NOT substitute `tx.origin`. No off-chain signature, relayer-supplied author, or delegated burning authorization is specified here.

All conforming historical schemas, configurations, assessments and burns MUST retain their original semantics. An upgrade or migration claiming continued v1 conformance MUST preserve them and every escrow liability and withdrawal entitlement. Administrative control MUST NOT be described as unable to violate these properties when an upgrade can in fact do so. A change to canonical encoding, normative ABI, payout semantics, or record identity MUST use a distinct advertised version and interface identifier for each changed interface rather than silently reuse v1. A version change MUST NOT retroactively reclassify v1 records or remove existing escrow and withdrawal entitlements; a migration MUST preserve access to their original interpretation and settlement rules.

## Rationale

### A single proposal with cohesive mechanisms

The interoperability object is an attributed, immutable configuration of qualities with separately observable economic commitments. All four mechanisms use that same object. Keeping them in one proposal avoids incompatible configuration identities and provenance models. Separate interface IDs identify implementation boundaries without introducing four separately governed standards. The full-profile marker deliberately requires all four mechanisms; a lighter subset is not advertised as full MDFFT.

### An extension of fungible balances, not a new transferable reputation asset

ERC-20 provides balance and transfer semantics; ERC-165 enables discovery of the additional interfaces. Neither supplies the assessment contract described here. Reputation belongs to a source, subject and context, not to whichever wallet later holds units. Transfer does not transfer authorship.

[ERC-1155](./eip-1155.md), [ERC-3525](./eip-3525.md), and [ERC-6909](./eip-6909.md) can represent multiple types or semi-fungible positions. They are alternatives for obligations with different rights, not mandatory bases for this single-class profile. A future adapter would need explicit subject scoping rather than a claim of automatic compatibility.

### Existing attributes, feedback, and burning

[ERC-7508](./eip-7508.md) describes a typed attribute repository centered on non-fungible and multi-token subjects. MDFFT instead binds immutable assessment configurations and economic actions to a fungible class, while preserving source-specific values.

[ERC-8004](./eip-8004.md) describes agent identity, feedback and validation registries. It is related work for provenance and execution verification, but its identity system and registry deployment are not required here. No claim is made that feedback, staking or dynamic attributes are individually new inventions.

[ERC-4974](./eip-4974.md) describes operator-managed numerical ratings. MDFFT retains separate authored, contextual assessments and immutable economic histories rather than one removable operator rating.

[ERC-5679](./eip-5679.md) describes mint/burn interfaces. MDFFT does not require public minting or third-party burning. Its burn operation additionally binds a real supply reduction to an immutable authored assessment. An implementation can expose another mint/burn interface separately without changing MDFFT authorization.

The historic idea of distinguishing economic assets through a "color" is conceptual background. This proposal instead identifies one fungible economic class and many contextual assessments of it. It does not claim that assigning metadata or representing tokenized obligations originated here.

### Why snapshots and source-specific projections coexist

An immutable configuration states what was evaluated. An assessment states by whom, in which context, and with what evidence. A projection makes the latest values easy to read without changing old commitments. A fixed scoring algorithm would embed application-specific incentives and enable capital to masquerade as objective observation; therefore aggregation remains outside the interface.

The core supports four fixed-width types to make hashing and comparison reproducible. Rich documents and observations can be committed through opaque values and definition hashes. Arbitrary executable schema languages, global semantic registries and new governance tokens are not necessary for this boundary.

### Stakes are not guarantees, and burns are not escrow

An assessment stake risks capital on a proposition. A performance guarantee assigns a contingent payout to a named beneficiary under committed performance terms. The payout table is intentionally all-or-nothing and contains no prediction-market matching engine. The resolver is an explicit trust dependency. Its refusal to act can lead to a timeout refund, so a displayed guarantee is not equivalent to unconditional insurance.

A burn has no escrow or payout entitlement. Supporting native burns only makes supply reduction and caller authorization directly observable. Arbitrary external burn adapters would introduce different supply models and trusted accounting; they are deferred rather than conflated with native burns.

### Execution evidence and review corrections

A receipt verifies a disclosed interaction rule, not the truth of every rating. Verifier-scoped receipt series let consumers distinguish a revised review from another completed purchase. Previous-record links preserve history even after a later opinion. Open, unverified feedback remains possible, but carries no proof-of-customer status.

## Backwards Compatibility

Legacy ERC-20 callers continue using the same methods and events. They do not need to understand qualities, feedback or collateral. Assessment burning reduces supply and balances through an explicit additional operation. Unaware wallets can therefore display a reduced balance without displaying why; MDFFT-aware interfaces can show the corresponding burn record.

The new requirement to answer interface-detection queries applies only to MDFFT implementations; it is not retroactively required of existing ERC-20 contracts. Fee-on-transfer and rebasing classes are not covered by this v1 profile. A legacy token cannot become conforming just because an unrelated metadata registry mentions it. A wrapper is a distinct subject with distinct asset and custody assumptions.

Existing transfer allowances do not authorize MDFFT feedback authorship or native burning. Contract wallets can call directly. Relayed signatures, permit-style approval and account abstraction are not implicitly standardized by this proposal.

## Test Cases

The [test vectors](../assets/eip-draft_mdfft/test-vectors.json) cover schema and configuration encoding, domain-separated record IDs, and interface selectors. The [encoding reference](../assets/eip-draft_mdfft/encoding_reference.py) and [local tests](../assets/eip-draft_mdfft/test_encoding.py) are reproducible aids, not substitutes for contract execution tests.

| ID | Input or action | Expected observable result |
| --- | --- | --- |
| Q01 | Register the same valid schema twice | Same ID; one registration event |
| Q02 | Reuse a key with changed definition or scale | Different schema ID; original unchanged |
| Q03 | Empty, 33-element, duplicate or unsorted configuration | Revert without stored configuration |
| Q04 | Boolean encoded as 2, unsupported type or invalid scale | Revert |
| Q05 | Valid numeric zero versus no submitted quality | `(true, 0, id)` versus `(false, 0, 0)` |
| F01 | Direct unverified feedback, empty proof | Authored immutable record and projection; no balance change |
| F02 | Nonempty proof with zero verifier | Revert |
| F03 | Receipt verifier reverts or returns zero, 31 bytes, or 64 bytes | Revert; no projection, nonce or record change |
| F04 | Same verified receipt submitted with stale previous ID | Revert; latest receipt link unchanged |
| F05 | Later linked review after a native burn | New review; preceding assessment and burn unchanged |
| S01 | Fund 100 exact-transfer collateral units | Custody +100; liability +100; unchanged supply |
| S02 | Custody receives 99, or sender loses 101, for a requested 100 | Atomic revert |
| S03 | Non-resolver, too-early or too-late resolution | Revert |
| S04 | Supported FOR stake / supported AGAINST stake | Staker / beneficiary becomes payout recipient |
| S05 | Refuted guarantee | Named beneficiary receives entitlement, not an arbitrary resolver address |
| S06 | At resolveBy, then resolveBy + 1 | Resolution allowed at boundary; timeout allowed only afterwards |
| S07 | Resolver never responds | Timeout refund; no successful-performance outcome |
| S08 | Withdraw twice or reenter withdrawal | At most one successful payout |
| S09 | Failed transfer during withdrawal | Entitlement remains retryable |
| S10 | Transfer returns 64 bytes or noncanonical boolean data | Atomic revert |
| S11 | Query support for the zero collateral address | False |
| B01 | Author with 100 units burns 7 on own assessment | Balance 93; supply -7; exactly one burn record and +7 cumulative amount |
| B02 | Third party burns against another author's assessment | Revert even with transfer allowance |
| B03 | Burn zero or more than available unencumbered balance | Revert |
| B04 | Transfer to a sink without supply reduction | Not a conforming assessment burn |
| B05 | Burn 7 for a three-coordinate configuration | Economic burn total 7, not 21 |
| I01 | Invalid and unsupported interface IDs | False; supported IDs true within detection gas bound |
| I02 | Reverted record creation | No nonce consumption and no persistent logs |
| I03 | Upgrade changes encoding or payout semantics | Distinct version/interface; original record semantics and escrow entitlements preserved |

Contract-level conformance should also exercise malicious verifiers, callback-capable collateral, donation attempts, mutable collateral support, exact outbound transfers, governance/upgrade preservation, and all value/time boundaries. These are planned scenarios; executing the encoding tests does not establish them.

## Reference Implementation

This working paper supplies Solidity ABI declarations and an executable encoding reference. It does not supply an executable MDFFT token, an escrow implementation, a resolver, a verifier, or an audited deployment. The prose, rather than a particular library, defines the proposed interoperability behavior.

## Security Considerations

### Truth, economic cost, and manipulation

A schema hash proves byte identity, not semantic honesty. A receipt from an untrusted verifier can be fabricated. Collusion, issuer self-reviews and Sybil addresses can create misleading activity; receipt uniqueness is verifier-scoped, not universal identity. A false claim can receive a large stake or burn. An issuer able to mint cheaply can manufacture apparent expenditure. Burns should be interpreted in the context of issuance, liquidity and concentration, not as a guarantee of accuracy.

A predicted probability cannot ordinarily be falsified by one binary outcome. Statistical quality claims need an explicit population, window, estimator and threshold in their definition and settlement terms. Otherwise two honest resolvers can disagree despite the same nominal score.

Temporary capital, hedged positions, borrowed assets and correlated guarantors can exaggerate apparent confidence. The opening-time resolution delay prevents opening and resolving within the same timestamp; it is not a general defense against financed manipulation. Funding a single configuration also does not create independent support for each projected coordinate.

### Resolver and guarantee trust

A resolver can be biased, compromised, censored or unavailable. It can submit a final dishonest outcome; the token cannot determine the off-chain truth. The stored resolver and terms commitment make this dependency visible, not trustless. An upgradeable resolver address can retain its address while changing behavior. A dispute process, when needed, is completed before the final call; the base token provides no second appeal after settlement.

A guarantee covers only the escrowed amount and specified trigger. Timeout and inconclusive outcomes return funds. Frozen or insolvent collateral can make payout impossible. A burn cannot compensate a harmed beneficiary because no collateral remains in escrow. Legal enforceability, actual resource delivery and discharge of an underlying claim require arrangements outside this proposal.

### Accounting and external calls

Receipt verification is a read-only external interaction but may revert, consume gas or return misleading data. Collateral contracts can reenter, lie about balances, introduce transfer fees, pause transfers or change behavior after admission. Exact-balance checks alone do not make a malicious token trustworthy. Only collateral whose behavior is understood should be supported.

Escrow positions and payouts require conservation, exclusive reservation, checks-effects-interactions and reentrancy protection across all relevant entry points. Pull withdrawals isolate payout failures from adjudication, although failed assets remain a liveness risk. Administrative support changes and donations cannot release reserved collateral. Base-unit arithmetic, overflow, signed interpretation and timestamp boundaries are sensitive areas.

### Historical integrity and privacy

Configuration and schema meanings can drift if applications display uncommitted mutable documents. Definition and evidence bytes need durable availability; their hashes alone do not make them readable. Reviewers should not publish personal information, invoice contents, or commercially sensitive details directly. Hashes of low-entropy documents can be guessed; opaque commitments are not a confidentiality system.

Permissionless submissions create storage and indexing load. Bounded vector and proof sizes limit individual calls, not total lifetime state growth or spam. Consumers need filtering without falsely representing filtering as deletion of immutable records.

Chain reorganizations can remove transactions before finality. Upgrades can defeat promised invariants if their controllers are malicious; interface detection is only a declaration, not proof of honest implementation. Historical burns remain expenditure records even when independent later issuance expands supply. Consumers need to distinguish immutable history from their current scoring policy.

## Copyright

Copyright and related rights waived via [CC0](../LICENSE.md).
