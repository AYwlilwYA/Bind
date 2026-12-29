# Bind 0.1 / V61 实际库目录

新手先打开 [START-HERE.zh-CN.md](START-HERE.zh-CN.md)，直接做一个真实库存例子。

- [库目录（67精确坐标）](标准库目录.zh-CN.md)
- [公开源码与完整安装的区别](源码与安装范围.zh-CN.md)
- [用同一原政策初始化、运行和编译](运行原库存例.zh-CN.md)
- [机器可查询索引](catalog.json)：实际公开函数签名、路径、哈希、依赖及provider声明。

Python本地检索：python3 catalog.py search 序列、python3 catalog.py show Bind.Sequence@1。此辅助工具独立于既有bind CLI；无远程注册表、无隐式权限、无旧项目迁移。
