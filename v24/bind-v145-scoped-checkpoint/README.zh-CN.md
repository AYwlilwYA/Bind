# Bind V144 → V145 Linux x86-64 精简工具包增量更新

这次已经从指定的完整 V144 安装目录只读基础，实际更新到独立的 V145 新目录。全部 9,121 个文件（9,115 个原件＋6 个封装文件）和 1,129 个目录逐项核验通过。此前旧增量链已另行真实验证，本次不是重新安装整个旧链。

更新 ZIP：Bind-V144-to-V145-Scoped-Checkpoint.zip，6,832,452 字节。
SHA-256: 2a19bcd26a513702238306b60b78cdc40ee7f90158a024742e7b482bea073472

Python 更新工具：scoped_checkpoint_v144_to_v145.py
SHA-256: db8464d7a75b6f1128270c2aac14322ee54092e5d484c36d77aeeb583b83a360

将 ZIP 与工具放在同一个普通目录，终端进入该目录。把以下两个示例路径换成自己已核验的 V144 安装目录和**尚不存在**的 V145 新目录。

先只校验，不写新安装目录：

    python3 scoped_checkpoint_v144_to_v145.py apply --base /路径/Bind-V144 --archive Bind-V144-to-V145-Scoped-Checkpoint.zip --update-sha256 2a19bcd26a513702238306b60b78cdc40ee7f90158a024742e7b482bea073472 --target /新路径/Bind-V145 --verify-only

校验成功后再实际安装：

    python3 scoped_checkpoint_v144_to_v145.py apply --base /路径/Bind-V144 --archive Bind-V144-to-V145-Scoped-Checkpoint.zip --update-sha256 2a19bcd26a513702238306b60b78cdc40ee7f90158a024742e7b482bea073472 --target /新路径/Bind-V145

最后在新安装目录执行真实已核验的入口：

    python3 /新路径/Bind-V145/verify-scoped-kit.py
    /新路径/Bind-V145/bind-public-cli-release-v145-next/bind project doctor
    /新路径/Bind-V145/bind-public-cli-release-v145-next/bind project guide --topic start
    /新路径/Bind-V145/bind-public-cli-release-v145-next/bind project guide --topic goal
    /新路径/Bind-V145/bind-public-cli-release-v145-next/bind project library find "" --all

最后一条空字符串参数不能省略；本次真实查询列出 99 个库。目标导航展示 V145 已封存的 12 项目标诊断事实，不是重新运行目标诊断或批准新的业务规则。

请为全新独立安装、ZIP 和安全余量准备至少约 700MB 可用空间。原 V144 安装仍保留。

工具不覆盖已有目录、不迁移工程数据库或旧 Pin、不批准业务规则、不自动授予权限。旧工程仍使用原安装、工作区和精确权限。新手可按当前教程从可读文本开始新工程，先独立审阅规则再接受。此更新只证明匹配精简安装的真实物料完整性，不证明任意程序、任意目标平台或全部历史原件。
