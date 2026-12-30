# Bind V143 → V144 Linux x86-64 精简工具包增量更新

本次已实际从精确 V143 安装只读基础，更新到独立新目录 V144：全部8583个文件（8577原件＋6封装文件）和1122个目录逐项核验通过。此前的旧增量链已经另行真实验证，本次不会重新安装整个旧链。

更新 ZIP：Bind-V143-to-V144-Scoped-Checkpoint.zip，6,830,958字节。
SHA-256: 293edf68086925ef0eeff85b3d1e6378a753ed49e7431d8a618d1abaf7c724da

Python更新工具：scoped_checkpoint_v143_to_v144.py
SHA-256: d2c37e2d572886562c5ca8500d0bd544ff6368b5aaa34b598fb61b4d2e9af5b9

将 ZIP 与工具放在同一个普通目录，终端进入该目录。把下列两个示例路径换成自己已核验的 V143 安装目录和**尚不存在**的 V144 新目录。

先只校验，不写新安装目录：

    python3 scoped_checkpoint_v143_to_v144.py apply --base /路径/Bind-V143 --archive Bind-V143-to-V144-Scoped-Checkpoint.zip --update-sha256 293edf68086925ef0eeff85b3d1e6378a753ed49e7431d8a618d1abaf7c724da --target /新路径/Bind-V144 --verify-only

校验成功后再实际安装：

    python3 scoped_checkpoint_v143_to_v144.py apply --base /路径/Bind-V143 --archive Bind-V143-to-V144-Scoped-Checkpoint.zip --update-sha256 293edf68086925ef0eeff85b3d1e6378a753ed49e7431d8a618d1abaf7c724da --target /新路径/Bind-V144

最后在新安装目录执行真实已核验入口：

    python3 /新路径/Bind-V144/verify-scoped-kit.py
    /新路径/Bind-V144/bind-public-cli-release-v144-next/bind project doctor
    /新路径/Bind-V144/bind-public-cli-release-v144-next/bind project guide --topic start

请为全新独立安装、ZIP和安全余量准备至少约700MB可用空间。原 V143 安装仍保留。

工具不覆盖已有目录、不迁移工程数据库或旧 Pin、不批准业务规则、不自动授予权限。旧工程仍使用原安装、工作区和精确权限。新手可按 V144 当前教程从可读文本开始新工程，先独立审阅规则再接受。此更新只证明匹配精简安装的真实物料完整性，不证明任意程序、任意目标平台或全部历史原件。
