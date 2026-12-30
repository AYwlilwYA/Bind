"""Public TypeScript import route over the pinned official compiler API component."""
import hashlib, os, pathlib, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
COMPONENT=ROOT/'bind-typescript-ast-v27'
PROFILE='typescript-checked-i64-sdk'
NUMBER_PROFILE='typescript-number-f64'
FLOAT_CORE_SHA='a0b35098d663d88e1c872d4cccd1ab5214c3b6f08bb4588c4386f9cba5f4be4f'
CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73'
PINS={
 'import_ts.cjs':'8436e45bf5c3ccd1c17d5514ffbc8185e4314fc413273f4cf94b047998cb1e6a',
 'prepare_vendor.py':'247c41d8681f65c23c72246008b49793649aca41703749dd9053e67b56813068',
 'typescript-5.9.3.files.json':'9eb97a18581c4bcfacc4e82b062622d4cf99c94faedd353fe8e873cd79fbf6a7',
 'typescript-5.9.3.tgz':'10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3',
 'bind_i64.mts':'b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86',
 'TYPESCRIPT-LICENSE.txt':'a7d00bfd54525bc694b6e32f64c7ebcf5e6b7ae3657be5cc12767bce74654a47'}
def digest(b):return hashlib.sha256(b).hexdigest()

def invoke(a,*,bounded,need,canon,parse,read_json,file_pin,core_identity,core_call,publish_files):
    profile=a.profile;number=profile==NUMBER_PROFILE
    need(a.from_language=='typescript' and a.to_language=='bind' and profile in (PROFILE,NUMBER_PROFILE),
         'E_PROFILE','explicit TypeScript -> Bind profile typescript-checked-i64-sdk or typescript-number-f64 required')
    need(a.output is not None and a.apply_to is None and a.entry,
         'E_INPUT','TypeScript requires --entry and new --output, not a file/Project edit')
    need(not any((a.c_abi,a.identity_map,a.expect_map_sha256,a.notes,a.notes_out,a.runtime_out,a.pin)),
         'E_INPUT','TypeScript import does not admit existing identity map, notes, runtime export or authority pin')
    need(a.source.suffix=='.mts' and a.source.name!='bind_i64.mts','E_INPUT','explicit .mts input source separate from checked SDK required')
    out=a.output.absolute();mp=(a.map or Path(str(out)+'.map.json')).absolute()
    need(out.resolve()!=mp.resolve() and out.parent.is_dir() and mp.parent.is_dir() and
         not os.path.lexists(out) and not os.path.lexists(mp),'E_OUTPUT','distinct new source and AST map paths required; no overwrite')
    # Source-only deployments may omit the redistributable npm archive
    # when an explicitly prepared and independently pinned vendor is used.
    verified_pins={f:h for f,h in PINS.items() if (not number or f!='bind_i64.mts') and (f!='typescript-5.9.3.tgz' or a.typescript_dir is None or (COMPONENT/f).exists())}
    def verify_components():
        need(all((COMPONENT/f).is_file() and digest((COMPONENT/f).read_bytes())==h for f,h in verified_pins.items()),
             'E_ENGINE','verified official TS AST component or offline dependency differs')
    verify_components()
    core,engine=core_identity(a);need(engine==(FLOAT_CORE_SHA if number else CORE_SHA),'E_ENGINE','TypeScript requires the exact selected Bind checker (number-f64 requires explicit Float core and SHA)')
    source_raw=bounded(a.source);source_sha=digest(source_raw)
    need(len(source_raw)<=1024*1024,'E_RESOURCE','TypeScript source exceeds 1 MiB')
    need(a.expect_input_sha256 is None or a.expect_input_sha256==source_sha,'E_PIN','TypeScript input raw SHA differs')
    sdk_path=a.source.absolute().parent/'bind_i64.mts';sdk=None if number else bounded(sdk_path)
    need(number or digest(sdk)==PINS['bind_i64.mts'],'E_PROFILE','exact checked-i64 SDK sibling required; not inferred from JS number or unbounded bigint')
    node=shutil.which('node');need(node is not None,'E_ENGINE','Node runtime unavailable for official TS compiler API')
    with tempfile.TemporaryDirectory(prefix='bind-public-ts-') as t:
        work=Path(t);snapshot=work/a.source.name;snapshot.write_bytes(source_raw)
        if not number:(work/'bind_i64.mts').write_bytes(sdk)
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','LANG':'C.UTF-8','TZ':'UTC','HOME':str(work),'TMPDIR':str(work)}
        if a.typescript_dir is None:
            vendor=work/'vendor'
            # Offline extraction of the exact licensed official archive. No
            # npm, network, install scripts, or global path modification.
            try:r=subprocess.run([sys.executable,str(COMPONENT/'prepare_vendor.py'),str(vendor)],env=env,capture_output=True,timeout=60)
            except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','offline TS dependency preparation timed out')
            need(r.returncode==0,'E_ENGINE','offline pinned TS archive extraction failed: '+r.stderr.decode(errors='replace')[-500:])
            ts_dir=vendor/'package';dependency='exact_bundled_offline_archive'
        else:
            ts_dir=a.typescript_dir.resolve();dependency='explicit_pinned_official_compiler_directory'
        graph=work/'candidate.json';mapping=work/'candidate.map.json'
        cmd=[str(Path(node).resolve()),str(COMPONENT/'import_ts.cjs'),'--source',str(snapshot),
             '--typescript-dir',str(ts_dir),'--entry',a.entry,'--numeric','number-f64' if number else 'checked-i64-sdk','--core',str(core),
             '--output',str(graph),'--manifest',str(mapping)]
        try:r=subprocess.run(cmd,env=env,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','official TS AST compiler timed out')
        need(len(r.stdout)<2*1024*1024 and len(r.stderr)<2*1024*1024,'E_RESOURCE','TS compiler output limit')
        try:result=parse(r.stdout)
        except (ValueError,TypeError):need(False,'E_ENGINE','official TS compiler returned invalid receipt')
        if r.returncode or not result.get('ok'):
            need(not graph.exists() and not mapping.exists(),'E_ENGINE','refused TS importer unexpectedly generated a candidate')
            return {**result,'ok':False,'published':False,'profile_selection':profile,'input_raw_sha256':source_sha},1
        candidate=read_json(graph);m=read_json(mapping);program=file_pin(candidate)
        raw=graph.read_bytes()
        need(result['source_sha256']==m['source_sha256']==source_sha and result['derived_bind_sha256']==m['derived_bind_sha256']==digest(raw),
             'E_PIN','source and candidate projection receipt differs')
        need(m.get('bind_checked') is True and m.get('bind_core_sha256')==engine and m.get('bind_source_sha256')==program['source_sha256'],
             'E_PIN','Bind checked source identity differs')
        # New public boundary independently checks exact canonical candidate.
        exact=work/'canonical.json';exact.write_bytes(canon(candidate))
        check,rc=core_call([str(core),'check',str(exact),'--expect-source-sha',program['source_sha256']],core,engine)
        need(rc==0 and check.get('ok') is True and check.get('independent_transport_verified') is True and
             check.get('source_sha256')==program['source_sha256'] and check.get('checked_ir_sha256')==m.get('checked_ir_sha256'),
             'E_PIN','public actual checker differs from TS candidate proof')
        verify_components()
        need(bounded(a.source)==source_raw and (number or bounded(sdk_path)==sdk),
             'E_STALE','TypeScript source or SDK changed during projection')
        need(m.get('profile')==('number-f64' if number else 'checked-i64-sdk'),'E_PIN','numeric profile differs from requested source semantics')
        m['program']=program;m['dependency_preparation']=dependency;m['component_sha256']=verified_pins
        m['publication_scope']='new_checked_candidate_only_no_existing_program_write'
        mb=canon(m)+b'\n'
        publish_files([(out,raw),(mp,mb)])
        need(digest(out.read_bytes())==digest(raw) and digest(mp.read_bytes())==digest(mb),
             'E_OUTPUT','published source or map identity differs')
    return {'ok':True,'status':'translated','translation':'typescript-to-bind','profile_selection':profile,
            'input_raw_sha256':source_sha,'program':program,'checked_ir_sha256':m['checked_ir_sha256'],
            'typescript_version':'5.9.3','dependency_preparation':dependency,'published':True,
            'authority_scope':'new_checked_source_candidate_not_workspace_commit',
            'artifacts':[{'path':str(out),'sha256':digest(raw),'bytes':len(raw)},
                         {'path':str(mp),'sha256':digest(mb),'bytes':len(mb)}]},0
