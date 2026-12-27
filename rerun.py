from pathlib import Path
import json,drive,hashlib
cfg=json.loads(Path('m1/config.json').read_text())
fixture=Path('m1/fixture')
notes={p.stem:p.read_text() for p in fixture.glob('*.md')}
assert len(notes)==25
tasks=json.loads((fixture/'tasks.json').read_text())['tasks']
print(drive.run(dict(folder=cfg['input'],tasks=tasks,expected_digest=hashlib.sha256(json.dumps(notes,sort_keys=True).encode()).hexdigest())))
