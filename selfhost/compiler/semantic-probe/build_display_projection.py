"""Author human labels in the one descriptor directory; no executable rules.
The prior tested no-display catalog remains preserved. A separate projection emits
only human metadata + existing authoritative type fields. Builtin metadata is
not user notes, and must not be used as proof of permission/validity.
"""
import json,hashlib,pathlib,re,copy
H=pathlib.Path(__file__).resolve().parent
src=H/'master_typed_catalog.json';g=json.loads(src.read_text());D=g['defs']['intrinsic.catalog']['body'][0]['value']['value']
def loc(label,meaning,inputs,output,limits):return dict(label=label,meaning=meaning,inputs=inputs,output=output,constraints=limits)
def both(zh,en):return {'zh':loc(*zh),'en':loc(*en)}
def add(name,zh,en):
 assert name in D and len(zh[2])==len(en[2])==len(D[name]['params']),name
 D[name]['display']=both(zh,en)
# Labels describe semantic operation, ordered input meaning, output meaning, and
# important error constraints. Types/effect bits always come from the descriptor.
for name,z,e,symbol in [('add','加法','Addition','+'),('sub','减法','Subtraction','−'),('mul','乘法','Multiplication','×'),('div','整数除法','Integer division','÷'),('mod','整数取余','Integer remainder','%')]:
 zargs=['左操作数','右操作数'];eargs=['left operand','right operand']
 zmeaning='计算左数 '+symbol+' 右数';emeaning='Compute left '+symbol+' right'
 limits=['输入为i64；结果必须在i64范围内。'];elimits=['Inputs are i64; result must fit i64.']
 if name in ('div','mod'):limits+=['除数不能为0；按运行时整数除法规则处理边界。'];elimits+=['Divisor must not be zero; integer division boundary rules apply.']
 add(name,(z,zmeaning,zargs,'整数结果',limits),(e,emeaning,eargs,'integer result',elimits))
for name,z,e,meaning in [('lt','小于','Less than','<'),('le','小于等于','Less than or equal','≤'),('gt','大于','Greater than','>'),('ge','大于等于','Greater than or equal','≥')]:
 add(name,(z,'判断左数 '+meaning+' 右数',['左整数','右整数'],'是否成立',['双方必须为i64。']),(e,'Test left '+meaning+' right',['left integer','right integer'],'true if relation holds',['Both operands must be i64.']))
for name,z,e,op in [('eq','相等','Equality','相等'),('ne','不相等','Inequality','不相等')]:
 add(name,(z,'判断两个值是否'+op,['左值','右值'],'是否成立',['具有兼容类型；引用与容器按运行时相等规则比较。']),(e,'Compare two values',['left value','right value'],'true if relation holds',['Compatible types; runtime equality rules apply to references and containers.']))
add('and',('并且','两个条件均为真才为真',['左条件','右条件'],'布尔值',['源表达式短路：左条件为假则不计算右侧。']),('Logical AND','True only when both conditions are true',['left condition','right condition'],'boolean',['Source expression short-circuits if left condition is false.']))
add('or',('或者','至少一个条件为真才为真',['左条件','右条件'],'布尔值',['源表达式短路：左条件为真则不计算右侧。']),('Logical OR','True if either condition is true',['left condition','right condition'],'boolean',['Source expression short-circuits if left condition is true.']))
add('not',('取反','把真变假、假变真',['原条件'],'相反布尔值',['必须为布尔值。']),('Logical NOT','Negate a condition',['condition'],'negated boolean',['Boolean required.']))
add('select',('条件选值','按条件从两个已求值的输入中选择',['条件','真时值','假时值'],'被选值',['不是短路控制；三个输入先求值。']),('Select value','Choose one of two evaluated values',['condition','true value','false value'],'chosen value',['Not short-circuit control; all inputs are evaluated.']))
for name,z,e in [('is_list','是列表','Is list'),('is_record','是记录','Is record'),('is_i64','是整数','Is i64'),('is_bool','是布尔值','Is boolean'),('is_text','是文本','Is text'),('is_unit','是空值','Is unit'),('is_ref','是引用','Is reference')]:
 add(name,(z,'检查值是否属于该运行时类别',['待检查值'],'是否属于',['不转换值；类别判断不自动授予权限。']),(e,'Test the runtime value category',['candidate value'],'category test',['Does not convert the value or grant authority.']))
add('len',('取长度','读取列表元素数、记录字段数或文本码点数',['集合或文本'],'长度整数',['不支持的类别会拒绝。']),('Length','Count elements, record fields, or text code points',['collection or text'],'integer count',['Unsupported categories fail.']))
add('get',('取元素/字段','按下标或字段名从集合中取出值',['列表或记录','下标或字段名'],'取出的值',['键必须存在、下标必须合法；不隐式转换。']),('Get item / field','Read a value by index or field key',['collection','index or field key'],'selected value',['Key/index must be valid; no implicit conversion.']))
add('append',('追加元素','将一个元素放在列表末尾，返回新列表',['原列表','新元素'],'新列表',['元素类型须兼容；受资源上限限制。']),('Append item','Return list with one item added at the end',['list','new item'],'new list',['Item type compatible; resource limits apply.']))
add('remove',('删除列表元素','按下标去掉一项，返回新列表',['原列表','删除下标'],'新列表',['下标必须有效。']),('Remove item','Return list without the indexed item',['list','index to remove'],'new list',['Index must be valid.']))
add('concat',('连接文本','把右文本接到左文本末尾',['左文本','右文本'],'连接后的文本',['输入均为文本；受资源上限限制。']),('Concatenate text','Append right text to left text',['left text','right text'],'concatenated text',['Both operands are text; resource limits apply.']))
add('keys',('列出字段名','取得记录的字段名，按确定顺序排列',['记录'],'字段名列表',['输入必须是记录。']),('Record keys','List record keys in deterministic order',['record'],'list of keys',['Record required.']))
add('has',('字段是否存在','判断记录里是否含指定字段',['记录','字段名'],'是否存在',['必须为记录和文本键。']),('Has key','Test whether a field exists',['record','field key'],'boolean',['Record and text key required.']))
add('put',('设置元素/字段','更新记录字段或列表元素，返回新集合',['原集合','字段名或下标','新值'],'新集合',['列表下标须合法，记录可增/改字段；类型和额度须满足。']),('Put item / field','Return a collection with an inserted or updated value',['collection','key or index','new value'],'new collection',['Valid list index; record insertion/replacement; type and resource limits apply.']))
add('drop_key',('移除字段','去掉指定记录字段，返回新记录',['原记录','字段名'],'新记录',['不存在的键不改变记录。']),('Drop record key','Return record without the key',['record','field key'],'new record',['Missing key leaves record unchanged.']))
add('slice',('截取片段','按半开区间[start,end)截取列表或文本',['原列表/文本','起始位置','结束位置'],'片段',['0≤开始≤结束≤长度；文本按码点。']),('Slice','Extract half-open range [start,end)',['list or text','start','end'],'slice',['0 ≤ start ≤ end ≤ length; text uses code points.']))
add('i64_text',('整数转文本','产生整数的十进制文字',['整数'],'十进制文本',['输入为i64。']),('Integer to text','Format integer in decimal',['integer'],'decimal text',['i64 required.']))
add('text_i64',('文本转整数','解析合法十进制整数文本',['十进制文本'],'整数',['格式必须合法，不能溢出i64。']),('Text to integer','Parse a strict decimal integer',['decimal text'],'integer',['Valid format and i64 range required.']))
add('text_bytes',('文本转UTF-8字节','把文本编码成UTF-8的0–255整数列表',['文本'],'字节列表',['受资源上限限制。']),('Text to UTF-8 bytes','Encode text as integers 0–255',['text'],'byte list',['Resource limits apply.']))
add('bytes_text',('UTF-8字节转文本','从有效UTF-8字节列表解码文本',['字节列表'],'文本',['每项0–255，必须为合法UTF-8。']),('UTF-8 bytes to text','Decode valid UTF-8 bytes',['byte list'],'text',['Each item 0–255; valid UTF-8 required.']))
add('json_text',('值转JSON文字','将可序列化值转成规范JSON文本',['待编码值'],'JSON文本',['引用等非JSON值拒绝；受资源限额。']),('Value to JSON text','Serialize a JSON-compatible value',['value'],'JSON text',['References and non-JSON values rejected; resource limited.']))
add('text_json',('JSON文字转值','把合法JSON文本解析成普通数据',['JSON文本'],'解析得到的数据',['只支持现有JSON值域；格式和资源检查。']),('JSON text to value','Parse JSON data',['JSON text'],'parsed data',['Supported value domain, syntax and resource checks apply.']))
add('join_text',('分隔连接文本','按分隔符连接文本列表',['文本列表','分隔文本'],'合并文本',['列表所有项是文本；结果受资源上限。']),('Join text','Join texts with a separator',['list of texts','separator'],'joined text',['All items text; resource limited.']))
add('alloc',('创建存储单元','在堆中创建保存初始值的存储单元',['初始值'],'单元引用',['受堆额度和生命周期约束；atomic内不允许。']),('Allocate cell','Create a heap cell with an initial value',['initial value'],'cell reference',['Heap limits/lifetime apply; prohibited in atomic.']))
add('read',('读取存储单元','通过单元引用读取当前值',['单元引用'],'当前值',['引用必须属于正确活跃单元；atomic内不允许。']),('Read cell','Read the value in a cell',['cell reference'],'current value',['Live valid cell reference required; prohibited in atomic.']))
add('write',('写入存储单元','将新值写入已有存储单元',['单元引用','新值'],'成功布尔值',['活跃引用且类型兼容；atomic内不允许。']),('Write cell','Update an existing cell',['cell reference','value'],'success boolean',['Valid live cell, compatible type; prohibited in atomic.']))
add('context_id',('当前执行上下文','返回当前执行实例身份',[],'上下文身份',['不是任意可伪造的业务ID。']),('Current context ID','Return current execution context identity',[],'context identity',['Not an arbitrary business identifier.']))
add('group_new',('创建任务组','创建可并发加入子任务的组',['并发上限','待处理上限'],'任务组身份',['用受限有效数量；atomic内不允许。']),('Create task group','Create group for concurrent children',['concurrency limit','pending limit'],'group identity',['Valid bounded capacities; prohibited in atomic.']))
add('group_close',('关闭任务组入口','禁止组继续加入新任务',['任务组身份'],'成功布尔值',['活跃任务组；atomic内不允许。']),('Close task group','Stop admitting new tasks to group',['group identity'],'success boolean',['Valid group required; prohibited in atomic.']))
add('group_cancel',('取消子任务','请求取消任务组中的指定任务',['任务组身份','任务身份'],'取消结果',['任务必须属于该组；atomic内不允许。']),('Cancel group task','Request cancellation of a group task',['group identity','task identity'],'cancellation result',['Task must belong to group; prohibited in atomic.']))
add('now',('读取逻辑时钟','读取当前调度语言时间',[],'逻辑时间整数',['不是未经授权的系统墙钟；atomic内不允许。']),('Logical clock','Read scheduler logical time',[],'logical time integer',['Not an arbitrary host wall clock; prohibited in atomic.']))
add('cell_read',('读共享状态','读取指定共享状态键的值',['共享状态键'],'当前值',['事务内通过当前事务读取；键/资源约束。']),('Read shared state','Read value at a shared state key',['state key'],'current value',['Uses current transaction inside atomic; key/resource checks apply.']))
add('cell_write',('写共享状态','在事务中写入共享状态，提交后生效',['共享状态键','新值'],'写入结果',['必须处于允许的atomic事务；冲突可重试。']),('Write shared state','Write shared state in a transaction',['state key','new value'],'write result',['Requires an atomic transaction; conflicts may retry.']))
assert all('display' in r for r in D.values())
# Builtin control names share actual op IDs; source-level labels remain a view.
def ctl(z,e,zm,em,zi=(),ei=(),zo='下一步',eo='next step',zl=(),el=()):return both((z,zm,list(zi),zo,list(zl)),(e,em,list(ei),eo,list(el)))
ir={
'const':ctl('常量','Constant','将图中固定值放入执行栈','Push the fixed source value',['常量值'],['literal'],'值','value'),
'load':ctl('读取局部变量','Load local','从当前帧读取已绑定槽','Read bound slot in current frame',['局部槽号'],['local slot'],'当前值','value',['必须已经绑定。'],['Slot must be bound.']),
'bind':ctl('绑定局部变量','Bind local','将求值结果连接到当前帧局部槽','Bind an evaluated value to local slot',['局部槽号','值'],['local slot','value']),
'unbind':ctl('解除局部绑定','Unbind local','解除当前帧该局部槽的绑定','Remove a local binding',['局部槽号'],['local slot']),
'list':ctl('组成列表','Build list','按有序输入组成列表','Construct an ordered list',['元素们'],['items'],'列表','list'),
'record':ctl('组成记录','Build record','将字段名和有序求值结果组成记录','Construct record from named fields',['字段名','值们'],['field keys','values'],'记录','record'),
'prim':ctl('基础运算','Primitive operation','调用目录中的基础操作','Execute intrinsic operation',['基础操作ID','输入值'],['primitive ID','operands'],'操作结果','result'),
'call':ctl('调用定义','Call definition','将有序实参连接到目标定义的稳定输入端口','Call a definition with ordered stable-port arguments',['目标定义','端口连线'],['target definition','ordered edges'],'返回值','return value'),
'closure':ctl('创建闭包','Create closure','保存目标定义及已绑定捕获端口','Capture selected input ports for a definition',['目标定义','捕获连线'],['target definition','captures'],'闭包','closure'),
'invoke':ctl('调用闭包','Invoke closure','连接剩余输入端口并执行闭包','Invoke closure with remaining input ports',['闭包','端口连线'],['closure','port edges'],'返回值','return value'),
'jump':ctl('跳到下一位置','Jump','转到指定的局部指令位置','Jump to an instruction position',['目标PC'],['target PC']),
'jump_false':ctl('条件不成立则跳转','Jump if false','条件为假时进入目标分支，否则继续','Jump to target when condition is false',['条件','目标PC'],['condition','target PC'],zl=['条件必须为bool。'],el=['Boolean required.']),
'end':ctl('结束本次执行','End frame','通过声明的退出原因返回值并结束当前帧','Return through declared exit reason and finish current frame',['退出原因','返回值'],['exit reason','value'],'退出结果','exit result'),
'dup':ctl('复制栈顶值','Duplicate top','复制栈顶的值引用','Duplicate the top stack value',zo='两个栈值',eo='two stack values'),
'pop':ctl('丢弃栈顶值','Discard top','移除已求值但不再使用的栈顶值','Drop an evaluated stack value'),
'emit':ctl('发送事件','Emit event','向指定上下文发送事件与值','Emit an event and value to a context',['事件ID','值','可选目标上下文'],['event ID','value','optional context'],zl=['不得伪造callback来源。'],el=['Callback-origin events cannot be forged.']),
'wait':ctl('等待事件','Wait for event','等待指定事件或超时，将等待结果绑定到槽','Wait for event or timeout into a local slot',['事件ID','目标槽','可选超时'],['event ID','target slot','optional timeout'],'等待结果','wait result'),
'spawn':ctl('加入并发子任务','Spawn child task','在任务组中启动定义实例','Start a definition instance in a task group',['任务组','目标定义','参数连线'],['task group','definition','argument edges'],'可选任务ID','optional task ID'),
'join':ctl('等待任务组结束','Join task group','等待组达到终态，绑定结果列表','Wait for group completion and bind terminal results',['任务组','目标槽'],['group','target slot'],'任务结果列表','task result list'),
'atomic_begin':ctl('开始原子事务','Begin atomic transaction','进入按共享状态冲突规则可重试的事务区域','Enter retryable shared-state transaction region',zl=['禁止不安全外部效果及嵌套atomic。'],el=['Unsafe effects and nested atomic forbidden.']),
'atomic_end':ctl('提交原子事务','End atomic transaction','检查冲突，成功提交或按规则重试','Validate transaction and commit/retry'),
'foreign_call':ctl('请求外部能力','Foreign capability call','通过固定版本ABI调用已授权能力','Invoke a granted pinned ABI capability',['能力稳定ID','参数连线'],['capability ID','argument edges'],'能力响应','capability response',['需真实运行时授权；atomic内禁止。'],['Runtime grant required; prohibited in atomic.'])}
front=(H.parents[1]/'src/frontend.cpp').read_text();names=re.search(r'std::string_view op_name\(Op op\).*?names\[\]\s*=\{([^}]+)\}',front,re.S)[1];assert set(re.findall(r'"([^"\n]+)"',names))==set(ir)
source={k:ir[v] for k,v in {'const':'const','ref':'load','bind':'bind','list':'list','record':'record','prim':'prim','call':'call','closure':'closure','invoke':'invoke','end':'end','emit':'emit','wait':'wait','spawn':'spawn','join':'join'}.items()}
source.update({'activate.once':ctl('如果…则…否则…','Conditional','判断条件一次，执行相应分支','Evaluate condition once and run matching branch',['条件','真分支','可选假分支'],['condition','true branch','optional false branch']),
'activate.keep':ctl('只要…就重复…','While loop','条件仍为真就重复执行主体','Repeat body while condition remains true',['条件','循环主体','可选结束分支'],['condition','loop body','optional end branch']),
'atomic':ctl('原子事务','Atomic transaction','把区域内共享状态变更作为一次事务执行','Execute region as one shared-state transaction',['事务主体'],['transaction body'],'事务完成后继续','continue after transaction')})
def dump(name,x):(H/name).write_text(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n')
dump('master_typed_catalog_display.json',g)
# Exact semantic digest ignores the non-executing display fields; raw graph SHA
# differs, and self-compilation of this graph naturally includes its literal data.
semantic=copy.deepcopy(g);sr=semantic['defs']['intrinsic.catalog']['body'][0]['value']['value']
for v in sr.values():v.pop('display')
assert semantic==json.loads(src.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
dump('intrinsic-display-map.json',{'schema':1,'source_sha256':sha(H/'master_typed_catalog_display.json'),'semantic_catalog_source_sha256':sha(src),'projection_only':True,'canonical':D,'aliases':g['defs']['intrinsic.aliases']['body'][0]['value']['value']})
dump('control-display.json',{'schema':1,'projection_only':True,'ir':ir,'source':source,'native_op_name_inventory_sha256':hashlib.sha256(names.encode()).hexdigest()})
print('primitive labels',len(D),'IR control labels',len(ir),'source labels',len(source),'semantic source unchanged',sha(src))
