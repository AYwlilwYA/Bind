# 文件输入与两个普通纯文本库：真实可用的底层路径及入口缺口

现有公开 file project 的普通 init 只有固定文件库集合，没有自定义普通库锁选项。用其现有四包锁调用原文本解析器，对新 Bind.Text.Partition@1::partition 和 Bind.Text.Delimiter@1::split 分别实际 E_LIBRARY_LOCK（要求精确锁定导出）。不能通过手改旧工程库锁或跳过门禁假装已经支持。

本例证明更小的合法底层组合：不使用整个 Std9，只用已有原固定输入载体 Bind.IO.InputCursor@1、严格 UTF8 的 Bind.Bytes.Pure@1、两个新纯文本库。四个原公共源码/精确依赖锁总约17KB。原源码草案读取自己的有界UTF8文件，先按首次等号拆分，再按逗号拆字段，返回纯结果。没有输出文件、任意路径、网络或隐含宿主访问。实际原 file-source formation 使用原锁、原PortID绑定和原逆变换，原文件Core负责执行。没有新Core或语言标准。

独立真实验证：固定公开Git 799993fc2a7b0e4a8db1aa7a124a3395cdcb146f 的四源码，本地521原文本解析器+原标准文件formation，已公开文件源构建的原Core 36a0de9e…14247。实际 detached source check/translate通过，effect64，独立checked IR transport真，IR SHA169939429b5531aa364a65879921d36bd41d5261ed41785401805b8509bc825e。明确 stdlib-readonly grant 和自己合成输入 "名称=中,🙂," 实际返回 Ok({key:"名称",values:["中","🙂",""]})。没有grant的实际同一图运行返回 E_FFI_DENIED。原独立IR另行落地执行因本次128KiB预算未做，不得将原transport核验称作另一独立IR运行。旧Store、Pin、locator、policy和库锁均不变，没有创建新Store。

复验用真实构建的文件Core和已准备好的原当前521 CLI。以下脚本在明确的全新独立目录复制四小库、原parser/formation生成source，再实际检查与执行有限自造只读输入。不会注册普通file project、批准业务Gate或写旧图：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    T="$REPO/v24/bind-file-pure-combination"
    python3 -I -S -B "$T/check-combination.py" --repo "$REPO" --bind "$BIND" --core "$FILE_CORE" --directory "$HOME/BindFilePure-New"

脚本要求与本次真实实测精确相同的CLI和文件Core SHA，并保留真实输出。下一步才是给原公开文件项目入口增加明确选用的纯库候选/精确完整锁和独立审阅，而不是另造host许可或让原旧项目自动换锁。这个 detached proof 不是普通文件工程已可任意引库。
