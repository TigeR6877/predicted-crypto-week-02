import shutil, pathlib
p = pathlib.Path('PREDICTED.json')
if p.exists():
    pathlib.Path('/output').mkdir(exist_ok=True)
    shutil.copy(p, '/output/PREDICTED.json')
    print('bind file copied')
else:
    print('PREDICTED.json not yet bound')
