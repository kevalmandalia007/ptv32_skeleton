import re,sys,os
# usage: python3 unpack.py OUTDIR bundle1 bundle2 ...   (later bundles overwrite earlier files)
# Order: isa_final_code_bundle, eth10_bundle, can_bundle, v11_programs_bundle, v11_tests_bundle, v12_bundle
# Then:  sed -i 's/txf) < 4/txf) < 2/' OUTDIR/programs/*.py      (2-word FIFOs, D50)
# Check: python3 OUTDIR/checks/audit.py ; bash OUTDIR/programs/run_all.sh (~15 min on 2 cores)
out=sys.argv[1]
for b in sys.argv[2:]:
    parts=re.split(r'(?m)^={3,5} ?FILE:? (\S+) ?={3,5}\n',open(b).read())
    for name,body in zip(parts[1::2],parts[2::2]):
        name=re.sub(r'^isa_final/','',name); p=os.path.join(out,name); assert '..' not in name and not name.startswith('/')
        os.makedirs(os.path.dirname(p) or '.',exist_ok=True); open(p,'w').write(body)
    print(b,len(parts)//2,'files')
