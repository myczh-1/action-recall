"""Download only public versioned source archives. Never run repository code."""
import os,tarfile,urllib.request,shutil,tempfile,hashlib
from pathlib import Path
from tasks import tags
os.chdir(Path(__file__).parent)
for tag,digest in zip(tags,Path('archives.sha256').read_text().splitlines(),strict=True):
 repo='vuejs/core' if tag.startswith('core-') or tag=='v3.2.47' else 'vitejs/vite'
 ref=tag.replace('core-','v')
 with tempfile.TemporaryFile() as tmp:
  with urllib.request.urlopen(f'https://codeload.github.com/{repo}/tar.gz/refs/tags/{ref}',timeout=90) as r:
   shutil.copyfileobj(r,tmp)
  tmp.seek(0)
  if hashlib.file_digest(tmp,'sha256').hexdigest()!=digest:raise ValueError('Archive changed: '+ref)
  tmp.seek(0)
  with tarfile.open(fileobj=tmp,mode='r:gz') as archive:
   for item in archive:
    parts=Path(item.name).parts
    if len(parts)!=4 or parts[1]!='packages' or parts[3]!='package.json' or not item.isfile() or '..' in parts:continue
    dest=Path('snapshots',tag,*parts[1:])
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(archive.extractfile(item).read())
