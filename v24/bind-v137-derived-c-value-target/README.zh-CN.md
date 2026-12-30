# Bind → C：受限的完整值状态目标（源码 addon）
这是 Bind 0.1 既有权威图的一条派生 C 目标，不是修改语言标准，
也不是把原 C 函数体复制回来。它读取原独立检查后的 schema5 IR，
逐 PC 构造实际 C 标签、静态类型局部值、直接函数调用和分支；
没有运行时 opcode 分派器。输出是独立 GNU C11 程序，使用既有
checked-width C 辅助头。标签是后端内部表示，不是新增 Bind goto。

本次实际 scope：V135 的真实三函数、闭合纯 checked graph。
完整 record/list 值复制，状态包括所有32个 Cell，包含失败前已写字段；
保留 checked 运算及 get/put/slice bounds。类型固定、无动态调用、
递归、外部库执行、任意指针或原始 C ABI。byte 列表容量16385，
Cell 列表容量32，这是本目标资源上限，不是语言通用上限。
原 VM fuel 或资源使用量与 C 不保证等价。

实际结果（不是推测）：127 个有效表示均完整值状态一致，
对照原 GCC14+UBSan C、独立 Python 模型、Bind source VM、独立 checked IR，
以及 GCC14+UBSan 编译的本派生 C（31 成功、96 返回失败值）。
2 个 checked E_BOUNDS 非法表示与原语言一致，4 个独立传输
格式/容量负控正确拒绝。实测修正输出 flush 后，127 个正常结果与
6 个拒绝的输出和退出码逐字节相同；真实 /dev/full 由错误的退出0
纠正为71。GNU C 编译器报告的所有静态或 dynamic,bounded 栈帧
保守总和198888B，测试进程栈限8MiB；不是精确进程峰值。
未重新导入生成 C，未生成 Bind 原生机器码，不声称通用 C 转换、
LLVM、SQLite 或 Linux 完整移植，不涉及生产项目/批准。

## 复现已检查输入，再生成普通 C
请先遵循同仓库 `v24/bind-v135-fixed-structured-state/README.zh-CN.md`
的确切 C 源 → GCC14 raw/SSA → detached wire → 现有 V130
ordinary check/translate/check-ir 路径。V135 包装此前已经从独立精确
公开依赖子集真实运行；本 addon 不分发原源副本、原 raw dump、
canonical graph、IR、生成 C、二进制、历史私有验证或任何批准。
所需真实 V130 Linux x86_64 工具包、原核心和工具链见
DEPENDENCY-SCOPE.json。只下载源码预览不等于取得该核心。

令 ADDON 指向本目录，CHECKED 指向 V135 `normalize_checked.py`
成功创建的新目录，KIT 指向真实完整 V130 kit，OUT 为尚不存在的
独立输出目录（不在源码根/安装根内）。以下只派生源码；对当前
已检查的精确研究输入，核对全部六个原输出身份，防止误把任意 IR
或自制检查回执当作本研究实证。输入哈希是固定研究边界，不代表
独立业务批准，且不能证明调用者如何取得文件。
请只在可信本地运行环境执行自有源码，不使用 python -O。

```sh
python3 -I -B - "$ADDON" "$CHECKED" "$KIT" "$OUT" <<'PY'
import sys,hashlib,json
from pathlib import Path
addon,checked,kit,out=map(Path,sys.argv[1:])
addon=addon.resolve(strict=True); checked=checked.resolve(strict=True)
kit=kit.resolve(strict=True); out=out.absolute()
if out.parent.resolve()!=out.parent or out.exists() or out.is_relative_to(addon) or out.is_relative_to(kit):
    raise ValueError("new independent output directory required")
def sha(b):return hashlib.sha256(b).hexdigest()
pins=json.loads((addon/'DEPENDENCY-SCOPE.json').read_bytes())
for name,expected in pins['checked_outputs'].items():
    if sha((checked/name).read_bytes())!=expected:raise ValueError("checked output mismatch: "+name)
header=(kit/'bind-c-width-bidir-next/bind_checked_width.h').read_bytes()
if sha(header)!=pins['width_header_sha256']:raise ValueError("width header mismatch")
sys.path.insert(0,str(addon))
import typed_cfg as Q,emit_c_value as E,value_protocol as V
raw=(checked/'checked-ir.json').read_bytes(); ir=Q.strict(raw)
if Q.can(ir)!=raw:raise ValueError("noncanonical checked IR")
code,mapping=E.render(ir)
program=(code+V.emit(ir)).encode()
out.mkdir(mode=0o700)
(out/'program.c').open('xb').write(program)
(out/'bind_checked_width.h').open('xb').write(header)
(out/'map.json').open('xb').write(Q.can(mapping))
print('Generated only; no approval or native Bind artifact:',sha(program))
PY
```

这条生成命令的独立精确源子集测试只验证产生同一已测试 C 字节，
不重新执行原127全矩阵。独立目标编译示例（生成 C 的验证阶段已真实
执行对应编译参数；本说明不提供完整 clean-source 矩阵包装器）：

```sh
cd "$OUT"
gcc -std=gnu11 -O1 -Wall -Wextra -Wpedantic -fstack-usage \
  -fsanitize=undefined -fno-sanitize-recover=undefined -c program.c -o program.o
gcc -fsanitize=undefined -fno-sanitize-recover=undefined program.o -o program
```

程序通过 stdin/stdout 传递单个 case：前缀 BIND-C-VALUE-1，
固定整数十进制值、Bool 0/1、列表长度随后元素、record 按确定的
字段名字排序依次编码。查看 map.json 的已检查函数/PortID 类型，
以及 V135 独立模型。正常返回的业务 status=0 是完整正常值，
程序退出0；checked trap 或传输 E_C_PROTOCOL/E_C_TARGET_CAPACITY
退出70并向 stderr 报错，不是正常业务值；输出失败退出71。
只有完整 checked graph 返回后才尝试输出；失败的外部输出流本身
可能收到部分字节，不声称原子传输。每 case 独立进程。
源文件中的早期研究 docstring 保留测试时精确字节；本 README
区分此前和当前实际证据。既有 Bind 目标和原权限路径未改变。
