# Bind V142 → V143 Linux x86_64 精简工具包增量更新
本次真实实测以已精确核验的 V142 为只读基础，直接更新到新目录 V143，全部8047个文件（8041原件＋6封装文件）逐项校验通过。此前从V130完整包顺序更新至V142的独立实体链已分别验证，本次不重复安装整个旧链。

下载 ZIP 和同批次的 Python 更新工具。本次 ZIP 为6,695,311字节，SHA-256:
a09372f949572d25bf9c5d21e0b246de59931d06ee11465214f90663b1eb3f92

工具 scoped_checkpoint_v142_to_v143.py 的 SHA-256:
d6e607658d7d13196afbdfbdff09999d20927ccbbe1c81148f5dbb342e9a9634

先校验，不写新安装目录。把两个示例路径改成自己已有的 V142 安装目录和不存在的 V143 新目录，ZIP 与 Python 工具置于当前目录：

    python3 scoped_checkpoint_v142_to_v143.py apply --base /路径/Bind-V142 --archive Bind-V142-to-V143-Scoped-Checkpoint.zip --update-sha256 a09372f949572d25bf9c5d21e0b246de59931d06ee11465214f90663b1eb3f92 --target /新路径/Bind-V143 --verify-only

校验成功后，实际安装：

    python3 scoped_checkpoint_v142_to_v143.py apply --base /路径/Bind-V142 --archive Bind-V142-to-V143-Scoped-Checkpoint.zip --update-sha256 a09372f949572d25bf9c5d21e0b246de59931d06ee11465214f90663b1eb3f92 --target /新路径/Bind-V143

最后在新目录执行：

    python3 /新路径/Bind-V143/verify-scoped-kit.py
    /新路径/Bind-V143/bind-mid project doctor
    /新路径/Bind-V143/bind-mid project guide --topic start

请准备至少约650MB可用空间用于全新独立目录、ZIP和安全余量。工具不会覆盖已有目录，不会改动旧安装或迁移旧项目，不会批准任何业务规则。旧工程仍使用原来的工具、工作区和精确权限；如要用 V143 新建工程，先看原有独立规则审阅流程。此包只验证精简工具包实际物料，不证明任意程序、全部目标平台或完整历史所有原件。
