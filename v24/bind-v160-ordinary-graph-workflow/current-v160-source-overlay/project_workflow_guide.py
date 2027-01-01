"""Small read-only navigator for actual installed CLI routes, documentation and original accepted capabilities."""
from __future__ import annotations
import argparse,hashlib,json,re,stat
from pathlib import Path
import standard_entry as se
SCHEMA='bind-workflow-guide-v1'
TOPICS={
 'start':('第一次开发','创建练习、审阅独立规则、运行同一项目'),
 'terminal':('终端程序','仅实际注册的普通终端练习及其原编译入口'),
 'graph':('图形编辑','查看同一函数、稳定身份、预览和原小提交'),
 'native':('运行与编译','原生或目标产物，不切换底层标准'),
 'library':('本地普通库','查找/精确锁/准备/运行/显式升级'),
 'file':('实际文件','review、独立规则、显式端点及每次授权'),
 'interop':('语言兼容','AST/明确子集转换、独立目标编译'),
 'goal':('独立业务目标','只读目标、实际流程核对和有限草案'),
 'inspect':('AI局部理解','按精确身份/Pin查看少量上下文'),
 'update':('工具链更新','相邻精确delta、先验证后显式新安装')
}
FEATURES={
 'start':('accepted_source_metadata','fresh_check','interpreted_execution'),
 'terminal':('interpreted_execution','native_compile'),
 'graph':('stable_identity_navigation','graphical_preview','leaf_edit','signature_add','signature_delete','statement_edit','private_definition_lifecycle','local_graph_clipboard','graph_move'),
 'native':('fresh_check','interpreted_execution','native_compile','direct_scalar_native','multi_root_execution'),
 'library':('locked_dependency_upgrade','fresh_check','interpreted_execution','native_compile'),
 'file':('interpreted_execution','native_compile','general_external_host'),
 'goal':('goal_workflow','goal_draft_wizard','finite_branch_coverage','connection_goal_context','connection_goal_repair','universal_business_proof'),
 'inspect':('accepted_source_metadata','stable_identity_navigation','authenticated_context_index','graph_edit_index','static_signature_index','copy_provenance_index','cross_copy_index'),
 'interop':(), 'update':()
}
# These are navigation hints only. Every command/flag/choice is checked against
# the actual registered parser before an example is shown. They are not a table
# of admitted operations for arbitrary programs.
def rec(path,tail,flags=(),choices=(),kind='read_only',why=''):
 return (path,tail,flags,choices,kind,why)
ROUTES={
 'start':[
  rec('project/plan',['--text-source','<MAIN_TEXT>','--rules-text','<INDEPENDENT_RULES_TEXT>','--review','<NEW_REVIEW_FILE>'],('--text-source','--rules-text','--review'),why='普通入门：精确use从已验证当前安装目录解析；自动锁，不必手填库路径。无use的普通文本也可审核。只生成完整独立规则草案与下一步命令，不建Store或自动批准。'),
  rec('project/start',['--review','<EXACT_REVIEW_FILE>','--review-sha256','<RETURNED_REVIEW_TOKEN>','--accept-reviewed-rules'],('--review','--review-sha256','--accept-reviewed-rules'),(),'explicit_original_gate','仅明确接受已阅读完整独立规则和返回的精确token后，原完整Gate创建同一新工程；不用手算SHA或选择编辑器。'),
  rec('project/source-local/build',['--source-root','<REVIEWED_SOURCE_V24_DIR>','--cc','<EXACT_LOCAL_CC>','--cxx','<EXACT_LOCAL_CXX>','--directory','<NEW_BUILD_DIR>'],('--source-root','--cc','--cxx','--directory'),(),'explicit_local_build','从精确已审查源码重新编译并验证本地新引擎；不是官方二进制或旧项目权限。'),
  rec('project/source-local/plan',['--text-source','<MAIN_TEXT>','--rules-text','<INDEPENDENT_RULES_TEXT>','--attestation','<LOCAL_BUILD>','--attestation-sha256','<BUILDER_TOKEN>','--review','<NEW_REVIEW>','--directory','<NEW_PROJECT>'],('--text-source','--rules-text','--attestation','--attestation-sha256','--review','--directory'),why='已审查本地核心+真实当前安装目录：文本有精确use且无显式锁/库目录时自动解析；需原attestation与token，只读审核不建Store。'),
  rec('project/source-local/plan',['--text-source','<MAIN_TEXT>','--rules-text','<INDEPENDENT_RULES_TEXT>','--library-dir','<EXACT_LOCAL_LIBRARIES>','--attestation','<LOCAL_BUILD>','--attestation-sha256','<BUILDER_TOKEN>','--review','<NEW_REVIEW>','--directory','<NEW_PROJECT>'],('--text-source','--rules-text','--library-dir','--attestation','--attestation-sha256','--review','--directory'),why='本地源码核心的显式替代：无use、仅源码预览或自有本地库，用明确--library-dir；可另给配套精确--library-lock，不改原锁。不建Store。'),
  rec('project/source-local/start',['--review','<EXACT_REVIEW>','--review-sha256','<RETURNED_REVIEW_TOKEN>','--accept-reviewed-rules','--directory','<REVIEWED_NEW_PROJECT>'],('--review','--review-sha256','--accept-reviewed-rules','--directory'),(),'explicit_original_gate','明确审核并接受原规则，使用原本地Gate，非官方核心或迁移。'),
  rec('project/source-local/rules',['--policy','<INDEPENDENT_POLICY>'],('--policy',),why='只读审核独立规则及生成摘要，不授予批准。'),
  rec('project/source-local/run',['--locator','<LOCAL_LOCATOR>','--local-pin','<EXACT_LOCAL_PIN>','--args-text','<READABLE_ARGS>'],('--locator','--local-pin','--args-text'),(),'explicit_run','从明确已接受本机源码工程运行原检查过的图；可读 args(name=value, ...) 数据文件，不授予新业务或主机权限。'),
  rec('project/source-local/start',['--attestation','<EXACT_LOCAL_BUILD>','--attestation-sha256','<REVIEWED_BUILD_SHA>','--package','<APP_SOURCE>','--entry','<EXACT_ENTRY>','--library-dir','<LOCKED_LIBRARIES>','--library-lock','<EXACT_LOCK>','--policy','<INDEPENDENT_POLICY>','--approved-spec-sha256','<REVIEWED_RULE_SHA>','--directory','<NEW_PROJECT>'],('--attestation','--attestation-sha256','--package','--entry','--library-dir','--library-lock','--policy','--approved-spec-sha256','--directory'),(),'explicit_original_gate','真实源码本地新纯多库项目；旧官方权限不可迁移，独立原Gate。'),
  rec('project/new',['--standard','bind-0.1','--template','hello','--describe'],('--standard','--template','--describe'),(('--standard','bind-0.1'),('--template','hello')),why='先看第一个练习与独立规则，不创建文件。'),
  rec('project/new',['--standard','bind-0.1','--template','hello','--directory','<NEW_DIR>','--demo-policy','hello-exact-v1'],('--standard','--template','--directory','--demo-policy'),(('--template','hello'),('--demo-policy','hello-exact-v1')),'explicit_new_practice','仅在明确接受该合成示例后，新目录不覆盖。'),
  rec('project/run',[],(),(), 'explicit_run','进入新项目目录后运行实际默认输入。'),
  rec('project/new',['--standard','bind-0.1','--template','receiving','--describe'],('--standard','--template','--describe'),(('--template','receiving'),),why='有界六标准库真实收货应用，先只读看独立样例；不是已接受工程。'),
  rec('project/new',['--standard','bind-0.1','--template','receiving','--directory','<NEW_DIR>'],('--standard','--template','--directory'),(('--template','receiving'),),'explicit_new_practice','新建 detached 普通项目，原锁/独立IR和真实CSV样例核验，不授予批准。'),
  rec('project/library/run',['--directory','<NEW_DIR>'],('--directory',),(),'explicit_run','运行准确已锁定 detached 应用；不是自动接受工程。'),
  rec('project/plan',['--source','<SOURCE>','--policy','<INDEPENDENT_POLICY>'],('--source','--policy'),(),why='自有程序先只读预检，未批准。'),
  rec('project/start',['--source','<SOURCE>','--policy','<INDEPENDENT_POLICY>','--approved-spec-sha256','<REVIEWED_SHA>'],('--source','--policy','--approved-spec-sha256'),(),'explicit_original_gate','仅在明确独立接受规则后创建真实新项目。')],
 'terminal':[
  rec('project/new',['--standard','bind-0.1','--template','terminal','--describe'],('--standard','--template','--describe'),(('--template','terminal'),),why='若原入口有该练习，先看明确规则。'),
  rec('project/new',['--standard','bind-0.1','--template','terminal','--directory','<NEW_DIR>','--demo-policy','terminal-six-cases-v1'],('--standard','--template','--directory','--demo-policy'),(('--template','terminal'),('--demo-policy','terminal-six-cases-v1')),'explicit_new_practice','明确接受合成终端示例才创建工程。'),
  rec('project/compile',['--target','terminal','--output','<NEW_EXECUTABLE>'],('--target','--output'),(('--target','terminal'),),'explicit_original_gate','argv-only练习，不读取stdin；实际项目目录及新产物路径，仍须原编译/Gate。'),
  rec('project/new',['--standard','bind-0.1','--template','terminal-stdin','--describe'],('--standard','--template','--describe'),(('--template','terminal-stdin'),),why='管道/标准输入是独立明确练习；先只读审阅。'),
  rec('project/new',['--standard','bind-0.1','--template','terminal-stdin','--directory','<NEW_DIR>','--demo-policy','terminal-stdin-nine-cases-v1'],('--standard','--template','--directory','--demo-policy'),(('--template','terminal-stdin'),('--demo-policy','terminal-stdin-nine-cases-v1')),'explicit_new_practice','仅明确接受该独立stdin合成练习才新建工程。'),
  rec('project/compile',['--target','terminal-stdin','--output','<NEW_EXECUTABLE>'],('--target','--output'),(('--target','terminal-stdin'),),'explicit_original_gate','有界stdin目标与旧argv-only不同；仍须原编译/Gate。')],
 'graph':[
  rec('project/branch',['--pin','<CURRENT_PIN>','--output','<NEW_EXTERNAL_EVIDENCE>'],('--pin','--output'),(),'explicit_output','普通纯标量无环GraphMove：原checker/独立IR稳定分支目录，默认未执行；输出外部新证据目录。'),
  rec('project/flow',['--pin','<CURRENT_PIN>','--definition','<EXACT_DEFID>'],('--pin','--definition'),why='普通GraphMove稳定当前Pin：真实checker/独立IR自动推导静态可能控制流，工程目录可直接查；不执行、不比较独立目标、不猜实际因果。'),
  rec('project/flow',['--pin','<CURRENT_PIN>','--definition','<EXACT_DEFID>','--output','<NEW_DOT_OR_SVG>'],('--pin','--definition','--output'),(),'explicit_output','同一只读推导图全量分页与精确图SHA核对后，使用原绘图器输出新文件；不修改Store或批准。'),
  rec('project/impact',['--pin','<CURRENT_PIN>','--request-file','<EXACT_GRAPH_EDIT>','--cases-file','<OPTIONAL_EXPLICIT_CASES>'],('--pin','--request-file','--cases-file'),(),'explicit_independent_evidence','已接受的原普通无锁静态标量工程：在工程目录选真实当前Pin，实际原规则门禁及有限源/独立IR输入探针；没有独立参照则业务正确性UNKNOWN，不提交、批准或推断全部输入。'),
  rec('project/source-local/adopt-authoring',['--locator','<LOCAL_LOCATOR>','--local-pin','<EXACT_LOCAL_PIN>','--output','<NEW_AUTHORING_LOCATOR>','--approve-statement-authoring'],('--locator','--local-pin','--output','--approve-statement-authoring'),(),'explicit_local_authoring','只在可信本地原已接受源码工程当前Pin下明确选择单一语句工具；不写Store、不新批准业务、不改变原执行引擎；版本变化须重新明确选择。'),
  rec('project/source-local/text/view',['--locator','<LOCAL_LOCATOR>','--local-pin','<EXACT_LOCAL_PIN>','--definition','<APP_DEFID>','--output','<NEW_VIEW>'],('--locator','--local-pin','--definition','--output'),why='源码本地当前图的可读投影，应用自有函数，不生成新权威。'),
  rec('project/source-local/text/preview',['--locator','<LOCAL_LOCATOR>','--local-pin','<EXACT_LOCAL_PIN>','--definition','<APP_DEFID>','--text-file','<EDITED_TEXT>','--review','<NEW_REVIEW>','--next-pin','<NEW_PIN>','--receipt','compact'],('--locator','--local-pin','--definition','--text-file','--review','--next-pin','--receipt'),(('--receipt','compact'),),why='原普通locator仍只预览同型单个字面值；若已明确选择当前Pin专用authoring locator，只支持新增一个顶层i64等值保护分支；两者均不接受，输出原精确审核及复制命令。'),
  rec('project/source-local/text/commit',['--locator','<LOCAL_LOCATOR>','--local-pin','<EXACT_LOCAL_PIN>','--review','<EXACT_REVIEW>','--review-sha256','<RETURNED_TOKEN>','--receipt','compact'],('--locator','--local-pin','--review','--review-sha256','--receipt'),(('--receipt','compact'),),'explicit_original_gate','仅接受真实审核与原Gate/CAS，实际head_program和新Pin一致。'),
  rec('text/view',['--workspace','<WORKSPACE>','--pin','<PIN>','--definition','<EXACT_DEFID>','--output','<NEW_TEXT_VIEW>'],('--workspace','--pin','--definition','--output'),why='从当前唯一权威生成可读文本投影，不手改图JSON。'),
  rec('text/preview',['--workspace','<WORKSPACE>','--pin','<PIN>','--definition','<EXACT_DEFID>','--text-file','<EDITED_VIEW>','--receipt','compact'],('--workspace','--pin','--definition','--text-file','--receipt'),(('--receipt','compact'),),why='普通默认和旧节点工程的实际已支持文本范围，原类型、稳定身份及原草案，不批准。'),
  rec('text/commit',['--workspace','<WORKSPACE>','--pin','<PIN>','--definition','<EXACT_DEFID>','--text-file','<EDITED_VIEW>','--preview-token','<EXACT_TOKEN>','--next-pin','<NEW_PIN_FILE>','--receipt','compact'],('--workspace','--pin','--definition','--text-file','--preview-token','--next-pin','--receipt'),(('--receipt','compact'),),'explicit_original_gate','同一工程原完整Gate/CAS。新返回head_program才是确认接受的当前Pin，旧 program 含义不改。'),
  rec('preview-typed-structural-batch',['--workspace','<WORKSPACE>','--pin','<PIN>','--request-file','<EXACT_TYPED_STRUCTURAL_REQUEST>','--output','<NEW_DRAFT>'],('--workspace','--pin','--request-file','--output'),(),'explicit_output','原同一Pin的有界类型语句插入与同型参数引用组合预览，完整候选独立检查，不执行或提交。'),
  rec('query',['--standard','bind-0.1','--workspace','<WORKSPACE>','--pin','<PIN>','--request','<EXPLICIT_ATOMIC_DRAFT_REQUEST>'],('--standard','--workspace','--pin','--request'),(),'read_only','已明确原子编辑的新工程；从选定节点读取真实旧值/身份，生成原预览草案，无自动批准。'),
  rec('project/new',['--standard','bind-0.1','--template','graph','--describe'],('--standard','--template','--describe'),(('--template','graph'),),why='先看独立图形练习。'),
  rec('project/new',['--standard','bind-0.1','--template','graph','--directory','<NEW_DIR>','--demo-policy','graph-four-cases-v1'],('--standard','--template','--directory','--demo-policy'),(('--template','graph'),('--demo-policy','graph-four-cases-v1')),'explicit_new_practice','只在明确接受合成规则后创建。'),
  rec('project/graph',['--definition','<EXACT_DEFID>'],('--definition',),why='在项目目录查看同一稳定定义。'),
  rec('project/run',['--locator','<EXPLICIT_EPOCH_LOCATOR>','--pin','<CURRENT_PIN>'],('--locator','--pin'),(),'explicit_run','仅明确授权的规则时期工程，真实当前Pin运行。'),
  rec('project/preview',['--locator','<EXPLICIT_EPOCH_LOCATOR>','--pin','<CURRENT_PIN>','--request-file','<REQUEST>'],('--locator','--pin','--request-file'),why='同一规则时期原普通编辑预览，未提交。'),
  rec('project/commit',['--locator','<EXPLICIT_EPOCH_LOCATOR>','--pin','<CURRENT_PIN>','--request-file','<REQUEST>','--preview-token','<TOKEN>','--next-locator-directory','<NEW_LOCATOR_DIR>'],('--locator','--pin','--request-file','--preview-token','--next-locator-directory'),(),'explicit_original_gate','同一原规则与Store原完整Gate/CAS，不会伪造规则新时期。'),
  rec('preview-typed-structural-batch',['--workspace','<EXACT_WORKSPACE>','--pin','<EXACT_PIN>','--request-file','<VERSIONED_V2_REQUEST>','--output','<NEW_DRAFT>'],('--workspace','--pin','--request-file','--output'),why='同一不可变Pin上显式v2纯类型语句或引用批量草案，原checker/独立IR，未批准或提交。'),
  rec('project/preview',['--pin','<PIN>','--request-file','<REQUEST>'],('--pin','--request-file'),why='预览明确连接/编辑请求，不提交。'),
  rec('project/commit',['--pin','<PIN>','--request-file','<REQUEST>','--preview-token','<TOKEN>','--next-pin','<NEW_PIN>'],('--pin','--request-file','--preview-token','--next-pin'),(),'explicit_original_gate','仅明确确认后，对原当前Pin/Gate/CAS提交；不得猜业务值。')],
 'native':[
  rec('project/batch-gate-audit',['--workspace','<EXACT_ORIGINAL_WORKSPACE>','--pin','<EXACT_ORIGINAL_PIN>'],('--workspace','--pin'),why='明确纯普通旧项目只读核对实际批量源与独立IR，原完整Gate收据必须精确一致。'),
  rec('project/batch-gate-start',['--source','<PURE_SOURCE>','--source-raw-sha256','<EXACT_SOURCE_SHA>','--policy','<INDEPENDENT_POLICY>','--policy-raw-sha256','<EXACT_POLICY_SHA>','--approved-spec-sha256','<EXPLICIT_CANONICAL_APPROVAL>','--directory','<NEW_DIR>'],('--source','--source-raw-sha256','--policy','--policy-raw-sha256','--approved-spec-sha256','--directory'),(),'explicit_original_gate','仅明确支持的纯同步全检查程序，新批量引擎身份独立，新Store不迁移旧批准。'),
  rec('project/batch-gate-read',['--locator','<EXACT_BATCH_LOCATOR>','--pin','<EXACT_PIN>'],('--locator','--pin'),why='仅核对独立的新批量工程精确Pin，不提供普通旧入口迁移。'),
  rec('compile',['--standard','bind-0.1','--source','<CANONICAL_SOURCE>','--core','<EXACT_D_CORE>','--core-sha256','<EXACT_CORE_SHA>','--target','amd64','--emit','executable','--native-check-args-file','<VALIDATION_ARGS>','--output','<NEW_ELF>'],('--standard','--source','--core','--core-sha256','--target','--emit','--native-check-args-file','--output'),(('--target','amd64'),('--emit','executable')),'explicit_output','明确候选具体Float闭包原生编译，必须实际源/IR/机器码样例一致才输出，非业务批准。'),
  rec('project/run',['--pin','<PIN>'],('--pin',),(),'explicit_run','项目目录原精确已接受Pin运行；真实独立规则不变。'),
  rec('project/run',['--pin','<PIN>','--args-text','<READABLE_ARGS>'],('--pin','--args-text'),(),'explicit_run','原V37普通锁定纯值默认入口，以及原普通 GraphMove 无锁静态标量单 value 出口默认入口；可读数据不执行表达式、不改变原规则或权限；其他范围继续原JSON。'),
  rec('project/compile',['--pin','<PIN>','--output','<NEW_ELF>'],('--pin','--output'),(),'explicit_original_gate','原 native 编译与全部实际业务 checks，不保证任意项目可编译。'),
  rec('compile-large-workspace',['--workspace','<WORKSPACE>','--pin','<PIN>','--output','<NEW_ELF>'],('--workspace','--pin','--output'),(),'explicit_original_gate','按原范围及组件验证；不存在新版自动降级。'),
  rec('compile-target',['--source','<SOURCE>','--target','<EXACT_TARGET>','--output','<NEW_OUTPUT>'],('--source','--target','--output'),(),'explicit_output','仅独立生成目标，不是第二权威。')],
 'library':[
  rec('project/plan',['--text-source','<MAIN_TEXT>','--rules-text','<INDEPENDENT_RULES_TEXT>','--review','<NEW_REVIEW_FILE>'],('--text-source','--rules-text','--review'),why='已验证当前安装目录的精确use自动取原依赖及锁；先生成只读独立规则审核，接受仍须原Gate。'),
  rec('project/plan',['--text-source','<MAIN_TEXT>','--rules-text','<RULES_TEXT>','--library-lock','<EXACT_LOCK>','--library-dir','<EXACT_LIBRARIES>','--review','<NEW_REVIEW_FILE>'],('--text-source','--rules-text','--library-lock','--library-dir','--review'),why='显式替代：由本地库目录与配套精确旧锁形成文本草案，原独立checked IR预检；不改旧锁，接受仍须原完整Gate。'),
  rec('project/library/plan',['--package','<EXACT_APP>','--entry','<EXACT_ENTRY>','--library-lock','<EXISTING_LOCK>'],('--package','--entry','--library-lock'),why='只读看所有已供包静态引用的精确缺失库行与完整锁草案；不覆盖旧锁或批准。'),
  rec('project/library/prepare',['--practice','invoice','--directory','<NEW_DIR>','--policy','<INDEPENDENT_POLICY>','--approved-spec-sha256','<REVIEWED_SHA>'],('--practice','--directory','--policy','--approved-spec-sha256'),(('--practice','invoice'),),'explicit_original_gate','六项独立合成发票规则；明确审阅后新建有界本地闭包工程；局部标量及明确捕获i64参数增删仍原预览/Gate/CAS，非自动批准。'),
  rec('project/library/find',['<QUERY>'],why='真实当前已安装库目录查询，不猜最新。'),
  rec('project/library/inspect',['<NAME@VERSION>'],why='查坐标、声明签名及精确依赖。find的source_visibility保留历史公开投影；current_installed_source仅确认本次已查验的当前扩展。inspect的source_manifest_member_present及精确源校验才是实际安装信息；不等于任意调用可运行。'),
  rec('project/library/inspect',['<NAME@VERSION>','--export','<EXACT_EXPORT>'],('--export',),why='只读精确一条声明签名；不保证任意调用可运行。'),
  rec('project/library/inspect',['<NAME@VERSION>','--export','<EXACT_EXPORT>','--archive','<LOCAL_ARCHIVE>','--archive-sha256','<TRUSTED_ARCHIVE_SHA>'],('--export','--archive','--archive-sha256'),why='同一原归档静态检查和冲突拒绝；读取明确成员声明，无持久安装。'),
  rec('project/library/plan',['<NAME@VERSION>','--entry','<EXACT_EXPORT>'],('--entry',),why='原实际选中静态入口与独立IR锁检查，不执行或授权。'),
  rec('project/library/pack',['--package','<LOCAL_PACKAGE>','--entry','<EXACT_EXPORT>','--license','<COORDINATE=LICENSE>','--output','<NEW_ARCHIVE>'],('--package','--entry','--license','--output'),(),'explicit_output','自己有权处理的本地数据包，明确许可和新路径。'),
  rec('project/library/install',['--archive','<LOCAL_ARCHIVE>','--archive-sha256','<TRUSTED_ARCHIVE_SHA>','--directory','<LOCAL_LIBRARY_DIR>'],('--archive','--archive-sha256','--directory'),(),'explicit_output','原数据包安装验证，摘要不代表业务批准或许可。'),
  rec('project/library/prepare',['--package','<APP_PACKAGE>','--entry','<DEF>','--directory','<NEW_DIR>','--args-file','<ARGS>'],('--package','--entry','--directory','--args-file'),(),'explicit_prepare','精确锁与预检；独立真实项目批准必须另行明确。'),
  rec('project/library/prepare',['--from-directory','<EXACT_DETACHED_RECEIVING>','--directory','<NEW_DIR>','--policy','<INDEPENDENT_REVIEWED_POLICY>','--approved-spec-sha256','<REVIEWED_SHA>'],('--from-directory','--directory','--policy','--approved-spec-sha256'),(),'explicit_original_gate','精确收货练习旧源/锁只读；明确审阅独立规则后，新接受项目独立原Gate，不迁移。'),
  rec('project/library/upgrade-plan',['--replace','<NAME@VERSION>','--output','<NEW_PREVIEW>'],('--replace','--output'),(),'explicit_preview_output','同身份显式版本替换的原影响预览，不自动选版本。')],
 'file':[
  rec('project/file/diagnose-edit',['--directory','<PROJECT>','--pin','<PIN>','--case','<APPROVED_CASE>','--grant','stdlib-stream','--input','<EXACT_APPROVED_INPUT>','--node-id','<APP_OWNED_I64_NODE>','--value-i64','<EXPLICIT_NEW_VALUE>','--evidence','<NEW_DIR>'],('--directory','--pin','--case','--grant','--input','--node-id','--value-i64','--evidence'),(('--grant','stdlib-stream'),),'requires_explicit_grant','原批准选定一例的实际 base/draft 文件诊断，显式值、私有输出、原规则；不提交、不是原完整Gate或自动批准。'),
  rec('project/file/review',['--recipe','<RECIPE>'],('--recipe',),why='只读独立规则与合同摘要。'),
  rec('project/file/start',['--recipe','<RECIPE>','--directory','<NEW_DIR>','--approved-recipe-sha256','<REVIEWED_RECIPE_SHA>','--approved-spec-sha256','<REVIEWED_POLICY_SHA>'],('--recipe','--directory','--approved-recipe-sha256','--approved-spec-sha256'),(),'explicit_original_gate','只接受明确审阅的独立规则；产生合同草稿，不自动授权端点。'),
  rec('project/file/cases',['--directory','<PROJECT>'],('--directory',),why='实际有限已批准案例/草稿状态。'),
  rec('project/file/diagnose',['--directory','<PROJECT>','--pin','<PIN>','--case','<APPROVED_CASE>','--grant','stdlib-stream','--input','<EXACT_APPROVED_INPUT>','--evidence','<NEW_DIR>'],('--directory','--pin','--case','--grant','--input','--evidence'),(('--grant','stdlib-stream'),),'requires_explicit_grant','原当前已批准用例的私有诊断，原独立期待核对资源事件并仅产生新证据，不发布业务输出或迁移批准。'),
  rec('project/file/run',[],(),(),'requires_explicit_grant','每次运行仍要求明确grant、批准范围及实际新端点；用该路由--help查准确参数。')],
 'interop':[
  rec('translate-language',['--from','python','--to','bind','--standard','bind-0.1','--profile','python-keyword-result-project-v1','--source-dialect','python3.12','--source-abi','none','--target-package','<PACKAGE>','--target-version','1','--source','<PY_PROJECT_MANIFEST>','--output','<NEW_GRAPH>'],('--from','--to','--standard','--profile','--source-dialect','--source-abi','--target-package','--target-version','--source','--output'),(('--from','python'),('--to','bind'),('--standard','bind-0.1'),('--profile','python-keyword-result-project-v1')),'explicit_output','实际支持的有界 Python checked-i64/Bool 项目，官方AST导入；使用文档项目清单，不执行宿主，不猜任意Python。'),
  rec('translate-language',['--from','bind','--to','python','--standard','bind-0.1','--profile','python-keyword-result-project-v1','--source-dialect','python3.12','--source-abi','none','--source','<EDITED_GRAPH>','--standard-base-source','<ORIGINAL_GRAPH>','--identity-map','<ORIGINAL_ORIGIN>','--expect-map-sha256','<REVIEWED_ORIGIN_SHA>','--output','<NEW_DIR>'],('--from','--to','--standard','--profile','--source-dialect','--source-abi','--source','--standard-base-source','--identity-map','--expect-map-sha256','--output'),(('--from','bind'),('--to','python'),('--profile','python-keyword-result-project-v1')),'explicit_output','同一权威图的现有自然 Python 投影，原精确身份及重新AST核验；不提交或允许宿主任意执行。'),
  rec('c-library/inspect',['--library','zlib','--symbol','crc32','--connections'],('--library','--symbol','--connections'),(('--library','zlib'),),'read_only','把已审核的真实crc32外部声明参数连接到已有Bind命名参数与精确策略，不调用库、不授予权限。'),
  rec('c-library/import-source',['--library','zlib','--source','<C_FILE>','--expect-source-sha256','<SOURCE_SHA>','--contract','<CALLER_CONTRACT>','--expect-contract-sha256','<CONTRACT_SHA>','--target-package','<PACKAGE>','--target-version','1','--output','<NEW_DIR>'],('--library','--source','--expect-source-sha256','--contract','--expect-contract-sha256','--target-package','--target-version','--output'),(('--library','zlib'),),'explicit_output','原C CRC32调用静态导入已审核的原库能力，显式长度和只读合同；不运行外部库、不批准。'),
  rec('c-library/export-source',['--library','zlib','--package','<BIND_PACKAGE>','--expect-package-sha256','<PACKAGE_SHA>','--base-package','<ORIGINAL_PACKAGE>','--expect-base-package-sha256','<ORIGINAL_SHA>','--contract','<CALLER_CONTRACT>','--expect-contract-sha256','<CONTRACT_SHA>','--origin','<ORIGIN>','--expect-origin-sha256','<ORIGIN_SHA>','--output','<NEW_FILE>'],('--library','--package','--expect-package-sha256','--base-package','--expect-base-package-sha256','--contract','--expect-contract-sha256','--origin','--expect-origin-sha256','--output'),(('--library','zlib'),),'explicit_output','当前Bind图反投原C函数，真实AST及静态检查，不允许执行库。'),
  rec('c-byte-transform/import',['--source','<C_FILE>','--contract','<REVIEWED_CONTRACT>','--package','<PACKAGE>','--version','1','--output','<NEW_DIR>'],('--source','--contract','--package','--version','--output'),(),'explicit_output','有限 C AST 字节变换导入；原检查，无自动业务批准。'),
  rec('c-byte-transform/export',['--source','<BIND_GRAPH>','--base','<ORIGINAL_GRAPH>','--origin','<ORIGIN>','--expect-origin-sha','<ORIGINAL_SHA>','--output','<NEW_DIR>'],('--source','--base','--origin','--expect-origin-sha','--output'),(),'explicit_output','稳定身份与原AST精确回验；不覆盖原图。'),
  rec('translate-language',['--from','<EXACT_LANGUAGE>','--to','bind','--source','<SOURCE>','--output','<NEW_OUTPUT>','--profile','<EXACT_SUPPORTED_ADAPTER>'],('--from','--to','--source','--output','--profile'),(('--to','bind'),),'explicit_output','明确支持的语法/类型子集及原工具链；不承诺任意语言互转。'),
  rec('compile-target',['--source','<SOURCE>','--target','<EXACT_TARGET>','--output','<NEW_OUTPUT>'],('--source','--target','--output'),(),'explicit_output','Bind本体是权威，生成目标是产物。'),
  rec('typescript-sdk/status',[],why='实际只读SDK文件身份，不推断已安装。'),
  rec('c-library',[],kind='scoped_library_route',why='明确审查的现存 C 库能力，不猜任意DSO或授权。'),
  rec('java-library',[],kind='scoped_library_route',why='明确审查的既有 Java 库能力，JDK准确依赖仍检查。')],
 'goal':[
  rec('project/branch',['--pin','<CURRENT_PIN>','--request-file','<EXPLICIT_DOMAIN_AND_REFERENCES>','--searches','1','--output','<NEW_EXTERNAL_EVIDENCE>'],('--pin','--request-file','--searches','--output'),(),'explicit_independent_evidence','原已批准案例真实源/独立IR有限分支观察；最多一次明确目标搜索，新见证expected:null，独立参照缺失UNKNOWN，不批准或提交。'),
  rec('project/impact',['--pin','<CURRENT_PIN>','--request-file','<EXACT_GRAPH_EDIT>','--cases-file','<OPTIONAL_EXPLICIT_CASES>'],('--pin','--request-file','--cases-file'),(),'explicit_independent_evidence','已接受的原普通无锁静态标量工程：在工程目录选真实当前Pin，实际原规则门禁及有限源/独立IR输入探针；没有独立参照则业务正确性UNKNOWN，不提交、批准或推断全部输入。'),
  rec('standard-nested-fixed-goal-review',['--workspace','<EXACT_WORKSPACE>','--pin','<CURRENT_PIN>','--request','<INDEPENDENT_REVIEW_REQUEST>','--request-sha256','<REVIEWED_RAW_SHA>','--output','<NEW_RECEIPT>'],('--workspace','--pin','--request','--request-sha256','--output'),why='原独立目标中嵌套有类型目标，有限代表案例源/独立IR实际轨迹，未观察项UNKNOWN；不提交不批准。'),
  rec('project/policy-epoch-adopt',['--locator','<EXACT_OLD_EPOCH_LOCATOR>','--pin','<CURRENT_PIN>','--directory','<NEW_LOCATOR_DIR>','--allow-ordinary-edit'],('--locator','--pin','--directory','--allow-ordinary-edit'),(),'explicit_new_practice','仅明确采用现有精确当前旧纪元定位到可普通编辑范围，不改数据库或规则。'),
  rec('project/policy-epoch-read',['--locator','<EXACT_EPOCH_LOCATOR>','--pin','<EXACT_CURRENT_OR_HISTORICAL_PIN>'],('--locator','--pin'),why='核对同一Store历史或当前完整Pin及独立规则纪元；不运行、编辑或批准。'),
  rec('project/policy-epoch-transition',['--previous-workspace','<EXACT_CONTEXT>','--previous-pin','<EXACT_PIN>','--policy','<INDEPENDENT_POLICY>','--approved-spec-sha256','<REVIEWED_POLICY_SHA>','--policy-raw-sha256','<REVIEWED_RAW_SHA>','--request','<REVIEWED_V2_EDIT>','--request-raw-sha256','<REVIEWED_EDIT_SHA>','--expected-transition-sha256','<REVIEWED_TRANSITION_SHA>','--structural-draft-sha256','<EXACT_CHECKED_DRAFT_SHA>','--directory','<NEW_LOCATOR_DIR>'],('--previous-workspace','--previous-pin','--policy','--approved-spec-sha256','--policy-raw-sha256','--request','--request-raw-sha256','--expected-transition-sha256','--structural-draft-sha256','--directory'),(),'explicit_original_gate','明确批准全新独立规则后重建精确v2草案，通过原独立完整Gate与CAS；同规则普通修改不造新时期。'),
  rec('project/policy-epoch-transition',['--previous-workspace','<EXACT_CONTEXT>','--previous-pin','<EXACT_PIN>','--policy','<INDEPENDENT_POLICY>','--approved-spec-sha256','<REVIEWED_POLICY_SHA>','--policy-raw-sha256','<REVIEWED_RAW_SHA>','--request','<REVIEWED_EDIT>','--request-raw-sha256','<REVIEWED_EDIT_SHA>','--expected-transition-sha256','<REVIEWED_TRANSITION_SHA>','--directory','<NEW_LOCATOR_DIR>'],('--previous-workspace','--previous-pin','--policy','--approved-spec-sha256','--policy-raw-sha256','--request','--request-raw-sha256','--expected-transition-sha256','--directory'),(),'explicit_original_gate','同一Store连续独立规则版；重新实际完整Gate和原子CAS，保留旧历史，不自动迁移；新普通编辑范围必须明确授权。'),
  rec('project/policy-branch',['--previous-workspace','<ORIGINAL_WORKSPACE>','--previous-pin','<ORIGINAL_PIN>','--draft','<EXACT_DRAFT>','--draft-sha256','<REVIEWED_DRAFT_SHA>','--policy','<NEW_INDEPENDENT_POLICY>','--approved-spec-sha256','<EXPLICIT_REVIEWED_POLICY_SHA>','--policy-raw-sha256','<REVIEWED_RAW_POLICY_SHA>','--expected-transition-sha256','<REVIEWED_TRANSITION_SHA>','--directory','<NEW_DIR>'],('--previous-workspace','--previous-pin','--draft','--draft-sha256','--policy','--approved-spec-sha256','--policy-raw-sha256','--expected-transition-sha256','--directory'),(),'explicit_original_gate','明确独立新政策和旧同Pin草案，原完整新Gate后才建立独立新Store，旧权威历史不变，不自动转移旧批准。'),
  rec('project/rules',['--policy','<NEW_INDEPENDENT_POLICY>','--previous-workspace','<OLD_WORKSPACE>','--previous-pin','<OLD_PIN>'],('--policy','--previous-workspace','--previous-pin'),why='旧独立已批准政策与新独立草稿精确差异，分页只读不自动批准或改旧Store。'),
  rec('standard-multi-data-distinguishing-witness',['--workspace','<WORKSPACE>','--pin','<PIN>','--request','<EXACT_FINITE_CANDIDATE_REQUEST>','--request-sha256','<REVIEWED_SHA>','--output','<NEW_DIR>'],('--workspace','--pin','--request','--request-sha256','--output'),(),'explicit_independent_evidence','在原独立批准有限目录选择最少额外区分输入，冻结预测并真实 source/IR 验证；未执行仍未知，不给修复或新批准。'),
  rec('standard-graph-order-goal-repair',['--workspace','<WORKSPACE>','--pin','<PIN>','--request','<EXACT_INDEPENDENT_ORDER_REQUEST>','--request-sha256','<REVIEWED_SHA>','--output','<NEW_DIR>'],('--workspace','--pin','--request','--request-sha256','--output'),(),'explicit_independent_evidence','原同块可安全移动纯调用，有限旧/交换候选，独立顺序目标与原完整Gate实际通过后才给隔离建议；歧义/未知不选，不提交。'),
  rec('project/goal',['catalog','--workspace','<WORKSPACE>','--pin','<PIN>'],('--workspace','--pin'),(('action','catalog'),),why='普通项目目标目录：沿用原真实诊断范围，不执行或批准。'),
  rec('standard-goal-diagnose',['catalog','--workspace','<WORKSPACE>','--pin','<PIN>'],('--workspace','--pin'),(('action','catalog'),),why='同一入口查看已批准案例、根及适用范围，不执行或批准。'),
  rec('standard-multi-data-workflow-goal-repair',['--workspace','<WORKSPACE>','--pin','<PIN>','--request','<EXPLICIT_BOUNDED_REQUEST>','--request-sha256','<REVIEWED_REQUEST_SHA>','--output','<NEW_DIR>','--full-original-gate'],('--workspace','--pin','--request','--request-sha256','--output','--full-original-gate'),(),'explicit_independent_evidence','有限独立流程候选与原完整Gate；唯一全通过才返回隔离建议，不自动提交。'),
  rec('standard-multi-data-workflow-goal-alignment',['--workspace','<WORKSPACE>','--pin','<PIN>','--request','<EXPLICIT_TARGET_REQUEST>','--request-sha256','<REVIEWED_REQUEST_SHA>','--output','<NEW_DIR>'],('--workspace','--pin','--request','--request-sha256','--output'),(),'explicit_independent_evidence','已批准的独立流程目标、原实际源/独立IR生命周期；同值错误流程明确冲突，未知不猜，不新增批准或提交。'),
  rec('standard-multi-data-generic-catalog',['--workspace','<WORKSPACE>','--pin','<PIN>','--output','<NEW_DIR>'],('--workspace','--pin','--output'),(),'explicit_independent_evidence','原批准有限目录全根静态预测和有限代表真实运行；未执行路径仍UNKNOWN，不新增批准。'),
  rec('standard-multi-data-generic-witness',['--workspace','<WORKSPACE>','--pin','<PIN>','--case','<ORIGINAL_APPROVED_CASE>','--output','<NEW_DIR>'],('--workspace','--pin','--case','--output'),(), 'explicit_independent_evidence','有原checker精确泛型见证才静态预测；真实有限case核对，未知或预算不足仍UNKNOWN，不更改权威。'),
  rec('standard-multi-data-prefix-coverage',['--workspace','<WORKSPACE>','--pin','<PIN>','--output','<NEW_DIR>'],('--workspace','--pin','--output'),(), 'explicit_independent_evidence','实际执行原批准有限案例，核对可证局部前缀并新建输出；整根未来路径与未核结果保持UNKNOWN，不更新原业务规则。'),
  rec('standard-goal-diagnose',['analyze','--workspace','<WORKSPACE>','--pin','<PIN>','--seed','<CASE_ID>','--output','<NEW_DIR>'],('--workspace','--pin','--seed','--output'),(('action','analyze'),),'explicit_independent_evidence','原有限实际预测和真实流程图；缺独立业务规则保持UNKNOWN。'),
  rec('project/goal',['repair','--workspace','<WORKSPACE>','--pin','<PIN>','--repair-request','<REJECTED_DRAFT_AND_INDEPENDENT_TARGET_REQUEST>','--repair-request-sha256','<REVIEWED_RAW_SHA>','--output','<NEW_DIR>'],('--workspace','--pin','--repair-request','--repair-request-sha256','--output'),(('action','repair'),),'explicit_independent_evidence','原锁定普通项目：真实错连参数、独立同值目标，有限引用候选完整核证，唯一才运行原完整Gate并给隔离草案；歧义/未知不猜；其他原GraphMove范围不扩张，不提交。'),
  rec('standard-goal-diagnose',['repair','--workspace','<WORKSPACE>','--pin','<PIN>','--repair-request','<EXPLICIT_BOUNDED_REQUEST>','--output','<NEW_DIR>'],('--workspace','--pin','--repair-request','--output'),(('action','repair'),),'explicit_independent_evidence','明确有限候选请求：原独立门禁与真实流程核证，唯一满足全部原独立规则才给修正草案；不自动提交。'),
  rec('standard-local-closed-capture-repair',['--workspace','<WORKSPACE>','--pin','<PIN>','--request','<BOUNDED_APPROVED_REQUEST>','--request-sha256','<REVIEWED_SHA>','--output','<NEW_DIR>'],('--workspace','--pin','--request','--request-sha256','--output'),(),'explicit_independent_evidence','有限常量候选实跑原独立规则；UNKNOWN不猜，唯一只是草案。'),
  rec('goal/view',['--store','<GOAL_STORE>','--approved'],('--store','--approved'),why='读原独立目标；不能从程序表现生成批准。'),
  rec('standard-goal-workflow',['--workspace','<WORKSPACE>','--pin','<PIN>','--request','<INDEPENDENT_REQUEST>','--request-sha256','<REQUEST_SHA>','--output','<NEW_OUTPUT>'],('--workspace','--pin','--request','--request-sha256','--output'),(),'explicit_independent_evidence','真实有限范围流程观察；UNKNOWN不猜，草案不提交。'),
  rec('standard-goal-wizard',['catalog','--workspace','<WORKSPACE>','--pin','<PIN>','--store','<GOAL_STORE>','--profile','<EXACT_PROFILE>'],('--workspace','--pin','--store','--profile'),(),why='使用原明确范围的目标向导目录，不添加批准。')],
 'inspect':[
  rec('project/flow',['--pin','<CURRENT_PIN>','--definition','<EXACT_DEFID>'],('--pin','--definition'),why='普通GraphMove稳定当前Pin：真实checker/独立IR自动推导静态可能控制流，工程目录可直接查；不执行、不比较独立目标、不猜实际因果。'),
  rec('standard-port-canonicalize',['--source','<EXACT_DETACHED_OLD_GRAPH>','--expect-source-sha256','<REVIEWED_SOURCE_SHA>','--output','<NEW_CANONICAL_GRAPH>'],('--source','--expect-source-sha256','--output'),(),'explicit_output','明确旧命名端口图一次接入，真实独立IR等价才生成新源；不批准、不创建工作区、不覆盖旧图。'),
  rec('project/standard',['--source','<CANONICAL_DETACHED_SOURCE>'],('--source',),why='固定 Bind 0.1 的明确安装检查路线逐条真实静态审查；不自动选择、提交、运行或承诺原生。'),
  rec('project/standard',['--workspace','<WORKSPACE>','--pin','<PIN>','--capabilities-only'],('--workspace','--pin','--capabilities-only'),why='原精确per-Pin能力卡。'),
  rec('project/graph',['--definition','<EXACT_DEFID>','--max-bytes','8192'],('--definition','--max-bytes'),why='精确局部定义，较小边界，不猜同名。'),
  rec('project/inspect',['--index-cache','<AUTHENTICATED_INDEX>','--pin','<PIN>','--index-relation','compact-context','--definition','<EXACT_DEFID>','--max-bytes','8192'],('--index-cache','--pin','--index-relation','--definition','--max-bytes'),(('--index-relation','compact-context'),),why='已有认证当前Pin索引时局部读上下文。'),
  rec('project/context-pack',['--index-cache','<AUTHENTICATED_INDEX>','--pin','<PIN>','--definition','<EXACT_DEFID>','--max-bytes','8192'],('--index-cache','--pin','--definition','--max-bytes'),why='原局部上下文工具；需要原权限/实际索引，不生成业务批准。')],
 'update':[]
}
DOC_EXTRA={
 'start':('bind-v119-typed-structural-batch/README.md','bind-v118-local-compact/README.md','bind-v117-source-local-text-edit/README.md','bind-v116-source-local-text/README.md','bind-v150-text-bootstrap/START.zh-CN.md','bind-v146-default-text-edit/DEFAULT-TEXT-WORKFLOW.zh-CN.md','bind-v93-workflow-guide/FIRST-STEPS.zh-CN.md','bind-v96-receiving-template/README.zh-CN.md'),
 'terminal':('bind-v91-terminal-workflow/README.md','bind-v92-stdin-project-workflow/README.md'),
 'native':('bind-v137-detached-pure-batch/README.zh-CN.md','bind-v113-large-native-route/README.zh-CN.md','bind-v112-repeated-generic-callable-native-candidate/README.zh-CN.md','bind-v111-generic-callable-native-candidate/README.zh-CN.md','bind-v110-generic-callable-interpreted-candidate/README.zh-CN.md','bind-v109-generic-data-native-candidate/README.zh-CN.md','bind-v108-generic-data-interpreted-candidate/README.zh-CN.md','bind-v106-source-rebuild/README.zh-CN.md','bind-v105-nested-float-native-candidate/README.zh-CN.md','bind-v103-closed-float-native-candidate/README.zh-CN.md','bind-v102-closed-float-interpreted-candidate/README.zh-CN.md','bind-native-v88-primitive-scratch-next/README.zh-CN.md'),
 'graph':('bind-v113-typed-structural-batch-draft/README.zh-CN.md','bind-v111-node-detail/README.zh-CN.md','bind-v110-fixed-node-pages/README.zh-CN.md','bind-v109-signature-alignment/README.zh-CN.md','bind-v108-reference-table/README.zh-CN.md','bind-v107-reviewed-atomic-confirm/README.zh-CN.md','bind-v136-locked-reference-session/BEGINNER.zh-CN.md','bind-v136-locked-reference-session/README.md','bind-v135-locked-initial-session/README.md','bind-v134-locked-signature-session/README.md','bind-v133-atomic-session/README.md','bind-v103-batch-studio/README.zh-CN.md','bind-v131-atomic-leaf-draft/README.md','bind-v130-atomic-leaf-batch/example/README.md','bind-v102-float-commit-studio/START-HERE.zh-CN.md','bind-v102-float-commit-studio/README.zh-CN.md','bind-v101-float-studio/README.zh-CN.md','bind-v129-multisite-capture/README.md'),
 'goal':('bind-v121-scalar-formal/README.md','bind-v120-structural-epoch/README.md','bind-v119-nested-goal/README.md','bind-v118-epoch-ordinary/README.md','bind-v149-fixed-int-goal-review/FIXED-INT-GOAL-REVIEW.zh-CN.md','bind-v144-policy-epochs/POLICY-EPOCHS.zh-CN.md','bind-v148-fixed-int-trace-witness/FIXED-INT-TRACE-WITNESS.zh-CN.md','bind-v143-independent-policy-branch/INDEPENDENT-POLICY-BRANCH.zh-CN.md','bind-v142-policy-transition-review/POLICY-TRANSITION-REVIEW.zh-CN.md','bind-v145-multi-data-distinguishing-witness/MULTI-DATA-DISTINGUISHING-WITNESS.zh-CN.md','bind-v144-graph-order-goal-repair/GRAPH-ORDER-GOAL-REPAIR.zh-CN.md','bind-v143-workflow-goal-repair/MULTI-DATA-WORKFLOW-GOAL-REPAIR.zh-CN.md','bind-v142-multi-data-workflow-goal-alignment/README.zh-CN.md','bind-v141-generic-catalog-coverage/MULTI-DATA-GENERIC-CATALOG.zh-CN.md','bind-v140-concrete-leaf-repair/MULTI-DATA-LEAF-REPAIR.zh-CN.md','bind-v138-generic-concrete-witness/MULTI-DATA-GENERIC-WITNESS.zh-CN.md','bind-v137-checked-generic-proof/CHECKED-GENERIC-PROOF.zh-CN.md','bind-v136-multi-data-prefix-coverage/MULTI-DATA-PREFIX-COVERAGE.zh-CN.md','bind-v135-unified-multi-data-goal/MULTI-DATA-GOAL-DIAGNOSE.zh-CN.md','bind-v134-unified-goal-repair/START-HERE.zh-CN.md','bind-v134-unified-goal-repair/GOAL-DIAGNOSE.zh-CN.md','bind-v132-local-closed-capture-repair/CAPTURE-REPAIR.zh-CN.md',),
 'interop':('bind-c-structured-control-project-v136/README.md','bind-python-keyword-project-v135/README.md','bind-python-keyword-project-v134/REFERENCE.zh-CN.md','bind-c-closed-callback-project-v133/examples/SCOPE.zh-CN.md','bind-v132-crc32-runtime-comparison/README.zh-CN.md','bind-c-zlib-import-v131/WORKFLOW.md','bind-c-library-connections-v130/README.md','bind-c-data-pointer-types-v129/BEGINNER.zh-CN.md','bind-java-record-project-v128/README.md','bind-python-keyword-project-v127/README.md','bind-c-structured-control-project-v126/README.md','bind-python-keyword-project-v125/README.md','bind-v124-c-byte-transform/README.md'),
 'library':('bind-v115-lock-completion/README.md','bind-v150-text-bootstrap/START.zh-CN.md','bind-v114-url-reference-complete-lock/README.zh-CN.md','bind-v113-stdlib-url-reference/README.zh-CN.md','bind-v112-stdlib-table-key-integrity/README.zh-CN.md','bind-v111-stdlib-csv-contract/README.zh-CN.md','bind-v111-csv-bom-supplement/README.zh-CN.md','bind-v110-stdlib-package-compatibility/README.zh-CN.md','bind-v109-stdlib-csv-header/README.zh-CN.md','bind-v108-stdlib-json-merge-patch/README.zh-CN.md','bind-v107-stdlib-json-pointer/README.zh-CN.md','bind-v106-module-change-review/README.zh-CN.md','bind-v105-stdlib-dependency-graph/README.zh-CN.md','bind-v104-stdlib-line-diff/README.zh-CN.md','bind-v103-stdlib-delimiter-stream/README.zh-CN.md','bind-v102-stdlib-envtext/README.zh-CN.md','bind-v101-stdlib-base64url/README.zh-CN.md','bind-v100-invoice-retirement-practice/README.zh-CN.md','bind-v97-receiving-accept/README.zh-CN.md','bind-v95-library-discovery/README.zh-CN.md','bind-v107-current-library-workflow/README.zh-CN.md'),
 'file':('bind-v140-file-edit-diagnostic/FILE-DIAGNOSE-EDIT.zh-CN.md','bind-v139-file-diagnostic-workflow/README.zh-CN.md','bind-v138-file-lifecycle-observation/FILE-LIFECYCLE.zh-CN.md','bind-v88-file-recipe/README.zh-CN.md',),
 'inspect':('bind-v112-detached-canonical-import/README.zh-CN.md','bind-v141-source-engine-compatibility/SOURCE-COMPATIBILITY.zh-CN.md',),
 'update':('bind-scoped-release-v90/README.zh-CN.md','bind-scoped-update-v89/README.zh-CN.md')
}
SECTIONS={'start':'从零写第一个 Bind 程序','terminal':'终端','graph':'现在写一个可修改的程序','native':'不必选择内部执行引擎','library':'把自己的库加入实际项目','file':'处理实际文件','interop':'C 和 Python兼容','goal':'核对程序是否真的按业务流程运行','inspect':'大工程浏览时只展开所需部分','update':'更新'}
# Release owners maintain only this separate selected, formal-manifest-bound
# schema. No receipt content chooses which sections or fields are shown.
FACT_SCHEMA_NAME='PROJECT-GUIDE-FACTS.json'
FACT_SCHEMA_ID='bind-guide-receipt-facts-v1'
FACT_TYPES={'bool','uint','terminal_target'}
FACT_NAME=re.compile(r'[a-z][A-Za-z0-9_]{0,95}')
FORBIDDEN_FACT_NAME=re.compile(r'(^|_)(sha256|digest|ledger|token|secret|password|credential|url|uri|path|key)(_|$)',re.IGNORECASE)
def fact_name(s):
 return isinstance(s,str) and FACT_NAME.fullmatch(s) is not None and FORBIDDEN_FACT_NAME.search(s) is None
def distinct_pairs(items):
 out={}
 for key,value in items:
  if key in out:raise ValueError('duplicate fact declaration')
  out[key]=value
 return out
def invalid_constant(_):raise ValueError('nonfinite fact declaration')
def parse_fact_schema(raw):
 if not isinstance(raw,bytes) or not 0<len(raw)<=114688:raise ValueError('fact declaration size')
 x=json.loads(raw,object_pairs_hook=distinct_pairs,parse_constant=invalid_constant)
 if not isinstance(x,dict) or set(x)!={'schema','topics','sections'} or x['schema']!=FACT_SCHEMA_ID:raise ValueError('fact declaration schema')
 topics=x['topics'];sections=x['sections']
 if not isinstance(topics,dict) or set(topics)!=set(TOPICS) or not isinstance(sections,dict) or len(sections)>160:raise ValueError('fact declaration groups')
 for topic,keys in topics.items():
  if not isinstance(keys,list) or len(keys)>36 or any(not fact_name(k) for k in keys) or len(set(keys))!=len(keys) or any(k not in sections for k in keys):raise ValueError('fact declaration topic')
 if set(sections)!={key for keys in topics.values()for key in keys}:raise ValueError('unused fact section')
 for section,fields in sections.items():
  if not fact_name(section) or not isinstance(fields,dict) or not 1<=len(fields)<=24 or any(not fact_name(k) or not isinstance(v,str) or v not in FACT_TYPES or (v=='terminal_target' and k!='current_target') for k,v in fields.items()):raise ValueError('fact declaration fields')
 return x
def fact_value(v,kind):
 # Never return arbitrary strings, floating points, arrays, objects or
 # sensitive digests. A future semantic selector needs an explicit type.
 return (kind=='bool' and type(v)is bool or kind=='uint' and type(v)is int and 0<=v<=10**9 or kind=='terminal_target' and type(v)is str and v in ('terminal','terminal-stdin'))
def project_receipt_facts(receipt,schema,topic):
 if schema is None or topic not in TOPICS:return {}
 facts={}
 for key in schema['topics'][topic]:
  part=receipt.get(key)
  if not isinstance(part,dict):continue
  chosen={name:part[name]for name,kind in schema['sections'][key].items() if name in part and fact_value(part[name],kind)}
  if chosen:facts[key]=chosen
 return facts
def read_fact_schema(root,entry,formal,scope):
 try:
  if not isinstance(formal,dict) or not isinstance(scope,dict):raise ValueError('fact declaration manifest rows')
  q=entry.parent/FACT_SCHEMA_NAME;rel=str(q.relative_to(root));r=formal.get(rel)
  if not isinstance(r,dict) or scope.get(rel)!=r or q.resolve()!=q or not q.is_file() or q.stat().st_size>114688:raise ValueError('fact declaration is not exact selected original')
  raw=q.read_bytes()
  if len(raw)!=r['bytes']or digest_bytes(raw)!=r['sha256']or oct(stat.S_IMODE(q.stat().st_mode))!=r['mode']:raise ValueError('fact declaration identity')
  return parse_fact_schema(raw),digest_bytes(raw)
 except (ValueError,OSError,KeyError,TypeError):return None,None
def digest_bytes(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def result_fail(code,error,**x):return {'ok':False,'code':code,'error':error,**x},1
def parser_for(root,path):
 parts=path.split('/')
 if not (1<=len(parts)<=5 and all(re.fullmatch(r'[a-z0-9-]+',x)for x in parts)):return None
 choices=root.choices;parser=None
 for i,n in enumerate(parts):
  parser=choices.get(n)
  if parser is None:return None
  if i+1<len(parts):
   sub=[a for a in parser._actions if isinstance(a,argparse._SubParsersAction)]
   if len(sub)!=1:return None
   choices=sub[0].choices
 return parser
def actions(parser):
 return [a for a in parser._actions if not isinstance(a,(argparse._HelpAction,argparse._SubParsersAction))]
def option_name(a):return a.option_strings[-1]if a.option_strings else a.dest
def route_card(root,r):
 path,tail,flags,choices,kind,why=r;p=parser_for(root,path)
 if p is None:return {'route':path,'registered':False,'status':'not_registered','note_zh':'当前CLI没有这个路由，不推断可用。'}
 by={k:a for a in actions(p)for k in (a.option_strings or [a.dest])};missing=[x for x in flags if x not in by]
 bad=[f'{k}={v}'for k,v in choices if k not in by or by[k].choices is None or v not in by[k].choices]
 if missing or bad:return {'route':path,'registered':True,'status':'requested_option_not_registered','missing_flags':missing,'missing_choices':bad,'help_argv':[*path.split('/'),'--help'],'note_zh':'当前实际路由没有该参数/选择，不能套用。'}
 out={'route':path,'registered':True,'status':'registered_route_only_not_execution_proof','action_kind':kind,'help_argv':[*path.split('/'),'--help'],'note_zh':why}
 if tail or not any(a.required for a in p._actions):out.update(argv=[*path.split('/'),*tail],placeholders_require_explicit_values=any(x.startswith('<')for x in tail))
 else:out['example_omitted']='actual route has required inputs or subcommands; consult exact help'
 return out
def describe_route(root,path,offset,limit):
 p=parser_for(root,path)
 if p is None:return None
 aa=actions(p);rows=[]
 for a in aa[offset:offset+limit]:
  r={'names':a.option_strings or [a.dest],'destination':a.dest,'required':bool(a.required),'nargs':a.nargs,'help':a.help if isinstance(a.help,str)and a.help!=argparse.SUPPRESS else None}
  if a.choices is not None:
   z=list(a.choices);r['choice_count']=len(z);r['choices']=[x if isinstance(x,(str,int,bool,float))else str(x)for x in z[:64]];r['choices_truncated']=len(z)>64
  rows.append(r)
 return {'route':path,'registered':True,'schema_source':'actual_current_registered_argparse_not_execution_admission','options_total':len(aa),'offset':offset,'limit':limit,'options':rows,'next_offset':offset+limit if offset+limit<len(aa)else None,'mutually_exclusive_groups':[{'required':bool(g.required),'members':[option_name(a)for a in g._group_actions]}for g in p._mutually_exclusive_groups], 'subcommands':sorted({n for a in p._actions if isinstance(a,argparse._SubParsersAction)for n in a.choices}),'help_argv':[*path.split('/'),'--help']}
class ReleaseDocs:
 def __init__(self,res):
  self.root=Path(res['root']);self.rel=res['release'];self.version=int(self.rel[1:]);self.entry=Path(res['current_cli']);self.receipt=None;self.receipt_sha256=None;self.fact_schema=None;self.fact_schema_sha256=None
  mf=self.entry.parent/'PACK-MANIFEST.json';self.raw=mf.read_bytes()
  self.formal=json.loads(self.raw);self.files=self.formal['files']
  self.default=f'bind-v{self.version}-docs/START-HERE-V{self.version}.zh-CN.md'
  try:
   sp=self.root/'SCOPED-MANIFEST.json';rp=self.root/'SCOPED-RECEIPT.json'
   if sp.resolve()!=sp or rp.resolve()!=rp or sp.stat().st_size>32*1024**2 or rp.stat().st_size>1024**2:raise ValueError()
   sr=sp.read_bytes();ss=json.loads(sr);receipt_raw=rp.read_bytes();rr=json.loads(receipt_raw,object_pairs_hook=distinct_pairs,parse_constant=invalid_constant)
   if (rr.get('ok')is True and rr.get('release')==self.rel and rr.get('fixed_scope_manifest_sha256')==digest_bytes(sr) and rr.get('original_manifest_sha256')==ss.get('original_manifest_sha256')==digest_bytes(self.raw) and rr.get('active_cli_sha256')==res['entry_sha256'] and rr.get('active_studio_sha256')==res['studio_sha256'] and rr.get('selected_original_members')==len(ss['files']) and rr.get('selected_original_bytes')==ss['selected_bytes'] and rr.get('original_full_history_verified')is False and rr.get('private_authority_not_distributed')is True):
    self.receipt=rr;self.receipt_sha256=digest_bytes(receipt_raw)
    self.fact_schema,self.fact_schema_sha256=read_fact_schema(self.root,self.entry,self.files,ss['files'])
  except (ValueError,OSError,KeyError,TypeError):pass
 def document(self,n,heading=None):
  q=self.root/n;r=self.files.get(n)
  try:
   if not isinstance(r,dict)or q.resolve()!=q or not q.is_file()or q.stat().st_size>1024**2:return {'path':n,'status':'not_verified_installed_document'}
   raw=q.read_bytes()
   if len(raw)!=r['bytes']or digest_bytes(raw)!=r['sha256']or oct(stat.S_IMODE(q.stat().st_mode))!=r['mode']:return {'path':n,'status':'not_verified_installed_document'}
   out={'path':n,'status':'exact_manifest_document','sha256':r['sha256']}
   if heading:
    for i,line in enumerate(raw.decode('utf8').splitlines(),1):
     if line.startswith('#')and heading in line:out.update(line=i,heading=line.lstrip('# ').strip());break
   return out
  except (ValueError,KeyError,OSError,TypeError):return {'path':n,'status':'not_verified_installed_document'}
 def evidence(self,topic):
  if self.receipt is None:return {'status':'no_matching_current_scoped_release_receipt','note_zh':'仅当前路由存在；不是本scope已实测能力。请使用原实际检查。'}
  r=self.receipt;facts=project_receipt_facts(r,self.fact_schema,topic)
  out={'status':'matching_installed_release_receipt_not_new_execution','path':'SCOPED-RECEIPT.json','receipt_sha256':self.receipt_sha256,'observed_release':self.rel,'scope_sha256':r['fixed_scope_manifest_sha256'],'facts':facts,'fact_schema_status':'exact_selected_fact_schema' if self.fact_schema is not None else 'fact_schema_missing_or_invalid','fact_schema_sha256':self.fact_schema_sha256,'fact_schema_path':str((self.entry.parent/FACT_SCHEMA_NAME).relative_to(self.root)),'trust_note_zh':'本地包装收据与scope/CLI/formal身份一致；仅按精确选件中的schema投影，不独立认证发布收据或授权。'}
  if self.fact_schema is None:out['note_zh']='当前精确声明缺失或无效，不展示事实；原能力查询和路由保持。'
  elif not facts:out['note_zh']='本次发布收据没有已声明的该主题确切事实；不要补猜支持。'
  return out
def compact_features(x,ids=None,feature=None,historical=False):
 c=x.get('capabilities',{})
 if c.get('schema')!='bind-standard-accepted-capabilities-v1' or c.get('capability_query_read_only')is not True:return None
 if c.get('authorization_granted') is not False or c.get('automatic_migration') is not False:return None
 rows=c.get('features')
 if not isinstance(rows,list)or any(not isinstance(z,dict)or not isinstance(z.get('id'),str)for z in rows):return None
 if feature is not None:rows=[z for z in rows if z['id']==feature]
 elif ids is not None:rows=[z for z in rows if z['id']in ids]
 result=[]
 for z in rows:
  r={k:z[k]for k in ('id','label_zh','status','note_zh','original_route','required_explicit_inputs')if k in z}
  if 'evidence'in z:r['original_evidence_digest']=digest_bytes(canonical(z['evidence']))
  result.append(r)
 return {'status':'original_exact_accepted_capability_projection','program':x.get('program'),'standard':x.get('standard'),'selected_pin_read_only':c.get('selected_pin_read_only'),'compatibility_route':c.get('compatibility_route'),'original_card_digest':digest_bytes(canonical(x)),'features':result,'full_original_card_argv':['project','standard','--workspace','<WORKSPACE>','--pin','<PIN>','--capabilities-only',*(['--historical']if historical else[])],'scope':'selected exact accepted Pin only; no new approval or migration'}
def bounded_unbound_topic(out,a,topic,full_bytes):
 # Only the route menu can be paged. All exact release facts, receipt
 # identity and document metadata remain unchanged on every page.
 all_routes=out['routes'];total=len(all_routes);offset=a.guide_offset
 if offset>total:return result_fail('E_INPUT','Topic route offset is beyond the actual menu',total_routes=total)
 full_hash=digest_bytes(canonical(out))
 minimum=None
 remaining=total-offset
 for count in range(min(a.guide_limit,remaining),-1,-1):
  # Do not return a non-progressing page while routes remain.
  if remaining and count==0:continue
  page=dict(out);page['routes']=all_routes[offset:offset+count]
  nxt=offset+count if offset+count<total else None
  page['topic_route_page']={'partial':offset>0 or offset+count<total,'offset':offset,'returned':count,'total_routes':total,'omitted_routes':total-count,'full_topic_sha256':full_hash,'exact_release_facts_preserved':True,'documents_preserved':True,'note_zh':'仅分页真实路由菜单；每页仍包含完整已声明当前实证和文档。比较 full_topic_sha256 避免混合不同当前版本/收据。'}
  if nxt is not None:page['topic_route_page']['next_argv']=['project','guide','--topic',topic,'--offset',str(nxt),'--limit',str(a.guide_limit),'--max-bytes',str(a.guide_max_bytes)]
  if full_bytes<=16384:page['topic_route_page']['full_topic_argv']=['project','guide','--topic',topic,'--max-bytes',str(max(8192,full_bytes))]
  page['topic_route_page']['route_details_argv']=['project','guide','--route','<EXACT_ROUTE>']
  size=len(canonical(page))+1;minimum=size if minimum is None else min(minimum,size)
  if size<=a.guide_max_bytes:return page,0
 return result_fail('E_BUDGET','Exact current facts and document metadata plus a usable route page exceed the requested bound; increase max-bytes or query an exact route',required_bytes=minimum if minimum is not None else full_bytes,full_topic_required_bytes=full_bytes,max_bytes=a.guide_max_bytes)

def invoke(a,result,delegate):
 route=a.guide_route;topic=a.guide_topic;feature=a.guide_feature;ws=a.guide_workspace;pin=a.guide_pin;historical=a.guide_historical
 if (ws is None)!=(pin is None)or historical and ws is None or feature is not None and ws is None:return result_fail('E_INPUT','Guide exact accepted capabilities require both --workspace and --pin; no implicit head')
 if feature is not None and not re.fullmatch(r'[a-z][a-z0-9_]{0,127}',feature):return result_fail('E_INPUT','Use an exact original capability feature ID')
 if route and (ws is not None or feature is not None):return result_fail('E_INPUT','Route declaration and accepted capability selection are separate lookups')
 if not 1024<=a.guide_max_bytes<=16384 or not 1<=a.guide_limit<=16 or a.guide_offset<0:return result_fail('E_INPUT','Guide max-bytes 1024..16384, page limit 1..16, nonnegative offset')
 if not route and (a.guide_offset!=0 or a.guide_limit!=8) and not(topic and ws is None):return result_fail('E_INPUT','Use --offset/--limit only with --route or an unbound --topic')
 out={'ok':True,'schema':SCHEMA,'release':result['release'],'standard':{'id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256},'current_cli_sha256':result['entry_sha256'],'status':'read_only_navigation_not_execution_proof','authorization_granted':False,'automatic_migration':False}
 if route:
  value=describe_route(a._guide_route_tree,route,a.guide_offset,a.guide_limit)
  if value is None:return result_fail('E_INPUT','Unregistered actual command route',route=route)
  out['route']=value
 else:
  if topic or feature is None:docs=ReleaseDocs(result)
  if topic:
   out['topic']={'id':topic,'label_zh':TOPICS[topic][0],'summary_zh':TOPICS[topic][1]}
   out['routes']=[route_card(a._guide_route_tree,r)for r in ROUTES[topic]]
   out['documents']=[docs.document(docs.default,SECTIONS[topic]),*[docs.document(n)for n in DOC_EXTRA.get(topic,())]]
   if topic=='native':
    out['native_limit_note_zh']='freestanding固定宽度对象若有已声明实际收据，仅说明所列用户态无libc调用和实际ABI域；不是内核执行、启动或任意平台证明。'
   if topic=='terminal':
    out['target_note_zh']='terminal 是旧argv-only入口；terminal-stdin 是独立有界标准输入入口。只按匹配当前收据的 current_target 解释该组案例，不能作为其他目标的实证；缺 selector 不补猜。'
   if topic=='graph':
    out['studio']={'entry':str(Path(result['studio']).relative_to(Path(result['root']))),'sha256':result['studio_sha256'],'example_argv':['python3','<INSTALLED_STUDIO>','--workspace','<WORKSPACE>'],'default_note_zh':'先只读打开本机网页；明确授权的编辑仍原预览/Gate/CAS，不宣称真实桌面绘制。'}
   if topic=='update':
    out['update_note_zh']='仅使用已核验相邻ZIP和可信发布SHA；原安装不改，默认只读验证、显式新目录安装，不执行包内程序。'
   out['release_evidence']=docs.evidence(topic)
  elif feature is None:
   out['topics']=[{'id':n,'label_zh':v[0],'summary_zh':v[1]}for n,v in TOPICS.items()]
   out['first_read_only_argv']=['project','guide','--topic','start']
   out['route_details_argv']=['project','guide','--route','project/library/prepare']
   out['exact_workspace_argv']=['project','guide','--workspace','<WORKSPACE>','--pin','<PIN>','--topic','graph']
   out['documents']=[docs.document(docs.default),docs.document(f'bind-v{docs.version}-docs/GOAL-MAP-V{docs.version}.zh-CN.md')]
   out['release_evidence_status']=docs.evidence(None)['status']
  if ws is not None:
   x,rc=delegate(result['current_cli'],'project','standard','--workspace',str(ws),'--pin',str(pin),'--capabilities-only',*(['--historical']if historical else[]))
   if rc or not x.get('ok'):return x,rc if rc else 1
   selected=compact_features(x,FEATURES[topic]if topic else () if feature is None else None,feature,historical)
   if selected is None:return result_fail('E_ENGINE','Original exact capability card did not return a read-only no-authorization result')
   if feature and len(selected['features'])!=1:return result_fail('E_INPUT','Feature is not present in the original exact card',feature=feature)
   if not topic and feature is None:
    rows=x['capabilities']['features'];counts={}
    for z in rows:counts[z['status']]=counts.get(z['status'],0)+1
    selected['feature_status_counts']=counts
    selected['feature_ids']=[z['id']for z in rows]
   out['accepted_capabilities']=selected
  else:out['accepted_workspace_capabilities']='not_queried_without_explicit_workspace_and_pin'
 n=len(canonical(out))
 # Prioritize original exact per-Pin card over release-wide facts if both
 # exceed the requested bound. Do not silently drop evidence: a separate
 # read-only topic query retrieves the omitted release projection.
 if n+1>a.guide_max_bytes and ws is not None and topic and out.get('release_evidence',{}).get('facts'):
  ev=out['release_evidence'];ev['facts']={};ev['facts_omitted_for_bound']=True;ev['facts_query_argv']=['project','guide','--topic',topic]
  n=len(canonical(out))
 if topic and ws is None and (n+1>a.guide_max_bytes or a.guide_offset!=0 or a.guide_limit!=8):return bounded_unbound_topic(out,a,topic,n+1)
 if n+1>a.guide_max_bytes:return result_fail('E_BUDGET','Guide answer exceeds requested bound; choose one topic/feature or smaller route page',required_bytes=n+1,max_bytes=a.guide_max_bytes)
 return out,0

def invoke_source(a,cli):
 """Actual parser navigation from a source checkout, never an installation claim."""
 if any((a.guide_workspace is not None,a.guide_pin is not None,a.guide_feature is not None,a.guide_historical)):
  return result_fail('E_INSTALL','Source-only guide cannot verify accepted workspace capability or installed receipt; use an independently verified installed authority')
 route=a.guide_route;topic=a.guide_topic
 if not 1024<=a.guide_max_bytes<=16384 or not 1<=a.guide_limit<=16 or a.guide_offset<0:return result_fail('E_INPUT','Guide max-bytes 1024..16384, page limit 1..16, nonnegative offset')
 if not route and (a.guide_offset!=0 or a.guide_limit!=8) and not topic:return result_fail('E_INPUT','Use --offset/--limit only with --route or --topic')
 out={'ok':True,'schema':SCHEMA,'release':None,'source_preview':True,'standard':{'id':se.STANDARD,'normative_sha256':se.NORMATIVE_SHA256},'current_cli_sha256':digest_bytes(Path(cli).read_bytes()),'status':'source_parser_navigation_only_not_installed_execution','authorization_granted':False,'automatic_migration':False,'installation_verified':False,'release_evidence':{'status':'source_checkout_no_install_manifest_no_release_facts'},'note_zh':'仅当前源码实际注册的命令及帮助；没有安装清单，未验证核心、依赖、业务规则、图编辑或任何运行/编译能力。'}
 if route:
  x=describe_route(a._guide_route_tree,route,a.guide_offset,a.guide_limit)
  if x is None:return result_fail('E_INPUT','Unregistered actual command route',route=route)
  out['route']=x
 elif topic:
  out['topic']={'id':topic,'label_zh':TOPICS[topic][0],'summary_zh':TOPICS[topic][1]}
  # Help routes only: never present full installed-only command recipes as
  # executable source instructions or expose installed facts/paths.
  routes=[]
  for r in ROUTES[topic]:
   x=route_card(a._guide_route_tree,r)
   safe={k:x[k] for k in ('route','registered','status','help_argv','missing_flags','missing_choices') if k in x}
   if safe not in routes:routes.append(safe)
  out['routes']=routes
  out['documents']=[]
 else:
  out['topics']=[{'id':n,'label_zh':v[0]}for n,v in TOPICS.items()]
  out['first_read_only_argv']=['project','guide','--topic','start']
  out['route_details_argv']=['project','guide','--route','init']
 n=len(canonical(out))+1
 if topic and (n>a.guide_max_bytes or a.guide_offset!=0 or a.guide_limit!=8):
  return bounded_unbound_topic(out,a,topic,n)
 if n>a.guide_max_bytes:return result_fail('E_BUDGET','Guide answer exceeds requested bound; choose one topic or smaller route page',required_bytes=n,max_bytes=a.guide_max_bytes)
 return out,0
