"""Regenerate illustrative vectors; generation itself is not independent validation."""
import json
from pathlib import Path
from encoding_reference import *

root = Path(__file__).parent
schema_inputs = [
    ('delivery.on_time', 2, 4, 'fraction',
     'Fraction of completed deliveries on time in the observation window named by contextId.'),
    ('product.quality', 1, 2, 'rating',
     'Reviewer quality score from -100.00 to 100.00 for the delivery named by contextId.'),
]
schemas = []
values = [9600, -250]
qualities = []
for (key, typ, dec, unit, definition), value in zip(schema_inputs, values):
    k = keccak256(key.encode())
    u = keccak256(unit.encode())
    d = keccak256(definition.encode())
    aid = attribute_id(k, typ, dec, u, d)
    v = i256(value) if typ == 1 else u256(value)
    schemas.append(dict(keyText=key, key='0x'+k.hex(), valueType=typ, decimals=dec,
                        unitText=unit, unit='0x'+u.hex(), definition=definition,
                        definitionHash='0x'+d.hex(), attributeId='0x'+aid.hex(),
                        integerValue=value, value='0x'+v.hex()))
    qualities.append((aid, v))
qualities.sort(key=lambda q:q[0])
conf = configuration_hash(qualities)
enc = CONFIG_DOMAIN + u256(64) + u256(len(qualities)) + b''.join(a+v for a,v in qualities)
chain = 1
token = bytes.fromhex('11'*20)
result = dict(
    profile='MDFFT working draft v1 / document revision 0.1',
    warning='Synthetic examples. Not contract execution or an endorsement of a deployed token.',
    domains={n:'0x'+d.hex() for n,d in [
        ('attribute',ATTRIBUTE_DOMAIN),('configuration',CONFIG_DOMAIN),
        ('assessment',ASSESSMENT_DOMAIN),('stake',STAKE_DOMAIN),('burn',BURN_DOMAIN)]},
    schemas=schemas,
    configuration=dict(qualities=[{'attributeId':'0x'+a.hex(),'value':'0x'+v.hex()} for a,v in qualities],
                       abiEncoding='0x'+enc.hex(), hash='0x'+conf.hex()),
    records=dict(chainId=chain, tokenAddress='0x'+token.hex(), nonce=1,
                 assessmentId='0x'+record_id(ASSESSMENT_DOMAIN,chain,token,1).hex(),
                 stakeId='0x'+record_id(STAKE_DOMAIN,chain,token,1).hex(),
                 burnId='0x'+record_id(BURN_DOMAIN,chain,token,1).hex()),
    interfaces={n: {'id':interface_id(s), 'functions':[
        {'signature':sig,'selector':'0x'+selector(sig).hex()} for sig in s]}
        for n,s in SIGNATURES.items()}
)
(root/'test-vectors.json').write_text(json.dumps(result,indent=2)+'\n')
print('Wrote',root/'test-vectors.json')
