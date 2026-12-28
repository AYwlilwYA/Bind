"""Local package-data assembly only; native/Bind linker resolves actual edges."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--entry-package",required=True);p.add_argument("--entry-version",required=True)
p.add_argument("--entry-def",required=True);p.add_argument("--output",required=True)
p.add_argument("packages",nargs="+")
a=p.parse_args()
bundle={"schema":"bind-bundle-v1","entry":{"package":a.entry_package,"version":a.entry_version,"def":a.entry_def},
        "packages":[json.loads(Path(path).read_text()) for path in a.packages]}
Path(a.output).write_text(json.dumps(bundle,ensure_ascii=False,separators=(",",":"))+"\n")
