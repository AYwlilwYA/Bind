# Bind 525：单一明确版本的正规学习器候选

这是源码注册候选，**没有实际setup或新正式安装**。默认仍为current，
原legacy/current/current-flow三条registry记录逐项原样保留。新版本
current-unified-525 用真实 current-flow 作唯一明确前驱，不需要未注册
的index或524中间学习器。发布固定真实锚点
37cab438ccb2c16c046a70e8dc7d03cfa7f697c0 / tree
fb750341be148713e94031ba2ea784dcc0f31dd5 包含原共同projector和G03五件。
真正旧学习器 tool-info、原两件库、原三护根、旧Core attestation、
固定全部公开字节及旧522→index522→统一524→525的内存闭环已实际通过。
新源525 aggregate a1a700ab563a0c1117526ccc43a3c34aed0bfde1eb11f4eba42c9a706db7d36a，
CLI 36809a1e9f712ed7765913b433d71201b677cf2124c80be04a81e16ff7f1d92f。

根候选四文件为 render-registry.py 从现有root launcher/dispatch/helper
固定精确字节和已真实绑定的learner自动生成；原三registry/default的
AST literal比对相等，新根真实help已可见该显式版本、detached O0/O2
compile，缺真实descriptor的现有524仍被拒绝。编译不使用接受Pin、不
宣称accepted native；新独立library helper仅允许精确新CLI且仍走原两次
正常planner及库lock，旧helper原字节不变。原public root旧library
helper SHA漂移（旧dispatch锁e156c629…，实际公开ab8fa39d…）真实
find拒绝E_BINDLANG_CONTEXT。候选仅重绑该精确SHA。原521/522真实
context各调用Bind.Data/Bind.Text find，4次结果与原真实helper逐字节
相同，均无业务接受/授权、新Store。旧工具行、旧许可及默认不变。新库/compile/普通批次尚须真实
setup后验证；Studio保持未准入，不借旧Studio证明。

## 唯一正规新建入口（待正式候选发布、容量批准）

```sh
/absolute/Bind/bindlang setup --version current-unified-525 \
  --checkout /absolute/Bind \
  --base-learning /absolute/actual-current-flow \
  --directory /absolute/external/new-learning
/absolute/Bind/bindlang context --repo /absolute/Bind \
  --learning /absolute/external/new-learning > new-context.json
```

明确新不存在外部路径，不覆盖已存在树。原学习器实际核验全部前驱；
原projector require_external_output 完整 marker/保护根/no-replace规则
不变，任何拒绝即停止。新真实临时树逐件验证，生成真实receipt及
descriptor后原子发布，再验证整个正常tool-info。绝不手工造descriptor、
替旧项目重新绑定Pin或修改系统保护。原先未绑定release时setup实际
E_RELEASE_UNBOUND拒绝并无目录；本次不执行新setup。

最低预估一个新源码约9.13MB，库16KiB，元数据、目录与一次新小项目/
native对象需额外约1–2MiB；仅待协调后一次新树。发布源码候选不等于
完成注册/测试；依次实测 context/tool-info、原小工程Gate/IR与CAS批次、
旧/异工具Pin拒绝、库真实双planner及O0/O2，再判断资格。
