### 在公开 branch/file 入口上的精确合并候选

基于实际公开 Git 93e4e44a1ac3c6cb83ad1c888745a7d0a192e8ba，原dispatcher SHAe8c8a3d…f765，候选固定新SHA d0f6d732…91f1。精确上下文补丁，零模糊合并；根 launcher 只重新绑定该固定SHA，不改原branch/file操作和任何项目图。

候选字节以真实checkout路径执行原固定helper，与未改公开根对照：默认完整17项 find Bind.逐字节相等；显式radix-25完整25项与固定公开helper逐字节相等。现有branch predict帮助、file帮助和既有v3 r3真实只读head也与原公开根逐字节相等。未执行完整prepare或新Store，本轮为候选合并前真实行为核验，不是更新后的公开根运行证明。
