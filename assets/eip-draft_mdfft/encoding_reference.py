"""MDFFT v1 encoding reference. Python 3.10+, standard library only.

This is not a smart-contract implementation or an official Ethereum validator.
The Keccak implementation is illustrative, non-constant-time and not for secrets.
"""
from __future__ import annotations

MASK = (1 << 64) - 1
RC = (
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
    0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)
ROT = (
    (0, 36, 3, 41, 18), (1, 44, 10, 45, 2), (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56), (27, 20, 39, 8, 14),
)


def _rol(x: int, n: int) -> int:
    return ((x << n) | (x >> ((64 - n) % 64))) & MASK


def _permute(a: list[int]) -> None:
    for rc in RC:
        c = [a[x] ^ a[x+5] ^ a[x+10] ^ a[x+15] ^ a[x+20] for x in range(5)]
        d = [c[(x-1) % 5] ^ _rol(c[(x+1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x+5*y] ^= d[x]
        b = [0]*25
        for x in range(5):
            for y in range(5):
                b[y+5*((2*x+3*y) % 5)] = _rol(a[x+5*y], ROT[x][y])
        for x in range(5):
            for y in range(5):
                a[x+5*y] = b[x+5*y] ^ ((~b[(x+1) % 5+5*y]) & b[(x+2) % 5+5*y])
        a[0] ^= rc


def keccak256(data: bytes) -> bytes:
    """Ethereum Keccak-256, NOT hashlib.sha3_256."""
    if not isinstance(data, bytes):
        raise TypeError('data must be bytes')
    rate = 136
    padding = rate - len(data) % rate
    padded = data + (b'\x81' if padding == 1 else b'\x01' + b'\0'*(padding-2) + b'\x80')
    state = [0]*25
    for p in range(0, len(padded), rate):
        block = padded[p:p+rate]
        for i in range(rate//8):
            state[i] ^= int.from_bytes(block[8*i:8*i+8], 'little')
        _permute(state)
    return b''.join(v.to_bytes(8, 'little') for v in state)[:32]


def u256(value: int) -> bytes:
    if not 0 <= value < 1 << 256:
        raise ValueError('uint256 out of range')
    return value.to_bytes(32, 'big')


def i256(value: int) -> bytes:
    if not -(1 << 255) <= value < 1 << 255:
        raise ValueError('int256 out of range')
    return (value % (1 << 256)).to_bytes(32, 'big')


def b32(value: bytes) -> bytes:
    if not isinstance(value, bytes) or len(value) != 32:
        raise ValueError('expected bytes32')
    return value


def address_word(address: bytes) -> bytes:
    if not isinstance(address, bytes) or len(address) != 20:
        raise ValueError('expected 20-byte address')
    return b'\0'*12 + address


ATTRIBUTE_DOMAIN = keccak256(b'MDFFT_ATTRIBUTE_V1')
CONFIG_DOMAIN = keccak256(b'MDFFT_CONFIGURATION_V1')
ASSESSMENT_DOMAIN = keccak256(b'MDFFT_ASSESSMENT_V1')
STAKE_DOMAIN = keccak256(b'MDFFT_STAKE_V1')
BURN_DOMAIN = keccak256(b'MDFFT_BURN_V1')


def attribute_id(key: bytes, value_type: int, decimals: int,
                 unit: bytes, definition_hash: bytes) -> bytes:
    b32(key); b32(unit); b32(definition_hash)
    if key == bytes(32) or definition_hash == bytes(32):
        raise ValueError('key and definitionHash must be nonzero')
    if value_type not in range(4):
        raise ValueError('unsupported value type')
    if not -18 <= decimals <= 18 or (value_type in (0, 3) and decimals != 0):
        raise ValueError('invalid decimals')
    return keccak256(ATTRIBUTE_DOMAIN + key + u256(value_type) + i256(decimals) + unit + definition_hash)


def configuration_hash(qualities: list[tuple[bytes, bytes]]) -> bytes:
    """abi.encode(bytes32, (bytes32,bytes32)[]) with a 0x40 array offset.

    This function checks shape/order only. A contract also checks registered
    schemas and type-correct values (including canonical booleans).
    """
    if not 1 <= len(qualities) <= 32:
        raise ValueError('configuration requires 1..32 attributes')
    last = -1
    body = bytearray()
    for aid, value in qualities:
        b32(aid); b32(value)
        n = int.from_bytes(aid, 'big')
        if n <= last:
            raise ValueError('attributes must be strictly increasing')
        last = n
        body.extend(aid + value)
    return keccak256(CONFIG_DOMAIN + u256(64) + u256(len(qualities)) + bytes(body))


def record_id(domain: bytes, chain_id: int, token: bytes, nonce: int) -> bytes:
    if domain not in (ASSESSMENT_DOMAIN, STAKE_DOMAIN, BURN_DOMAIN):
        raise ValueError('unknown record domain')
    if nonce < 1:
        raise ValueError('nonce starts at one')
    return keccak256(domain + u256(chain_id) + address_word(token) + u256(nonce))


def selector(signature: str) -> bytes:
    return keccak256(signature.encode('ascii'))[:4]


def interface_id(signatures: list[str]) -> str:
    result = 0
    for signature in signatures:
        result ^= int.from_bytes(selector(signature), 'big')
    return f'0x{result:08x}'


SIGNATURES = {
    'IERC165': ['supportsInterface(bytes4)'],
    'IERC20': ['totalSupply()', 'balanceOf(address)', 'transfer(address,uint256)',
               'allowance(address,address)', 'approve(address,uint256)',
               'transferFrom(address,address,uint256)'],
    'IMDFFTQualities': [
        'registerAttribute((bytes32,uint8,int8,bytes32,bytes32))',
        'getAttributeSchema(bytes32)',
        'registerConfiguration((bytes32,bytes32)[])',
        'getConfiguration(bytes32)', 'getQuality(address,bytes32)',
    ],
    'IMDFFTFeedback': [
        'submitFeedback((bytes32,bytes32,bytes32,bytes32,address),bytes)',
        'getAssessment(bytes32)', 'latestReceiptAssessment(address,address,bytes32)',
    ],
    'IMDFFTReceiptVerifier': ['verifyFeedback(address,address,bytes32,bytes32,bytes32,bytes)'],
    'IMDFFTStaking': [
        'isCollateralSupported(address)',
        'stakeForAssessment(bytes32,(address,uint256,address,address,uint64,uint64,bytes32,uint8,bool))',
        'getStake(bytes32)', 'resolveStake(bytes32,uint8,bytes32)',
        'expireStake(bytes32)', 'withdrawStake(bytes32)',
    ],
    'IMDFFTBurning': ['burnForAssessment(bytes32,uint256)', 'getBurn(bytes32)',
                     'burnedForAssessment(bytes32)'],
    # Solidity interface IDs exclude inherited functions.
    'IMDFFT': ['mdfftVersion()'],
}
