"""Prepare the official, hash-verified local TypeScript archive. No npm install or scripts."""
import hashlib,base64,sys,tarfile
from pathlib import Path
archive=Path(__file__).with_name('typescript-5.9.3.tgz');raw=archive.read_bytes()
assert hashlib.sha1(raw).hexdigest()=='5b4f59e15310ab17a216f5d6cf53ee476ede670f'
assert hashlib.sha256(raw).hexdigest()=='10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3'
assert 'sha512-'+base64.b64encode(hashlib.sha512(raw).digest()).decode()=='sha512-jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw=='
out=Path(sys.argv[1]if len(sys.argv)>1 else 'vendor');out.mkdir(exist_ok=False)
with tarfile.open(archive) as t:t.extractall(out,filter='data')
print(out/'package')
