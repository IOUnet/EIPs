"""Executable checks for encoding, ABI declarations and draft consistency.

No Solidity compiler, EVM, state machine, escrow or deployment is tested here.
"""
import json
from pathlib import Path
import unittest
from encoding_reference import *

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
V = json.loads((HERE/'test-vectors.json').read_text())


def hx(s):
    return bytes.fromhex(s.removeprefix('0x'))


class KeccakKnownAnswerTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(keccak256(b'').hex(),
            'c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470')
    def test_abc(self):
        self.assertEqual(keccak256(b'abc').hex(),
            '4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45')
    def test_transfer_selector(self):
        self.assertEqual(selector('transfer(address,uint256)').hex(),'a9059cbb')
    def test_erc165(self):
        self.assertEqual(interface_id(SIGNATURES['IERC165']),'0x01ffc9a7')
    def test_erc20(self):
        self.assertEqual(interface_id(SIGNATURES['IERC20']),'0x36372b07')
    def test_not_sha3(self):
        import hashlib
        self.assertNotEqual(keccak256(b'abc'),hashlib.sha3_256(b'abc').digest())


class AttributeTests(unittest.TestCase):
    def setUp(self):
        self.args = [keccak256(b'quality'),2,4,bytes(32),keccak256(b'definition')]
    def test_schema_vectors(self):
        for s in V['schemas']:
            self.assertEqual(attribute_id(hx(s['key']),s['valueType'],s['decimals'],
                hx(s['unit']),hx(s['definitionHash'])),hx(s['attributeId']))
    def test_definition_change(self):
        a=attribute_id(*self.args); self.args[-1]=keccak256(b'other')
        self.assertNotEqual(a,attribute_id(*self.args))
    def test_scale_change(self):
        a=attribute_id(*self.args); self.args[2]=3
        self.assertNotEqual(a,attribute_id(*self.args))
    def test_signed_scale_abi_word(self):
        self.assertEqual(i256(-1),b'\xff'*32)
    def test_boolean_nonzero_scale_rejected(self):
        self.args[1]=0
        with self.assertRaises(ValueError): attribute_id(*self.args)
    def test_opaque_nonzero_scale_rejected(self):
        self.args[1]=3
        with self.assertRaises(ValueError): attribute_id(*self.args)
    def test_scale_boundaries(self):
        for x in (-18,18):
            self.args[2]=x; self.assertEqual(len(attribute_id(*self.args)),32)
    def test_out_of_range_scales(self):
        for x in (-19,19):
            self.args[2]=x
            with self.assertRaises(ValueError): attribute_id(*self.args)
    def test_unknown_type(self):
        self.args[1]=4
        with self.assertRaises(ValueError): attribute_id(*self.args)
    def test_zero_key(self):
        self.args[0]=bytes(32)
        with self.assertRaises(ValueError): attribute_id(*self.args)
    def test_zero_definition(self):
        self.args[4]=bytes(32)
        with self.assertRaises(ValueError): attribute_id(*self.args)
    def test_bad_bytes32(self):
        self.args[0]=b'bad'
        with self.assertRaises(ValueError): attribute_id(*self.args)


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.q=[(hx(x['attributeId']),hx(x['value'])) for x in V['configuration']['qualities']]
    def test_known_vector(self):
        self.assertEqual(configuration_hash(self.q),hx(V['configuration']['hash']))
    def test_abi_bytes(self):
        encoded=hx(V['configuration']['abiEncoding'])
        self.assertEqual(encoded[32:64],u256(64))
        self.assertEqual(encoded[64:96],u256(2))
        self.assertEqual(keccak256(encoded),configuration_hash(self.q))
    def test_unsorted_rejected(self):
        with self.assertRaises(ValueError): configuration_hash(self.q[::-1])
    def test_duplicates_rejected(self):
        with self.assertRaises(ValueError): configuration_hash([self.q[0]]*2)
    def test_empty_rejected(self):
        with self.assertRaises(ValueError): configuration_hash([])
    def test_maximum_size(self):
        self.assertEqual(len(configuration_hash([(u256(i),u256(0)) for i in range(1,33)])),32)
    def test_oversize_rejected(self):
        with self.assertRaises(ValueError): configuration_hash([(u256(i),u256(0)) for i in range(1,34)])
    def test_one_coordinate(self):
        self.assertNotEqual(configuration_hash(self.q[:1]),configuration_hash(self.q))
    def test_value_change(self):
        q=list(self.q); q[0]=(q[0][0],u256(42))
        self.assertNotEqual(configuration_hash(q),configuration_hash(self.q))


class DomainTests(unittest.TestCase):
    def test_record_vectors(self):
        r=V['records']
        for d,k in [(ASSESSMENT_DOMAIN,'assessmentId'),(STAKE_DOMAIN,'stakeId'),(BURN_DOMAIN,'burnId')]:
            self.assertEqual(record_id(d,r['chainId'],hx(r['tokenAddress']),r['nonce']),hx(r[k]))
    def test_chain_separation(self):
        t=bytes.fromhex('11'*20)
        self.assertNotEqual(record_id(BURN_DOMAIN,1,t,1),record_id(BURN_DOMAIN,2,t,1))
    def test_contract_separation(self):
        self.assertNotEqual(record_id(BURN_DOMAIN,1,b'\x11'*20,1),record_id(BURN_DOMAIN,1,b'\x22'*20,1))
    def test_family_separation(self):
        ids={record_id(d,1,b'\x11'*20,1) for d in (ASSESSMENT_DOMAIN,STAKE_DOMAIN,BURN_DOMAIN)}
        self.assertEqual(len(ids),3)
    def test_nonce_separation(self):
        self.assertNotEqual(record_id(BURN_DOMAIN,1,b'\x11'*20,1),record_id(BURN_DOMAIN,1,b'\x11'*20,2))
    def test_zero_nonce_rejected(self):
        with self.assertRaises(ValueError): record_id(BURN_DOMAIN,1,b'\x11'*20,0)


class DraftConsistencyTests(unittest.TestCase):
    def test_interface_ids_match_document(self):
        doc=(ROOT/'ERCS/eip-draft_mdfft.md').read_text()
        for name,sigs in SIGNATURES.items():
            self.assertEqual(interface_id(sigs),V['interfaces'][name]['id'])
            self.assertIn(interface_id(sigs),doc)
    def test_no_selector_collisions(self):
        sigs=[s for ss in SIGNATURES.values() for s in ss]
        selectors=[selector(s) for s in sigs]
        self.assertEqual(len(selectors),len(set(selectors)))
    def test_header_and_sections(self):
        doc=(ROOT/'ERCS/eip-draft_mdfft.md').read_text()
        header=doc.split('---',2)[1]
        fields=dict(line.split(': ',1) for line in header.strip().splitlines())
        self.assertLessEqual(len(fields['title']),44)
        self.assertLessEqual(len(fields['description']),140)
        self.assertEqual(fields['requires'],'20, 165')
        self.assertNotIn('eip',fields)
        headings=[line[3:] for line in doc.splitlines() if line.startswith('## ')]
        self.assertEqual(headings,['Abstract','Motivation','Specification','Rationale',
            'Backwards Compatibility','Test Cases','Reference Implementation',
            'Security Considerations','Copyright'])
    def test_submission_placeholders_are_explicit(self):
        doc=(ROOT/'ERCS/eip-draft_mdfft.md').read_text()
        self.assertIn('<Author name and GitHub username to be confirmed>',doc)
        self.assertIn('<Ethereum Magicians topic to be created>',doc)
    def test_integer_bounds(self):
        self.assertEqual(i256(-250).hex(),V['schemas'][1]['value'][2:])
        for bad in (-1,1<<256):
            with self.assertRaises(ValueError): u256(bad)
        for bad in (-(1<<255)-1,1<<255):
            with self.assertRaises(ValueError): i256(bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
