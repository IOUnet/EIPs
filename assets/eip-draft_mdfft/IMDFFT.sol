// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

// ABI specification only. No implementation or deployment is included.
interface IERC20 {
    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    function totalSupply() external view returns (uint256);
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function allowance(address owner, address spender) external view returns (uint256);
    function approve(address spender, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}

interface IERC165 {
    function supportsInterface(bytes4 interfaceId) external view returns (bool);
}

library MDFFTTypes {
    // ValueType: 0 = boolean, 1 = int256, 2 = uint256, 3 = bytes32.
    struct AttributeSchema {
        bytes32 key;
        uint8 valueType;
        int8 decimals;
        bytes32 unit;
        bytes32 definitionHash;
    }
    struct Quality {
        bytes32 attributeId;
        bytes32 value;
    }
    struct FeedbackRequest {
        bytes32 configurationHash;
        bytes32 contextId;
        bytes32 evidenceHash;
        bytes32 previousAssessmentId;
        address verifier;
    }
    struct Assessment {
        address author;
        bytes32 configurationHash;
        bytes32 contextId;
        bytes32 evidenceHash;
        bytes32 previousAssessmentId;
        address verifier;
        bytes32 receiptKey;
        uint64 recordedAt;
    }
    // kind: 0 = assessment stake, 1 = performance guarantee.
    // outcome: 0 = unset, 1 = supported, 2 = refuted, 3 = inconclusive.
    // state: 0 = absent, 1 = active, 2 = resolved, 3 = expired, 4 = withdrawn.
    struct StakeTerms {
        address collateral;
        uint256 amount;
        address resolver;
        address beneficiary;
        uint64 resolveAfter;
        uint64 resolveBy;
        bytes32 termsHash;
        uint8 kind;
        bool against;
    }
    struct StakeRecord {
        bytes32 assessmentId;
        address staker;
        StakeTerms terms;
        uint64 openedAt;
        uint8 state;
        uint8 outcome;
        address payoutRecipient;
        bytes32 resolutionEvidenceHash;
    }
    struct BurnRecord {
        bytes32 assessmentId;
        address author;
        uint256 amount;
        uint64 recordedAt;
    }
}

interface IMDFFTQualities {
    event AttributeRegistered(bytes32 indexed attributeId, bytes32 indexed key);
    event ConfigurationRegistered(bytes32 indexed configurationHash);
    event QualityUpdated(
        address indexed source,
        bytes32 indexed attributeId,
        bytes32 indexed assessmentId,
        bytes32 value
    );
    function registerAttribute(MDFFTTypes.AttributeSchema calldata schema)
        external returns (bytes32 attributeId);
    function getAttributeSchema(bytes32 attributeId)
        external view returns (MDFFTTypes.AttributeSchema memory);
    function registerConfiguration(MDFFTTypes.Quality[] calldata qualities)
        external returns (bytes32 configurationHash);
    function getConfiguration(bytes32 configurationHash)
        external view returns (MDFFTTypes.Quality[] memory);
    function getQuality(address source, bytes32 attributeId)
        external view returns (bool exists, bytes32 value, bytes32 assessmentId);
}

interface IMDFFTFeedback {
    event FeedbackSubmitted(
        bytes32 indexed assessmentId,
        address indexed author,
        bytes32 indexed configurationHash,
        bytes32 contextId,
        address verifier,
        bytes32 receiptKey,
        bytes32 previousAssessmentId,
        bytes32 evidenceHash
    );
    function submitFeedback(MDFFTTypes.FeedbackRequest calldata request, bytes calldata proof)
        external returns (bytes32 assessmentId);
    function getAssessment(bytes32 assessmentId)
        external view returns (MDFFTTypes.Assessment memory);
    function latestReceiptAssessment(address author, address verifier, bytes32 receiptKey)
        external view returns (bytes32 assessmentId);
}

// Optional proof provider, called with STATICCALL by a conforming token.
interface IMDFFTReceiptVerifier {
    function verifyFeedback(
        address token,
        address author,
        bytes32 contextId,
        bytes32 configurationHash,
        bytes32 evidenceHash,
        bytes calldata proof
    ) external view returns (bytes32 receiptKey);
}

interface IMDFFTStaking {
    event StakeOpened(
        bytes32 indexed stakeId,
        bytes32 indexed assessmentId,
        address indexed staker,
        address collateral,
        uint256 amount,
        bytes32 termsHash
    );
    event StakeResolved(
        bytes32 indexed stakeId,
        uint8 outcome,
        address indexed payoutRecipient,
        bytes32 evidenceHash
    );
    event StakeExpired(bytes32 indexed stakeId);
    event StakeWithdrawn(bytes32 indexed stakeId, address indexed recipient, uint256 amount);
    function isCollateralSupported(address collateral) external view returns (bool);
    function stakeForAssessment(bytes32 assessmentId, MDFFTTypes.StakeTerms calldata terms)
        external returns (bytes32 stakeId);
    function getStake(bytes32 stakeId) external view returns (MDFFTTypes.StakeRecord memory);
    function resolveStake(bytes32 stakeId, uint8 outcome, bytes32 evidenceHash) external;
    function expireStake(bytes32 stakeId) external;
    function withdrawStake(bytes32 stakeId) external;
}

interface IMDFFTBurning {
    event AssessmentBurned(
        bytes32 indexed burnId,
        bytes32 indexed assessmentId,
        address indexed author,
        uint256 amount
    );
    function burnForAssessment(bytes32 assessmentId, uint256 amount)
        external returns (bytes32 burnId);
    function getBurn(bytes32 burnId) external view returns (MDFFTTypes.BurnRecord memory);
    function burnedForAssessment(bytes32 assessmentId) external view returns (uint256);
}

interface IMDFFT is IERC20, IERC165, IMDFFTQualities, IMDFFTFeedback,
    IMDFFTStaking, IMDFFTBurning
{
    // Full-profile marker; does not by itself prove conformance.
    function mdfftVersion() external pure returns (uint256);
}
