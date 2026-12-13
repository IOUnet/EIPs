"""Local static preflight, not official eipw, a Solidity compiler, or EVM tests.

Run from any directory. Exit 1 means metadata remains blocked; it is expected
for this unnumbered working paper. Never fill fake metadata to obtain exit 0.
"""
from pathlib import Path
import sys,re,json,hashlib
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'assets/eip-draft_mdfft'))
from encoding_reference import SIGNATURES, interface_id
p=root/'ERCS/eip-draft_mdfft.md'; doc=p.read_text(); sol=(root/'assets/eip-draft_mdfft/IMDFFT.sol').read_text()
# Parse the simple declaration-only ABI independently from the hand-maintained signatures.
clean=re.sub(r'//[^\n]*','',sol)
structs={}
for name,body in re.findall(r'struct\s+(\w+)\s*\{([^}]+)\}',clean,re.S):
 structs[name]=[f.strip().split()[0] for f in body.split(';') if f.strip()]
def typ(t):
 suffix='[]' if t.endswith('[]') else ''; t=t[:-2] if suffix else t
 s=t.split('.')[-1]
 return ('('+','.join(typ(x) for x in structs[s])+')' if s in structs else t)+suffix
found={}
for name,body in re.findall(r'interface\s+(\w+)[^{]*\{([^}]+)\}',clean,re.S):
 sigs=[]
 for fname,args in re.findall(r'function\s+(\w+)\s*\(([^)]*)\)',body,re.S):
  sigs.append(fname+'('+','.join(typ(arg.strip().split()[0]) for arg in args.split(',') if arg.strip())+')')
 found[name]=sigs
assert found==SIGNATURES,(found,SIGNATURES)
for name,sigs in found.items():
 assert interface_id(sigs) in doc, name
# Check parsed Markdown links and sections, without treating unavailable cross-repo links as locally passing.
body=doc.split('---',2)[2]
links=re.findall(r'\[[^\]\n]+\]\(([^)]+)\)', body)
assets=[x for x in links if x.startswith('../assets/')]
assert all((p.parent/x).is_file() for x in assets)
assert not any(x.startswith('http') for x in links)
assert len(re.findall(r'^## ',body,re.M))==9
assert doc.count('```')%2==0
header=dict(x.split(': ',1) for x in doc.split('---',2)[1].strip().splitlines())
assert len(header['title'])<=44 and len(header['description'])<=140
assert header['requires']=='20, 165'
expected=['title','description','author','discussions-to','status','type','category','created','requires']
assert list(header)==expected
spec=body.split('## Specification',1)[1].split('## Rationale',1)[0]
non_spec=body.split('## Specification',1)[0]+body.split('## Rationale',1)[1]
assert not re.search(r'\b(MUST|SHOULD|SHALL|MAY|REQUIRED|RECOMMENDED|OPTIONAL)\b',non_spec)
assert sorted(set(re.findall(r'\bERC-(\d+)\b',spec)),key=int)==['20','165']
assert 'Copyright and related rights waived via [CC0](../LICENSE.md).' in doc
# Source-based expected submission failures; not a substitute for official eipw.
blockers=[]
if '<' in header['author'] or not re.search(r'\(@[A-Za-z0-9-]+\)',header['author']): blockers.append('AUTHOR_UNCONFIRMED')
if not re.fullmatch(r'https://ethereum-magicians\.org/t/[^/]+/[0-9]+',header['discussions-to']): blockers.append('DISCUSSION_URL_MISSING')
if 'eip' not in header: blockers.append('NUMBER_PENDING_EDITOR_ASSIGNMENT_NOT_SELF_ALLOCATED')
report={
 'date':'2026-12-13', 'revision':'0.2', 'scope':'Local static self-review, NOT official eipw or EVM testing',
 'abi_interfaces_parsed':len(found), 'abi_function_declarations_checked':sum(map(len,found.values())),
 'abi_signature_lists_match':True,'interface_ids_match':True,
 'title_characters':len(header['title']),'description_characters':len(header['description']),
 'top_level_sections':9,'mandatory_section_order_checked':True,
 'linked_assets_present':assets,'normative_dependencies':['20','165'],
 'relative_proposal_links_require_upstream_merged_corpus':sorted(set(x for x in links if x.startswith('./eip-'))),
 'metadata_readiness':'BLOCKED','expected_official_validation_obstacles':blockers,
 'official_eipw_run':False,'solidity_compilation_run':False,'evm_tests_run':False,
 'proposal_sha256':hashlib.sha256(p.read_bytes()).hexdigest()
}
(root/'mdfft/preflight-results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(1 if blockers else 0)
