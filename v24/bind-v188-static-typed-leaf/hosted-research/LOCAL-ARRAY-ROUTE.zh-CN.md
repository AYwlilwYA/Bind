# 固定局部数组：明确委托原正式 byte-region manifest 路

此前共同 hosted C研究入口仅私有 readonly span/受限静态helper。固定局部数组和初始化后的写读不是同一类外部地址能力。原 V47 byte-memory 适配器已随正式旧 kit 恢复，明确 scalar root ABI、局部 bounded stack region、共享 memory carrier、alive/init/extent 检查（至多8×1024B、总4096B）、受限借用指针，无任意原始地址或host授权。无需发明新核心语义或放宽 hosted 审核。c_research_entry.py 是显式共同入口：hosted 委托现有研究 static DAG；byte-region-manifest 只用原已注册 c-gcc14-byte-memory、gnu11、lp64-signed-char、bind-0.1、明确 manifest source closure，原正式 CLI 及必要研究源精确 SHA 锁。无自动fallback、不会偷偷把陌生 C 文本改为写内存语义。

## 实际支持与实际缺口
两份自编例仅区别返回值的 C 写法。原 hosted research 对无头的 local array 外部根例拒 exact two explicit hosted header imports。原正式 byte-region profile 直接传 .c 也真实 E_INPUT（明确 manifest 要求）。以 rejected-array-ref/local.c 和 project.json 输入原正式 manifest 路，a[idx] 读取真拒 unsupported actual typed GCC memory assignment array_ref，未产生图。它不是任意 C 数组都支持。此源在定义域本身可以有效；拒绝只是原 adapter 当前 GCC SSA shape 限制。

以 local-array/local.c 和 project.json 使用 u8 *p=a+idx; return *p;，原正式 CLI 实际GO standard_source_checked_not_business_accepted，真实 GCC metadata a extent2、2 byte stores、1 byte load、1 pointer addition、1 terminal lifetime end、all uses dominated、no calls/effect0。标准 canonical8731fe0dfbf04b5291b69e995753153697ba4b28302db9378f78a7f3a6c8b8ca，wire c62b6e216a467c3d197cacbea985c2c578d698e903fe50f6dc7f174225467e27，原 checked IR233f01d84a5f521433a530f4958de0b526db61618dbfa29231157760437d7d72，与重新标准transport原独立IR完全相同。不是业务 Gate 批准。

同545组定义C输入（256种低位字节两个合法读取位、随机u64、MAX回绕等）×原 C GCC/UBSan/真实标准 transport source/独立IR 四路线2180次，独立 (x+idx)%256 预期一致，Bind steps一致。原固定 kit driver.c实际 -MM依赖本例 local.c 和原 driver 真实文件。另未初始化/越界4组×2=8真正Bind E_BOUNDS，**这些C未定义输入不执行**。原标准、origin、独立checked IR哈希和失败日志均保留。本轮以 memfd 承载真实 transport 和IR，避免重复写盘。实际共同显式委托 argv 与此前真实原成功命令逐项相同；共同入口实际 raw-C manifest拒绝也与原正式拒绝一致。未再重复整个成功正式转换，不宣称全C或直接 array_ref 已修复。

## 使用
将 c_research_entry.py 放 hosted-research 根（保留原研究依赖）。两个同名 source/explicit manifest 放 local-array/ 与 rejected-array-ref/，测试 test_local_array.py 放 local-array/。固定准确 V186 kit 和 GCC14，输出新外部路径。普通 manifest 路不复制20 hosted系统头，不开任意写指针/host/ABI。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-local-array-test.XXXXXX)"
    python3 -B "$R/c_research_entry.py" byte-region-manifest "$KIT" "$R/local-array/project.json" "$T/standard.json"
    python3 -B "$R/c_research_entry.py" byte-region-manifest "$KIT" "$R/rejected-array-ref/project.json" "$T/refused.json" # 应拒绝
    DRIVER="$KIT/bind-c-gcc14-byte-memory/authored/driver.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -MM "$R/local-array/local.c" "$DRIVER"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 "$R/local-array/local.c" "$DRIVER" -o "$T/gcc.elf"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all "$R/local-array/local.c" "$DRIVER" -o "$T/ubsan.elf"
    python3 -B "$R/local-array/test_local_array.py" "$KIT" "$T/standard.json" "$T"

原只读研究入口仍可显式使用：
    python3 -B "$R/c_research_entry.py" hosted "$KIT" "$R/second.c" tally 64 "$T/readonly"

仅公开原创入口、两套 fixtures/manifest、测试、本说明；原kit driver需SHA c02dcebed8045ab82e3c8d95c55572a51d1c0ccdd36310740b17a9a0cd780b1c，未复制进仓库。本次没有修改任何原正式源/adapter，未建Store或授予业务批准。direct array_ref 真正缺口仍待 typed actual memory operand proof 的精确实现及独立验证。
