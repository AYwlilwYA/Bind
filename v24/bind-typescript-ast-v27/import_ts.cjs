// Official TypeScript compiler AST + TypeChecker to ordinary Bind source.
// No language grammar, tokenizer, transpiler, or text-based symbol resolution.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),os=require('node:os'),cp=require('node:child_process');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const LIB_LOCK_SHA='9eb97a18581c4bcfacc4e82b062622d4cf99c94faedd353fe8e873cd79fbf6a7';
const TS_SHA='3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675';
const FLOAT_CORE_SHA='a0b35098d663d88e1c872d4cccd1ab5214c3b6f08bb4588c4386f9cba5f4be4f';
const F64=Object.freeze({kind:'float',bits:64});
const CORE_SHA='5ffbc42681f17ae388f77fc2bb8d9aca3fd918025828eff6c68b79e58c4fae73';
const SDK_SHA='b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86';
const MIN=-(1n<<63n),MAX=(1n<<63n)-1n;
const fail=(m,n,source)=>{const e=new Error(m);e.code='E_AST_UNSUPPORTED';if(n&&source){const pos=source.getLineAndCharacterOfPosition(n.getStart(source));e.location={line:pos.line+1,column:pos.character+1,kind:arrayName(n.kind)}}throw e};
let ts=null;const arrayName=k=>ts?ts.SyntaxKind[k]:String(k);
const need=(x,m,n,s)=>{if(!x)fail(m,n,s)};
function args(argv){const o=Object.create(null);for(let i=0;i<argv.length;i+=2){need(i+1<argv.length&&argv[i].startsWith('--'),'expected --key value');const k=argv[i].slice(2);need(['source','typescript-dir','entry','numeric','output','manifest','emit-original-dir','core'].includes(k)&&!(k in o),'unknown or repeated option '+k);o[k]=argv[i+1]}for(const k of ['source','typescript-dir','entry','numeric','output','manifest','core'])need(o[k],'missing --'+k);need(['checked-i64-sdk','number-f64'].includes(o.numeric),'explicit checked-i64-sdk or number-f64 numeric profile required');return o}
function encode(v){if(v===null)return 'null';if(typeof v==='bigint')return v.toString();if(typeof v==='string'||typeof v==='boolean'||typeof v==='number')return JSON.stringify(v);if(Array.isArray(v))return '['+v.map(encode).join(',')+']';return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+encode(v[k])).join(',')+'}'}
function main(o){
 const numberMode=o.numeric==='number-f64',corePin=numberMode?FLOAT_CORE_SHA:CORE_SHA;
 const lockBytes=fs.readFileSync(path.join(__dirname,'typescript-5.9.3.files.json'));need(sha(lockBytes)===LIB_LOCK_SHA,'official TypeScript file lock mismatch');const fileLock=JSON.parse(lockBytes);
 const vendor=path.resolve(o['typescript-dir']);const lib=path.join(vendor,'lib');const compiler=path.join(lib,'typescript.js');
 need(sha(fs.readFileSync(compiler))===TS_SHA,'official pinned TypeScript compiler bytes differ');ts=require(compiler);need(ts.version==='5.9.3','wrong compiler version');
 const sourcePath=path.resolve(o.source),sdkPath=path.join(path.dirname(sourcePath),'bind_i64.mts');
 need(sourcePath!==sdkPath&&sourcePath.endsWith('.mts'),'ordinary TS input must be a separate .mts file');
 const raw=fs.readFileSync(sourcePath),sdk=numberMode?null:fs.readFileSync(sdkPath);
 need(raw.length<=1024*1024,'TS input exceeds bound');need(numberMode||sha(sdk)===SDK_SHA,'checked-i64 SDK source must match pinned arithmetic contract');
 let sourceText;try{sourceText=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw)}catch(e){fail('TS source is not exact UTF-8')}
 const source=ts.createSourceFile(sourcePath,sourceText,ts.ScriptTarget.ES2022,true,ts.ScriptKind.TS);
 need(!source.parseDiagnostics.length,'TypeScript parser rejected source');
 need(!source.referencedFiles.length&&!source.typeReferenceDirectives.length&&!source.libReferenceDirectives.length,'reference directives unsupported');
 need(!source.pragmas?.has('ts-nocheck')&&!source.commentDirectives?.length,'TypeScript semantic diagnostic suppressions are unsupported');
 const helperNames=new Set(['add','sub','mul','div','mod']);
 // Preflight only AST nodes, no arbitrary module load, no side effect import.
 for(const n of source.statements){
  if(ts.isImportDeclaration(n)){
   need(!numberMode,'number-f64 profile uses ordinary number without imports',n,source);
   need(ts.isStringLiteral(n.moduleSpecifier)&&n.moduleSpecifier.text==='./bind_i64.mjs','only exact checked SDK import',n,source);
   need(n.importClause&&!n.importClause.isTypeOnly&&!n.importClause.name&&n.importClause.namedBindings&&ts.isNamedImports(n.importClause.namedBindings),'named value SDK imports only',n,source);
   for(const x of n.importClause.namedBindings.elements)need(!x.isTypeOnly&&helperNames.has((x.propertyName||x.name).text),'unsupported SDK symbol',x,source);
  }else need(ts.isFunctionDeclaration(n)&&n.name&&n.body&&!n.asteriskToken,'top-level ordinary named function definitions only',n,source);
 }
 // Checked official compiler host only reads exact supplied TS/SDK and official lib declaration files.
 const options={target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.NodeNext,moduleResolution:ts.ModuleResolutionKind.NodeNext,strict:true,noImplicitReturns:true,noImplicitAny:true,noEmitOnError:true,skipLibCheck:true,types:[],lib:['lib.es2022.d.ts'],outDir:path.resolve(o['emit-original-dir']||path.join(path.dirname(sourcePath),'_not_emitted'))};
 const data=new Map([[sourcePath,sourceText]]);if(!numberMode)data.set(sdkPath,sdk.toString('utf8'));
 const libFile=f=>path.dirname(path.resolve(f))===lib&&/^lib(?:\..+)?\.d\.ts$/.test(path.basename(f));
 const reads=new Map();
 function read(f){f=path.resolve(f);if(data.has(f))return data.get(f);if(libFile(f)&&fs.existsSync(f)){const b=fs.readFileSync(f);const h=sha(b);need(fileLock[path.basename(f)]===h,'official TypeScript lib file differs: '+path.basename(f));reads.set(path.basename(f),h);return b.toString('utf8')}return undefined}
 const host=ts.createCompilerHost(options);
 host.getSourceFile=(f,lv)=>{const s=read(f);return s===undefined?undefined:ts.createSourceFile(f,s,lv,true,ts.ScriptKind.TS)};
 host.fileExists=f=>data.has(path.resolve(f))||libFile(f)&&fs.existsSync(f);
 host.readFile=read;host.getCurrentDirectory=()=>path.dirname(sourcePath);host.realpath=f=>path.resolve(f);
 host.getDefaultLibLocation=()=>lib;host.getDefaultLibFileName=()=>path.join(lib,'lib.es2022.d.ts');
 const program=ts.createProgram([...data.keys()],options,host);const sf=program.getSourceFile(sourcePath);const checker=program.getTypeChecker();
 const diagnostics=ts.getPreEmitDiagnostics(program);if(diagnostics.length){const msg=diagnostics.map(d=>ts.flattenDiagnosticMessageText(d.messageText,'\n')).join('; ');fail('official TypeScript semantic diagnostics: '+msg)}
 const aliases=new Map(),functions=new Map(),declMapping=[],mapping=[];const ids=new Set();
 for(const n of sf.statements)if(ts.isImportDeclaration(n)){
  for(const x of n.importClause.namedBindings.elements){
   const alias=checker.getSymbolAtLocation(x.name);need(alias&&(alias.flags&ts.SymbolFlags.Alias),'unresolved checked SDK alias',x,sf);
   const target=checker.getAliasedSymbol(alias);const name=(x.propertyName||x.name).text;
   need(target.getName()===name&&target.declarations?.length===1&&path.resolve(target.declarations[0].getSourceFile().fileName)===sdkPath,'SDK symbol origin differs',x,sf);
   aliases.set(alias,name);
  }
 }else {
  const nSym=checker.getSymbolAtLocation(n.name);need(nSym&&nSym.declarations?.length===1,'overloads/merged functions unsupported',n,sf);
  need(!n.typeParameters?.length&&(!n.modifiers||n.modifiers.every(x=>x.kind===ts.SyntaxKind.ExportKeyword)),'unsupported modifiers/generic function',n,sf);
  need(!ids.has(n.name.text),'duplicate function identity',n,sf);ids.add(n.name.text);
  functions.set(nSym,{node:n,id:n.name.text,params:[],returns:null});
 }
 const declared=t=>{need(t,'explicit type annotation required');if(!numberMode&&t.kind===ts.SyntaxKind.BigIntKeyword)return 'i64';if(numberMode&&t.kind===ts.SyntaxKind.NumberKeyword)return F64;if(t.kind===ts.SyntaxKind.BooleanKeyword)return 'bool';fail(numberMode?'only explicit number and boolean annotations supported':'only explicit bigint (checked-i64 contract) and boolean types supported; JS number is not i64',t,sf)};
 const inferred=n=>{const t=checker.getTypeAtLocation(n);if(!numberMode&&(t.flags&ts.TypeFlags.BigIntLike))return 'i64';if(numberMode&&(t.flags&ts.TypeFlags.NumberLike))return F64;if(t.flags&ts.TypeFlags.BooleanLike)return 'bool';fail('unsupported/inexact semantic type '+checker.typeToString(t),n,sf)};
 for(const f of functions.values()){
  for(const p of f.node.parameters){
   need(ts.isIdentifier(p.name)&&!p.initializer&&!p.dotDotDotToken&&!p.questionToken&&!p.modifiers,'plain required named parameters only',p,sf);
   const t=declared(p.type);need(inferred(p.name)===t,'declared and semantic param type differ',p,sf);
   f.params.push({id:p.name.text,type:t,sym:checker.getSymbolAtLocation(p.name),node:p});
  }
  f.returns=declared(f.node.type);
 }
 const esc=x=>String(x).replaceAll('~','~0').replaceAll('/','~1');
 function mark(n,p,symbol){const start=n.getStart(sf),end=n.getEnd(),lc=sf.getLineAndCharacterOfPosition(start);mapping.push({path:p,kind:arrayName(n.kind),start_utf16:start,end_utf16:end,line:lc.line+1,column:lc.character+1,...(symbol?{symbol}:{} )})}
 const C=value=>({op:'const',value}),R=id=>({op:'ref',id}),P=(name,args)=>({op:'prim',name,args});
 function floatConst(x){const b=Buffer.alloc(8);b.writeDoubleBE(x);return {op:'const_float',type:F64,bits_hex:b.toString('hex')}}
 function exactBigint(n){need(ts.isBigIntLiteral(n),'expected bigint literal',n,sf);return BigInt(n.text.slice(0,-1).replaceAll('_',''))}
 function defBody(f){
  const env=new Map(),names=new Set();let seq=0;const params=Object.create(null); // All identifier names are data, never JavaScript prototype setters.
  for(const p of f.params){need(p.sym&&!names.has(p.id),'invalid binding',p.node,sf);names.add(p.id);params[p.id]=p.type;env.set(p.sym,{id:p.id,type:p.type,mutable:true});declMapping.push({def_id:f.id,port_id:p.id,source_start_utf16:p.node.getStart(sf)})}
  const path0='$/defs/'+esc(f.id);
  function expr(n,p){
   const t=inferred(n);mark(n,p);
   if(ts.isParenthesizedExpression(n))return expr(n.expression,p);
   if(numberMode&&ts.isNumericLiteral(n)){const x=Number(n.text);need(!Number.isNaN(x),'official numeric literal did not decode to number',n,sf);return floatConst(x)}
   if(ts.isBigIntLiteral(n)){const x=exactBigint(n);need(x>=MIN&&x<=MAX,'bigint literal outside explicit i64 domain',n,sf);return C(x)}
   if(n.kind===ts.SyntaxKind.TrueKeyword||n.kind===ts.SyntaxKind.FalseKeyword)return C(n.kind===ts.SyntaxKind.TrueKeyword);
   if(ts.isIdentifier(n)){
    const sym=checker.getSymbolAtLocation(n),v=env.get(sym);need(v&&v.type===t,'unresolved local semantic symbol',n,sf);
    mark(n,p,{def_id:f.id,slot_id:v.id});return R(v.id);
   }
   if(ts.isPrefixUnaryExpression(n)){
    if(numberMode&&inferred(n.operand)===F64){need(n.operator===ts.SyntaxKind.MinusToken||n.operator===ts.SyntaxKind.PlusToken,'only numeric unary + or -',n,sf);if(n.operator===ts.SyntaxKind.PlusToken)return expr(n.operand,p);return {op:'float_unary',operator:'neg',args:[expr(n.operand,p+'/args/0')]}}
    if(n.operator===ts.SyntaxKind.MinusToken&&ts.isBigIntLiteral(n.operand)){const x=-exactBigint(n.operand);need(x>=MIN&&x<=MAX,'signed bigint literal outside i64 domain',n,sf);return C(x)}
    need(n.operator===ts.SyntaxKind.ExclamationToken&&inferred(n.operand)==='bool','only boolean ! or signed bigint literal (arithmetic uses SDK)',n,sf);
    return P('not',[expr(n.operand,p+'/args/0')]);
   }
   if(ts.isBinaryExpression(n)){
    const k=n.operatorToken.kind;
    if(numberMode&&inferred(n.left)===F64&&inferred(n.right)===F64){
     const arithmetic=new Map([[ts.SyntaxKind.PlusToken,'add'],[ts.SyntaxKind.MinusToken,'sub'],[ts.SyntaxKind.AsteriskToken,'mul'],[ts.SyntaxKind.SlashToken,'div']]).get(k);
     const compare=new Map([[ts.SyntaxKind.EqualsEqualsEqualsToken,'eq'],[ts.SyntaxKind.ExclamationEqualsEqualsToken,'ne'],[ts.SyntaxKind.LessThanToken,'lt'],[ts.SyntaxKind.LessThanEqualsToken,'le'],[ts.SyntaxKind.GreaterThanToken,'gt'],[ts.SyntaxKind.GreaterThanEqualsToken,'ge']]).get(k);
     need(arithmetic||compare,'number operator is not value-equivalent in this profile (modulo, exponentiation, bitwise, coercion rejected)',n,sf);
     const args=[expr(n.left,p+'/args/0'),expr(n.right,p+'/args/1')];return {op:arithmetic?'float_binary':'float_compare',operator:arithmetic||compare,args};
    }
    const op=new Map([[ts.SyntaxKind.EqualsEqualsEqualsToken,'eq'],[ts.SyntaxKind.ExclamationEqualsEqualsToken,'ne'],[ts.SyntaxKind.LessThanToken,'lt'],[ts.SyntaxKind.LessThanEqualsToken,'le'],[ts.SyntaxKind.GreaterThanToken,'gt'],[ts.SyntaxKind.GreaterThanEqualsToken,'ge'],[ts.SyntaxKind.AmpersandAmpersandToken,'and'],[ts.SyntaxKind.BarBarToken,'or']]).get(k);
    need(op,'raw bigint arithmetic / JS coercive operator unsupported; use imported checked SDK functions',n,sf);
    const a=inferred(n.left),b=inferred(n.right);need(a===b,'mixed semantic operand types',n,sf);
    need(['eq','ne'].includes(op)||(['and','or'].includes(op)?a==='bool':a==='i64'),'operator/type mismatch',n,sf);
    return P(op,[expr(n.left,p+'/args/0'),expr(n.right,p+'/args/1')])
   }
   if(ts.isConditionalExpression(n)){need(inferred(n.condition)==='bool'&&inferred(n.whenTrue)===inferred(n.whenFalse),'conditional expression type mismatch',n,sf);
    // Existing Bind select evaluates all values; TS conditional is lazy.
    fail('conditional expression has lazy semantics; use ordinary if/else or explicit function result',n,sf)
   }
   if(ts.isCallExpression(n)){
    need(ts.isIdentifier(n.expression)&&!n.questionDotToken&&!n.typeArguments?.length,'static direct function calls only',n,sf);
    const sym=checker.getSymbolAtLocation(n.expression),helper=aliases.get(sym);
    if(helper){need(n.arguments.length===2&&n.arguments.every(a=>inferred(a)==='i64')&&t==='i64','exact checked SDK signature mismatch',n,sf);
     mark(n,p,{checked_sdk:helper,origin:'bind_i64.mts'});return P(helper,n.arguments.map((a,i)=>expr(a,p+'/args/'+i)))}
    const target=functions.get(sym);need(target&&n.arguments.length===target.params.length&&t===target.returns,'unresolved or mismatched static function call',n,sf);
    mark(n,p,{def_id:target.id,ports:target.params.map(x=>x.id)});
    return {op:'call',target:target.id,args:n.arguments.map((x,i)=>{need(inferred(x)===target.params[i].type,'argument type mismatch',x,sf);return {port:target.params[i].id,value:expr(x,p+'/args/'+i+'/value')}})};
   }
   fail('unsupported official AST expression '+arrayName(n.kind),n,sf)
  }
  function stmts(ns,p){
   const out=[];const one=(n)=>{const at=p+'/'+out.length;
    if(ts.isBlock(n)){for(const sub of n.statements)one(sub);return}
    mark(n,at);
    if(ts.isVariableStatement(n)){
     need(!n.modifiers?.length&&!(n.declarationList.flags&ts.NodeFlags.Using),'ordinary variable statement only',n,sf);
     const fl=n.declarationList.flags;need(fl&(ts.NodeFlags.Let|ts.NodeFlags.Const),'var scope unsupported',n,sf);
     for(const d of n.declarationList.declarations){need(ts.isIdentifier(d.name)&&d.initializer,'explicit initialized local only',d,sf);const t=declared(d.type);need(inferred(d.name)===t&&inferred(d.initializer)===t,'local semantic type differs',d,sf);
      const sym=checker.getSymbolAtLocation(d.name);need(sym&&!env.has(sym),'local binding duplicated',d,sf);
      let id;do{id=d.name.text+'__local'+(++seq)}while(names.has(id));names.add(id);
      const a=p+'/'+out.length;const value=expr(d.initializer,a+'/value');env.set(sym,{id,type:t,mutable:!!(fl&ts.NodeFlags.Let)});
      mark(d,a,{def_id:f.id,slot_id:id});out.push({op:'bind',target:id,value});
     }return
    }
    if(ts.isExpressionStatement(n)){
     const x=n.expression;need(ts.isBinaryExpression(x)&&x.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isIdentifier(x.left),'only ordinary named assignment statements',n,sf);
     const v=env.get(checker.getSymbolAtLocation(x.left));need(v&&v.mutable&&inferred(x.right)===v.type,'immutable or unresolved assignment target',x,sf);
     mark(x.left,at,{def_id:f.id,slot_id:v.id});out.push({op:'bind',target:v.id,value:expr(x.right,at+'/value')});return
    }
    if(ts.isReturnStatement(n)){need(n.expression&&inferred(n.expression)===f.returns,'explicit matching return',n,sf);out.push({op:'end',value:expr(n.expression,at+'/value')});return}
    if(ts.isIfStatement(n)){need(inferred(n.expression)==='bool','if condition must be boolean',n,sf);out.push({op:'activate',mode:'once',cond:expr(n.expression,at+'/cond'),body:stmts([n.thenStatement],at+'/body'),else:n.elseStatement?stmts([n.elseStatement],at+'/else'):[]});return}
    if(ts.isWhileStatement(n)){need(inferred(n.expression)==='bool','while condition must be boolean',n,sf);out.push({op:'activate',mode:'keep',cond:expr(n.expression,at+'/cond'),body:stmts([n.statement],at+'/body'),else:[]});return}
    fail('unsupported official AST statement '+arrayName(n.kind),n,sf)
   };for(const n of ns)one(n);return out
  }
  return {params,returns:f.returns,body:stmts(f.node.body.statements,path0+'/body')}
 }
 const defs=Object.create(null);
 for(const f of functions.values()){need(!hasOwn(defs,f.id),'duplicate def');defs[f.id]=defBody(f)}
 const chosen=[...functions.values()].find(f=>f.id===o.entry);need(chosen&&chosen.node.modifiers?.some(m=>m.kind===ts.SyntaxKind.ExportKeyword),'entry must be explicitly exported');
 const graph={schema:1,entry:chosen.id,defs};
 const graphBytes=Buffer.from(encode(graph)+'\n');
 const core=path.resolve(o.core);need(sha(fs.readFileSync(core))===corePin,'exact stable Bind checker hash differs');let checked;
 const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'bind-ast-import-'));try{const file=path.join(scratch,'candidate.json');fs.writeFileSync(file,graphBytes);const x=cp.spawnSync(core,['check',file],{encoding:'utf8',timeout:60000,maxBuffer:64*1024*1024});need(x.status===0,'actual Bind checker rejected candidate: '+String(x.stdout).slice(0,1000));checked=JSON.parse(x.stdout);need(checked.ok&&checked.source_sha256===sha(Buffer.from(encode(graph)))&&checked.independent_transport_verified,'exact Bind checked candidate receipt differs');}finally{fs.rmSync(scratch,{recursive:true,force:true})}
 need(sha(fs.readFileSync(core))===corePin,'Bind checker changed during projection');
 const manifest={schema:'bind-official-ts-ast-import-v1',source_file:path.basename(sourcePath),source_sha256:sha(raw),...(!numberMode?{sdk_sha256:SDK_SHA}:{}),typescript_version:ts.version,typescript_compiler_sha256:TS_SHA,typescript_file_lock_sha256:LIB_LOCK_SHA,official_lib_files:Object.fromEntries([...reads].sort()),profile:o.numeric,source_schema:1,derived_bind_sha256:sha(graphBytes),diagnostics:[],bind_core_sha256:corePin,bind_source_sha256:checked.source_sha256,checked_ir_sha256:checked.checked_ir_sha256,bind_checked:true,declared_ports:declMapping,stable_defs:[...functions.values()].map(f=>({def_id:f.id,source_start_utf16:f.node.getStart(sf)})),mapping,...(numberMode?{numeric_semantics:'binary64 arithmetic and comparisons, signed-zero observable, NaN abstract value (payload/sign not JS language contract)'}:{}),authority:'derived ordinary Bind proposal only; source remains unmodified; no workspace commit'};
 // Actual TS emission is optional verification artifact, not part of Bind backend.
 const output=path.resolve(o.output),receipt=path.resolve(o.manifest);need(output!==receipt&&!fs.existsSync(output)&&!fs.existsSync(receipt),'output exists or collision');
 if(o['emit-original-dir']){
  const dir=path.resolve(o['emit-original-dir']);need(!fs.existsSync(dir),'original emit directory exists');fs.mkdirSync(dir,{recursive:false});
  const emitted=program.emit(undefined,(name,text)=>{const dst=path.resolve(name);need(path.dirname(dst)===dir&&/\.mjs$/.test(dst),'unexpected official compiler output');fs.writeFileSync(dst,text,{flag:'wx'})});
  need(!emitted.emitSkipped&&!emitted.diagnostics.length,'official TypeScript emission failed')
 }
 fs.writeFileSync(output,graphBytes,{flag:'wx'});fs.writeFileSync(receipt,JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
 console.log(JSON.stringify({ok:true,profile:o.numeric,source_sha256:manifest.source_sha256,derived_bind_sha256:manifest.derived_bind_sha256,typescript_version:ts.version,definitions:Object.keys(defs).length,source_mapping_sites:mapping.length}));
}
const hasOwn=(x,k)=>Object.prototype.hasOwnProperty.call(x,k);
try{main(args(process.argv.slice(2)))}catch(e){console.log(JSON.stringify({ok:false,code:e.code||'E_AST_IMPORT',error:e.message,location:e.location}));process.exitCode=1}
