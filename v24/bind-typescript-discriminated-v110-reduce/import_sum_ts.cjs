// Official TS5.9 Compiler/TypeChecker only. Strict finite readonly value subset.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const LIB_SHA='9eb97a18581c4bcfacc4e82b062622d4cf99c94faedd353fe8e873cd79fbf6a7',TS_SHA='3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675';
const SDK={'bind_i64.mts':'b9b9b4553e142f6e67d315e1fe726894237157951fe06fdd15cbc1bf560efa86','bind_value.mts':'b1fbfb2cb0cc02d03766d8616e2f0b0fb28f9615c926fcf1f20b1ca5da3701f0'};
let ts;
function need(x,msg,n){if(!x){const e=new Error(msg);e.code='E_AST_UNSUPPORTED';if(n){const s=n.getSourceFile(),p=s.getLineAndCharacterOfPosition(n.getStart(s));e.location={file:path.basename(s.fileName),line:p.line+1,column:p.character+1,kind:ts.SyntaxKind[n.kind]}}throw e}}
function encode(x){if(x===null)return 'null';if(typeof x==='bigint')return x.toString();if(typeof x==='number'||typeof x==='string'||typeof x==='boolean')return JSON.stringify(x);if(Array.isArray(x))return '['+x.map(encode).join(',')+']';return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+encode(x[k])).join(',')+'}'}
const eq=(a,b)=>encode(a)===encode(b),ident=x=>typeof x==='string'&&/^[A-Za-z_][A-Za-z0-9_]{0,63}$/.test(x)&&!['__proto__','constructor','prototype'].includes(x),P=(name,args)=>({op:'prim',name,args}),ref=id=>({op:'ref',id});
function parseArgs(v){const a={};for(let i=0;i<v.length;i+=2){need(i+1<v.length&&v[i].startsWith('--'),'exact option');const k=v[i].slice(2);need(['manifest','typescript-dir','lib-lock','prefix','version','entry','output','origin','emit-original-dir'].includes(k)&&!(k in a),'unexpected/repeated option '+k);a[k]=v[i+1]}for(const k of ['manifest','typescript-dir','lib-lock','prefix','version','entry','output','origin'])need(a[k],'missing '+k);return a}
function main(a){
 const lock=fs.readFileSync(a['lib-lock']);need(sha(lock)===LIB_SHA,'exact official compiler file lock');const lockMap=JSON.parse(lock),vendor=path.resolve(a['typescript-dir']),lib=path.join(vendor,'lib'),cc=path.join(lib,'typescript.js');need(sha(fs.readFileSync(cc))===TS_SHA,'exact TypeScript official compiler');ts=require(cc);need(ts.version==='5.9.3','official version');
 const manifestPath=path.resolve(a.manifest),dir=path.dirname(manifestPath),mr=fs.readFileSync(manifestPath),man=JSON.parse(mr);need(Object.keys(man).sort().join(',')==='files,schema'&&man.schema==='bind-ts-discriminated-project-v1'&&man.files&&typeof man.files==='object','exact explicit source-set manifest');
 const names=Object.keys(man.files).sort();need(names.length>=3&&names.length<=32&&names.every(n=>/^[A-Za-z_][A-Za-z_0-9]{0,63}\.mts$/.test(n))&&Object.keys(SDK).every(n=>man.files[n]===SDK[n]),'bounded explicit module source-set + exact SDK files');
 need(/^[A-Za-z_][A-Za-z0-9_.]{0,96}$/.test(a.prefix)&&/^[A-Za-z0-9_.-]{1,24}$/.test(a.version)&&/^[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*$/.test(a.entry),'exact package prefix/version and module.entry');
 const texts=new Map(),sourceBy=new Map(),reads=new Map(),raws=new Map();let total=0;
 for(const n of names){const f=path.join(dir,n);need(fs.lstatSync(f).isFile()&&!fs.lstatSync(f).isSymbolicLink()&&fs.realpathSync(f)===f,'regular exact source path '+n);const b=fs.readFileSync(f);total+=b.length;need(total<=1024*1024&&sha(b)===man.files[n],'source bytes/size differs '+n);const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(b);texts.set(f,text);raws.set(n,b)}
 const modules=names.filter(n=>!(n in SDK)),moduleSet=new Set(modules),typeNames=new Set(),helpers={'bind_i64.mts':new Set(['add','sub','mul','div','mod']),'bind_value.mts':new Set(['len','at','append'])};
 const fileName=n=>path.basename(n.getSourceFile().fileName);
 const modName=n=>n.slice(0,-4),pkg=n=>a.prefix+'.'+modName(n),qualified=(n,name)=>pkg(n)+'@'+a.version+'::'+name;
 const options={target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.NodeNext,moduleResolution:ts.ModuleResolutionKind.NodeNext,strict:true,noImplicitReturns:true,noImplicitAny:true,noEmitOnError:true,skipLibCheck:true,types:[],lib:['lib.es2022.d.ts'],outDir:path.resolve(a['emit-original-dir']||path.join(dir,'_not_emitted'))};
 const libFile=f=>path.dirname(path.resolve(f))===lib&&/^lib(?:\..+)?\.d\.ts$/.test(path.basename(f));
 function read(f){f=path.resolve(f);if(texts.has(f))return texts.get(f);if(libFile(f)&&fs.existsSync(f)){const b=fs.readFileSync(f),h=sha(b);need(lockMap[path.basename(f)]===h,'official TypeScript lib differs '+path.basename(f));reads.set(path.basename(f),h);return b.toString('utf8')}return undefined}
 const host=ts.createCompilerHost(options);host.getSourceFile=(f,lv)=>{const t=read(f);return t===undefined?undefined:ts.createSourceFile(f,t,lv,true,ts.ScriptKind.TS)};host.fileExists=f=>texts.has(path.resolve(f))||libFile(f)&&fs.existsSync(f);host.readFile=read;host.getCurrentDirectory=()=>dir;host.realpath=f=>path.resolve(f);host.getDefaultLibLocation=()=>lib;host.getDefaultLibFileName=()=>path.join(lib,'lib.es2022.d.ts');host.getDirectories=()=>[];host.directoryExists=f=>[dir,lib,vendor,path.dirname(vendor),path.dirname(dir)].includes(path.resolve(f));
 const program=ts.createProgram([...texts.keys()],options,host),checker=program.getTypeChecker(),diagnostics=ts.getPreEmitDiagnostics(program);need(!diagnostics.length,'official TS diagnostics: '+diagnostics.map(d=>ts.flattenDiagnosticMessageText(d.messageText,'\n')).join('; '));
 const fns=new Map(),symbols=[],aliases=new Map(),decls=new Map(),typeDecls=new Set(),sums=[],sumByAlias=new Map();
 for(const n of modules){const sf=program.getSourceFile(path.join(dir,n));sourceBy.set(n,sf);need(sf&&!sf.parseDiagnostics.length&&!sf.referencedFiles.length&&!sf.typeReferenceDirectives.length&&!sf.libReferenceDirectives.length&&!sf.pragmas?.has('ts-nocheck')&&!sf.commentDirectives?.length,'unsupported directives');
  for(const st of sf.statements){
   if(ts.isImportDeclaration(st)){need(ts.isStringLiteral(st.moduleSpecifier)&&/^\.\/[A-Za-z_][A-Za-z0-9_]*\.mjs$/.test(st.moduleSpecifier.text),'only explicitly supplied named local module imports',st);const dest=st.moduleSpecifier.text.slice(2,-4)+'.mts';need(names.includes(dest),'undeclared source module',st);const c=st.importClause;need(c&&!c.name&&c.namedBindings&&ts.isNamedImports(c.namedBindings),'named imports only',st);
    for(const e of c.namedBindings.elements){const s=checker.getSymbolAtLocation(e.name);need(s&&(s.flags&ts.SymbolFlags.Alias),'official resolved alias',e);const target=checker.getAliasedSymbol(s),dd=target.declarations;need(dd?.length===1&&path.resolve(dd[0].getSourceFile().fileName)===path.join(dir,dest),'exact alias target declared in locked module',e);aliases.set(s,target);if(dest in SDK)need(!c.isTypeOnly&&!e.isTypeOnly&&helpers[dest].has(target.getName()),'exact SDK helper identity',e)}
   }else if(ts.isTypeAliasDeclaration(st)){need(ident(st.name.text)&&!st.typeParameters?.length&&(!st.modifiers||st.modifiers.every(m=>m.kind===ts.SyntaxKind.ExportKeyword)),'ordinary structural readonly value type alias only',st);typeDecls.add(st)}
   else if(ts.isFunctionDeclaration(st)){need(st.name&&ident(st.name.text)&&st.body&&!st.asteriskToken&&!st.typeParameters?.length&&(!st.modifiers||st.modifiers.every(m=>m.kind===ts.SyntaxKind.ExportKeyword)),'ordinary named synchronous function only',st);const sym=checker.getSymbolAtLocation(st.name);need(sym?.declarations?.length===1&&!fns.has(sym),'exact official single declaration');const f={sym,node:st,module:n,id:st.name.text,exported:!!st.modifiers?.some(x=>x.kind===ts.SyntaxKind.ExportKeyword)};fns.set(sym,f);symbols.push(f)}
   else need(false,'unsupported top-level TS AST node',st)
  }
 }
 function target(s){return aliases.get(s)||s}
 function semantic(t,requireReadonly=false,depth=0,seen=new Set()){
  need(t&&depth<=16&&!seen.has(t),'recursive/unknown value type');let flags=t.flags;
  if(t.flags&ts.TypeFlags.Union){const su=sumByAlias.get(t.aliasSymbol);if(su){need(su.type,'nonrecursive sum only');return su.type}}
  if(requireReadonly)need(!(flags&(ts.TypeFlags.BigIntLiteral|ts.TypeFlags.StringLiteral|ts.TypeFlags.BooleanLiteral)),'non-discriminator literal type is outside projection');
  if(flags&(ts.TypeFlags.BigInt|ts.TypeFlags.BigIntLiteral))return 'i64';
  if(flags&(ts.TypeFlags.Boolean|ts.TypeFlags.BooleanLiteral))return 'bool';
  if(flags&(ts.TypeFlags.String|ts.TypeFlags.StringLiteral))return 'text';
  need(!(flags&(ts.TypeFlags.Any|ts.TypeFlags.Unknown|ts.TypeFlags.Null|ts.TypeFlags.Undefined|ts.TypeFlags.Number|ts.TypeFlags.NumberLiteral|ts.TypeFlags.TypeParameter|ts.TypeFlags.Intersection|ts.TypeFlags.Union)),'unsupported or unconstrained semantic type '+checker.typeToString(t));
  seen=new Set(seen);seen.add(t);
  if(checker.isArrayType(t)){const sym=t.target?.symbol||t.symbol;need(sym&&['ReadonlyArray','Array'].includes(sym.getName())&&(!requireReadonly||sym.getName()==='ReadonlyArray'),'explicit readonly array type required');need(sym.declarations?.every(d=>path.dirname(path.resolve(d.getSourceFile().fileName))===lib),'official array type only');const args=checker.getTypeArguments(t);need(args.length===1,'exact array element');return {list:semantic(args[0],requireReadonly,depth+1,seen)}}
  need(flags&ts.TypeFlags.Object,'unsupported value type '+checker.typeToString(t));need(!checker.getSignaturesOfType(t,ts.SignatureKind.Call).length&&!checker.getSignaturesOfType(t,ts.SignatureKind.Construct).length&&!checker.getIndexInfosOfType(t).length,'functions/methods/index signatures not admitted');
  const props=checker.getPropertiesOfType(t),fields={};need(props.length>=1&&props.length<=64,'bounded readonly record fields');
  for(const s of props){const n=s.getName();need(ident(n)&&!(s.flags&ts.SymbolFlags.Optional)&&s.declarations?.length===1,'exact nonoptional field '+n);const d=s.declarations[0];if(requireReadonly)need(ts.isPropertySignature(d)&&d.modifiers?.some(x=>x.kind===ts.SyntaxKind.ReadonlyKeyword)&&!d.questionToken&&moduleSet.has(fileName(d)),'explicit readonly property signature',d);else need(ts.isPropertySignature(d)||ts.isPropertyAssignment(d)||ts.isShorthandPropertyAssignment(d),'no getters/classes/methods',d);fields[n]=semantic(checker.getTypeOfSymbolAtLocation(s,d),requireReadonly,depth+1,seen)}
  return {record:fields}
 }
 function decl(t){need(t,'explicit type annotation');return semantic(checker.getTypeFromTypeNode(t),true)}
 function inferred(n){return semantic(checker.getTypeAtLocation(n))}
 // Register exact official TypeAlias symbols before evaluating any signatures.
 for(const d of typeDecls)if(ts.isUnionTypeNode(d.type)){
  const sym=checker.getSymbolAtLocation(d.name),t=checker.getTypeFromTypeNode(d.type);need(sym&&t.flags&ts.TypeFlags.Union&&t.aliasSymbol===sym&&t.types.length>=2&&t.types.length<=16,'explicit named finite discriminated union',d);
  const su={module:fileName(d),name:d.name.text,exported:!!d.modifiers?.some(x=>x.kind===ts.SyntaxKind.ExportKeyword),sym,t,variants:[]};need(!sums.some(x=>x.name===su.name),'unique sum alias name under reverse projection',d);sumByAlias.set(sym,su);sums.push(su);
 }
 function discriminant(t,n,strict){
  const props=checker.getPropertiesOfType(t);need(t.flags&ts.TypeFlags.Object&&props.length>=2&&props.length<=64&&!checker.getSignaturesOfType(t,ts.SignatureKind.Call).length&&!checker.getSignaturesOfType(t,ts.SignatureKind.Construct).length&&!checker.getIndexInfosOfType(t).length,'plain readonly discriminated record with payload',n);
  const fields={};let kind=null;
  for(const p of props){const k=p.getName(),ds=p.declarations;need(ident(k)&&!(p.flags&ts.SymbolFlags.Optional)&&ds?.length===1,'exact nonoptional discriminated field',n);const d=ds[0],ft=checker.getTypeOfSymbolAtLocation(p,d);if(strict)need(ts.isPropertySignature(d)&&d.modifiers?.some(x=>x.kind===ts.SyntaxKind.ReadonlyKeyword)&&moduleSet.has(fileName(d)),'explicit readonly discriminated field signature',d);else need(ts.isPropertyAssignment(d)||ts.isPropertySignature(d),'plain discriminated property',n);
   if(k==='kind'){need(ft.flags&ts.TypeFlags.StringLiteral&&/^[A-Za-z_][A-Za-z0-9_]{0,23}$/.test(ft.value),'literal kind identity required',n);kind=ft.value;}else{fields[k]=semantic(ft,strict);need(!fields[k].sum,'nested sum payload is outside this profile',n);}
  }
  need(kind!==null&&Object.keys(fields).length,'required kind and at least one payload field',n);return {kind,payload:{record:fields}};
 }
 for(const su of sums){
  const d=su.sym.declarations[0],seen=new Set();for(const t of su.t.types){const {kind,payload}=discriminant(t,d,true);need(!seen.has(kind),'duplicate discriminant rejected even if payload differs',d);seen.add(kind);const tag='V'+sha(Buffer.from(encode({package:pkg(su.module),version:a.version,alias:su.name,kind}))).slice(0,32)+'_'+kind;su.variants.push({kind,tag,payload});}
  su.variants.sort((a,b)=>a.kind.localeCompare(b.kind,'en'));su.type={sum:Object.fromEntries(su.variants.map(v=>[v.tag,v.payload]))};
 }
 need(sums.length>0,'at least one actual declared discriminated union required');
 for(const t of typeDecls)if(!ts.isUnionTypeNode(t.type))decl(t.type);
 const sumFor=t=>sums.find(s=>eq(s.type,t));
 for(const f of symbols){const n=f.node,seen=new Set();f.params=n.parameters.map(p=>{need(ts.isIdentifier(p.name)&&ident(p.name.text)&&!p.initializer&&!p.dotDotDotToken&&!p.questionToken&&!p.modifiers?.length&&!seen.has(p.name.text),'ordinary explicit parameter',p);seen.add(p.name.text);return {name:p.name.text,sym:checker.getSymbolAtLocation(p.name),type:decl(p.type)}});f.returns=decl(n.type)}
 const records=[],maps=[];
 for(const f of symbols){
  const env=new Map(f.params.map(x=>[x.sym,{id:x.name,type:x.type,mutable:false}])),localTypes={},used=new Set(f.params.map(x=>x.name));let seq=0,forSeq=0,arraySeq=0;let activeMatch=null;const patterns=[],loops=[],arrayMethods=[];
  // Actual lexical declarations, not imported alias spelling (which can change in projection).
  const localNames=new Set(f.params.map(x=>x.name));const pending=[f.node.body];let astCount=0;
  while(pending.length){const z=pending.pop();need(++astCount<=65536,'bounded function AST');if((ts.isVariableDeclaration(z)||ts.isParameter(z))&&ts.isIdentifier(z.name))localNames.add(z.name.text);ts.forEachChild(z,v=>{pending.push(v);})}
  function arrayTmp(t){let n;do{n='_bindArray'+(++arraySeq)}while(used.has(n)||localNames.has(n));return local(n,t,false,null)}
  function forTmp(t){let n;do{n='_bindFor'+(++forSeq)}while(used.has(n)||localNames.has(n));return local(n,t,false,null)}
  function local(name,t,mut,sym){need(ident(name)&&!used.has(name),'shadowed/reused local name outside projection scope');used.add(name);localTypes[name]=t;if(sym)env.set(sym,{id:name,type:t,mutable:mut});return name}
  function tmp(t){let n;do{n='_bindField'+(++seq)}while(used.has(n));return local(n,t,false,null)}
  const mark=(n,p)=>maps.push({module:f.module,definition_id:qualified(f.module,f.id),source_start_utf16:n.getStart(n.getSourceFile()),source_end_utf16:n.getEnd(),construction_path_hint:p});
  function expr(n,expected,pre,allowConstruct,p){
   if(ts.isParenthesizedExpression(n))return expr(n.expression,expected,pre,allowConstruct,p);
   const t=expected||inferred(n);
   if(t?.sum&&ts.isObjectLiteralExpression(n)){
    const su=sumFor(t);need(su&&allowConstruct,'explicit union literal initializer or return only',n);
    const ct=checker.getContextualType(n);need(ct&&(su.t.types.includes(ct)||eq(semantic(ct),t)),'actual union contextual type',n);
    const {kind,payload}=discriminant(checker.getTypeAtLocation(n),n,false),v=su.variants.find(z=>z.kind===kind);need(v&&eq(v.payload,payload),'actual compiler-selected exact variant payload',n);const fields={},seen=new Set();
    const complex=n.properties.some(x=>ts.isPropertyAssignment(x)&&x.name.text!=='kind'&&!(ts.isIdentifier(x.initializer)||ts.isBigIntLiteral(x.initializer)||ts.isStringLiteral(x.initializer)||[ts.SyntaxKind.TrueKeyword,ts.SyntaxKind.FalseKeyword].includes(x.initializer.kind)));
    for(const x of n.properties){need(ts.isPropertyAssignment(x)&&ts.isIdentifier(x.name)&&ident(x.name.text)&&!seen.has(x.name.text),'exact discriminated named literal, no spreads/getters',x);const k=x.name.text;seen.add(k);if(k==='kind'){need(ts.isStringLiteral(x.initializer)&&x.initializer.text===kind,'literal discriminant identity',x);continue;}need(Object.hasOwn(payload.record,k),'exact variant payload field',x);const val=expr(x.initializer,payload.record[k],pre,true,p+'/value/fields/'+k);if(complex){const id=tmp(payload.record[k]);pre.push({op:'bind',target:id,value:val});fields[k]=ref(id)}else fields[k]=val;
    }need(seen.size===Object.keys(payload.record).length+1&&seen.has('kind'),'complete variant literal fields',n);mark(n,p);return {op:'variant',type:t,case:v.tag,value:{op:'record',fields}};
   }
   if(ts.isArrayLiteralExpression(n)&&n.elements.length===0&&t.list!==undefined){const ct=checker.getContextualType(n);need(ct&&eq(semantic(ct),t),'explicit typed empty list contextual value',n)}else need(eq(inferred(n),t),'exact semantic expression type differs '+checker.typeToString(checker.getTypeAtLocation(n)),n);mark(n,p);
   if(ts.isIdentifier(n)){const v=env.get(checker.getSymbolAtLocation(n));need(v&&eq(v.type,t),'unresolved value binding',n);return ref(v.id)}
   if(ts.isBigIntLiteral(n)||ts.isPrefixUnaryExpression(n)&&n.operator===ts.SyntaxKind.MinusToken&&ts.isBigIntLiteral(n.operand)){let v=BigInt(ts.isBigIntLiteral(n)?n.text.slice(0,-1):n.operand.text.slice(0,-1));if(!ts.isBigIntLiteral(n))v=-v;need(v>=-(1n<<63n)&&v<(1n<<63n),'i64 literal out of range',n);return {op:'const',value:v}}
   if(n.kind===ts.SyntaxKind.TrueKeyword||n.kind===ts.SyntaxKind.FalseKeyword)return {op:'const',value:n.kind===ts.SyntaxKind.TrueKeyword};
   if(ts.isStringLiteral(n)){need(!/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/.test(n.text),'isolated surrogate not admitted',n);return {op:'const',value:n.text}}
   if(ts.isPrefixUnaryExpression(n)&&n.operator===ts.SyntaxKind.ExclamationToken)return P('not',[expr(n.operand,'bool',pre,false,p+'/args/0')]);
   if(ts.isBinaryExpression(n)){const ops=new Map([[ts.SyntaxKind.EqualsEqualsEqualsToken,'eq'],[ts.SyntaxKind.ExclamationEqualsEqualsToken,'ne'],[ts.SyntaxKind.LessThanToken,'lt'],[ts.SyntaxKind.LessThanEqualsToken,'le'],[ts.SyntaxKind.GreaterThanToken,'gt'],[ts.SyntaxKind.GreaterThanEqualsToken,'ge'],[ts.SyntaxKind.AmpersandAmpersandToken,'and'],[ts.SyntaxKind.BarBarToken,'or']]);const op=ops.get(n.operatorToken.kind),a=inferred(n.left),b=inferred(n.right);need(op&&eq(a,b)&&typeof a==='string'&&t==='bool'&&(['and','or'].includes(op)?a==='bool':['eq','ne'].includes(op)||a==='i64'),'strict scalar comparison/logic only, no object identity or unchecked arithmetic',n);return P(op,[expr(n.left,a,pre,false,p+'/args/0'),expr(n.right,b,pre,false,p+'/args/1')])}
   if(ts.isPropertyAccessExpression(n)){
    if(activeMatch&&ts.isIdentifier(n.expression)&&checker.getSymbolAtLocation(n.expression)===activeMatch.symbol){
     const k=n.name.text,v=activeMatch.variant,actual=discriminant(checker.getTypeAtLocation(n.expression),n,false);need(actual.kind===v.kind&&eq(actual.payload,v.payload)&&k!=='kind'&&Object.hasOwn(v.payload.record,k)&&eq(v.payload.record[k],t),'official narrowed payload field only',n);return P('get',[ref(activeMatch.id),{op:'const',value:k}]);
    }
    const b=inferred(n.expression),k=n.name.text;need(!n.questionDotToken&&b.record&&ident(k)&&Object.hasOwn(b.record,k)&&eq(b.record[k],t),'exact readonly field access only',n);return P('get',[expr(n.expression,b,pre,false,p+'/args/0'),{op:'const',value:k}])}
   if(ts.isCallExpression(n)&&ts.isPropertyAccessExpression(n.expression)&&n.expression.name.text==='reduce'){
    // Explicit initial value and actual compiler-selected ReadonlyArray overload.
    // Accumulator remains a checked scalar value, never a callable or mutable object.
    const receiver=n.expression.expression;
    need(allowConstruct&&!activeMatch&&!n.questionDotToken&&!n.expression.questionDotToken&&!n.typeArguments?.length&&n.arguments.length===2&&['i64','bool'].includes(t),'explicit typed complete scalar reduce result and mandatory initial value',n);
    const sig=checker.getResolvedSignature(n),sd=sig?.declaration;
    need(sd&&ts.isMethodSignature(sd)&&ts.isInterfaceDeclaration(sd.parent)&&sd.parent.name.text==='ReadonlyArray'&&sd.name.getText()==='reduce'&&sd.parameters.length===2&&libFile(sd.getSourceFile().fileName)&&reads.get(path.basename(sd.getSourceFile().fileName))===lockMap[path.basename(sd.getSourceFile().fileName)],'actual official locked two-argument ReadonlyArray.reduce declaration',n);
    need(eq(semantic(checker.getReturnTypeOfSignature(sig)),t)&&sig.parameters.length===2&&eq(semantic(checker.getTypeOfSymbolAtLocation(sig.parameters[1],n)),t),'exact instantiated reducer result and initial signature',n);
    const vt=semantic(checker.getTypeAtLocation(receiver),true);need(vt&&Object.hasOwn(vt,'list'),'exact readonly array receiver',n);
    const a=n.arguments[0];need(ts.isArrowFunction(a)&&!a.modifiers?.length&&!a.typeParameters?.length&&a.parameters.length===2&&!ts.isBlock(a.body)&&(!a.type||!ts.isTypePredicateNode(a.type)),'two synchronous expression arrow parameters, no arbitrary callable',a);
    const [accDec,itemDec]=a.parameters;
    for(const dec of a.parameters)need(ts.isIdentifier(dec.name)&&ident(dec.name.text)&&!dec.initializer&&!dec.dotDotDotToken&&!dec.questionToken&&!dec.modifiers?.length&&!['add','sub','mul','div','mod','len','at','append'].includes(dec.name.text),'exact plain callback value parameter',dec);
    need(accDec.name.text!==itemDec.name.text,'distinct reducer callback labels',a);
    const accType=semantic(checker.getTypeAtLocation(accDec.name),true),itemType=semantic(checker.getTypeAtLocation(itemDec.name),true),cs=checker.getSignatureFromDeclaration(a);
    need(eq(accType,t)&&eq(itemType,vt.list)&&cs&&eq(semantic(checker.getReturnTypeOfSignature(cs)),t)&&!checker.getTypePredicateOfSignature(cs),'exact accumulator, item and result types; no predicate narrowing',a);
    const rp=[];const v=expr(receiver,vt,rp,false,p+'/receiver');need(!rp.length&&!pre.length,'single ordered receiver evaluation and no chained or staged operands',n);
    const ip=[];const initial=expr(n.arguments[1],t,ip,false,p+'/initial');need(!ip.length,'single explicit initial evaluation before callback',n);
    const snapshot=arrayTmp(vt),index=arrayTmp('i64'),result=arrayTmp(t),item=arrayTmp(itemType);
    const asy=checker.getSymbolAtLocation(accDec.name),isy=checker.getSymbolAtLocation(itemDec.name);need(asy&&isy&&asy!==isy&&asy.declarations?.length===1&&isy.declarations?.length===1,'actual distinct callback parameter symbols',a);
    const before=new Map(env);env.set(asy,{id:result,type:t,mutable:false});env.set(isy,{id:item,type:itemType,mutable:false});let cv;
    try{const cp=[];cv=expr(a.body,t,cp,false,p+'/callback');need(!cp.length,'callback evaluation remains inside ordered iteration, no staged expression',a)}finally{env.clear();for(const [k,z]of before)env.set(k,z)}
    const B=(target,value)=>({op:'bind',target,value}),K=value=>({op:'const',value});
    pre.push(B(snapshot,v),B(result,initial),B(index,K(0n)),{op:'activate',mode:'keep',cond:P('lt',[ref(index),P('len',[ref(snapshot)])]),body:[B(item,P('get',[ref(snapshot),ref(index)])),B(result,cv),B(index,P('add',[ref(index),K(1n)]))],else:[]});
    arrayMethods.push({snapshot,index,result,item,item_name:itemDec.name.text,acc_name:accDec.name.text,input_type:vt,result_type:t,method:'reduce',official_method:{owner:'ReadonlyArray',name:'reduce',lib:path.basename(sd.getSourceFile().fileName),declaration_sha256:sha(Buffer.from(sd.getText()))}});return ref(result)
   }
   if(ts.isCallExpression(n)&&ts.isPropertyAccessExpression(n.expression)&&['map','filter'].includes(n.expression.name.text)){
    // Actual official compiler resolution, never a method selected merely
    // by its spelling. Only the closed plain readonly value-array scope.
    const method=n.expression.name.text,receiver=n.expression.expression;
    need(allowConstruct&&!activeMatch&&!n.questionDotToken&&!n.expression.questionDotToken&&!n.typeArguments?.length&&n.arguments.length===1&&t.list!==undefined,'explicit typed complete readonly map/filter result and one callback',n);
    const sig=checker.getResolvedSignature(n),sd=sig?.declaration;
    need(sd&&ts.isMethodSignature(sd)&&ts.isInterfaceDeclaration(sd.parent)&&sd.parent.name.text==='ReadonlyArray'&&sd.name.getText()===(method)&&libFile(sd.getSourceFile().fileName)&&reads.get(path.basename(sd.getSourceFile().fileName))===lockMap[path.basename(sd.getSourceFile().fileName)],'actual official locked ReadonlyArray method declaration',n);
    const vt=semantic(checker.getTypeAtLocation(receiver),true);need(vt&&Object.hasOwn(vt,'list'),'exact readonly array receiver',n);
    const a=n.arguments[0];need(ts.isArrowFunction(a)&&!a.modifiers?.length&&!a.typeParameters?.length&&a.parameters.length===1&&!ts.isBlock(a.body)&&(!a.type||!ts.isTypePredicateNode(a.type)),'single synchronous expression arrow callback, no arbitrary callable',a);
    const dec=a.parameters[0];need(ts.isIdentifier(dec.name)&&ident(dec.name.text)&&!dec.initializer&&!dec.dotDotDotToken&&!dec.questionToken&&!dec.modifiers?.length&&!['add','sub','mul','div','mod','len','at','append'].includes(dec.name.text),'one exact plain callback value parameter',dec);
    const itemType=semantic(checker.getTypeAtLocation(dec.name),true),cs=checker.getSignatureFromDeclaration(a),rt=cs&&semantic(checker.getReturnTypeOfSignature(cs));
    need(eq(itemType,vt.list)&&eq(rt,method==='map'?t.list:'bool')&&(method!=='filter'||eq(t,vt)&&!checker.getTypePredicateOfSignature(cs)),'exact callback/input/result typing; no explicit or inferred type predicate narrowing',a);
    const rp=[];const v=expr(receiver,vt,rp,false,p+'/receiver');need(!rp.length&&!pre.length,'single ordered receiver evaluation and no chained or staged operands',n);
    const snapshot=arrayTmp(vt),index=arrayTmp('i64'),result=arrayTmp(t),item=arrayTmp(itemType),sym=checker.getSymbolAtLocation(dec.name);need(sym&&sym.declarations?.length===1,'actual callback parameter symbol',dec);
    const before=new Map(env);env.set(sym,{id:item,type:itemType,mutable:false});let cv;
    try{const cp=[];cv=expr(a.body,rt,cp,method==='map',p+'/callback');need(!cp.length,'callback evaluation remains inside ordered iteration; explicit helper for complex construction',a)}finally{env.clear();for(const [k,z]of before)env.set(k,z)}
    const B=(target,value)=>({op:'bind',target,value}),K=value=>({op:'const',value});const append=B(result,P('append',[ref(result),method==='map'?cv:ref(item)]));
    const body=method==='map'?[append]:[{op:'activate',mode:'once',cond:cv,body:[append],else:[]}];
    pre.push(B(snapshot,v),B(index,K(0n)),B(result,{op:'list',items:[]}),{op:'activate',mode:'keep',cond:P('lt',[ref(index),P('len',[ref(snapshot)])]),body:[B(item,P('get',[ref(snapshot),ref(index)])),...body,B(index,P('add',[ref(index),K(1n)]))],else:[]});
    arrayMethods.push({snapshot,index,result,item,item_name:dec.name.text,input_type:vt,result_type:t,method,official_method:{owner:'ReadonlyArray',name:method,lib:path.basename(sd.getSourceFile().fileName),declaration_sha256:sha(Buffer.from(sd.getText()))}});return ref(result)
   }
   if(ts.isCallExpression(n)){
    need(ts.isIdentifier(n.expression)&&!n.questionDotToken&&!n.typeArguments?.length,'static direct resolved calls only',n);const sym=target(checker.getSymbolAtLocation(n.expression));need(sym&&sym.declarations?.length===1,'resolved function declaration',n);const dest=fileName(sym.declarations[0]),nm=sym.getName();
    const args=n.arguments.map((v,j)=>expr(v,inferred(v),pre,false,p+'/args/'+j));
    if(dest in SDK){need(helpers[dest].has(nm),'exact SDK symbol',n);
     if(dest==='bind_i64.mts'){need(n.arguments.length===2&&n.arguments.every(x=>inferred(x)==='i64')&&t==='i64','exact checked i64 SDK signature',n);return P(nm,args)}
     const lt=inferred(n.arguments[0]);need(lt.list!==undefined,'exact readonly collection SDK list operand',n);
     if(nm==='len')need(args.length===1&&t==='i64','exact length signature',n);
     if(nm==='at')need(args.length===2&&inferred(n.arguments[1])==='i64'&&eq(t,lt.list),'exact checked index signature',n);
     if(nm==='append')need(args.length===2&&eq(inferred(n.arguments[1]),lt.list)&&eq(t,lt),'exact persistent append signature',n);
     return P(nm==='at'?'get':nm,args)
    }
    const g=fns.get(sym);need(g&&g.params.length===args.length&&eq(g.returns,t)&&g.params.every((x,j)=>eq(x.type,inferred(n.arguments[j])))&&(g.module===f.module||g.exported),'exact cross-module call target',n);
    return {op:'call',target:g.module===f.module?g.id:{package:pkg(g.module),version:a.version,def:g.id},args:args.map((value,j)=>({port:g.params[j].name,value}))}
   }
   if(ts.isObjectLiteralExpression(n)){
    need(allowConstruct&&t.record&&n.properties.length===Object.keys(t.record).length,'record literal only explicit value initializer/return, exact fields',n);const fields={},seen=new Set();
    // Complex field expressions run in actual TS source order before the
    // canonical unordered record assembly of evaluated immutable values.
    const complex=n.properties.some(x=>ts.isPropertyAssignment(x)&&!(ts.isIdentifier(x.initializer)||ts.isBigIntLiteral(x.initializer)||ts.isStringLiteral(x.initializer)||[ts.SyntaxKind.TrueKeyword,ts.SyntaxKind.FalseKeyword].includes(x.initializer.kind)));
    for(const x of n.properties){need(ts.isPropertyAssignment(x)&&ts.isIdentifier(x.name)&&ident(x.name.text)&&!seen.has(x.name.text)&&Object.hasOwn(t.record,x.name.text),'exact named literal fields; no spread/computed/getters',x);const k=x.name.text;seen.add(k);const v=expr(x.initializer,t.record[k],pre,true,p+'/fields/'+k);if(complex){const id=tmp(t.record[k]);pre.push({op:'bind',target:id,value:v});fields[k]=ref(id)}else fields[k]=v}
    return {op:'record',fields};
   }
   if(ts.isArrayLiteralExpression(n)){need(allowConstruct&&t.list!==undefined,'list literal only explicit value initializer/return',n);const items=[];for(let j=0;j<n.elements.length;j++){const v=n.elements[j];need(!ts.isSpreadElement(v)&&!ts.isOmittedExpression(v),'no sparse/spread arrays',v);const v0=expr(v,t.list,pre,false,p+'/items/'+j);items.push(v0)}return {op:'list',items}}
   need(false,'unsupported official TS expression '+ts.SyntaxKind[n.kind],n)
  }
  function stmts(nodes,p){const out=[];for(const n of nodes){
   const at=p+'/'+out.length;mark(n,at);
   if(ts.isVariableStatement(n)){need(!n.modifiers?.length&&(n.declarationList.flags&(ts.NodeFlags.Let|ts.NodeFlags.Const))&&n.declarationList.declarations.length===1,'explicit single initialized let/const only',n);const d=n.declarationList.declarations[0];need(ts.isIdentifier(d.name)&&d.initializer&&ident(d.name.text),'explicit named initialized variable',d);const t=decl(d.type);let pre=[];const v=expr(d.initializer,t,pre,true,at+'/value');const id=local(d.name.text,t,!!(n.declarationList.flags&ts.NodeFlags.Let),checker.getSymbolAtLocation(d.name));out.push(...pre,{op:'bind',target:id,value:v});continue}
   if(ts.isExpressionStatement(n)){const q=n.expression;need(ts.isBinaryExpression(q)&&q.operatorToken.kind===ts.SyntaxKind.EqualsToken&&ts.isIdentifier(q.left),'only mutable local rebind, no object/list mutation',q);const x=env.get(checker.getSymbolAtLocation(q.left));need(x?.mutable,'local assignment only',q);let pre=[];const v=expr(q.right,x.type,pre,true,at+'/value');out.push(...pre,{op:'bind',target:x.id,value:v});continue}
   if(ts.isReturnStatement(n)){need(n.expression,'explicit return expression',n);let pre=[];const v=expr(n.expression,f.returns,pre,true,at+'/value');out.push(...pre,{op:'end',value:v});continue}
   if(ts.isForOfStatement(n)){
    need(!activeMatch&&!n.awaitModifier&&ts.isVariableDeclarationList(n.initializer)&&(n.initializer.flags&ts.NodeFlags.Const)&&n.initializer.declarations.length===1&&ts.isBlock(n.statement),'explicit const by-value for-of over readonly array, compound body',n);
    const dec=n.initializer.declarations[0];need(ts.isIdentifier(dec.name)&&ident(dec.name.text)&&!dec.initializer&&!dec.type&&!dec.exclamationToken,'exact official inferred const iteration variable, no unpack or initializer',dec);
    const vt=semantic(checker.getTypeAtLocation(n.expression),true),it=semantic(checker.getTypeAtLocation(dec.name),true);need(vt&&Object.hasOwn(vt,'list')&&eq(vt.list,it),'official readonly array and exact inferred item type; no arbitrary iterable',n);
    const pre=[],v=expr(n.expression,vt,pre,false,at+'/value');need(!pre.length,'range source evaluation once; no reordered initialization',n);
    const before=new Map(env),snapshot=forTmp(vt),index=forTmp('i64'),item=local(dec.name.text,it,false,checker.getSymbolAtLocation(dec.name));loops.push({snapshot,index,item,type:vt});
    const body=stmts(n.statement.statements,at+'/body');need(body.length,'nonempty for-of body',n);
    env.clear();for(const [k,z] of before)env.set(k,z);
    out.push({op:'bind',target:snapshot,value:v},{op:'bind',target:index,value:{op:'const',value:0n}},{op:'activate',mode:'keep',cond:P('lt',[ref(index),P('len',[ref(snapshot)])]),body:[{op:'bind',target:item,value:P('get',[ref(snapshot),ref(index)])},...body,{op:'bind',target:index,value:P('add',[ref(index),{op:'const',value:1n}])}],else:[]});continue;
   }
   if(ts.isSwitchStatement(n)){
    need(!activeMatch&&n===nodes[nodes.length-1]&&ts.isPropertyAccessExpression(n.expression)&&n.expression.name.text==='kind'&&ts.isIdentifier(n.expression.expression),'terminal switch on exact union identifier.kind only',n);
    const selector=n.expression.expression,sym=checker.getSymbolAtLocation(selector),v=env.get(sym),su=v&&sumFor(v.type);need(su&&eq(inferred(selector),v.type),'explicit actual union switch selector',n);const cases={},pat=[];
    for(const c of n.caseBlock.clauses){need(ts.isCaseClause(c)&&ts.isStringLiteral(c.expression)&&c.statements.length>=1,'single explicit return per case, no default/fallthrough',c);const z=su.variants.find(q=>q.kind===c.expression.text);need(z&&!Object.hasOwn(cases,z.tag),'actual unique known variant case',c);const id=local('_bindCase_'+z.tag,z.payload,false,null);activeMatch={symbol:sym,variant:z,id};const arm=c.statements.length===1&&ts.isBlock(c.statements[0])?c.statements[0].statements:c.statements;need(arm.length>=1&&ts.isReturnStatement(arm[arm.length-1])&&arm.slice(0,-1).every(ts.isVariableStatement),'finite ordered locals then explicit return, no fallthrough',c);const body=stmts(arm,at+'/cases/'+z.tag+'/body');activeMatch=null;cases[z.tag]={bind:id,body};pat.push({tag:z.tag,kind:z.kind,id,selector:v.id});}
    need(Object.keys(cases).length===su.variants.length,'every discriminant must have explicit return case',n);patterns.push({selector:v.id,variants:pat.sort((a,b)=>a.tag.localeCompare(b.tag,'en'))});out.push({op:'match',value:ref(v.id),cases});continue;
   }
   if(ts.isIfStatement(n)||ts.isWhileStatement(n)){const once=ts.isIfStatement(n);const pre=[];const c=expr(n.expression,'bool',pre,false,at+'/cond');need(!pre.length,'conditional construction would reorder execution',n);const block=x=>ts.isBlock(x)?x.statements:[x];out.push({op:'activate',mode:once?'once':'keep',cond:c,body:stmts(block(once?n.thenStatement:n.statement),at+'/body'),else:once&&n.elseStatement?stmts(block(n.elseStatement),at+'/else'):[]});continue}
   need(false,'unsupported TS statement '+ts.SyntaxKind[n.kind],n)
  }return out}
  const body=stmts(f.node.body.statements,['body'].join('/'));f.body={params:Object.fromEntries(f.params.map(x=>[x.name,x.type])),returns:f.returns,body};records.push({definition_id:qualified(f.module,f.id),module:f.module,name:f.id,exported:f.exported,param_order:f.params.map(x=>x.name),params:f.params.map(x=>({name:x.name,type:x.type})),returns:f.returns,local_types:localTypes,patterns,...(loops.length?{loops}:{}),...(arrayMethods.length?{array_methods:arrayMethods}:{})})
 }
 const e=a.entry.split('.'),entry= symbols.find(f=>modName(f.module)===e[0]&&f.id===e[1]&&f.exported);need(entry,'explicit exported entry function');
 const packages=modules.map(n=>({id:pkg(n),version:a.version,exports:symbols.filter(f=>f.module===n&&f.exported).map(f=>f.id).sort(),defs:Object.fromEntries(symbols.filter(f=>f.module===n).map(f=>[f.id,f.body]))})).filter(p=>Object.keys(p.defs).length);
 const wire={schema:'bind-standard-bundle-v0.1',entry:{package:pkg(entry.module),version:a.version,def:entry.id},packages,types:{},role_scope:[]};
 const origin={schema:'bind-typescript-discriminated-project-origin-v1',compiler_version:ts.version,compiler_sha256:TS_SHA,lib_lock_sha256:LIB_SHA,official_lib_files:Object.fromEntries([...reads].sort()),source_set_sha256:sha(mr),source_files_sha256:man.files,package_prefix:a.prefix,version:a.version,entry:a.entry,definitions:records,sums:sums.map(({module,name,exported,type,variants})=>({module,name,exported,type,variants})),ast_sites:maps,ast_sites_scope:'official AST source spans and construction hints, not canonical NodeID/path identity',wire_sha256:sha(Buffer.from(encode(wire))),scope:records.some(r=>r.array_methods?.some(z=>z.method==='reduce'))?'ordinary synchronously evaluated immutable structural record/list and finite sum values with exact official ReadonlyArray map/filter/reduce, explicit checked scalar reducer accumulator and initial value, no arbitrary callback or host':records.some(r=>r.array_methods)?'ordinary synchronously evaluated immutable structural record/list and finite sum values, exact official ReadonlyArray map/filter with explicit closed one-value expression callback, no arbitrary callback or host':'ordinary synchronously evaluated plain immutable structural record/list and explicit readonly discriminated finite sum values, exact checked i64/collection SDK, no hidden callbacks or host'};
 for(const n of names)need(sha(fs.readFileSync(path.join(dir,n)))===man.files[n],'source changed during semantic check');
 if(a['emit-original-dir']){const od=path.resolve(a['emit-original-dir']);fs.mkdirSync(od);const emission=program.emit(undefined,(p,t)=>{const dest=path.resolve(p);need(path.dirname(dest)===od&&/\.mjs$/.test(dest),'actual compiler output escapes directory');fs.writeFileSync(dest,t,{flag:'wx'})});need(!emission.emitSkipped&&!emission.diagnostics.length,'actual official TS emission refused')}
 fs.writeFileSync(a.output,encode(wire),{flag:'wx'});fs.writeFileSync(a.origin,JSON.stringify(origin),{flag:'wx'});console.log(JSON.stringify({ok:true,definitions:records.length,modules:packages.length,typescript_version:ts.version,wire_sha256:origin.wire_sha256}))
}
try{main(parseArgs(process.argv.slice(2)))}catch(e){console.log(JSON.stringify({ok:false,code:e.code||'E_AST_IMPORT',error:e.message,location:e.location}));process.exitCode=1}
