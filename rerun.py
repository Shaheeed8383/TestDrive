from pathlib import Path
import json,drive,hashlib,sys
cfg=json.loads(Path('m1/config.json').read_text())
fixture=Path('m1/fixture')
notes={p.stem:p.read_text() for p in fixture.glob('*.md')}
assert len(notes)==25
options={}
if '--semantic' in sys.argv:
    options=dict(semantic=True,goals=['How can visitors join the wireless network?', 'What is my train reservation number?', 'When should I water my plants?', 'Which novel is the group reading?', 'When is my design project due?'])
print(drive.run(dict(**options,folder=cfg['input'],box_tasks=True,expected_digest=hashlib.sha256(json.dumps(notes,sort_keys=True).encode()).hexdigest())))
