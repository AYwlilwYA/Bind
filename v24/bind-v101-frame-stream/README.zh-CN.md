# Bind.Binary.FrameStream@1 — 有界二进制分帧流

既有 Bind.Binary@1 有明确大小端、整数宽度、固定 u32BE 长度帧；Bind.Varint@1 有规范无符号 LEB128 和完整帧。它们可以从已完整的 bytes 和 offset 读取帧，但没有在输入被任意分块时维护未完成帧的普通状态。本包填补该实际缺口，**头部解码真实复用**原 Bind.Binary.read_u32_be / Bind.Varint.decode_u64，原旧包、协议、锁、接口不改。没有新核心语义、宿主调用、网络、文件路径或默认权限。

每个字节是 list<i64> 中 0..255 的整数；完全二进制，不解释字符编码。每条帧为显式选择的长度头，以及准确该长度的后续 payload：

- U32BE：4 byte 无符号 big-endian 长度。
- Varint：原既有 canonical unsigned LEB128 u64 长度，最多10字节；不接受 overlong/noncanonical、10th-byte overflow。0 长度合法两个格式均可以表示。

## 普通 API

- start(format,max_frame) -> Result<State,Error>，明确格式与 payload 最大长度。
- feed(state,chunk) -> Result<{state:State,frames:list<Frame>},Error>，输入一个明确 chunk，结果含新的普通不可变 state 与全部在这一 chunk 完成的帧。
- finish(state) -> Result<unit,Error>：完整边界 Ok，否则 Incomplete。
- decode_chunks(format,max_frame,chunks) -> Result<list<Frame>,Error>：普通批次包装器，逐一 feed 再 finish。

格式 sum 的命名 JSON 为 {"case":"U32BE","value":null} 或 {"case":"Varint","value":null}。Frame={start:i64,end:i64,payload:list<i64>}：start 为从流开始的绝对头部位置，end 不含在内；间隔包含源头和 payload 原始字节，payload 原样返回。零长度帧也有头、不会无限循环。

State = {format,max_frame,offset,start,header,expected,body}，offset 为已消费流字节数，start 为当前帧头位置，expected=-1 表示等待头部，否则是当前 payload 的预期总长度，header/body 为明确仍暂存的 bytes。状态可作为普通数据传递/保存，不是资源句柄、文件指针或加密认证历史。每次 feed/finish 会独立验证一致的 offset、header/body 边界/byte 范围、原 decoder canonical length；拒绝不可能出现的状态（例如伪造 expected 与实际头不匹配）。这不意味着一个结构上有效的外部 state 已通过身份认证或真的从某文件读过数据。finish 是纯完整性检查，不授予或撤销权限，调用者可以显式使用自己的旧不可变 state 值。

限制：max_frame 0..4096，chunk<=4096 bytes，累计 stream<=65536 bytes，每次 feed 最多128完整帧，每次 decode_chunks 最多128 chunks及256完整帧。头部宣称超限在消费 payload 前拒绝，varint 超长真实返回原 decoder 错误。前缀/数据可能被任意切割；每个 feed 在错误时不返回部分新 state/frames，调用者可保留自己原 state 或用更小 chunk 明确重试。decode_chunks 如果有任何错误不返部分结果，独立之前 feed 已得到的结果不被偷偷撤销。旧 runtime 指令 budget 仍另行有效；有界结构不宣称常量时间或无限流。大规模无界或实时流需外部应用另行设计。

错误：
- Byte：chunk 非byte整数绝对 offset，原 state 未更新。
- Header：start 绝对头位置和完整旧 Fixed 或 Varint decoder 错误；旧 decoder 的 offset 相对 header，要结合 start。
- FrameLength：start、精确 unsigned 长度 hi/lo（各32-bit limb）与limit，避免把过大 u64 转为 i64。
- Incomplete：phase=header/payload、准确start/offset、needed。固定头所缺字节准确；变长头未结束时 minimum needed=1，实际还需几字节未确定；payload 所缺字节准确。
- Limit：kind、actual、limit；State：伪造/不完整 state 的具体不变量名称。均不产生部分成功报告。

## 直接调用

将三份准确的本地包放到同一明确 library 目录：本包，既有 Bind.Binary@1（canonical42c4d6248b585f1ddef76385e3af09cd9490f181cf52f9367182aa1fb7b781b1），既有 Bind.Varint@1（canonical38cc8b5aca692fe6cf47e96d9f6b48d9e377180cafc9f96adfaebc112714065f）。两份旧包在已有安装各自 library 下；本产品不复制它们。版本锁是源内容引用，不授予宿主权限。

    BIND=/path/to/install/bind
    LIB=/path/to/explicit/local/library
    DEMO=/path/to/install/bind-v101-frame-stream/demo
    "$BIND" package-lock --package "$LIB/Bind.Binary.FrameStream@1.json" --package-entry decode_chunks --library-dir "$LIB" --output /tmp/new-stream.lock.json
    "$BIND" run --package "$LIB/Bind.Binary.FrameStream@1.json" --package-entry decode_chunks --library-dir "$LIB" --library-lock /tmp/new-stream.lock.json --language-profile pure-typed-exits-v37 --args '{"format":{"case":"Varint","value":null},"max_frame":10,"chunks":[[3,65],[66],[67,0]]}' --budget 50000000

得到两帧：{start:0,end:4,payload:[65,66,67]}、{start:4,end:5,payload:[]}。也可使用 start/feed/finish 普通图 API，分别调用 feed 保留返回的下一 state。三份真实示例：
- journal.json：固定长度二进制日志记录流；
- records.json：canonical varint 长度消息流；
- sensor.json：固定帧载荷必须正好10 bytes，复用原 Binary.read_u16_be 和 read_i64_le 解出 u16BE device 与 signed i64LE reading，并保留原 span。不是具体传感器/通信设备协议的兼容承诺，不接触真实设备。

## 实证范围

210 组普通 source、独立 checked IR、真实 Linux AMD64 ELF 三路与独立 Python struct / canonical LEB128 oracle 完整一致，覆盖 split、空帧、错误头、伪造状态、不完整 EOF、索引与边界。另真实从头完整 65536 bytes 输入（128个512-byte frame，16×4096实际块）三路一致3660321 ticks；真实65537追加第17块拒绝，3660351 ticks，不只是凭伪造 offset。8 个旧完整帧实际 source/IR 对照原 decoder 不改。Sensor 128帧实际248728 ticks，与旧大小端函数、signed MIN/MAX同一真实程序组合。原独立合成 Sensor8 Gate/native8 全过，同型 stable 最大帧值10→9预览成功但原业务 E_VALIDATOR 拒绝，旧 head byte exact 不变。这不是用户真实设备或生产业务批准。未加语言/compiler profile/外部provider。
