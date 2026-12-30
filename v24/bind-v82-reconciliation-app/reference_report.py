"""Independent ordinary reference, not part of Bind runtime or approval."""
from pathlib import Path
import sys,json
from baseline import baseline
args=json.loads(Path(sys.argv[1]).read_bytes());print(json.dumps(baseline(args),sort_keys=True,separators=(',',':'),ensure_ascii=False))
