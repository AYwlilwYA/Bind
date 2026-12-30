"""Copy actual Bind result bytes to caller-selected stdout; no business computation."""
from pathlib import Path
import json,sys
x=json.loads(Path(sys.argv[1]).read_bytes())
value=x.get('core',x)['value']
if value.get('case')!='Ok':raise SystemExit(json.dumps(value,ensure_ascii=False))
sys.stdout.buffer.write(bytes(value['value']['csv']))
