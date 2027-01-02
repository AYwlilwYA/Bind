### 公开统一目录入口已实际回归

真实 clean Git 79b219c610067e1b7ae93fc8ac22f99c9321141f（tree1601e028e939f7213000aa2151ab4b7c1b4e91cc），根 bindlang SHAa82eb310…f11b、dispatcher SHAd0f6d732…91f1。直接执行该真实公开根，现有current521上下文默认 libraries find Bind. 返回17项（7305字节），与旧根完整输出逐字节相等；显式 libraries --catalog radix-25 find Bind. 返回25项（10782字节），与原固定公开helper完整输出逐字节相等。原branch predict帮助、file帮助与原真实既有readonly v3 r3的head逐字节一致；数据库、旧Pins、规则、锁及竞争哨兵/暂存Pin未改变。本轮未执行prepare、Gate或新Store，不能据此声称新的工程已接受。
